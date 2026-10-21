"""
PC 扫码登录 scene 存储

优先写入 Redis；本机未启动 Redis 时回退到进程内存，避免二维码刚生成就被判定过期。
内存兜底仅对单进程有效（本地 uvicorn --reload 可用），生产环境仍应使用 Redis。
"""
import time
from typing import Dict, Optional, Tuple

from loguru import logger

from db.redis import RedisCache

# 二维码有效期（秒）：扫码后还需打开小程序、同意协议、授权手机号，5 分钟偏紧
QRCODE_SCENE_TTL_SECONDS = 600

_SCENE_KEY_PREFIX = "mp:login:scene:"
# key -> (value, expire_at_monotonic)
_MEMORY_STORE: Dict[str, Tuple[str, float]] = {}
_LOGGED_MEMORY_FALLBACK = False


def _scene_key(scene: str) -> str:
    return f"{_SCENE_KEY_PREFIX}{scene}"


def _cleanup_memory(now: float) -> None:
    """清理已过期的内存 scene，避免开发环境泄漏"""
    expired_keys = [key for key, (_, expire_at) in _MEMORY_STORE.items() if expire_at <= now]
    for key in expired_keys:
        _MEMORY_STORE.pop(key, None)


def _memory_set(key: str, value: str, expire: int, log_fallback: bool = False) -> None:
    global _LOGGED_MEMORY_FALLBACK
    now = time.monotonic()
    _cleanup_memory(now)
    _MEMORY_STORE[key] = (value, now + expire)
    if log_fallback and not _LOGGED_MEMORY_FALLBACK:
        _LOGGED_MEMORY_FALLBACK = True
        logger.warning(
            "Redis 不可用，扫码登录 scene 已写入进程内存。"
            "本地可继续扫码；生产环境请启动 Redis，否则多进程无法共享登录状态。"
        )


def _memory_get(key: str) -> Optional[str]:
    item = _MEMORY_STORE.get(key)
    if not item:
        return None
    value, expire_at = item
    if expire_at <= time.monotonic():
        _MEMORY_STORE.pop(key, None)
        return None
    return value


async def set_scene_data(
    scene: str,
    data_str: str,
    expire: int = QRCODE_SCENE_TTL_SECONDS,
) -> bool:
    """写入扫码 scene。Redis 失败时回退内存，保证本地扫码可用。"""
    key = _scene_key(scene)
    saved = await RedisCache.set(key, data_str, expire=expire)
    # 无论 Redis 是否成功都写入内存，避免本进程内 GET 超时被误判过期
    _memory_set(key, data_str, expire, log_fallback=not saved)
    return True


async def get_scene_data(scene: str) -> Optional[str]:
    """读取扫码 scene：先 Redis，未命中再读内存兜底。"""
    key = _scene_key(scene)
    value = await RedisCache.get(key)
    if value is not None:
        return value
    return _memory_get(key)


async def delete_scene_data(scene: str) -> None:
    """登录成功后删除临时 scene，Redis 与内存都清掉。"""
    key = _scene_key(scene)
    await RedisCache.delete(key)
    _MEMORY_STORE.pop(key, None)
