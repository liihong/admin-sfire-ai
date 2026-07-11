"""
URL 安全校验 — 防止 SSRF 攻击
"""
import ipaddress
from urllib.parse import urlparse


_PRIVATE_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # link-local / AWS IMDSv1
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
]


def validate_external_url(url: str) -> str:
    """
    校验 URL 是否为合法的外部地址。

    - 仅允许 http/https scheme
    - 禁止指向私有 IP 段（防 SSRF）
    - 域名形式的 host 允许通过（DNS 解析阶段的 SSRF 不在此防护范围）

    Returns:
        原始 url（通过校验）

    Raises:
        ValueError: 不合法的 URL
    """
    if not url or not url.strip():
        raise ValueError("URL 不能为空")

    parsed = urlparse(url.strip())

    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"不允许的 URL scheme: {parsed.scheme!r}，仅支持 http/https")

    host = parsed.hostname
    if not host:
        raise ValueError("URL 缺少有效的 host")

    try:
        addr = ipaddress.ip_address(host)
        for net in _PRIVATE_RANGES:
            if addr in net:
                raise ValueError(f"不允许访问内网/私有地址: {host}")
    except ValueError as exc:
        # 只重新抛出我们自己的错误；ip_address() 解析失败说明是域名，放行
        if "不允许" in str(exc):
            raise

    return url
