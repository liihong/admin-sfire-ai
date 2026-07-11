"""
Token 黑名单 — 基于 Redis 实现 JWT 吊销
"""
from loguru import logger


async def add_to_blacklist(jti: str, ttl_seconds: int) -> None:
    """将 jti 加入黑名单，TTL 为 token 剩余有效期"""
    if ttl_seconds <= 0:
        return
    try:
        from db.redis import redis_client
        if redis_client:
            await redis_client.set(f"blacklist:jti:{jti}", "1", ex=ttl_seconds)
    except Exception as e:
        logger.error(f"写入 token 黑名单失败: {e}")


async def is_blacklisted(jti: str) -> bool:
    """检查 jti 是否在黑名单中"""
    try:
        from db.redis import redis_client
        if not redis_client:
            return False
        result = await redis_client.exists(f"blacklist:jti:{jti}")
        return bool(result)
    except Exception as e:
        logger.error(f"查询 token 黑名单失败: {e}")
        return False
