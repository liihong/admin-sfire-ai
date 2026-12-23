"""排产任务模型"""
import enum
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import BaseModel

if TYPE_CHECKING:
    from models.project import Project
    from models.user import User


class PipelineStatus(str, enum.Enum):
    SHOOTING = "shooting"
    EDITING = "editing"
    READY_PUBLISH = "ready_publish"
    PUBLISHED = "published"


PIPELINE_STATUS_LABELS = {
    PipelineStatus.SHOOTING.value: "待拍摄",
    PipelineStatus.EDITING.value: "待剪辑",
    PipelineStatus.READY_PUBLISH.value: "待发布",
    PipelineStatus.PUBLISHED.value: "已发布",
}


class ProductionTask(BaseModel):
    __tablename__ = "production_tasks"
    __table_args__ = (
        Index("ix_production_tasks_tenant_id", "tenant_id"),
        Index("ix_production_tasks_project_id", "project_id"),
        Index("ix_production_tasks_project_updated", "project_id", "updated_at"),
        {"comment": "排产任务表"},
    )

    tenant_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False, default=1
    )
    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    publish_title: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    topics: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    script_content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    publish_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    pipeline_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=PipelineStatus.SHOOTING.value
    )

    project: Mapped["Project"] = relationship("Project", lazy="selectin")
    assignees: Mapped[List["ProductionTaskAssignee"]] = relationship(
        "ProductionTaskAssignee",
        back_populates="task",
        lazy="selectin",
        cascade="all, delete-orphan",
    )


class ProductionTaskAssignee(BaseModel):
    __tablename__ = "production_task_assignees"
    __table_args__ = (
        Index("ix_pta_task_id", "task_id"),
        Index("ix_pta_user_id", "user_id"),
        Index("uq_pta_task_user", "task_id", "user_id", unique=True),
    )

    task_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("production_tasks.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    task: Mapped["ProductionTask"] = relationship("ProductionTask", back_populates="assignees")
    user: Mapped["User"] = relationship("User", lazy="selectin")