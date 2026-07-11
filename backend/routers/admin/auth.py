"""
Authentication Endpoints
认证相关接口
"""
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from db import get_db
from core.constants import admin_has_platform_privilege
from core.deps import get_current_user
from models.admin_user import AdminUser
from schemas import LoginRequest, LoginResponse
from services.system import AuthService
from services.system import MenuService
from services.system.role import RoleService
from utils.response import success, ResponseMsg
from core.security import decode_token, create_access_token, create_refresh_token
from core.token_blacklist import add_to_blacklist
from core.config import settings
from utils.exceptions import BadRequestException

router = APIRouter()


@router.post("/login", summary="用户登录")
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录
    
    - **username**: 用户名
    - **password**: 密码
    
    返回访问令牌
    """
    auth_service = AuthService(db)
    tokens = await auth_service.login(request.username, request.password)

    return success(
        data={
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "expires_in": tokens["expires_in"]
        },
        msg=ResponseMsg.LOGIN_SUCCESS
    )


@router.post("/logout", summary="用户退出")
async def logout(
    authorization: Optional[str] = Header(None),
):
    """
    用户退出 — 将当前 access token 加入黑名单
    """
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        payload = decode_token(token, audience="admin")
        if payload:
            jti = payload.get("jti")
            exp = payload.get("exp")
            if jti and exp:
                remaining = int(exp) - int(datetime.now(timezone.utc).timestamp())
                if remaining > 0:
                    await add_to_blacklist(jti, remaining)
    return success(msg=ResponseMsg.LOGOUT_SUCCESS)


@router.get("/me", summary="当前管理员信息")
async def admin_profile(
    db: AsyncSession = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user),
):
    """返回租户归属与角色信息；tenant_id 为空表示平台超级管理员。"""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload
    from models.tenant import Tenant

    result = await db.execute(
        select(AdminUser)
        .options(selectinload(AdminUser.role))
        .where(AdminUser.id == current_user.id, AdminUser.is_deleted == False)
    )
    u = result.scalar_one_or_none()
    if not u:
        from utils.exceptions import UnauthorizedException

        raise UnauthorizedException(msg="用户不存在")

    tenant_name = None
    if u.tenant_id is not None:
        tr = await db.execute(select(Tenant.name).where(Tenant.id == u.tenant_id))
        tenant_name = tr.scalar_one_or_none()

    return success(
        data={
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "tenant_id": u.tenant_id,
            "tenant_name": tenant_name,
            "role_id": u.role_id,
            "role_name": u.role.name if u.role else None,
            "role_code": u.role.code if u.role else None,
            "is_platform_admin": admin_has_platform_privilege(
                tenant_id=u.tenant_id,
                role_id=u.role_id,
            ),
        }
    )


@router.get("/buttons", summary="获取按钮权限")
async def get_auth_buttons(
    db: AsyncSession = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user),
):
    """
    获取按钮权限列表
    
    返回用户的按钮级别权限
    
    格式: { "pageName": ["add", "edit", "delete"] }
    """
    menu_service = MenuService(db)
    buttons = await menu_service.get_auth_buttons()
    return success(data=buttons)


@router.get("/menus", summary="获取菜单权限")
async def get_auth_menus(
    db: AsyncSession = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user),
):
    """
    获取菜单权限列表
    
    返回用户可访问的菜单（树形结构）
    """
    menu_service = MenuService(db)
    role_permissions = None
    if current_user.role_id:
        role_service = RoleService(db)
        role_permissions = await role_service.get_role_permissions(current_user.role_id)
    allowed_ids = await menu_service.resolve_admin_allowed_menu_ids(
        tenant_id=current_user.tenant_id,
        role_id=current_user.role_id,
        role_permissions=role_permissions,
    )
    menus = await menu_service.get_menu_tree(
        include_hidden=True,
        allowed_menu_ids=allowed_ids,
    )
    return success(data=menus)


# ============== Token Refresh ==============

class RefreshTokenRequest(BaseModel):
    """刷新令牌请求"""
    refresh_token: str = Field(..., description="刷新令牌")


@router.post("/refresh", summary="刷新令牌")
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    使用刷新令牌获取新的访问令牌

    - **refresh_token**: 刷新令牌（7天有效）

    流程:
    1. 验证refresh_token是否有效
    2. 提取用户ID并查询管理员用户
    3. 生成新的access_token和refresh_token
    4. 返回新token
    """
    from models.admin_user import AdminUser
    from sqlalchemy import select
    from loguru import logger

    try:
        # 1. 解码并验证refresh_token
        payload = decode_token(request.refresh_token, audience="admin")
        if not payload:
            raise BadRequestException("刷新令牌无效或已过期")

        # 2. 验证token类型
        token_type = payload.get("type")
        if token_type != "refresh":
            raise BadRequestException("令牌类型错误")

        # 3. 提取用户ID
        user_id = payload.get("sub")
        if not user_id:
            raise BadRequestException("令牌数据无效")

        # 4. 查询管理员用户
        result = await db.execute(
            select(AdminUser).where(
                AdminUser.id == int(user_id),
                AdminUser.is_deleted == False
            )
        )
        user = result.scalar_one_or_none()

        if not user:
            raise BadRequestException("用户不存在")

        if not user.is_active:
            raise BadRequestException("用户已被封禁")

        # 5. 生成新的access_token和refresh_token（Admin 使用 8 小时有效期）
        new_access_token = create_access_token(data={"sub": str(user.id), "aud": "admin"}, admin_long_session=True)
        new_refresh_token = create_refresh_token(data={"sub": str(user.id), "aud": "admin"})

        logger.info(f"Admin token refreshed successfully for user: {user.id}")

        return success(
            data={
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "expires_in": settings.JWT_ADMIN_ACCESS_TOKEN_EXPIRE_HOURS * 3600
            },
            msg="令牌刷新成功"
        )

    except BadRequestException:
        raise
    except Exception as e:
        logger.error(f"Admin token refresh failed: {str(e)}", exc_info=True)
        raise BadRequestException(f"令牌刷新失败: {str(e)}")

