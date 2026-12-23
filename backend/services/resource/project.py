"""
Project Service - 项目数据持久化服务

使用 SQLAlchemy 异步操作和 Redis 存储活跃项目
"""
import enum
import json
import random
from dataclasses import dataclass
from typing import Optional, List, Tuple
from sqlalchemy import select, desc, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.attributes import flag_modified
from loguru import logger

from core.tenant_constants import DEFAULT_TENANT_ID, effective_tenant_id
from models.project import Project, ProjectStatus
from models.project_member import ProjectMember, ProjectMemberStatus
from models.user import User
from schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    PersonaSettings,
)
from db.redis import RedisCache
from utils.exceptions import (
    NotFoundException,
    BadRequestException,
)
from services.system.permission import PermissionService


class ProjectAccessMode(str, enum.Enum):
    """项目访问模式：默认 owner_only 与现网一致，避免文案库等模块被成员越权读取。"""

    OWNER_ONLY = "owner_only"
    COLLABORATOR_READ = "collaborator_read"


@dataclass
class ProjectAccess:
    """当前用户对项目的访问结果"""

    project: Project
    role: str  # owner | editor | operator


class ProjectService:
    """项目管理服务类"""
    
    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _active_project_key(user_id: int, tenant_id: int) -> str:
        return f"user:{user_id}:tenant:{tenant_id}:active_project"

    @staticmethod
    def _apply_tenant_scope(
        query,
        tenant_id: Optional[int],
        user_tenant_id: Optional[int] = None,
    ):
        """按租户过滤；子租户用户可兼容迁移前落在主租户(DEFAULT=1)的存量项目。"""
        if tenant_id is None:
            return query
        tid = effective_tenant_id(tenant_id)
        user_tid = effective_tenant_id(user_tenant_id) if user_tenant_id is not None else None
        if user_tid is not None and tid == user_tid and tid != DEFAULT_TENANT_ID:
            return query.where(
                or_(
                    Project.tenant_id == tid,
                    Project.tenant_id == DEFAULT_TENANT_ID,
                )
            )
        return query.where(Project.tenant_id == tid)

    async def _resolve_user_tenant_id(self, user_id: Optional[int]) -> Optional[int]:
        if user_id is None:
            return None
        row = (
            await self.db.execute(select(User.tenant_id).where(User.id == user_id))
        ).scalar_one_or_none()
        return int(row) if row is not None else None

    async def _repair_legacy_project_tenant(
        self,
        project: Project,
        user_tenant_id: Optional[int],
        tenant_id: Optional[int],
    ) -> None:
        if (
            user_tenant_id is None
            or tenant_id is None
            or project.tenant_id != DEFAULT_TENANT_ID
        ):
            return
        user_tid = effective_tenant_id(user_tenant_id)
        tid = effective_tenant_id(tenant_id)
        if user_tid != tid or tid == DEFAULT_TENANT_ID:
            return
        project.tenant_id = user_tid
        await self.db.flush()
    
    async def get_projects_by_user(
        self,
        user_id: int,
        tenant_id: Optional[int] = None,
        user_tenant_id: Optional[int] = None,
        include_deleted: bool = False
    ) -> List[Project]:
        """
        获取用户的所有项目，按更新时间倒序
        
        Args:
            user_id: 用户ID
            tenant_id: 租户ID（非空时仅返回该租户下的项目）
            include_deleted: 是否包含已删除的项目
        
        Returns:
            项目列表
        """
        query = select(Project).where(Project.user_id == user_id)
        resolved_user_tid = user_tenant_id
        if resolved_user_tid is None:
            resolved_user_tid = await self._resolve_user_tenant_id(user_id)
        query = self._apply_tenant_scope(query, tenant_id, resolved_user_tid)
        
        if not include_deleted:
            query = query.where(Project.is_deleted == False)
        
        query = query.order_by(desc(Project.updated_at))
        
        result = await self.db.execute(query)
        projects = result.scalars().all()

        if (
            resolved_user_tid is not None
            and tenant_id is not None
            and effective_tenant_id(tenant_id) != DEFAULT_TENANT_ID
        ):
            user_tid = effective_tenant_id(resolved_user_tid)
            repaired = False
            for project in projects:
                if project.tenant_id == DEFAULT_TENANT_ID and user_tid != DEFAULT_TENANT_ID:
                    project.tenant_id = user_tid
                    repaired = True
            if repaired:
                await self.db.flush()
        
        return list(projects)
    
    async def get_active_ip_count(self, user_id: int) -> int:
        """
        统计用户活跃IP数量（排除冻结和删除的）
        
        Args:
            user_id: 用户ID
        
        Returns:
            活跃IP数量
        """
        query = select(Project).where(
            Project.user_id == user_id,
            Project.is_deleted == False,
            Project.status == ProjectStatus.ACTIVE.value
        )
        
        result = await self.db.execute(query)
        projects = result.scalars().all()
        
        return len(projects)

    async def get_project_access(
        self,
        project_id: int,
        user_id: int,
        tenant_id: Optional[int] = None,
        user_tenant_id: Optional[int] = None,
        include_deleted: bool = False,
    ) -> Optional[ProjectAccess]:
        """
        解析用户对项目的访问角色：Owner 或 active 成员。
        """
        query = select(Project).where(Project.id == project_id)
        resolved_user_tid = user_tenant_id
        if resolved_user_tid is None:
            resolved_user_tid = await self._resolve_user_tenant_id(user_id)
        query = self._apply_tenant_scope(query, tenant_id, resolved_user_tid)
        if not include_deleted:
            query = query.where(Project.is_deleted == False)

        result = await self.db.execute(query)
        project = result.scalar_one_or_none()
        if project is None:
            return None

        await self._repair_legacy_project_tenant(project, resolved_user_tid, tenant_id)

        if project.user_id == user_id:
            return ProjectAccess(project=project, role="owner")

        member_row = (
            await self.db.execute(
                select(ProjectMember).where(
                    and_(
                        ProjectMember.project_id == project_id,
                        ProjectMember.user_id == user_id,
                        ProjectMember.status == ProjectMemberStatus.ACTIVE.value,
                    )
                )
            )
        ).scalar_one_or_none()
        if member_row is None:
            return None

        return ProjectAccess(project=project, role=member_row.role)

    async def get_projects_for_user_with_roles(
        self,
        user_id: int,
        tenant_id: Optional[int] = None,
        user_tenant_id: Optional[int] = None,
        include_deleted: bool = False,
    ) -> List[Tuple[Project, str]]:
        """
        获取用户可见项目列表（拥有的 + 作为 active 成员加入的），附带角色。
        同一项目若同时为 Owner 与成员记录，以 owner 为准。
        """
        owned = await self.get_projects_by_user(
            user_id,
            tenant_id=tenant_id,
            user_tenant_id=user_tenant_id,
            include_deleted=include_deleted,
        )
        by_id: dict[int, Tuple[Project, str]] = {p.id: (p, "owner") for p in owned}

        member_query = (
            select(Project, ProjectMember.role)
            .join(ProjectMember, ProjectMember.project_id == Project.id)
            .where(
                ProjectMember.user_id == user_id,
                ProjectMember.status == ProjectMemberStatus.ACTIVE.value,
            )
        )
        resolved_user_tid = user_tenant_id
        if resolved_user_tid is None:
            resolved_user_tid = await self._resolve_user_tenant_id(user_id)
        member_query = self._apply_tenant_scope(member_query, tenant_id, resolved_user_tid)
        if not include_deleted:
            member_query = member_query.where(Project.is_deleted == False)
        member_query = member_query.order_by(desc(Project.updated_at))

        member_rows = (await self.db.execute(member_query)).all()
        for project, role in member_rows:
            if project.id not in by_id:
                by_id[project.id] = (project, role)

        ordered = list(by_id.values())
        ordered.sort(key=lambda x: x[0].updated_at or x[0].created_at, reverse=True)
        return ordered
    
    async def get_project_by_id(
        self,
        project_id: int,
        user_id: Optional[int] = None,
        tenant_id: Optional[int] = None,
        user_tenant_id: Optional[int] = None,
        include_deleted: bool = False,
        access: ProjectAccessMode = ProjectAccessMode.OWNER_ONLY,
    ) -> Optional[Project]:
        """
        根据 ID 获取项目
        
        Args:
            project_id: 项目ID
            user_id: 可选的用户ID（用于权限验证）
            tenant_id: 可选的租户ID（用于租户隔离）
            include_deleted: 是否包含已删除的项目
            access: owner_only（默认，仅 Owner）或 collaborator_read（Owner 或 active 成员）
        
        Returns:
            项目对象，如果不存在则返回 None
        """
        if user_id is not None and access == ProjectAccessMode.COLLABORATOR_READ:
            pa = await self.get_project_access(
                project_id,
                user_id,
                tenant_id=tenant_id,
                user_tenant_id=user_tenant_id,
                include_deleted=include_deleted,
            )
            return pa.project if pa else None

        query = select(Project).where(Project.id == project_id)
        
        if user_id is not None:
            query = query.where(Project.user_id == user_id)

        resolved_user_tid = user_tenant_id
        if resolved_user_tid is None:
            resolved_user_tid = await self._resolve_user_tenant_id(user_id)
        query = self._apply_tenant_scope(query, tenant_id, resolved_user_tid)
        
        if not include_deleted:
            query = query.where(Project.is_deleted == False)
        
        result = await self.db.execute(query)
        project = result.scalar_one_or_none()

        if project is not None:
            await self._repair_legacy_project_tenant(
                project, resolved_user_tid, tenant_id
            )
        
        return project
    
    async def create_project(
        self,
        user_id: int,
        data: ProjectCreate,
        tenant_id: Optional[int] = None,
    ) -> Project:
        """
        创建新项目（带权限检查和并发控制）
        
        支持嵌套 persona_settings 或与 PersonaSettings 同名的扁平字段。
        
        并发安全：
        - 使用数据库事务+SELECT FOR UPDATE锁定用户记录
        - 在事务内检查权限并创建，确保原子性
        
        Args:
            user_id: 用户ID
            data: 项目创建数据
        
        Returns:
            创建的项目对象
        
        Raises:
            BadRequestException: 权限检查失败（IP数量超限）
        """
        # 1. 检查用户是否可以创建IP（实时检查VIP状态）
        permission_service = PermissionService(self.db)
        can_create, error_msg = await permission_service.check_can_create_ip(user_id)
        
        if not can_create:
            raise BadRequestException(error_msg)
        
        # 2. 使用SELECT FOR UPDATE锁定用户记录，防止并发创建IP
        # 锁定用户记录（SELECT FOR UPDATE），确保在检查权限和创建项目之间不会有其他请求插入
        user_query = select(User).where(
            User.id == user_id,
            User.is_deleted == False
        ).with_for_update()
        
        user_result = await self.db.execute(user_query)
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise NotFoundException("用户不存在")
        
        # 再次检查权限（在锁内检查，确保准确性）
        can_create, error_msg = await permission_service.check_can_create_ip(user_id)
        if not can_create:
            raise BadRequestException(error_msg)
        
        # 3. 创建项目
        # 提取首字母作为头像显示
        avatar_letter = data.name[0].upper() if data.name else 'P'
        
        # 随机选择一个颜色（科技蓝色系）
        colors = ['#3B82F6', '#6366F1', '#8B5CF6', '#0EA5E9', '#14B8A6', '#F97316']
        avatar_color = data.avatar_color or random.choice(colors)
        
        persona_settings: dict = {}
        if data.persona_settings:
            persona_settings = data.persona_settings.model_dump()
        persona_settings, _ = self._merge_persona_fields(persona_settings, data)
        persona_settings["ip_name"] = data.name.strip() if data.name else ""
        persona_settings["ip_industry"] = data.industry or "通用"

        project = Project(
            user_id=user_id,
            tenant_id=effective_tenant_id(tenant_id),
            name=data.name,
            industry=data.industry or "通用",
            avatar_letter=avatar_letter,
            avatar_color=avatar_color,
            persona_settings=persona_settings,
            status=ProjectStatus.ACTIVE.value,  # 新创建的项目默认为正常状态
        )
        
        self.db.add(project)
        await self.db.flush()
        await self.db.refresh(project)
        
        logger.info(f"Created project {project.id} for user {user_id}")
        
        # 确保 updated_at 已加载，避免后续访问时触发延迟加载
        _ = project.updated_at
        
        return project
    
    def _merge_persona_fields(self, current_persona: dict, data) -> tuple[dict, bool]:
        """
        合并扁平化的人设字段到 persona_settings
        
        Args:
            current_persona: 当前的 persona_settings 字典
            data: 包含扁平化人设字段的数据对象
        
        Returns:
            (更新后的 persona_settings, 是否有更新)
        """
        persona_updated = False
        
        for field in PersonaSettings.model_fields.keys():
            value = getattr(data, field, None)
            if value is not None:
                current_persona[field] = value
                persona_updated = True
                logger.debug(f"Merging persona field: {field} = {value}")
        
        logger.info(f"Persona merge result: updated={persona_updated}, fields={list(current_persona.keys())}")
        return current_persona, persona_updated

    async def update_project(
        self,
        project_id: int,
        user_id: int,
        data: ProjectUpdate,
        tenant_id: Optional[int] = None,
    ) -> Project:
        """
        更新项目
        
        支持嵌套 persona_settings 或与 PersonaSettings 同名的扁平字段。
        
        Args:
            project_id: 项目ID
            user_id: 用户ID（用于权限验证）
            data: 项目更新数据
        
        Returns:
            更新后的项目对象
        
        Raises:
            NotFoundException: 项目不存在或无权访问
        """
        project = await self.get_project_by_id(
            project_id, user_id=user_id, tenant_id=tenant_id
        )
        if not project:
            raise NotFoundException("项目不存在或无权访问")
        
        # 更新基础字段
        if data.name is not None:
            project.name = data.name
            # 如果未单独指定 avatar_letter，则根据名称自动生成
            if data.avatar_letter is None:
                project.avatar_letter = data.name[0].upper() if data.name else 'P'
        
        if data.industry is not None:
            project.industry = data.industry
        
        # 更新头像相关字段
        if data.avatar_letter is not None:
            project.avatar_letter = data.avatar_letter
        
        if data.avatar_color is not None:
            project.avatar_color = data.avatar_color
        
        # 处理人设配置（支持嵌套和扁平两种方式）
        # 注意：保存设置时不更新 master_prompt，仅更新 persona_settings
        current_persona = project.get_persona_settings_dict()
        persona_updated = False
        
        # 方式1: 如果传入了嵌套的 persona_settings，直接使用
        if data.persona_settings is not None:
            current_persona = data.persona_settings.model_dump()
            # 确保移除 master_prompt（如果存在），因为它是独立字段
            if "master_prompt" in current_persona:
                del current_persona["master_prompt"]
            persona_updated = True
        
        current_persona, flat_updated = self._merge_persona_fields(current_persona, data)
        persona_updated = persona_updated or flat_updated

        if data.name is not None:
            current_persona["ip_name"] = data.name
            persona_updated = True
        if data.industry is not None:
            current_persona["ip_industry"] = data.industry
            persona_updated = True

        if "master_prompt" in current_persona:
            del current_persona["master_prompt"]
            persona_updated = True

        # 如果有任何人设配置更新，保存到数据库
        if persona_updated:
            project.persona_settings = current_persona
            # 显式标记 JSON 字段已修改，确保 SQLAlchemy 检测到变化
            flag_modified(project, "persona_settings")
            logger.info(f"Updated persona_settings for project {project_id}: {current_persona}")
        
        await self.db.flush()
        await self.db.refresh(project)
        
        logger.info(f"Updated project {project_id} for user {user_id}")
        
        return project
    
    async def delete_project(
        self,
        project_id: int,
        user_id: int,
        tenant_id: Optional[int] = None,
    ) -> bool:
        """
        删除项目（软删除）
        
        Args:
            project_id: 项目ID
            user_id: 用户ID（用于权限验证）
        
        Returns:
            是否删除成功
        
        Raises:
            NotFoundException: 项目不存在或无权访问
        """
        project = await self.get_project_by_id(
            project_id, user_id=user_id, tenant_id=tenant_id
        )
        if not project:
            raise NotFoundException("项目不存在或无权访问")
        
        project.is_deleted = True
        await self.db.flush()
        
        # 如果删除的是活跃项目，清除活跃项目缓存
        active_id = await self.get_active_project(user_id, tenant_id=tenant_id)
        if active_id == project_id:
            await self.set_active_project(user_id, None, tenant_id=tenant_id)
        
        logger.info(f"Deleted project {project_id} for user {user_id}")
        
        return True
    
    async def get_active_project(
        self,
        user_id: int,
        tenant_id: Optional[int] = None,
    ) -> Optional[int]:
        """
        获取用户当前激活的项目ID
        
        Args:
            user_id: 用户ID
            tenant_id: 租户ID（非空时按租户隔离活跃项目）
        
        Returns:
            项目ID，如果没有激活的项目则返回 None
        """
        if tenant_id is None:
            return None

        key = self._active_project_key(user_id, tenant_id)
        project_id_str = await RedisCache.get(key)
        
        if project_id_str:
            try:
                return int(project_id_str)
            except (ValueError, TypeError):
                return None
        
        return None
    
    async def set_active_project(
        self,
        user_id: int,
        project_id: Optional[int],
        tenant_id: Optional[int] = None,
    ) -> bool:
        """
        设置用户当前激活的项目
        
        Args:
            user_id: 用户ID
            project_id: 项目ID，如果为 None 则清除活跃项目
            tenant_id: 租户ID（非空时按租户隔离活跃项目）
        
        Returns:
            是否设置成功
        
        Raises:
            NotFoundException: 项目不存在或无权访问（当 project_id 不为 None 时）
        """
        if tenant_id is None:
            raise BadRequestException("设置活跃项目时必须指定租户")

        key = self._active_project_key(user_id, tenant_id)
        
        if project_id is None:
            # 清除活跃项目
            await RedisCache.delete(key)
            logger.info(f"Cleared active project for user {user_id}")
            return True
        
        # 验证项目可读（Owner 或协作成员可切换活跃项目）
        project = await self.get_project_by_id(
            project_id,
            user_id=user_id,
            tenant_id=tenant_id,
            access=ProjectAccessMode.COLLABORATOR_READ,
        )
        if not project:
            raise NotFoundException("项目不存在或无权访问")
        
        # 设置活跃项目（缓存7天）
        await RedisCache.set(key, str(project_id), expire=7 * 24 * 3600)
        
        logger.info(f"Set active project {project_id} for user {user_id}")
        
        return True
    
    async def get_user_by_openid(self, openid: str) -> Optional[User]:
        """
        通过 openid 查找用户
        
        Args:
            openid: 微信 openid
        
        Returns:
            用户对象，如果不存在则返回 None
        """
        query = select(User).where(
            User.openid == openid,
            User.is_deleted == False
        )
        
        result = await self.db.execute(query)
        user = result.scalar_one_or_none()
        
        return user
    
    async def compress_ip_info(self, raw_info: dict) -> dict:
        """压缩 IP 信息；输出字段与 persona 新结构一致（含 ip_experience 等）。"""
        from services.content import AIService
        import json

        def _txt(d: dict, *keys: str) -> str:
            for k in keys:
                v = d.get(k)
                if v is None:
                    continue
                if isinstance(v, str) and v.strip():
                    return v
                if not isinstance(v, str) and v:
                    return str(v)
            return ""

        ip_exp = _txt(raw_info, "ip_experience")
        style_tones = _txt(raw_info, "style_tones") or "专业亲和"
        cl_tgt = _txt(raw_info, "cl_targetPopulation")
        mantra = _txt(raw_info, "style_mantra")
        kws = raw_info.get("keywords") or []
        if not isinstance(kws, list):
            kws = []

        compress_prompt = """你是一个IP信息压缩专家。请将用户提供的IP信息压缩到以下限制：
- 经历介绍 ip_experience：200字以内
- 目标人群 cl_targetPopulation：50字以内
- 关键词 keywords：最多8个
- 语气风格 style_tones、个人口头禅 style_mantra：保持简短

要求：保留核心信息；输出严格 JSON，字段为：
name, industry, ip_experience, style_tones, cl_targetPopulation, style_mantra, keywords

原始信息：
"""

        raw_text = f"""项目名称：{raw_info.get('name', '')}
所属赛道：{raw_info.get('industry', '')}
经历介绍：{ip_exp}
语气风格：{style_tones}
目标人群：{cl_tgt}
个人口头禅：{mantra}
关键词：{', '.join(str(x) for x in kws if x)}
"""
        
        # 调用AI服务进行压缩
        ai_service = AIService(self.db)
        messages = [
            {"role": "system", "content": compress_prompt},
            {"role": "user", "content": raw_text + "\n请压缩上述IP信息，输出JSON格式。"}
        ]
        
        # 从环境变量读取模型配置，使用预定义的默认值
        from core.config import settings
        from constants.agent import DEFAULT_MODEL_ID
        model_id = settings.AI_COLLECT_MODEL_ID or DEFAULT_MODEL_ID
        
        try:
            response = await ai_service.chat(
                messages=messages,
                model=model_id,
                temperature=0.3,  # 较低温度，确保输出稳定
                max_tokens=1000
            )
            
            # 提取AI回复
            ai_reply = ""
            if response.get("message"):
                ai_reply = response["message"].get("content", "")
            elif response.get("choices") and len(response["choices"]) > 0:
                ai_reply = response["choices"][0].get("message", {}).get("content", "")
            
            # 尝试从回复中提取JSON
            compressed_info = {}
            
            # 尝试直接解析JSON
            try:
                # 查找JSON代码块
                if "```json" in ai_reply:
                    json_start = ai_reply.find("```json") + 7
                    json_end = ai_reply.find("```", json_start)
                    json_str = ai_reply[json_start:json_end].strip()
                elif "```" in ai_reply:
                    json_start = ai_reply.find("```") + 3
                    json_end = ai_reply.find("```", json_start)
                    json_str = ai_reply[json_start:json_end].strip()
                else:
                    # 尝试直接解析整个回复
                    json_str = ai_reply.strip()
                
                compressed_info = json.loads(json_str)
            except (json.JSONDecodeError, ValueError):
                # 如果JSON解析失败，尝试手动提取字段
                logger.warning("AI返回的JSON解析失败，尝试手动提取")
                compressed_info = self._extract_info_from_text(ai_reply, raw_info)
            
            # 验证和限制字数
            compressed_info = self._validate_and_limit(compressed_info, raw_info)
            
            logger.info(f"IP信息压缩完成: {compressed_info}")
            return compressed_info
            
        except Exception as e:
            logger.error(f"AI压缩失败: {e}")
            # 如果AI压缩失败，使用简单的截断策略
            return self._simple_compress(raw_info)
    
    def _extract_info_from_text(self, text: str, raw_info: dict) -> dict:
        """从文本中提取信息（备用方案）"""
        import re

        ip_exp = (raw_info.get("ip_experience") or "")[:200]
        cl_tgt = (raw_info.get("cl_targetPopulation") or "")[:50]

        result = {
            "name": raw_info.get("name", ""),
            "industry": raw_info.get("industry", "通用"),
            "ip_experience": ip_exp,
            "style_tones": (raw_info.get("style_tones") or "专业亲和")[:50],
            "cl_targetPopulation": cl_tgt,
            "style_mantra": raw_info.get("style_mantra") or "",
            "keywords": (raw_info.get("keywords") or [])[:8],
        }

        intro_match = re.search(r'经历介绍[：:]\s*(.+?)(?:\n|$)', text)
        if intro_match:
            result["ip_experience"] = intro_match.group(1).strip()[:200]
        intro_match2 = re.search(r'IP简介[：:]\s*(.+?)(?:\n|$)', text)
        if intro_match2 and not result["ip_experience"]:
            result["ip_experience"] = intro_match2.group(1).strip()[:200]

        audience_match = re.search(r'目标人群[：:]\s*(.+?)(?:\n|$)', text)
        if audience_match:
            result["cl_targetPopulation"] = audience_match.group(1).strip()[:50]
        audience_match2 = re.search(r'目标受众[：:]\s*(.+?)(?:\n|$)', text)
        if audience_match2 and not result["cl_targetPopulation"]:
            result["cl_targetPopulation"] = audience_match2.group(1).strip()[:50]

        return result

    def _validate_and_limit(self, compressed_info: dict, raw_info: dict) -> dict:
        """验证和限制字数"""

        def _ensure_str(val, default: str = "", max_len: int = 500) -> str:
            if val is None:
                return default
            if isinstance(val, str):
                s = val
            elif isinstance(val, (list, tuple)):
                s = ", ".join(str(v) for v in val if v) if val else default
            else:
                s = str(val) if val else default
            return s[:max_len] if len(s) > max_len else s

        def _pick(ci: dict, ri: dict, *keys: str) -> str:
            for d in (ci, ri):
                for k in keys:
                    if k in d and d[k] is not None and str(d[k]).strip():
                        return _ensure_str(d[k], "", 500)
            return ""

        ip_exp = _pick(compressed_info, raw_info, "ip_experience")[:200]
        cl_pop = _pick(compressed_info, raw_info, "cl_targetPopulation")[:50]
        tones = _pick(compressed_info, raw_info, "style_tones") or "专业亲和"
        mantra = _pick(compressed_info, raw_info, "style_mantra")[:100]

        kws = compressed_info.get("keywords", raw_info.get("keywords", []))[:8]
        if not isinstance(kws, list):
            if isinstance(kws, str):
                kws = [x.strip() for x in kws.split(",") if x.strip()][:8]
            else:
                kws = []

        return {
            "name": compressed_info.get("name", raw_info.get("name", "")),
            "industry": compressed_info.get("industry", raw_info.get("industry", "通用")),
            "ip_experience": ip_exp,
            "style_tones": tones[:50],
            "cl_targetPopulation": cl_pop,
            "style_mantra": mantra,
            "keywords": kws,
        }

    def _simple_compress(self, raw_info: dict) -> dict:
        """简单的截断压缩（备用方案）"""
        def g(key: str) -> str:
            v = raw_info.get(key)
            return str(v).strip() if v is not None and str(v).strip() else ""

        kws = raw_info.get("keywords") or []
        if not isinstance(kws, list):
            kws = []
        st = g("style_tones") or "专业亲和"
        return {
            "name": raw_info.get("name", ""),
            "industry": raw_info.get("industry", "通用"),
            "ip_experience": g("ip_experience")[:200],
            "style_tones": st[:50],
            "cl_targetPopulation": g("cl_targetPopulation")[:50],
            "style_mantra": g("style_mantra")[:100],
            "keywords": kws[:8],
        }

