"""项目成员 Pydantic 模型"""
from typing import Optional, List

from pydantic import BaseModel, Field, field_validator

from models.project_member import ProjectMemberRole


class ProjectMemberInvite(BaseModel):
    """邀请成员（手机号 + 角色）"""

    phone: str = Field(..., min_length=5, max_length=20, description="被邀请用户手机号")
    role: str = Field(
        default=ProjectMemberRole.EDITOR.value,
        description="角色：editor / operator",
    )

    @field_validator("phone")
    @classmethod
    def _clean_phone(cls, v: str) -> str:
        return (v or "").strip()

    @field_validator("role")
    @classmethod
    def _validate_role(cls, v: str) -> str:
        allowed = {e.value for e in ProjectMemberRole}
        if v not in allowed:
            raise ValueError(f"无效的角色: {v}")
        return v


class ProjectMemberRoleUpdate(BaseModel):
    """更新成员角色"""

    role: str = Field(..., description="角色：editor / operator")

    @field_validator("role")
    @classmethod
    def _validate_role(cls, v: str) -> str:
        allowed = {e.value for e in ProjectMemberRole}
        if v not in allowed:
            raise ValueError(f"无效的角色: {v}")
        return v


class ProjectMemberUserBrief(BaseModel):
    """成员关联用户摘要"""

    id: int
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    phone: Optional[str] = None


class ProjectMemberResponse(BaseModel):
    """项目成员响应"""

    id: int
    project_id: int
    user_id: int
    role: str
    status: str
    invited_by: Optional[int] = None
    user: Optional[ProjectMemberUserBrief] = None


class ProjectMemberListResponse(BaseModel):
    """成员列表包装"""

    members: List[ProjectMemberResponse] = Field(default_factory=list)