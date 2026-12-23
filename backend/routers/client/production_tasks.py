"""
C 端：排产任务

联调示例（需替换 TOKEN、project_id）：
  curl -H "Authorization: Bearer TOKEN" \\
    "http://localhost:8000/api/v1/client/projects/{project_id}/production-tasks?scope=mine&pageNum=1&pageSize=20"
  curl -X PATCH -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" \\
    -d '{"pipeline_status":"editing"}' \\
    "http://localhost:8000/api/v1/client/projects/{project_id}/production-tasks/{task_id}"
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.client_public_scope import resolve_optional_public_tenant_id
from core.deps import get_current_miniprogram_user
from db import get_db
from models.user import User
from schemas.production_task import (
    ProductionTaskCollaboratorPatch,
    ProductionTaskCreate,
    ProductionTaskQueryParams,
    ProductionTaskUpdate,
)
from services.resource.production_task import ProductionTaskService, task_to_response_dict
from utils.response import page_response, success

router = APIRouter()


@router.get("/{project_id}/production-tasks", summary="排产任务列表")
async def list_production_tasks(
    project_id: int,
    pageNum: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=100),
    scope: Optional[str] = Query(default=None, description="mine | all（仅 Owner 可用 all）"),
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    params = ProductionTaskQueryParams(pageNum=pageNum, pageSize=pageSize, scope=scope)
    service = ProductionTaskService(db)
    result = await service.list_tasks(
        project_id, current_user.id, params, tenant_id=tenant_id
    )
    items = [task_to_response_dict(t) for t in result.list]
    return page_response(
        items=items,
        total=result.total,
        page_num=result.pageNum,
        page_size=result.pageSize,
        msg="获取成功",
    )


@router.post("/{project_id}/production-tasks", summary="创建排产任务（仅 Owner）")
async def create_production_task(
    project_id: int,
    data: ProductionTaskCreate,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProductionTaskService(db)
    task = await service.create_task(
        project_id, current_user.id, data, tenant_id=tenant_id
    )
    return success(data=task_to_response_dict(task), msg="创建成功")


@router.get("/{project_id}/production-tasks/{task_id}", summary="排产任务详情")
async def get_production_task(
    project_id: int,
    task_id: int,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProductionTaskService(db)
    task = await service.get_task_by_id(
        project_id, task_id, current_user.id, tenant_id=tenant_id
    )
    return success(data=task_to_response_dict(task), msg="获取成功")


@router.put("/{project_id}/production-tasks/{task_id}", summary="全量更新（仅 Owner）")
async def update_production_task(
    project_id: int,
    task_id: int,
    data: ProductionTaskUpdate,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProductionTaskService(db)
    task = await service.update_task(
        project_id, task_id, current_user.id, data, tenant_id=tenant_id
    )
    return success(data=task_to_response_dict(task), msg="更新成功")


@router.patch("/{project_id}/production-tasks/{task_id}", summary="协作者更新状态/档期")
async def patch_production_task(
    project_id: int,
    task_id: int,
    data: ProductionTaskCollaboratorPatch,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProductionTaskService(db)
    task = await service.patch_task_collaborator(
        project_id, task_id, current_user.id, data, tenant_id=tenant_id
    )
    return success(data=task_to_response_dict(task), msg="更新成功")


@router.delete("/{project_id}/production-tasks/{task_id}", summary="删除任务（仅 Owner）")
async def delete_production_task(
    project_id: int,
    task_id: int,
    current_user: User = Depends(get_current_miniprogram_user),
    scoped_public_tenant_id: Optional[int] = Depends(resolve_optional_public_tenant_id),
    db: AsyncSession = Depends(get_db),
):
    from routers.client.projects import _client_project_tenant_id

    tenant_id = _client_project_tenant_id(current_user, scoped_public_tenant_id)
    service = ProductionTaskService(db)
    await service.delete_task(
        project_id, task_id, current_user.id, tenant_id=tenant_id
    )
    return success(msg="删除成功")