"""
AI Service
AI 对话服务
"""
from typing import List, Optional, AsyncGenerator, Union, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import asyncio

from core.config import settings
from schemas.ai import ChatMessage
from services.resource import LLMModelService
from services.shared.llm_service import (
    normalize_model_id_for_google_gemini_api,
    resolve_google_gemini_chat_completions_url,
)
import httpx
import json
import uuid


class AIService:
    """AI对话服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.llm_model_service = LLMModelService(db)
        # 兼容旧代码：如果没有配置模型，使用环境变量
        self.openai_api_key = settings.OPENAI_API_KEY
        self.openai_base_url = "https://api.deepseek.com"

        # HTTP/2 + Gzip 压缩的客户端配置
        # 支持 HTTP/2 以提升性能（头部压缩、多路复用）
        # httpx 会自动处理 gzip 压缩（自动添加 Accept-Encoding: gzip）
        self._client_config = {
            "timeout": httpx.Timeout(120.0, connect=10.0),
            "limits": httpx.Limits(max_keepalive_connections=20, max_connections=100),
            "http2": True,  # 启用 HTTP/2 支持
            "verify": False,  # 验证 SSL 证书
            "follow_redirects": True,
            "trust_env": False,   # ⬅️ 关键：禁用读取系统代理环境变量
        }

    @staticmethod
    def _upstream_error_user_message(status_code: int) -> str:
        """将上游 LLM API HTTP 状态码映射为用户友好提示（原始响应仅写日志）。"""
        if status_code == 402:
            return "系统故障，请联系管理员"
        if status_code in (401, 403):
            return "系统故障，请联系管理员"
        if status_code == 429:
            return "请求过于频繁，请稍后重试"
        if status_code >= 500:
            return "服务暂时不可用，请稍后重试"
        return "生成失败，请稍后重试"

    def _update_token_usage_async(self, model_id: str, total_tokens: int) -> None:
        """
        异步更新 token 使用统计（后台任务）

        使用 create_task 创建后台任务，不阻塞主流程
        """
        async def _do_update():
            # 创建独立的数据库会话
            from db.session import async_session_maker
            async with async_session_maker() as db:
                try:
                    # 使用新的会话创建 service
                    llm_service = LLMModelService(db)
                    await llm_service.update_token_usage(model_id, total_tokens)
                    await db.commit()
                except Exception as e:
                    await db.rollback()
                    # 只记录警告，不影响主流程
                    logger.warning(f"Failed to update token usage (async): {e}")

        # 创建后台任务
        asyncio.create_task(_do_update())

    def _apply_cache_control_for_claude(
        self,
        messages: List[dict],
        model_id: str,
    ) -> List[dict]:
        """
        为 system 消息添加 cache_control，使系统提示词能命中缓存。
        兼容 OpenRouter、Anthropic 原生 API 等。ENABLE_PROMPT_CACHE 关闭时跳过。
        """
        if not settings.ENABLE_PROMPT_CACHE:
            return messages
        if not model_id:
            return messages
        # PROMPT_CACHE_FOR_ALL_MODELS=True 时对所有模型启用；否则仅对 Claude 等支持缓存的模型启用
        if not settings.PROMPT_CACHE_FOR_ALL_MODELS and "claude" not in model_id.lower():
            return messages

        result = []
        for msg in messages:
            if msg.get("role") != "system":
                result.append(msg)
                continue

            content = msg.get("content", "")
            if not content:
                result.append(msg)
                continue

            # 将 system 消息转为带 cache_control 的格式
            if isinstance(content, str):
                result.append({
                    "role": "system",
                    "content": [
                        {
                            "type": "text",
                            "text": content,
                            "cache_control": {"type": "ephemeral"},
                        }
                    ],
                })
            elif isinstance(content, list):
                # 已是数组格式，为每个 text 块添加 cache_control
                new_content = []
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        new_block = {**block, "cache_control": {"type": "ephemeral"}}
                        new_content.append(new_block)
                    else:
                        new_content.append(block)
                result.append({"role": "system", "content": new_content})
            else:
                result.append(msg)

        return result

    async def _get_model_config(self, model_id: str) -> tuple[Optional[str], Optional[str]]:
        """
        根据模型ID获取模型配置（API key 和 base_url）

        Args:
            model_id: 模型ID（可能是数据库ID字符串，或模型标识如 "gpt-4o"）

        Returns:
            (api_key, base_url) 或 (None, None) 如果未找到
        """
        try:
            model = None

            # 优化：直接判断类型，避免 try-except 造成的重复查询
            if model_id.isdigit():
                # 如果是纯数字，作为数据库ID查找
                model = await self.llm_model_service.get_llm_model_by_id(int(model_id))
            else:
                # 否则作为 model_id 查找
                model = await self.llm_model_service.get_llm_model_by_model_id(model_id)

            if model:
                if model.api_key and model.is_enabled:
                    base_url = model.base_url or self.llm_model_service.DEFAULT_BASE_URLS.get(model.provider)
                    # 规范化 base_url：移除末尾斜杠和路径部分
                    if base_url:
                        base_url = base_url.rstrip('/')
                        # 移除 /chat/completions 等路径（如果存在）
                        if '/chat/completions' in base_url:
                            base_url = base_url.split('/chat/completions')[0]

                    return model.api_key, base_url
        except Exception as e:
            logger.warning(f"Failed to get model config for {model_id}: {e}")

        return None, None

    async def _resolve_model_identity(self, model: str) -> Tuple[str, Optional[str]]:
        """
        解析数据库中的模型记录，得到上游 model_id 与 provider。
        model 可为数字主键或 model_id 字符串。
        """
        actual_model_id = model
        provider: Optional[str] = None
        try:
            if model.isdigit():
                llm_model = await self.llm_model_service.get_llm_model_by_id(int(model))
            else:
                llm_model = await self.llm_model_service.get_llm_model_by_model_id(model)
            if llm_model:
                actual_model_id = llm_model.model_id
                provider = llm_model.provider
        except Exception:
            pass
        return actual_model_id, provider

    @staticmethod
    def _is_wavespeed_api(base_url: Optional[str]) -> bool:
        """是否经 WaveSpeed 网关（可减少推理片段输出以降低 token）。"""
        return bool(base_url and "wavespeed" in base_url.lower())

    @staticmethod
    def _is_deepseek_api(provider: Optional[str], base_url: Optional[str]) -> bool:
        """是否走 DeepSeek 官方兼容接口（可开启思考模式）。"""
        if AIService._is_wavespeed_api(base_url):
            return False
        if provider == "deepseek":
            return True
        if base_url and "deepseek" in base_url.lower():
            return True
        return False

    @staticmethod
    def _should_enable_deepseek_thinking(model_id: str) -> bool:
        """
        是否向 DeepSeek 请求体注入思考模式字段。

        deepseek-chat 对应 V4 非思考模式，附带 thinking/reasoning_effort 可能导致上游异常；
        deepseek-reasoner 及 deepseek-v4-* 才应启用思考参数。
        """
        model_key = (model_id or "").strip().lower()
        if model_key == "deepseek-chat":
            return False
        if "reasoner" in model_key or model_key.startswith("deepseek-v4"):
            return True
        return False

    @staticmethod
    def _deepseek_thinking_fields() -> dict:
        """DeepSeek V4 思考模式：与 OpenAI SDK extra_body 扁平化后的 JSON 一致。"""
        return {
            "reasoning_effort": "high",
            "thinking": {"type": "enabled"},
        }

    def _resolve_client_config(self, base_url: Optional[str]) -> dict:
        """按上游地址选择 HTTP 客户端配置（DeepSeek 官方 API 在 HTTP/2 下偶发 StreamReset）。"""
        config = dict(self._client_config)
        if base_url and "deepseek.com" in base_url.lower():
            config["http2"] = False
        return config

    @staticmethod
    def _sanitize_request_body_for_gemini(request_body: dict) -> None:
        """
        Gemini HTTP OpenAI 兼容接口会拒绝部分 OpenAI 专有字段（Protobuf 严格校验），
        例如 frequency_penalty / presence_penalty，传入即 400。
        """
        request_body.pop("frequency_penalty", None)
        request_body.pop("presence_penalty", None)

    async def chat(
        self,
        messages: List[Union[dict, ChatMessage]],
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
    ) -> dict:
        """
        非流式对话
        
        Args:
            messages: 消息列表
            model: 模型ID（数据库ID字符串或模型标识）
            temperature: 温度参数
            max_tokens: 最大token数
            top_p: Top P采样
            frequency_penalty: 频率惩罚
            presence_penalty: 存在惩罚
        
        Returns:
            对话响应字典
        """
        # 尝试从数据库获取模型配置
        api_key, base_url = await self._get_model_config(model)
        
        # 如果数据库中没有配置，使用环境变量（向后兼容）
        if not api_key:
            # 优先使用 AI_COLLECT 专用配置
            if hasattr(settings, 'AI_COLLECT_API_KEY') and settings.AI_COLLECT_API_KEY:
                api_key = settings.AI_COLLECT_API_KEY
                base_url = settings.AI_COLLECT_BASE_URL or self.openai_base_url
            else:
                # 使用通用配置
                api_key = self.openai_api_key
                base_url = self.openai_base_url
            
            if not api_key:
                raise ValueError("模型未配置 API Key，且环境变量也未配置（请设置 AI_COLLECT_API_KEY 或 OPENAI_API_KEY）")
        
        # 转换消息格式（支持ChatMessage对象或字典）
        formatted_messages = []
        for msg in messages:
            if isinstance(msg, dict):
                formatted_messages.append(msg)
            else:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
        
        # 确定实际使用的模型标识与 provider（用于 DeepSeek 思考模式等）
        actual_model_id, db_provider = await self._resolve_model_identity(model)

        # 为 Claude 模型的 system 消息添加 cache_control，使系统提示词能命中缓存
        formatted_messages = self._apply_cache_control_for_claude(
            formatted_messages, actual_model_id
        )
        
        # 规范化 base_url 并构建完整 URL（与环境变量中带完整路径的配置兼容）
        normalized_base_url = base_url.rstrip('/')
        if '/chat/completions' in normalized_base_url:
            normalized_base_url = normalized_base_url.split('/chat/completions')[0]
        normalized_base_url = normalized_base_url.rstrip('/')
        if db_provider == "google":
            api_url = resolve_google_gemini_chat_completions_url(normalized_base_url)
        else:
            api_url = f"{normalized_base_url}/chat/completions"

        model_for_upstream = (
            normalize_model_id_for_google_gemini_api(actual_model_id, normalized_base_url)
            if db_provider == "google"
            else actual_model_id
        )

        # 构建请求体
        request_body = {
            "model": model_for_upstream,
            "messages": formatted_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p,
            "frequency_penalty": frequency_penalty,
            "presence_penalty": presence_penalty,
            "stream": False,
        }
        if self._is_deepseek_api(db_provider, base_url) and self._should_enable_deepseek_thinking(
            model_for_upstream
        ):
            request_body.update(self._deepseek_thinking_fields())
        if self._is_wavespeed_api(base_url):
            request_body["include_reasoning"] = False
        if db_provider == "google":
            self._sanitize_request_body_for_gemini(request_body)

        # 手动序列化JSON,确保正确的编码
        request_body_json = json.dumps(request_body, ensure_ascii=False)
        request_body_size = len(request_body_json.encode('utf-8'))

        # 构建请求头
        # httpx 会自动添加 Accept-Encoding: gzip, deflate
        # 显式添加可以确保压缩被启用
        request_headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept-Encoding": "gzip, deflate",  # 显式启用压缩
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
            "Content-Length": str(request_body_size),
        }

        # 调用 API（使用 HTTP/2 和 Gzip 支持）
        async with httpx.AsyncClient(**self._resolve_client_config(base_url)) as client:
            response = await client.post(
                api_url,
                headers=request_headers,
                content=request_body_json.encode('utf-8'),  # 手动编码,使用content而不是json
            )
            
            if response.status_code != 200:
                error_text = response.text

                # 🔍 详细错误日志
                # 查找system prompt长度(可能在任何位置)
                system_prompt_length = 'N/A'
                for m in formatted_messages:
                    if m.get('role') == 'system':
                        c = m.get('content', '')
                        if isinstance(c, str):
                            system_prompt_length = len(c)
                        elif isinstance(c, list):
                            system_prompt_length = sum(
                                len(b.get('text', '')) for b in c
                                if isinstance(b, dict) and b.get('type') == 'text'
                            )
                        break

                logger.error(f"❌ [API] LLM API请求失败 (非流式):")
                logger.error(f"  - HTTP Status: {response.status_code}")
                logger.error(f"  - API URL: {api_url}")
                logger.error(f"  - Request Model: {model_for_upstream}")
                if model_for_upstream != actual_model_id:
                    logger.error(f"  - Catalog Model: {actual_model_id}")
                logger.error(f"  - Model Type: {model}")
                logger.error(f"  - Response Headers: {dict(response.headers)}")
                logger.error(f"  - Error Response: {error_text[:1000]}")  # 限制长度
                logger.error(f"  - Request Messages Count: {len(formatted_messages)}")
                logger.error(f"  - System Prompt Length: {system_prompt_length}")

                # 如果是503,提供特别提示
                if response.status_code == 503:
                    logger.error(f"  ⚠️ 503错误可能原因:")
                    logger.error(f"    1. API网关过载或不可用")
                    logger.error(f"    2. Base URL配置错误: {api_url}")
                    logger.error(f"    3. 网关认证密钥(X-My-Gate-Key)无效")
                    logger.error(f"    4. 外部API服务暂时不可用")
                    logger.error(f"    💡 建议: 检查数据库中的base_url和api_key配置")

                raise Exception(self._upstream_error_user_message(response.status_code))
            
            data = response.json()

            # 更新 token 使用统计（异步后台任务，不阻塞响应）
            usage = data.get("usage")
            if usage and isinstance(usage, dict):
                total_tokens = usage.get("total_tokens", 0)
                if total_tokens > 0:
                    # 使用异步后台任务更新，不阻塞主流程
                    self._update_token_usage_async(actual_model_id, total_tokens)

            # 格式化响应（DeepSeek 思考模式会返回 reasoning_content）
            raw_msg = data["choices"][0]["message"]
            message_out = {
                "role": raw_msg["role"],
                "content": raw_msg.get("content"),
            }
            if raw_msg.get("reasoning_content"):
                message_out["reasoning_content"] = raw_msg["reasoning_content"]

            return {
                "id": data.get("id", str(uuid.uuid4())),
                "model": data.get("model", actual_model_id),
                "message": message_out,
                "usage": usage,
                "finish_reason": data["choices"][0].get("finish_reason"),
            }
    
    async def stream_chat(
        self,
        messages: List[Union[dict, ChatMessage]],
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
    ) -> AsyncGenerator[str, None]:
        """
        SSE 流式对话
        
        Args:
            messages: 消息列表
            model: 模型ID（数据库ID字符串或模型标识）
            temperature: 温度参数
            max_tokens: 最大token数
            top_p: Top P采样
            frequency_penalty: 频率惩罚
            presence_penalty: 存在惩罚
        
        Yields:
            JSON 字符串格式的流式数据块
        """
        # 尝试从数据库获取模型配置
        api_key, base_url = await self._get_model_config(model)
        
        # 如果数据库中没有配置，使用环境变量（向后兼容）
        if not api_key:
            # 优先使用 AI_COLLECT 专用配置
            if hasattr(settings, 'AI_COLLECT_API_KEY') and settings.AI_COLLECT_API_KEY:
                api_key = settings.AI_COLLECT_API_KEY
                base_url = settings.AI_COLLECT_BASE_URL or self.openai_base_url
            else:
                # 使用通用配置
                api_key = self.openai_api_key
                base_url = self.openai_base_url
            
            if not api_key:
                raise ValueError("模型未配置 API Key，且环境变量也未配置（请设置 AI_COLLECT_API_KEY 或 OPENAI_API_KEY）")
        
        # 转换消息格式（支持ChatMessage对象或字典）
        formatted_messages = []
        for msg in messages:
            if isinstance(msg, dict):
                formatted_messages.append(msg)
            else:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
        
        # 确定实际使用的模型标识与 provider
        actual_model_id, db_provider = await self._resolve_model_identity(model)

        # 为 Claude 模型的 system 消息添加 cache_control，使系统提示词能命中缓存
        formatted_messages = self._apply_cache_control_for_claude(
            formatted_messages, actual_model_id
        )
        
        # 调用 API（流式）
        usage_info = None

        # 构建请求头
        # httpx 会自动添加 Accept-Encoding: gzip, deflate
        # 显式添加可以确保压缩被启用
        request_headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept-Encoding": "gzip, deflate",  # 显式启用压缩
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
        }

        # 规范化 base_url 并构建完整 URL
        normalized_base_url = base_url.rstrip('/')
        if '/chat/completions' in normalized_base_url:
            normalized_base_url = normalized_base_url.split('/chat/completions')[0]
        normalized_base_url = normalized_base_url.rstrip('/')
        if db_provider == "google":
            api_url = resolve_google_gemini_chat_completions_url(normalized_base_url)
        else:
            api_url = f"{normalized_base_url}/chat/completions"

        model_for_upstream = (
            normalize_model_id_for_google_gemini_api(actual_model_id, normalized_base_url)
            if db_provider == "google"
            else actual_model_id
        )

        # 🔍 调试日志: 打印请求详情
        logger.info(f"🔍 [DEBUG] API Request Details:")
        logger.info(f"  - API URL: {api_url}")
        logger.info(f"  - Model: {model_for_upstream}")
        logger.info(f"  - Messages count: {len(formatted_messages)}")
        client_config = self._resolve_client_config(base_url)
        logger.info(f"  - HTTP/2 enabled: {client_config.get('http2', False)}")
        logger.info(f"  - Gzip compression: enabled")
        logger.info(f"  - Request headers keys: {list(request_headers.keys())}")

        # 打印消息结构(但不打印完整内容,避免日志过长)
        for i, msg in enumerate(formatted_messages):
            role = msg.get('role', 'unknown')
            c = msg.get('content', '')
            if isinstance(c, str):
                content_len = len(c)
            elif isinstance(c, list):
                content_len = sum(
                    len(b.get('text', '')) for b in c
                    if isinstance(b, dict) and b.get('type') == 'text'
                )
            else:
                content_len = 0
            logger.info(f"  - Message {i+1}: role={role}, content_length={content_len}")

        # 构建请求体
        request_body = {
            "model": model_for_upstream,
            "messages": formatted_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p,
            "frequency_penalty": frequency_penalty,
            "presence_penalty": presence_penalty,
            "stream": True,
        }
        if self._is_deepseek_api(db_provider, base_url) and self._should_enable_deepseek_thinking(
            model_for_upstream
        ):
            request_body.update(self._deepseek_thinking_fields())
        if self._is_wavespeed_api(base_url):
            request_body["include_reasoning"] = False
        if db_provider == "google":
            self._sanitize_request_body_for_gemini(request_body)

        # 计算并打印请求体大小
        # 手动序列化JSON,使用ensure_ascii=False支持中文
        request_body_json = json.dumps(request_body, ensure_ascii=False)
        request_body_size = len(request_body_json.encode('utf-8'))
        logger.info(f"  - Request body size: {request_body_size} bytes ({request_body_size/1024:.2f} KB)")
        logger.info(f"  - Estimated compressed size: ~{request_body_size//3} bytes (gzip)")

        # 检查是否有可能导致问题的特殊字符
        if request_body_size > 50000:  # 50KB
            logger.warning(f"  ⚠️ Large request body detected: {request_body_size} bytes")
            logger.warning(f"  This may cause API gateway 503 errors")
            logger.warning(f"  💡 Gzip compression will reduce this by ~70%")

        # 使用content参数手动发送JSON,确保正确的编码
        request_headers["Content-Length"] = str(request_body_size)

        # 使用 HTTP/2 + Gzip 压缩的客户端（DeepSeek 官方 API 自动降级 HTTP/1.1）
        async with httpx.AsyncClient(**client_config) as client:
            try:
                async with client.stream(
                    "POST",
                    api_url,
                    headers=request_headers,
                    content=request_body_json.encode('utf-8'),  # 手动编码,使用content而不是json
                ) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        error_text_str = error_text.decode('utf-8', errors='ignore') if error_text else ""

                        # 🔍 详细错误日志
                        # 查找system prompt长度(可能在任何位置)
                        system_prompt_length = 'N/A'
                        for m in formatted_messages:
                            if m.get('role') == 'system':
                                c = m.get('content', '')
                                if isinstance(c, str):
                                    system_prompt_length = len(c)
                                elif isinstance(c, list):
                                    system_prompt_length = sum(
                                        len(b.get('text', '')) for b in c
                                        if isinstance(b, dict) and b.get('type') == 'text'
                                    )
                                break

                        logger.error(f"❌ [API] LLM API请求失败:")
                        logger.error(f"  - HTTP Status: {response.status_code}")
                        logger.error(f"  - API URL: {api_url}")
                        logger.error(f"  - Request Model: {model_for_upstream}")
                        if model_for_upstream != actual_model_id:
                            logger.error(f"  - Catalog Model: {actual_model_id}")
                        logger.error(f"  - Model Type: {model}")
                        logger.error(f"  - Response Headers: {dict(response.headers)}")
                        logger.error(f"  - Error Response: {error_text_str[:1000]}")  # 限制长度
                        logger.error(f"  - Request Messages Count: {len(formatted_messages)}")
                        logger.error(f"  - System Prompt Length: {system_prompt_length}")

                        # 如果是503,提供特别提示
                        if response.status_code == 503:
                            logger.error(f"  ⚠️ 503错误可能原因:")
                            logger.error(f"    1. API网关过载或不可用")
                            logger.error(f"    2. Base URL配置错误: {api_url}")
                            logger.error(f"    3. 网关认证密钥(X-My-Gate-Key)无效")
                            logger.error(f"    4. 外部API服务暂时不可用")
                            logger.error(f"    💡 建议: 检查数据库中的base_url和api_key配置")

                        error_chunk = {
                            "error": {
                                "message": self._upstream_error_user_message(response.status_code),
                                "type": "APIError",
                                "status_code": response.status_code,
                                "api_url": api_url,
                                "model_id": actual_model_id,
                                "request_model": model_for_upstream,
                            }
                        }
                        yield json.dumps(error_chunk)
                        return
                    
                    # 检查响应内容类型，如果不是 SSE 格式，返回错误
                    content_type = response.headers.get("content-type", "").lower()
                    if "text/event-stream" not in content_type and "text/plain" not in content_type and "application/json" not in content_type:
                        # 可能是 HTML 或其他格式的错误响应
                        error_text = await response.aread()
                        error_msg = error_text.decode('utf-8', errors='ignore')[:500]  # 限制长度
                        logger.error(f"API returned non-SSE response: {content_type} - {error_msg[:200]}")
                        error_chunk = {
                            "error": {
                                "message": f"API 返回了非 SSE 格式的响应 (content-type: {content_type})，可能是认证失败或 URL 错误",
                                "type": "InvalidResponseError",
                                "details": error_msg[:200] if len(error_msg) > 0 else "无错误详情"
                            }
                        }
                        yield json.dumps(error_chunk)
                        return
                    
                    # 解析 SSE 流
                    buffer = ""
                    async for chunk in response.aiter_text():
                        # 检查第一个 chunk 是否是 HTML 响应
                        if chunk.strip().startswith("<!DOCTYPE") or chunk.strip().startswith("<html"):
                            logger.error(f"API returned HTML response instead of SSE stream")
                            error_chunk = {
                                "error": {
                                    "message": "API 返回了 HTML 响应而不是 SSE 流，可能是认证失败或 URL 错误",
                                    "type": "InvalidResponseError",
                                    "details": chunk[:200] if len(chunk) > 0 else "无错误详情"
                                }
                            }
                            yield json.dumps(error_chunk)
                            return
                        
                        buffer += chunk
                        
                        # 处理完整的 SSE 消息（以 \n\n 分隔）
                        while "\n\n" in buffer:
                            line, buffer = buffer.split("\n\n", 1)
                            
                            if not line.startswith("data: "):
                                continue
                            
                            data_str = line[6:]  # 移除 "data: " 前缀
                            
                            # 检查是否是结束标记
                            if data_str.strip() == "[DONE]":
                                # 流结束时更新 token 使用统计（异步后台任务，不阻塞响应）
                                if usage_info and usage_info.get("total_tokens", 0) > 0:
                                    # 使用异步后台任务更新，不阻塞主流程
                                    self._update_token_usage_async(actual_model_id, usage_info["total_tokens"])
                                return
                            
                            try:
                                # 解析 JSON 数据
                                data = json.loads(data_str)
                                
                                # 保存 usage 信息（通常在最后一个 chunk 中）
                                if "usage" in data:
                                    usage_info = data["usage"]

                                # 提取 delta content
                                choices = data.get("choices", [])
                                delta = choices[0]["delta"] if choices and "delta" in choices[0] else {}
                                content = delta.get("content") or ""
                                reasoning_piece = delta.get("reasoning_content") or ""

                                if content or reasoning_piece:
                                    # 格式化为前端需要的格式，附带 usage 供调用方计费使用
                                    delta_out = {}
                                    if content:
                                        delta_out["content"] = content
                                    if reasoning_piece:
                                        delta_out["reasoning_content"] = reasoning_piece
                                    if delta.get("role") is not None:
                                        delta_out["role"] = delta.get("role")
                                    chunk_data = {
                                        "id": data.get("id", ""),
                                        "delta": delta_out,
                                        "finish_reason": choices[0].get("finish_reason") if choices else None,
                                    }
                                    if "usage" in data:
                                        chunk_data["usage"] = data["usage"]
                                    yield json.dumps(chunk_data)
                                elif "usage" in data:
                                    # 最后一个 chunk 可能仅有 usage 无 content，单独 yield 供调用方计费
                                    chunk_data = {
                                        "usage": data["usage"],
                                        "finish_reason": choices[0].get("finish_reason") if choices else None,
                                    }
                                    yield json.dumps(chunk_data)
                            except json.JSONDecodeError as e:
                                logger.warning(f"Failed to parse SSE data: {data_str[:100]} - {e}")
                                continue
            except (httpx.ConnectError, httpx.ConnectTimeout) as e:
                # 连接错误：无法建立到API服务器的连接
                logger.error(f"❌ [API] 连接失败:")
                logger.error(f"  - Error Type: {type(e).__name__}")
                logger.error(f"  - Error Message: {str(e)}")
                logger.error(f"  - API URL: {api_url}")
                logger.error(f"  - Request Model: {model_for_upstream}")
                
                # 提取底层异常信息
                if hasattr(e, '__cause__') and e.__cause__:
                    logger.error(f"  - Underlying Error: {type(e.__cause__).__name__}: {str(e.__cause__)}")
                
                # 连接错误诊断
                logger.error(f"  - 连接错误诊断:")
                logger.error(f"    * 可能原因: 网络连接失败、DNS解析失败、防火墙阻止、API服务不可用")
                logger.error(f"    * API地址: {api_url}")
                logger.error(f"    * 建议检查: 网络连接、API服务状态、代理设置、防火墙规则")
                
                error_chunk = {
                    "error": {
                        "message": f"无法连接到AI服务: {str(e) if str(e) else '连接失败'}",
                        "type": "ConnectionError",
                        "api_url": api_url,
                        "model_id": actual_model_id,
                        "request_model": model_for_upstream,
                        "details": "请检查网络连接和API服务状态"
                    }
                }
                yield json.dumps(error_chunk)
                return
            except httpx.RemoteProtocolError as e:
                # HTTP/2 流被上游重置（DeepSeek 等偶发 StreamReset）
                logger.error(f"❌ [API] 上游连接被重置:")
                logger.error(f"  - Error Type: {type(e).__name__}")
                logger.error(f"  - Error Message: {str(e)}")
                logger.error(f"  - API URL: {api_url}")
                logger.error(f"  - Request Model: {model_for_upstream}")
                logger.error(f"  - HTTP/2 enabled: {client_config.get('http2', False)}")

                error_chunk = {
                    "error": {
                        "message": "AI服务连接异常，请稍后重试",
                        "type": "RemoteProtocolError",
                        "api_url": api_url,
                        "model_id": actual_model_id,
                        "request_model": model_for_upstream,
                    }
                }
                yield json.dumps(error_chunk)
                return
            except httpx.TimeoutException as e:
                # 超时错误
                logger.error(f"❌ [API] 请求超时:")
                logger.error(f"  - API URL: {api_url}")
                logger.error(f"  - Request Model: {model_for_upstream}")
                logger.error(f"  - Timeout: {self._client_config.get('timeout')}")
                
                error_chunk = {
                    "error": {
                        "message": f"AI服务响应超时: {str(e) if str(e) else '请求超时'}",
                        "type": "TimeoutError",
                        "api_url": api_url,
                        "model_id": actual_model_id,
                        "request_model": model_for_upstream,
                    }
                }
                yield json.dumps(error_chunk)
                return
            except Exception as e:
                # 其他未预期的错误
                import traceback
                logger.error(f"❌ [API] 未预期的错误:")
                logger.error(f"  - Error Type: {type(e).__name__}")
                logger.error(f"  - Error Message: {str(e)}")
                logger.error(f"  - API URL: {api_url}")
                logger.error(f"  - Request Model: {model_for_upstream}")
                logger.error(f"  - Traceback:\n{traceback.format_exc()}")
                
                error_chunk = {
                    "error": {
                        "message": f"AI服务请求失败: {str(e)}",
                        "type": type(e).__name__,
                        "api_url": api_url,
                        "model_id": actual_model_id,
                        "request_model": model_for_upstream,
                    }
                }
                yield json.dumps(error_chunk)
                return

