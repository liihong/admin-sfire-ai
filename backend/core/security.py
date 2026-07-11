"""
Security utilities - JWT and Password hashing
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Any
from uuid import uuid4

from jose import jwt, JWTError
import bcrypt

from core.config import settings


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    try:
        return bcrypt.checkpw(
            plain_password.encode('utf-8'),
            hashed_password.encode('utf-8')
        )
    except Exception:
        return False


def hash_password(password: str) -> str:
    """对密码进行哈希"""
    # 生成盐并哈希密码
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def get_password_hash(password: str) -> str:
    """获取密码哈希（hash_password 的别名）"""
    return hash_password(password)


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
    client_long_session: bool = False,
    admin_long_session: bool = False
) -> str:
    """
    创建访问令牌
    
    Args:
        data: 要编码到令牌中的数据
        expires_delta: 过期时间增量
        client_long_session: 是否为 PC 客户端长期会话（7天有效期，小程序端不使用）
        admin_long_session: 是否为 Admin 后台长期会话（8小时有效期，可配合 refresh_token 续期）
    
    Returns:
        JWT 令牌字符串
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    elif client_long_session:
        # PC 客户端：7 天有效期，与 refresh_token 一致
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_CLIENT_ACCESS_TOKEN_EXPIRE_DAYS
        )
    elif admin_long_session:
        # Admin 后台：8 小时有效期，离开后回来可通过 refresh_token 续期
        expire = datetime.now(timezone.utc) + timedelta(
            hours=settings.JWT_ADMIN_ACCESS_TOKEN_EXPIRE_HOURS
        )
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode.update({"exp": expire, "type": "access", "jti": str(uuid4())})
    if "aud" not in to_encode:
        to_encode["aud"] = "client"

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    return encoded_jwt


def create_refresh_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
    long_lived: bool = False
) -> str:
    """
    创建刷新令牌
    
    Args:
        data: 要编码到令牌中的数据
        expires_delta: 过期时间增量
        long_lived: 是否为长期有效的token（小程序使用，100年有效期）
    
    Returns:
        JWT 令牌字符串
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    elif long_lived:
        # 小程序长期token：30天有效期
        expire = datetime.now(timezone.utc) + timedelta(days=30)
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        )
    
    to_encode.update({"exp": expire, "type": "refresh", "jti": str(uuid4())})
    if "aud" not in to_encode:
        to_encode["aud"] = "client"

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt


def decode_token(token: str, audience: Optional[str] = None) -> Optional[dict[str, Any]]:
    """
    解码 JWT 令牌

    Args:
        token: JWT 令牌字符串
        audience: 预期受众（"admin" 或 "client"），None 则不校验

    Returns:
        解码后的数据字典，如果无效则返回 None
    """
    try:
        # 必须将 audience 传给 jose，否则 token 含 aud 字段时 jose 会直接抛 JWTError
        options = {}
        if audience is None:
            # 不校验 aud（用于限流中间件、游客模式等不需要区分身份的场景）
            options["verify_aud"] = False

        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            audience=audience,
            options=options,
        )
        return payload
    except JWTError:
        return None



