"""扫码登录 scene 存储：Redis 不可用时回退内存。"""
import asyncio
import json

from utils.qrcode_scene_store import (
    _MEMORY_STORE,
    get_scene_data,
    set_scene_data,
)


def test_scene_store_memory_fallback_when_redis_unavailable():
    """Redis 未连接时，scene 应能写入并读回 waiting 状态。"""

    async def _run() -> None:
        _MEMORY_STORE.clear()
        scene = "testScene01"
        payload = json.dumps({"status": "waiting"})

        saved = await set_scene_data(scene, payload, expire=30)
        assert saved is True

        loaded = await get_scene_data(scene)
        assert loaded is not None
        assert json.loads(loaded)["status"] == "waiting"

        _MEMORY_STORE.clear()

    asyncio.run(_run())
