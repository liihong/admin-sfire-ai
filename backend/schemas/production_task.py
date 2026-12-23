"""排产任务 Pydantic 模型"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from models.production_task import PipelineStatus
from schemas.common import PageParams


class ProductionTaskAssigneeBrief(BaseModel):
    """负责人摘要"""

    user_id: int
    nickname: Optional[str] = None
    avatar: Optional[str] = None


class ProductionTaskBase(BaseModel):
    """排产任务公共字段"""

    publish_title: str = Field(default="", max_length=500, description="发布标题")
    topics: Optional[List[str]] = Field(default_factory=list, description="话题标签")
    script_content: str = Field(default="", max_length=200000, description="脚本文案")
    publish_at: Optional[datetime] = Field(default=None, description="计划发布时间")
    pipeline_status: str = Field(
        default=PipelineStatus.SHOOTING.value,
        description="流水线状态",
    )

    @field_validator("publish_title", "script_content")
    @classmethod
    def _strip_text(cls, v: str) -> str:
        return (v or "").strip()

    @field_validator("topics")
    @classmethod
    def _clean_topics(cls, v: Optional[List[str]]) -> List[str]:
        if not v:
            return []
        cleaned: List[str] = []
        for t in v:
            s = str(t).strip()
            if s:
                cleaned.append(s[:100])
        return cleaned[:20]

    @field_validator("pipeline_status")
    @classmethod
    def _validate_status(cls, v: str) -> str:
        allowed = {e.value for e in PipelineStatus}
        if v not in allowed:
            raise ValueError(f"无效的 pipeline_status: {v}")
        return v


class ProductionTaskCreate(ProductionTaskBase):
    """创建排产任务（Owner）"""

    assignee_user_ids: List[int] = Field(
        ...,
        min_length=1,
        description="负责人用户 ID 列表，至少 1 人，可含 Owner 本人",
    )


class ProductionTaskUpdate(ProductionTaskBase):
    """全量更新（仅 Owner PUT）"""

    assignee_user_ids: List[int] = Field(
        ...,
        min_length=1,
        description="负责人用户 ID 列表",
    )


class ProductionTaskCollaboratorPatch(BaseModel):
    """协作者 PATCH：仅状态；运营可多改发布时间"""

    pipeline_status: Optional[str] = Field(default=None, description="流水线状态")
    publish_at: Optional[datetime] = Field(default=None, description="计划发布时间（运营）")

    @field_validator("pipeline_status")
    @classmethod
    def _validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        allowed = {e.value for e in PipelineStatus}
        if v not in allowed:
            raise ValueError(f"无效的 pipeline_status: {v}")
        return v


class ProductionTaskQueryParams(PageParams):
    """列表查询"""

    scope: Optional[str] = Field(
        default=None,
        description="mine：仅我负责的；all：全部（仅 Owner）",
    )


class ProductionTaskResponse(BaseModel):
    """排产任务详情"""

    id: int
    project_id: int
    created_by: int
    publish_title: str
    topics: List[str] = Field(default_factory=list)
    script_content: str
    publish_at: Optional[datetime] = None
    pipeline_status: str
    pipeline_status_label: str = ""
    assignees: List[ProductionTaskAssigneeBrief] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None