"""排产任务服务"""
from typing import List, Optional, Set

from loguru import logger
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.production_task import (
    PIPELINE_STATUS_LABELS,
    ProductionTask,
    ProductionTaskAssignee,
)
from models.project_member import ProjectMember, ProjectMemberStatus
from models.user import User
from schemas.production_task import (
    ProductionTaskCollaboratorPatch,
    ProductionTaskCreate,
    ProductionTaskQueryParams,
    ProductionTaskUpdate,
)
from services.resource.project import ProjectAccess, ProjectService
from utils.exceptions import BadRequestException, ForbiddenException, NotFoundException
from utils.pagination import PageResult


class ProductionTaskService:
    """排产任务 CRUD 与权限"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.project_service = ProjectService(db)

    async def _get_access(
        self, project_id: int, user_id: int, tenant_id: Optional[int] = None
    ) -> ProjectAccess:
        access = await self.project_service.get_project_access(
            project_id, user_id, tenant_id=tenant_id
        )
        if not access:
            raise NotFoundException("项目不存在或无权访问")
        return access

    async def _active_member_user_ids(self, project_id: int) -> Set[int]:
        rows = await self.db.execute(
            select(ProjectMember.user_id).where(
                and_(
                    ProjectMember.project_id == project_id,
                    ProjectMember.status == ProjectMemberStatus.ACTIVE.value,
                )
            )
        )
        return {int(r[0]) for r in rows.all()}

    async def _validate_assignees(
        self,
        project_id: int,
        owner_user_id: int,
        assignee_user_ids: List[int],
    ) -> List[int]:
        if not assignee_user_ids:
            raise BadRequestException("负责人至少指定 1 人")
        # 去重并保持顺序
        seen: Set[int] = set()
        normalized: List[int] = []
        for uid in assignee_user_ids:
            if uid in seen:
                continue
            seen.add(uid)
            normalized.append(uid)

        member_ids = await self._active_member_user_ids(project_id)
        for uid in normalized:
            if uid == owner_user_id:
                continue
            if uid not in member_ids:
                raise BadRequestException(f"用户 {uid} 不是该项目的有效成员，无法设为负责人")
        return normalized

    def _sync_assignees(self, task: ProductionTask, user_ids: List[int]) -> None:
        existing = {a.user_id: a for a in (task.assignees or [])}
        keep = set(user_ids)
        for uid in user_ids:
            if uid not in existing:
                self.db.add(ProductionTaskAssignee(task_id=task.id, user_id=uid))
        for uid, row in list(existing.items()):
            if uid not in keep:
                self.db.delete(row)

    async def list_tasks(
        self,
        project_id: int,
        user_id: int,
        params: ProductionTaskQueryParams,
        tenant_id: Optional[int] = None,
    ) -> PageResult[ProductionTask]:
        access = await self._get_access(project_id, user_id, tenant_id)
        scope = params.scope
        if scope is None:
            scope = "all" if access.role == "owner" else "mine"

        if scope == "all":
            if access.role != "owner":
                raise ForbiddenException("仅项目 Owner 可查看全部任务")
        elif scope == "mine":
            pass
        else:
            raise BadRequestException("无效的 scope，仅支持 mine 或 all")

        filters = [ProductionTask.project_id == project_id]
        if scope == "mine":
            filters.append(ProductionTaskAssignee.user_id == user_id)
            count_q = (
                select(func.count(func.distinct(ProductionTask.id)))
                .select_from(ProductionTask)
                .join(
                    ProductionTaskAssignee,
                    ProductionTaskAssignee.task_id == ProductionTask.id,
                )
                .where(and_(*filters))
            )
            query = (
                select(ProductionTask)
                .join(
                    ProductionTaskAssignee,
                    ProductionTaskAssignee.task_id == ProductionTask.id,
                )
                .where(and_(*filters))
            )
        else:
            count_q = select(func.count()).select_from(ProductionTask).where(
                ProductionTask.project_id == project_id
            )
            query = select(ProductionTask).where(ProductionTask.project_id == project_id)

        total = (await self.db.execute(count_q)).scalar() or 0

        query = (
            query.options(
                selectinload(ProductionTask.assignees).selectinload(
                    ProductionTaskAssignee.user
                )
            )
            .order_by(
                ProductionTask.publish_at.is_(None).asc(),
                desc(ProductionTask.publish_at),
                desc(ProductionTask.updated_at),
            )
            .offset(params.offset)
            .limit(params.pageSize)
        )
        items = list((await self.db.execute(query)).scalars().unique().all())
        return PageResult(
            list=items,
            total=int(total),
            pageNum=params.pageNum,
            pageSize=params.pageSize,
        )

    async def get_task_by_id(
        self,
        project_id: int,
        task_id: int,
        user_id: int,
        tenant_id: Optional[int] = None,
    ) -> ProductionTask:
        access = await self._get_access(project_id, user_id, tenant_id)
        task = (
            await self.db.execute(
                select(ProductionTask)
                .where(
                    ProductionTask.id == task_id,
                    ProductionTask.project_id == project_id,
                )
                .options(
                    selectinload(ProductionTask.assignees).selectinload(
                        ProductionTaskAssignee.user
                    )
                )
            )
        ).scalar_one_or_none()
        if not task:
            raise NotFoundException("任务不存在")

        if access.role != "owner":
            assignee_ids = {a.user_id for a in task.assignees}
            if user_id not in assignee_ids:
                raise NotFoundException("任务不存在或无权访问")
        return task

    async def create_task(
        self,
        project_id: int,
        user_id: int,
        data: ProductionTaskCreate,
        tenant_id: Optional[int] = None,
    ) -> ProductionTask:
        access = await self._get_access(project_id, user_id, tenant_id)
        if access.role != "owner":
            raise ForbiddenException("仅项目 Owner 可创建任务")

        project = access.project
        assignee_ids = await self._validate_assignees(
            project_id, project.user_id, data.assignee_user_ids
        )

        task = ProductionTask(
            tenant_id=project.tenant_id or 1,
            project_id=project_id,
            created_by=user_id,
            publish_title=data.publish_title,
            topics=data.topics,
            script_content=data.script_content,
            publish_at=data.publish_at,
            pipeline_status=data.pipeline_status,
        )
        self.db.add(task)
        await self.db.flush()
        for uid in assignee_ids:
            self.db.add(ProductionTaskAssignee(task_id=task.id, user_id=uid))
        await self.db.flush()
        await self.db.refresh(task)
        return await self.get_task_by_id(project_id, task.id, user_id, tenant_id)

    async def update_task(
        self,
        project_id: int,
        task_id: int,
        user_id: int,
        data: ProductionTaskUpdate,
        tenant_id: Optional[int] = None,
    ) -> ProductionTask:
        access = await self._get_access(project_id, user_id, tenant_id)
        if access.role != "owner":
            raise ForbiddenException("仅项目 Owner 可全量编辑任务")

        task = await self.get_task_by_id(project_id, task_id, user_id, tenant_id)
        assignee_ids = await self._validate_assignees(
            project_id, access.project.user_id, data.assignee_user_ids
        )

        task.publish_title = data.publish_title
        task.topics = data.topics
        task.script_content = data.script_content
        task.publish_at = data.publish_at
        task.pipeline_status = data.pipeline_status
        self._sync_assignees(task, assignee_ids)
        await self.db.flush()
        return await self.get_task_by_id(project_id, task_id, user_id, tenant_id)

    async def patch_task_collaborator(
        self,
        project_id: int,
        task_id: int,
        user_id: int,
        data: ProductionTaskCollaboratorPatch,
        tenant_id: Optional[int] = None,
    ) -> ProductionTask:
        access = await self._get_access(project_id, user_id, tenant_id)
        if access.role == "owner":
            raise ForbiddenException("Owner 请使用 PUT 全量更新接口")

        task = await self.get_task_by_id(project_id, task_id, user_id, tenant_id)
        assignee_ids = {a.user_id for a in task.assignees}
        if user_id not in assignee_ids:
            raise ForbiddenException("仅任务负责人可更新状态")

        if data.pipeline_status is None and data.publish_at is None:
            raise BadRequestException("请至少提交 pipeline_status 或 publish_at")

        if data.pipeline_status is not None:
            task.pipeline_status = data.pipeline_status

        if data.publish_at is not None:
            if access.role != "operator":
                raise ForbiddenException("仅运营角色可修改发布时间")
            task.publish_at = data.publish_at

        await self.db.flush()
        return await self.get_task_by_id(project_id, task_id, user_id, tenant_id)

    async def delete_task(
        self,
        project_id: int,
        task_id: int,
        user_id: int,
        tenant_id: Optional[int] = None,
    ) -> None:
        access = await self._get_access(project_id, user_id, tenant_id)
        if access.role != "owner":
            raise ForbiddenException("仅项目 Owner 可删除任务")

        task = (
            await self.db.execute(
                select(ProductionTask).where(
                    ProductionTask.id == task_id,
                    ProductionTask.project_id == project_id,
                )
            )
        ).scalar_one_or_none()
        if not task:
            raise NotFoundException("任务不存在")

        await self.db.delete(task)
        await self.db.flush()
        logger.info(f"排产任务已删除: task_id={task_id}, project_id={project_id}")


def task_to_response_dict(task: ProductionTask) -> dict:
    """ORM 转 API 响应字典"""
    assignees = []
    for a in task.assignees or []:
        u: Optional[User] = a.user
        assignees.append(
            {
                "user_id": a.user_id,
                "nickname": u.nickname if u else None,
                "avatar": u.avatar if u else None,
            }
        )
    status = task.pipeline_status
    return {
        "id": task.id,
        "project_id": task.project_id,
        "created_by": task.created_by,
        "publish_title": task.publish_title,
        "topics": task.topics or [],
        "script_content": task.script_content,
        "publish_at": task.publish_at,
        "pipeline_status": status,
        "pipeline_status_label": PIPELINE_STATUS_LABELS.get(status, status),
        "assignees": assignees,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
    }