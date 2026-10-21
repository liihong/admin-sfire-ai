"""本机 /c_hello 探活应在最外层被丢弃，不得进入后续应用逻辑。"""
import asyncio

from middleware.probe_drop import DropLocalProbeMiddleware


def _http_scope(path: str) -> dict:
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"asker=backuper",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("127.0.0.1", 8000),
    }


async def _empty_receive() -> dict:
    return {"type": "http.disconnect"}


def test_c_hello_probe_is_dropped_without_calling_app():
    """/c_hello 必须直接 404，且不得进入后续中间件。"""
    inner_called = {"value": False}

    async def inner(scope, receive, send):
        inner_called["value"] = True
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    app = DropLocalProbeMiddleware(inner)
    messages = []

    async def send(message):
        messages.append(message)

    asyncio.run(app(_http_scope("/c_hello"), _empty_receive, send))

    assert inner_called["value"] is False
    assert messages[0]["type"] == "http.response.start"
    assert messages[0]["status"] == 404
    assert messages[1]["body"] == b""


def test_normal_path_still_reaches_app():
    """其它路径必须原样放行。"""
    inner_called = {"value": False}

    async def inner(scope, receive, send):
        inner_called["value"] = True
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    app = DropLocalProbeMiddleware(inner)
    messages = []

    async def send(message):
        messages.append(message)

    asyncio.run(app(_http_scope("/health"), _empty_receive, send))

    assert inner_called["value"] is True
    assert messages[0]["status"] == 200
    assert messages[1]["body"] == b"ok"
