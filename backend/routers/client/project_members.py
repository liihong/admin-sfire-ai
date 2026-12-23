"""
C 端：项目协作成员
"""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.client_public_scope import resolve_optional_public_tenant_id
from core.deps import get_current_miniprogram_user
from db import get_db
from models.user import User
from schemas.project_member import (
    ProjectMemberInvite,
    ProjectMemberResponse,
    ProjectMemberRoleUpdate,
    ProjectMemberUserBrief,
)
from services.resource.project_member import ProjectMemberService
from utils.response import success

router = APIRouter()


def _member_to_response(row) -> dict:
    user = row.user
    return ProjectMemberResponse(
        id=row.id,
        project_id=row.project_id,
        user_id=row.user_id,
        role=row.role,
        status=row.status,
        invited_by=row.invited_by,
        user=ProjectMemberUserBrief(
            id=user.id,
            nickname=user.nickname,
            avatar=user.avatar,
            phone=user.phone,
        )
        if user
        else None,
    ).model_dump()


@router.get("/{project_id}/members", summary="项目成员列表")
async def list_project_members(
    project_id: int,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProjectMemberService(db)
    members = await service.list_members(project_id, current_user.id, tenant_id=tenant_id)
    items = [_member_to_response(m) for m in members]
    return success(data={"members": items}, msg="获取成功")


@router.post("/{project_id}/members", summary="邀请成员（仅 Owner）")
async def invite_project_member(
    project_id: int,
    data: ProjectMemberInvite,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProjectMemberService(db)
    member = await service.invite_member(
        project_id, current_user.id, data, tenant_id=tenant_id
    )
    return success(data=_member_to_response(member), msg="邀请成功")


@router.patch("/{project_id}/members/{member_id}", summary="更新成员角色（仅 Owner）")
async def update_project_member(
    project_id: int,
    member_id: int,
    data: ProjectMemberRoleUpdate,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProjectMemberService(db)
    member = await service.update_member_role(
        project_id, member_id, current_user.id, data, tenant_id=tenant_id
    )
    return success(data=_member_to_response(member), msg="更新成功")


@router.delete("/{project_id}/members/{member_id}", summary="移除成员（仅 Owner）")
async def remove_project_member(
    project_id: int,
    member_id: int,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProjectMemberService(db)
    await service.remove_member(
        project_id, member_id, current_user.id, tenant_id=tenant_id
    )
    return success(msg="移除成功")