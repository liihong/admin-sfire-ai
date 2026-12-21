"""自动剪辑方案回填的请求与响应模型。"""
from typing import List, Literal

from pydantic import BaseModel, Field, field_validator


class PlanLine(BaseModel):
    """留下的一句原话及其作用。"""

    text: str = Field(..., min_length=1, description="原话")
    purpose: str = Field(..., min_length=1, description="这句话在成片里的作用")


class PlanDrop(BaseModel):
    """去掉的一句原话及原因。"""

    text: str = Field(..., min_length=1, description="原话")
    reason: str = Field(..., min_length=1, description="去掉原因")


class PlanBackfill(BaseModel):
    """已经定下来的剪辑方案。"""

    title: str
    topic: str
    copy: str
    before: str
    after: str
    quote: str
    limit: str
    sourceKind: Literal["experience", "fact", "summary"]
    openingText: str
    openingReason: str
    unusedOpening: str
    kept: List[PlanLine]
    dropped: List[PlanDrop]
    gaps: List[str]
    tradeoff: str


class PlanBackfillRequest(BaseModel):
    """回填请求。rawText 是外部剪辑结果原文。"""

    taskId: str = Field(..., min_length=1, max_length=80, description="任务编号")
    rawText: str = Field(..., min_length=1, max_length=20000, description="回填原文")

    @field_validator("taskId")
    @classmethod
    def _clean_task_id(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("任务编号不能为空")
        allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
        if any(char not in allowed for char in cleaned):
            raise ValueError("任务编号只能包含字母、数字、下划线和短横线")
        return cleaned

    @field_validator("rawText")
    @classmethod
    def _clean_raw_text(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("请先粘贴剪辑结果")
        return cleaned


class PlanBackfillRecord(BaseModel):
    """保存后的回填记录。"""

    taskId: str
    rawText: str
    plan: PlanBackfill
