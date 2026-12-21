"""C 端自动剪辑方案回填接口。"""
from typing import Optional

from fastapi import APIRouter, Depends

from core.deps import get_current_miniprogram_user_optional
from models.user import User
from schemas.auto_edit import PlanBackfillRequest
from services.auto_edit.plan_backfill import load_plan_backfill, save_plan_backfill
from utils.exceptions import BadRequestException
from utils.response import success

router = APIRouter()

_TASK_ID_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")


def _user_id(current_user: Optional[User]) -> int:
    """登录用户按本人保存；演示页 token 对不上本地后端时落到 0，避免把人踢回登录。"""
    return current_user.id if current_user else 0


def _check_task_id(task_id: str) -> str:
    cleaned = (task_id or "").strip()
    if not cleaned or any(char not in _TASK_ID_CHARS for char in cleaned):
        raise BadRequestException("任务编号只能包含字母、数字、下划线和短横线")
    return cleaned


@router.post("/plans/backfill")
async def backfill_plan(
    data: PlanBackfillRequest,
    current_user: Optional[User] = Depends(get_current_miniprogram_user_optional),
):
    """解析回填文本并保存。"""
    record = save_plan_backfill(_user_id(current_user), data.taskId, data.rawText)
    return success(data=record, msg="回填成功")


@router.get("/plans/{task_id}")
async def get_plan(
    task_id: str,
    current_user: Optional[User] = Depends(get_current_miniprogram_user_optional),
):
    """读取已保存的回填方案。"""
    record = load_plan_backfill(_user_id(current_user), _check_task_id(task_id))
    return success(data=record, msg="获取成功")
