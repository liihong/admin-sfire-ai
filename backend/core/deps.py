"""
API Dependencies
API 依赖项
"""
from typing import Optional
from fastapi import Depends, Header
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

# 延迟导入 get_db 以避免循环导入
# db 模块在初始化时会导入 core.config，而 core/__init__.py 会导入 core.deps
# 如果在模块级别导入 get_db，会形成循环依赖
from core.security import decode_token
from core.constants import admin_has_platform_privilege
from core.token_blacklist import is_blacklisted
from utils.exceptions import UnauthorizedException, ForbiddenException
from models.admin_user import AdminUser
from models.role import Role
from models.user import User


def _get_db_dependency():
    """
    延迟导入 get_db 以避免循环导入
    这个函数在运行时才会导入 db 模块
    返回 get_db 函数本身，供 Depends 使用
    """
    from db import get_db
    return get_db


# 创建一个异步生成器函数来延迟导入 get_db
async def _get_db():
    """延迟导入 get_db 的包装函数"""
    from db import get_db
    async for session in get_db():
        yield session


async def get_current_user(
    authorization: Optional[str] = Header(None, description="Bearer Token"),
    db: AsyncSession = Depends(_get_db),
) -> AdminUser:
    """
    获取当前登录的管理员用户
    
    从 Authorization header 中提取并验证 JWT token
    """
    if not authorization:
        raise UnauthorizedException(msg="未提供认证令牌")
    
    # 提取 Bearer token
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise UnauthorizedException(msg="无效的认证格式")
    
    # 解码 token
    payload = decode_token(token, audience="admin")
    if not payload:
        raise UnauthorizedException(msg="令牌无效或已过期")

    # 检查 token 是否已被吊销
    jti = payload.get("jti")
    if jti and await is_blacklisted(jti):
        raise UnauthorizedException(msg="令牌已失效，请重新登录")

    # 验证 token 类型（必须是 access_token，不能是 refresh_token）
    token_type = payload.get("type")
    if token_type != "access":
        raise UnauthorizedException(msg="令牌类型错误，请使用访问令牌")

    # 获取用户ID
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException(msg="令牌数据无效")

    # 从数据库获取管理员用户
    result = await db.execute(
        select(AdminUser).where(
            AdminUser.id == int(user_id),
            AdminUser.is_deleted == False
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise UnauthorizedException(msg="用户不存在")
    
    if not user.is_active:
        raise UnauthorizedException(msg="用户已被封禁")
    
    return user


async def get_current_active_user(
    current_user: AdminUser = Depends(get_current_user),
) -> AdminUser:
    """获取当前活跃用户（已验证状态）"""
    return current_user


async def get_current_admin(
    current_user: AdminUser = Depends(get_current_user),
) -> AdminUser:
    """获取当前管理员用户（需要角色权限）"""
    # 检查用户是否有角色
    if not current_user.role_id:
        raise ForbiddenException(msg="需要管理员权限")
    
    # 可以进一步检查角色代码，例如只有特定角色才能访问
    # 这里暂时只检查是否有角色
    return current_user


# 别名：保持向后兼容
get_current_admin_user = get_current_admin


async def require_platform_admin(
    current_user: AdminUser = Depends(get_current_admin),
) -> AdminUser:
    """
    仅平台超级管理员可访问：admin_users.tenant_id 必须为空（显式平台账号）。

    已绑定租户的「管理员」角色仅能操作本租户数据，不能走平台专属接口。
    """
    if not admin_has_platform_privilege(
        tenant_id=current_user.tenant_id,
        role_id=current_user.role_id,
    ):
        raise ForbiddenException(msg="仅平台管理员可操作")
    return current_user


async def get_current_miniprogram_user(
    authorization: Optional[str] = Header(None, description="Bearer Token"),
    db: AsyncSession = Depends(_get_db),
) -> User:
    """
    获取当前登录的小程序用户

    从 Authorization header 中提取并验证 JWT token
    适用于微信小程序接口
    """
    if not authorization:
        raise UnauthorizedException(msg="未提供认证令牌")

    # 提取 Bearer token
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise UnauthorizedException(msg="无效的认证格式")

    # 解码 token
    payload = decode_token(token, audience="client")
    if not payload:
        raise UnauthorizedException(msg="令牌无效或已过期")

    # 检查 token 是否已被吊销
    jti = payload.get("jti")
    if jti and await is_blacklisted(jti):
        raise UnauthorizedException(msg="令牌已失效，请重新登录")

    # 验证 token 类型（必须是 access_token，不能是 refresh_token）
    token_type = payload.get("type")
    if token_type != "access":
        raise UnauthorizedException(msg="令牌类型错误，请使用访问令牌")

    # 获取用户ID
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException(msg="令牌数据无效")

    # 从数据库获取用户（小程序用户使用 User 表，不是 AdminUser）
    # 使用原始 SQL 查询避免枚举值转换错误
    try:
        result = await db.execute(
            select(User).where(
                User.id == int(user_id),
                User.is_deleted == False
            )
        )
        user = result.scalar_one_or_none()
    except Exception as e:
        # 处理查询异常（兼容旧数据）
        from loguru import logger
        
        logger.error(f"查询用户失败: {str(e)}, user_id={user_id}")
        
        # 尝试修复：使用原始 SQL 更新用户的 level_code 字段为默认值
        try:
            await db.execute(
                update(User)
                .where(User.id == int(user_id))
                .values(level_code="normal")
            )
            await db.commit()
            
            # 重新查询
            result = await db.execute(
                select(User).where(
                    User.id == int(user_id),
                    User.is_deleted == False
                )
            )
            user = result.scalar_one_or_none()
        except Exception as fix_error:
            logger.error(f"修复用户等级失败: {str(fix_error)}")
            raise UnauthorizedException(msg="用户数据异常，请联系管理员")

    if not user:
        raise UnauthorizedException(msg="用户不存在")

    if not user.is_active:
        raise UnauthorizedException(msg="用户已被封禁")

    return user


async def get_current_miniprogram_user_optional(
    authorization: Optional[str] = Header(None, description="Bearer Token"),
    db: AsyncSession = Depends(_get_db),
) -> Optional[User]:
    """
    获取当前登录的小程序用户（可选，支持游客模式）

    从 Authorization header 中提取并验证 JWT token
    如果没有提供 token 或 token 无效，返回 None（游客模式）
    适用于需要支持游客访问的微信小程序接口
    """
    if not authorization:
        return None

    # 提取 Bearer token
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None

    # 解码 token
    payload = decode_token(token)
    if not payload:
        return None

    # 验证 token 类型（必须是 access_token，不能是 refresh_token）
    token_type = payload.get("type")
    if token_type != "access":
        return None

    # 获取用户ID
    user_id = payload.get("sub")
    if not user_id:
        return None

    # 从数据库获取用户（小程序用户使用 User 表，不是 AdminUser）
    result = await db.execute(
        select(User).where(
            User.id == int(user_id),
            User.is_deleted == False
        )
    )
    user = result.scalar_one_or_none()

    if not user:
        return None

    if not user.is_active:
        return None

    return user





