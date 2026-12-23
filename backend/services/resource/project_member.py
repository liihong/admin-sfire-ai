"""项目成员服务"""
from typing import List, Optional

from loguru import logger
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.tenant_constants import effective_tenant_id
from models.project_member import ProjectMember, ProjectMemberStatus
from models.user import User
from schemas.project_member import ProjectMemberInvite, ProjectMemberRoleUpdate
from services.resource.project import ProjectService
from utils.exceptions import BadRequestException, NotFoundException


class ProjectMemberService:
    """项目成员管理"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.project_service = ProjectService(db)

    async def _require_owner(
        self, project_id: int, user_id: int, tenant_id: Optional[int] = None
    ):
        project = await self.project_service.get_project_by_id(
            project_id, user_id=user_id, tenant_id=tenant_id
        )
        if not project:
            raise NotFoundException("项目不存在或无权访问")
        return project

    async def _require_collaborator_read(
        self, project_id: int, user_id: int, tenant_id: Optional[int] = None
    ):
        access = await self.project_service.get_project_access(
            project_id, user_id, tenant_id=tenant_id
        )
        if not access:
            raise NotFoundException("项目不存在或无权访问")
        return access

    async def list_members(
        self,
        project_id: int,
        user_id: int,
        tenant_id: Optional[int] = None,
    ) -> List[ProjectMember]:
        await self._require_collaborator_read(project_id, user_id, tenant_id)

        query = (
            select(ProjectMember)
            .where(
                and_(
                    ProjectMember.project_id == project_id,
                    ProjectMember.status == ProjectMemberStatus.ACTIVE.value,
                )
            )
            .options(selectinload(ProjectMember.user))
            .order_by(ProjectMember.id.asc())
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def invite_member(
        self,
        project_id: int,
        owner_id: int,
        data: ProjectMemberInvite,
        tenant_id: Optional[int] = None,
    ) -> ProjectMember:
        project = await self._require_owner(project_id, owner_id, tenant_id)
        phone = data.phone.strip()
        if not phone:
            raise BadRequestException("手机号不能为空")

        tid = effective_tenant_id(tenant_id or project.tenant_id)
        invitee = (
            await self.db.execute(
                select(User).where(
                    User.phone == phone,
                    User.is_deleted == False,
                    User.tenant_id == tid,
                )
            )
        ).scalar_one_or_none()
        if not invitee:
            raise NotFoundException("未找到该手机号对应的同租户用户")
        if invitee.id == owner_id:
            raise BadRequestException("不能邀请项目 Owner 本人为成员")

        existing = (
            await self.db.execute(
                select(ProjectMember).where(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == invitee.id,
                )
            )
        ).scalar_one_or_none()

        if existing and existing.status == ProjectMemberStatus.ACTIVE.value:
            raise BadRequestException("该用户已是项目成员")

        if existing:
            existing.status = ProjectMemberStatus.ACTIVE.value
            existing.role = data.role
            existing.invited_by = owner_id
            member = existing
        else:
            member = ProjectMember(
                tenant_id=project.tenant_id or tid,
                project_id=project_id,
                user_id=invitee.id,
                role=data.role,
                status=ProjectMemberStatus.ACTIVE.value,
                invited_by=owner_id,
            )
            self.db.add(member)

        await self.db.flush()
        await self.db.refresh(member, attribute_names=["user"])
        logger.info(
            f"项目成员邀请成功: project_id={project_id}, user_id={invitee.id}, role={data.role}"
        )
        return member

    async def update_member_role(
        self,
        project_id: int,
        member_id: int,
        owner_id: int,
        data: ProjectMemberRoleUpdate,
        tenant_id: Optional[int] = None,
    ) -> ProjectMember:
        await self._require_owner(project_id, owner_id, tenant_id)
        member = (
            await self.db.execute(
                select(ProjectMember)
                .where(
                    ProjectMember.id == member_id,
                    ProjectMember.project_id == project_id,
                    ProjectMember.status == ProjectMemberStatus.ACTIVE.value,
                )
                .options(selectinload(ProjectMember.user))
            )
        ).scalar_one_or_none()
        if not member:
            raise NotFoundException("成员不存在")

        member.role = data.role
        await self.db.flush()
        await self.db.refresh(member)
        return member

    async def remove_member(
        self,
        project_id: int,
        member_id: int,
        owner_id: int,
        tenant_id: Optional[int] = None,
    ) -> None:
        await self._require_owner(project_id, owner_id, tenant_id)
        member = (
            await self.db.execute(
                select(ProjectMember).where(
                    ProjectMember.id == member_id,
                    ProjectMember.project_id == project_id,
                )
            )
        ).scalar_one_or_none()
        if not member or member.status == ProjectMemberStatus.REMOVED.value:
            raise NotFoundException("成员不存在")

        member.status = ProjectMemberStatus.REMOVED.value
        await self.db.flush()
        logger.info(f"项目成员已移除: member_id={member_id}, project_id={project_id}")