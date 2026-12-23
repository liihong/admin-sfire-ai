"""项目成员模型 - IP 协作（剪辑/运营）。Owner 由 projects.user_id 表示。"""
import enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import BaseModel

if TYPE_CHECKING:
    from models.project import Project
    from models.user import User


class ProjectMemberRole(str, enum.Enum):
    EDITOR = "editor"
    OPERATOR = "operator"


class ProjectMemberStatus(str, enum.Enum):
    ACTIVE = "active"
    REMOVED = "removed"


class ProjectMember(BaseModel):
    __tablename__ = "project_members"
    __table_args__ = (
        Index("ix_project_members_tenant_id", "tenant_id"),
        Index("ix_project_members_project_id", "project_id"),
        Index("ix_project_members_user_id", "user_id"),
        Index("uq_project_members_project_user", "project_id", "user_id", unique=True),
        {"comment": "项目协作成员表"},
    )

    tenant_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False, default=1
    )
    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False, default=ProjectMemberRole.EDITOR.value)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ProjectMemberStatus.ACTIVE.value
    )
    invited_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    project: Mapped["Project"] = relationship("Project", lazy="selectin")
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], lazy="selectin")