"""
LLM Service Module - Factory Pattern Implementation

This module provides a unified interface for different LLM providers:
- DeepSeek (OpenAI compatible format)
- Anthropic Claude (Anthropic API)
- Doubao (Volcengine/火山引擎 API)
- Google (Gemini, OpenAI compatible format)
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, AsyncGenerator, Union
from urllib.parse import urlparse
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings

# Gemini HTTP API（OpenAI 兼容）官方路径，见 Google AI Studio 文档。
_GEMINI_OPENAI_COMPAT_TAIL = "/v1beta/openai/chat/completions"


def strip_openai_chat_completions_suffix(url: str) -> str:
    """去掉末尾的 /chat/completions，得到请求的 origin 路径前缀。"""
    u = url.strip().rstrip("/")
    suffix = "/chat/completions"
    if u.lower().endswith(suffix):
        u = u[: -len(suffix)].rstrip("/")
    return u


def resolve_google_gemini_chat_completions_url(configured_base_or_endpoint: str) -> str:
    """
    解析 Google Gemini（OpenAI 兼容）的完整 chat/completions URL。

    - 官方域名为 generativelanguage.googleapis.com，路径需含 /v1beta/openai/chat/completions。
    - 自建 Nginx：`location /gemini/` 转发到 Google 时，库中常配 `.../gemini/chat/completions`，
      实际应对齐为 `.../gemini/v1beta/openai/chat/completions` 经 rewrite 后到 Google 正确路径。
    - 聚合商（如 OpenRouter）基座不含上述特征时，保持 `{origin}/chat/completions`。
    """
    origin = strip_openai_chat_completions_suffix(configured_base_or_endpoint)
    b = origin.rstrip("/")
    lower_b = b.lower()
    compat_marker = "/v1beta/openai"
    if lower_b.endswith(compat_marker):
        return f"{b}/chat/completions"
    uses_google_host = "generativelanguage.googleapis.com" in lower_b
    path_parts: list[str] = []
    try:
        path_parts = [
            p for p in urlparse(b).path.strip("/").split("/") if p
        ]
    except Exception:
        path_parts = []
    uses_gemini_nginx = any(p.lower() == "gemini" for p in path_parts)
    if uses_google_host or uses_gemini_nginx:
        return f"{b}{_GEMINI_OPENAI_COMPAT_TAIL}"
    return f"{b}/chat/completions"


def is_google_ai_studio_openai_compatible_base(base_url: str) -> bool:
    """
    是否直连 Google generativelanguage（或等价的 /gemini/ Nginx 反代）。
    OpenRouter 等聚合商不在此列，仍会使用其自身的 model 命名（可含 google/ 前缀）。
    """
    if not base_url or not base_url.strip():
        return False
    b = base_url.strip().rstrip("/")
    lower = b.lower()
    if "generativelanguage.googleapis.com" in lower:
        return True
    path_parts: list[str] = []
    try:
        path_parts = [p for p in urlparse(b).path.strip("/").split("/") if p]
    except Exception:
        path_parts = []
    return any(p.lower() == "gemini" for p in path_parts)


def normalize_model_id_for_google_gemini_api(model_id: str, base_url: str) -> str:
    """
    直连 Google Gemini OpenAI 兼容接口时，`model` 须为 publishers 模型 id（如 gemini-2.5-pro）。
    OpenRouter 等使用的 `google/gemini-...` 会解析成错误的 resource：models/google/gemini-... → 404。
    """
    if not is_google_ai_studio_openai_compatible_base(base_url):
        return model_id
    m = model_id.strip()
    if m.lower().startswith("google/"):
        rest = m[7:].strip()
        return rest if rest else m
    return m


def _wavespeed_disable_reasoning(payload: Dict[str, Any], base_url: str) -> None:
    """经 WaveSpeed 网关时关闭推理/思考片段返回；移除 DeepSeek 思考开关字段以免冲突。"""
    if not base_url or "wavespeed" not in base_url.lower():
        return
    payload["include_reasoning"] = False
    payload.pop("reasoning_effort", None)
    payload.pop("thinking", None)


def _extract_content_from_openai_response(data: dict) -> str:
    """
    从 OpenAI 兼容格式的 API 响应中安全提取 content。
    当 API 返回错误结构（如 rate limit、content filter）时，抛出带明确信息的异常。
    """
    if "error" in data:
        err = data["error"]
        msg = err.get("message", err.get("type", str(err)))
        raise ValueError(f"AI服务返回错误: {msg}")
    choices = data.get("choices")
    if not choices:
        raise ValueError("AI服务返回空结果（choices 为空），可能是限流或内容过滤，请稍后重试")
    msg = choices[0].get("message", {})
    content = msg.get("content")
    if content is None:
        raise ValueError("AI服务返回的 message 中无 content 字段，请检查模型配置")
    return content or ""


class BaseLLM(ABC):
    """Abstract base class for LLM implementations."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
    
    @abstractmethod
    async def generate_text(self, prompt: str, **kwargs) -> str:
        """
        Generate text based on the given prompt.
        
        Args:
            prompt: The input prompt for text generation.
            **kwargs: Additional parameters for the API call.
            
        Returns:
            Generated text response.
        """
        pass
    
    @abstractmethod
    async def generate_stream(self, prompt: str, **kwargs) -> AsyncGenerator[str, None]:
        """
        Generate text in streaming mode.
        
        Args:
            prompt: The input prompt for text generation.
            **kwargs: Additional parameters for the API call.
            
        Yields:
            Generated text chunks.
        """
        pass


class DeepSeekLLM(BaseLLM):
    """
    DeepSeek LLM implementation using OpenAI-compatible API format.
    
    API Documentation: https://platform.deepseek.com/api-docs
    """
    
    DEFAULT_BASE_URL = "https://api.deepseek.com"
    DEFAULT_MODEL = "deepseek-chat"
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        # 移除环境变量fallback，必须明确传入api_key
        if not api_key:
            raise ValueError("DeepSeek API key is required. Must be explicitly provided.")
        super().__init__(api_key)
        self.base_url = base_url or self.DEFAULT_BASE_URL
        self.model = model or self.DEFAULT_MODEL
        if base_url:  # 仅对非默认 URL 校验（避免校验默认 api.deepseek.com 等）
            from core.url_validator import validate_external_url
            try:
                validate_external_url(base_url)
            except ValueError as e:
                raise ValueError(f"LLM base_url 不合法: {e}") from e

    async def generate_text(self, prompt: str, **kwargs) -> str:
        """Generate text using DeepSeek API (OpenAI compatible format)."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
        }
        
        payload = {
            "model": kwargs.get("model", self.model),
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2048),
            "stream": False,
            "reasoning_effort": "high",
            "thinking": {"type": "enabled"},
        }
        
        if "system_prompt" in kwargs:
            payload["messages"].insert(0, {
                "role": "system",
                "content": kwargs["system_prompt"]
            })
        _wavespeed_disable_reasoning(payload, self.base_url)

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return _extract_content_from_openai_response(data)
    
    async def generate_stream(self, prompt: str, **kwargs) -> AsyncGenerator[str, None]:
        """Generate text in streaming mode using DeepSeek API."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
        }

        payload = {
            "model": kwargs.get("model", self.model),
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2048),
            "stream": True,
            "reasoning_effort": "high",
            "thinking": {"type": "enabled"},
        }
        
        if "system_prompt" in kwargs:
            payload["messages"].insert(0, {
                "role": "system",
                "content": kwargs["system_prompt"]
            })
        _wavespeed_disable_reasoning(payload, self.base_url)

        # 规范化 base_url 并构建完整 URL
        normalized_base_url = self.base_url.rstrip('/')
        if '/v1' not in normalized_base_url and not normalized_base_url.endswith('/v1'):
            request_url = f"{normalized_base_url}/v1/chat/completions"
        else:
            request_url = f"{normalized_base_url}/chat/completions"
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                request_url,
                headers=headers,
                json=payload
            ) as response:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    # 先读取响应体到内存，然后才能访问 .text
                    await e.response.aread()
                    error_msg = e.response.text
                    print(f"DeepSeek服务器报错内容: {error_msg}")
                    raise
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            import json
                            chunk = json.loads(data)
                            content = chunk["choices"][0]["delta"].get("content", "")
                            if content:
                                yield content
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue


class ClaudeLLM(BaseLLM):
    """
    Claude LLM implementation supporting both Anthropic API and OpenAI-compatible proxies.
    """
    
    DEFAULT_BASE_URL = "https://api.anthropic.com"
    DEFAULT_MODEL = "claude-3-5-sonnet-20241022"
    API_VERSION = "2023-06-01"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        # 移除环境变量fallback，必须明确传入api_key
        if not api_key:
            raise ValueError("Claude API key is required. Must be explicitly provided.")
        super().__init__(api_key)
        self.base_url = base_url or self.DEFAULT_BASE_URL
        self.model = model or self.DEFAULT_MODEL
        self.use_openai_format = False
        if base_url:  # 仅对非默认 URL 校验（避免校验默认 api.anthropic.com 等）
            from core.url_validator import validate_external_url
            try:
                validate_external_url(base_url)
            except ValueError as e:
                raise ValueError(f"LLM base_url 不合法: {e}") from e

    async def generate_text(self, prompt: str, **kwargs) -> str:
        """Generate text using Claude API."""
        is_official_api = "api.anthropic.com" in self.base_url
        use_openai_format = self.use_openai_format or (not is_official_api)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
        }

        if is_official_api and not use_openai_format:
            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": self.API_VERSION,
                "Content-Type": "application/json",
                "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
            }

        base_url = self.base_url.rstrip("/")

        if use_openai_format:
            # 构建 messages，为 Claude 模型启用缓存
            messages = []
            is_claude_model = kwargs.get("model", self.model).startswith("claude")

            if "system_prompt" in kwargs and kwargs["system_prompt"]:
                system_prompt = kwargs["system_prompt"]
                if is_claude_model:
                    # Claude 模型使用列表结构并启用缓存
                    messages.append({
                        "role": "system",
                        "content": [
                            {
                                "type": "text",
                                "text": system_prompt,
                                "cache_control": {"type": "ephemeral"}
                            }
                        ]
                    })
                else:
                    # 其他模型使用普通字符串
                    messages.append({"role": "system", "content": system_prompt})

            # user 消息不需要缓存
            messages.append({"role": "user", "content": prompt})

            payload = {
                "model": kwargs.get("model", self.model),
                "messages": messages,
                "temperature": kwargs.get("temperature", 0.7),
                "max_tokens": kwargs.get("max_tokens", 2048),
                "stream": False
            }
            _wavespeed_disable_reasoning(payload, base_url)
            url = f"{base_url}/v1/chat/completions"
        else:
            # Anthropic 原生 API 格式
            is_claude_model = kwargs.get("model", self.model).startswith("claude")

            # 构建用户消息，为 Claude 启用缓存
            user_content = [{"type": "text", "text": prompt}]
            if is_claude_model:
                user_content[0]["cache_control"] = {"type": "ephemeral"}

            payload = {
                "model": kwargs.get("model", self.model),
                "max_tokens": kwargs.get("max_tokens", 2048),
                "messages": [{"role": "user", "content": user_content}]
            }
            if "temperature" in kwargs:
                payload["temperature"] = kwargs["temperature"]
            if "system_prompt" in kwargs and kwargs["system_prompt"]:
                payload["system"] = kwargs["system_prompt"]
            url = f"{base_url}/v1/messages"

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            if use_openai_format:
                return _extract_content_from_openai_response(data)
            else:
                if "error" in data:
                    err = data["error"]
                    raise ValueError(f"AI服务返回错误: {err.get('message', err.get('type', str(err)))}")
                content_blocks = data.get("content", [])
                return "".join(block.get("text", "") for block in content_blocks if block.get("type") == "text")
    
    async def generate_stream(self, prompt: str, **kwargs) -> AsyncGenerator[str, None]:
        """Generate text in streaming mode using Claude API."""
        import json

        is_official_api = "api.anthropic.com" in self.base_url
        use_openai_format = self.use_openai_format or (not is_official_api)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
        }

        if is_official_api and not use_openai_format:
            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": self.API_VERSION,
                "Content-Type": "application/json",
                "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
            }

        if use_openai_format:
            # 构建 messages，为 Claude 模型启用缓存
            messages = []
            is_claude_model = kwargs.get("model", self.model).startswith("claude")

            if "system_prompt" in kwargs and kwargs["system_prompt"]:
                system_prompt = kwargs["system_prompt"]
                if is_claude_model:
                    # Claude 模型使用列表结构并启用缓存
                    messages.append({
                        "role": "system",
                        "content": [
                            {
                                "type": "text",
                                "text": system_prompt,
                                "cache_control": {"type": "ephemeral"}
                            }
                        ]
                    })
                else:
                    # 其他模型使用普通字符串
                    messages.append({"role": "system", "content": system_prompt})

            # user 消息不需要缓存
            messages.append({"role": "user", "content": prompt})

            payload = {
                "model": kwargs.get("model", self.model),
                "messages": messages,
                "temperature": kwargs.get("temperature", 0.7),
                "max_tokens": kwargs.get("max_tokens", 2048),
                "stream": True
            }
            # 添加可选参数（与 AIService 保持一致）
            if "top_p" in kwargs:
                payload["top_p"] = kwargs["top_p"]
            if "frequency_penalty" in kwargs:
                payload["frequency_penalty"] = kwargs["frequency_penalty"]
            if "presence_penalty" in kwargs:
                payload["presence_penalty"] = kwargs["presence_penalty"]
            _wavespeed_disable_reasoning(payload, self.base_url)

            # 记录 system_prompt 长度（可能很大）
            system_prompt_length = len(kwargs.get("system_prompt", "")) if "system_prompt" in kwargs else 0

            # 规范化 base_url 并构建完整 URL
            normalized_base_url = self.base_url.rstrip('/')
            if '/v1' not in normalized_base_url and not normalized_base_url.endswith('/v1'):
                url = f"{normalized_base_url}/v1/chat/completions"
            else:
                url = f"{normalized_base_url}/chat/completions"
        else:
            # Anthropic 原生 API 格式
            is_claude_model = kwargs.get("model", self.model).startswith("claude")

            # 构建用户消息，为 Claude 启用缓存
            user_content = [{"type": "text", "text": prompt}]
            if is_claude_model:
                user_content[0]["cache_control"] = {"type": "ephemeral"}

            payload = {
                "model": kwargs.get("model", self.model),
                "max_tokens": kwargs.get("max_tokens", 2048),
                "messages": [{"role": "user", "content": user_content}],
                "stream": True
            }
            if "temperature" in kwargs:
                payload["temperature"] = kwargs["temperature"]
            if "system_prompt" in kwargs and kwargs["system_prompt"]:
                payload["system"] = kwargs["system_prompt"]
            url = f"{self.base_url}/v1/messages"
        
        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    # 先读取响应体到内存，然后才能访问 .text（必须在 async with 块内）
                    await e.response.aread()
                    error_msg = e.response.text
                    print(f"Claude服务器报错内容: {error_msg}")
                    raise
                # 如果状态码是 200，直接流式返回，不要调用 .aread()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            if use_openai_format:
                                content = chunk["choices"][0]["delta"].get("content", "")
                                if content:
                                    yield content
                            else:
                                if chunk.get("type") == "content_block_delta":
                                    text = chunk.get("delta", {}).get("text", "")
                                    if text:
                                        yield text
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue


class DoubaoLLM(BaseLLM):
    """
    Doubao (豆包) LLM implementation using Volcengine (火山引擎) API.
    """
    
    DEFAULT_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
    DEFAULT_MODEL = "ep-20241226000000-00000"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        # 移除环境变量fallback，必须明确传入api_key
        if not api_key:
            raise ValueError("Doubao API key is required. Must be explicitly provided.")
        super().__init__(api_key)
        self.base_url = base_url or self.DEFAULT_BASE_URL
        self.model = model or self.DEFAULT_MODEL
    
    async def generate_text(self, prompt: str, **kwargs) -> str:
        """Generate text using Volcengine Doubao API."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
        }
        
        payload = {
            "model": kwargs.get("model", self.model),
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2048),
            "stream": False
        }
        
        if "system_prompt" in kwargs:
            payload["messages"].insert(0, {
                "role": "system",
                "content": kwargs["system_prompt"]
            })
        _wavespeed_disable_reasoning(payload, self.base_url)

        # 规范化 base_url 并构建完整 URL（Doubao 可能不需要 /v1）
        normalized_base_url = self.base_url.rstrip('/')
        # Doubao API 路径通常是 /api/v3/chat/completions
        # 但如果 base_url 已经包含路径，直接使用
        if '/chat/completions' in normalized_base_url:
            request_url = normalized_base_url
        elif '/v3' in normalized_base_url or normalized_base_url.endswith('/v3'):
            request_url = f"{normalized_base_url}/chat/completions"
        else:
            # 默认情况下，如果 base_url 是 /api，可能需要 /v1 或 /v3
            # 这里假设如果 base_url 不包含版本号，则使用 /v1
            if '/v1' not in normalized_base_url and '/v3' not in normalized_base_url:
                request_url = f"{normalized_base_url}/v1/chat/completions"
            else:
                request_url = f"{normalized_base_url}/chat/completions"
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                request_url,
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return _extract_content_from_openai_response(data)
    
    async def generate_stream(self, prompt: str, **kwargs) -> AsyncGenerator[str, None]:
        """Generate text in streaming mode using Volcengine Doubao API."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,  # 网关认证密钥
        }
        
        payload = {
            "model": kwargs.get("model", self.model),
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2048),
            "stream": True
        }
        
        if "system_prompt" in kwargs:
            payload["messages"].insert(0, {
                "role": "system",
                "content": kwargs["system_prompt"]
            })
        _wavespeed_disable_reasoning(payload, self.base_url)

        # 规范化 base_url 并构建完整 URL（Doubao 流式）
        normalized_base_url = self.base_url.rstrip('/')
        if '/chat/completions' in normalized_base_url:
            request_url = normalized_base_url
        elif '/v3' in normalized_base_url or normalized_base_url.endswith('/v3'):
            request_url = f"{normalized_base_url}/chat/completions"
        else:
            if '/v1' not in normalized_base_url and '/v3' not in normalized_base_url:
                request_url = f"{normalized_base_url}/v1/chat/completions"
            else:
                request_url = f"{normalized_base_url}/chat/completions"
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                request_url,
                headers=headers,
                json=payload
            ) as response:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    await e.response.aread()
                    error_msg = e.response.text
                    print(f"Doubao服务器报错内容: {error_msg}")
                    raise
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            import json
                            chunk = json.loads(data)
                            content = chunk["choices"][0]["delta"].get("content", "")
                            if content:
                                yield content
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue


class GoogleLLM(BaseLLM):
    """
    Google Gemini LLM implementation using OpenAI-compatible API format.
    
    Supports Google AI Studio (generativelanguage.googleapis.com) and other
    OpenAI-compatible proxies for Gemini models.
    """
    
    DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
    DEFAULT_MODEL = "gemini-2.0-flash"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        if not api_key:
            raise ValueError("Google API key is required. Must be explicitly provided.")
        super().__init__(api_key)
        self.base_url = base_url or self.DEFAULT_BASE_URL
        raw_model = model or self.DEFAULT_MODEL
        if self.base_url == self.DEFAULT_BASE_URL:
            self.model = raw_model.split("/")[-1] if "/" in raw_model else raw_model
        else:
            self.model = normalize_model_id_for_google_gemini_api(raw_model, self.base_url)

    def _get_request_url(self) -> str:
        """构建请求 URL"""
        return resolve_google_gemini_chat_completions_url(self.base_url)

    async def generate_text(self, prompt: str, **kwargs) -> str:
        """Generate text using Google Gemini API (OpenAI compatible format)."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,
        }
        resolved_model = normalize_model_id_for_google_gemini_api(
            kwargs.get("model", self.model),
            self.base_url,
        )
        payload = {
            "model": resolved_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2048),
            "stream": False,
        }
        if "system_prompt" in kwargs:
            payload["messages"].insert(0, {
                "role": "system",
                "content": kwargs["system_prompt"]
            })
        _wavespeed_disable_reasoning(payload, self.base_url)
        request_url = self._get_request_url()
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(request_url, headers=headers, json=payload)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                body = e.response.text
                from loguru import logger
                logger.error(
                    f"Google/Gemini API 请求失败: {e.response.status_code} {e.response.reason_phrase}. "
                    f"URL={request_url}, model={payload.get('model')}. 响应体: {body[:500]}"
                )
                raise
            data = response.json()
            return _extract_content_from_openai_response(data)

    async def generate_stream(self, prompt: str, **kwargs) -> AsyncGenerator[str, None]:
        """Generate text in streaming mode using Google Gemini API."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-My-Gate-Key": settings.GATEWAY_KEY,
        }
        resolved_model = normalize_model_id_for_google_gemini_api(
            kwargs.get("model", self.model),
            self.base_url,
        )
        payload = {
            "model": resolved_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2048),
            "stream": True,
        }
        if "system_prompt" in kwargs:
            payload["messages"].insert(0, {
                "role": "system",
                "content": kwargs["system_prompt"]
            })
        _wavespeed_disable_reasoning(payload, self.base_url)
        request_url = self._get_request_url()
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", request_url, headers=headers, json=payload) as response:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    await e.response.aread()
                    print(f"Google Gemini 服务器报错: {e.response.text}")
                    raise
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            import json
                            chunk = json.loads(data)
                            content = chunk["choices"][0]["delta"].get("content", "")
                            if content:
                                yield content
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue


class LLMFactory:
    """
    Factory class for creating LLM instances.
    """

    # 历史别名：claude 曾作为 provider 写入数据库或配置，统一归并到 anthropic
    _PROVIDER_ALIASES: Dict[str, str] = {
        "claude": "anthropic",
    }

    _registry: Dict[str, type] = {
        "deepseek": DeepSeekLLM,
        "doubao": DoubaoLLM,
        "anthropic": ClaudeLLM,
        "google": GoogleLLM,
    }
    
    @classmethod
    def create(cls, model_type: str, **kwargs) -> BaseLLM:
        """Create an LLM instance based on the model type."""
        model_type = model_type.lower().strip()
        model_type = cls._PROVIDER_ALIASES.get(model_type, model_type)

        if model_type not in cls._registry:
            supported = ", ".join(cls._registry.keys())
            raise ValueError(
                f"Unsupported model type: '{model_type}'. "
                f"Supported types: {supported}"
            )
        
        return cls._registry[model_type](**kwargs)
    
    @classmethod
    def register(cls, name: str, llm_class: type) -> None:
        """Register a new LLM class."""
        if not issubclass(llm_class, BaseLLM):
            raise TypeError(f"{llm_class} must be a subclass of BaseLLM")
        cls._registry[name.lower()] = llm_class
    
    @classmethod
    def get_supported_models(cls) -> list:
        """Return a list of supported model types."""
        return list(cls._registry.keys())
    
    @classmethod
    async def create_from_db(
        cls,
        db: AsyncSession,
        model_id_or_name: Union[int, str]
    ) -> BaseLLM:
        """
        从数据库创建LLM实例
        
        Args:
            db: 异步数据库会话
            model_id_or_name: 模型ID（数据库主键）或模型标识（model_id字段）
        
        Returns:
            BaseLLM: LLM实例
        
        Raises:
            ValueError: 如果模型不存在、未启用或未配置API Key
        """
        from services.resource import LLMModelService
        
        llm_model_service = LLMModelService(db)
        
        # 尝试通过ID查询
        if isinstance(model_id_or_name, int):
            try:
                llm_model = await llm_model_service.get_llm_model_by_id(model_id_or_name)
            except Exception:
                llm_model = None
        else:
            # 尝试通过model_id字段查询
            llm_model = await llm_model_service.get_llm_model_by_model_id(model_id_or_name)
            
            # 如果还是找不到，尝试通过provider查询
            if not llm_model:
                from sqlalchemy import select
                from models.llm_model import LLMModel
                result = await db.execute(
                    select(LLMModel).where(
                        LLMModel.provider == model_id_or_name.lower(),
                        LLMModel.is_enabled == True
                    ).order_by(LLMModel.sort_order).limit(1)
                )
                llm_model = result.scalar_one_or_none()
        
        if not llm_model:
            # 查询所有可用的模型ID，用于错误提示
            from sqlalchemy import select, func
            from models.llm_model import LLMModel
            try:
                all_ids_result = await db.execute(select(LLMModel.id).order_by(LLMModel.id))
                all_ids = [row[0] for row in all_ids_result.all()]
                available_ids_str = ", ".join(map(str, all_ids)) if all_ids else "无"
                raise ValueError(
                    f"模型 {model_id_or_name} 不存在。"
                    f"数据库中可用的模型ID: [{available_ids_str}]。"
                    f"请检查配置或创建对应的模型。"
                )
            except Exception:
                # 如果查询失败，使用简单错误信息
                raise ValueError(f"模型 {model_id_or_name} 不存在")
        
        if not llm_model.is_enabled:
            raise ValueError(f"模型 {llm_model.name} 未启用")
        
        if not llm_model.api_key:
            raise ValueError(f"模型 {llm_model.name} 未配置 API Key")
        
        # 根据provider创建对应的LLM实例
        return cls.create(
            model_type=llm_model.provider,
            api_key=llm_model.api_key,
            base_url=llm_model.base_url,
            model=llm_model.model_id
        )

