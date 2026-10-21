"""丢弃本机打印组件对 /c_hello 的探活，避免进入路由和异常日志。"""
import logging
from typing import Any, Awaitable, Callable

Scope = dict[str, Any]
Receive = Callable[[], Awaitable[dict[str, Any]]]
Send = Callable[[dict[str, Any]], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]

# C-Lodop 等本机打印组件会定时 GET /c_hello?asker=backuper
DROPPED_PROBE_PATHS = frozenset({"/c_hello"})


class _SkipDroppedProbeAccessLog(logging.Filter):
    """过滤 uvicorn 访问日志里的探活请求，避免刷屏。"""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        return "/c_hello" not in message


def install_dropped_probe_access_log_filter() -> None:
    """给 uvicorn.access 安装一次过滤器。"""
    access_logger = logging.getLogger("uvicorn.access")
    if any(isinstance(item, _SkipDroppedProbeAccessLog) for item in access_logger.filters):
        return
    access_logger.addFilter(_SkipDroppedProbeAccessLog())


class DropLocalProbeMiddleware:
    """
    最外层直接丢弃无业务意义的本机探活。

    C-Lodop 打印服务常占用 8000 端口，其看门狗会请求 /c_hello。
    该路径不属于本 API，走完整 404 处理会反复打 WARNING 并序列化 JSON。
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        install_dropped_probe_access_log_filter()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope.get("path") in DROPPED_PROBE_PATHS:
            # 立刻返回空 404，不进入限流、路由、异常处理和业务日志
            await send({
                "type": "http.response.start",
                "status": 404,
                "headers": [
                    (b"content-length", b"0"),
                    (b"connection", b"close"),
                ],
            })
            await send({
                "type": "http.response.body",
                "body": b"",
                "more_body": False,
            })
            return
        await self.app(scope, receive, send)
