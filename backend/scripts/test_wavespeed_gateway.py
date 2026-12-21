"""
WaveSpeed 网关连通性自检（与 stream_chat 同源地址与请求头）

推荐（Windows，避免 PATH 里 Inkscape 的 python 无 httpx）:
  cd backend
  .\\scripts\\test_wavespeed_gateway.ps1
  .\\scripts\\test_wavespeed_gateway.ps1 -Stream

或显式指定 Python 3.12:
  cd backend
  $env:PYTHONPATH = "."
  py -3.12 scripts/test_wavespeed_gateway.py --stream
"""
from __future__ import annotations

import argparse
import sys
import time

try:
    import httpx
    import pymysql
except ModuleNotFoundError as e:
    print(
        "缺少依赖模块（常见原因：用了 PATH 里 Inkscape 的 python，而不是装了 requirements 的 Python 3.12）。\n"
        "请改用: py -3.12 scripts/test_wavespeed_gateway.py\n"
        "或: .\\scripts\\test_wavespeed_gateway.ps1\n"
        f"原始错误: {e}",
        file=sys.stderr,
    )
    raise SystemExit(1) from e

from core.config import settings

DEFAULT_MODEL_PK = 4  # anthropic/claude-sonnet-4.6


def _load_model(pk: int) -> tuple[str, str, str]:
    conn = pymysql.connect(
        host=settings.MYSQL_HOST,
        port=settings.MYSQL_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        database=settings.MYSQL_DATABASE,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT model_id, base_url, api_key FROM llm_models WHERE id=%s",
                (pk,),
            )
            row = cur.fetchone()
            if not row:
                raise SystemExit(f"llm_models 中未找到 id={pk}")
            model_id, base_url, api_key = row
            if not api_key:
                raise SystemExit(f"模型 id={pk} 未配置 api_key")
            base = (base_url or "").rstrip("/")
            if "/chat/completions" in base:
                base = base.split("/chat/completions")[0].rstrip("/")
            url = f"{base}/chat/completions"
            return model_id, url, api_key
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", type=int, default=DEFAULT_MODEL_PK)
    parser.add_argument("--stream", action="store_true", help="与线上一致使用 stream=true")
    args = parser.parse_args()

    if not settings.GATEWAY_KEY:
        print("WARN: backend/.env 中 GATEWAY_KEY 为空，网关可能返回 403")

    model_id, api_url, api_key = _load_model(args.model_id)
    body = {
        "model": model_id,
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 16,
        "stream": args.stream,
        "include_reasoning": False,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept-Encoding": "gzip, deflate",
        "X-My-Gate-Key": settings.GATEWAY_KEY,
    }

    print(f"GATEWAY_KEY: {'已配置 (' + str(len(settings.GATEWAY_KEY)) + ' 字符)' if settings.GATEWAY_KEY else '未配置'}")
    print(f"模型: id={args.model_id} model_id={model_id}")
    print(f"URL: {api_url}")
    print(f"api_key: 已加载 (前缀 {api_key[:12]}…)")

    t0 = time.perf_counter()
    timeout = httpx.Timeout(30.0, connect=10.0)
    try:
        with httpx.Client(
            http2=True,
            timeout=timeout,
            verify=False,
            trust_env=False,
        ) as client:
            if args.stream:
                with client.stream(
                    "POST", api_url, headers=headers, json=body
                ) as resp:
                    elapsed = time.perf_counter() - t0
                    print(f"连接+首包: {elapsed:.2f}s  HTTP {resp.status_code}")
                    if resp.status_code != 200:
                        print(resp.read().decode("utf-8", errors="replace")[:800])
                        sys.exit(1)
                    n = 0
                    for chunk in resp.iter_text():
                        if chunk:
                            n += 1
                            if n <= 3:
                                print(f"  chunk#{n}: {chunk[:120].replace(chr(10), ' ')}")
                    print("SSE 流读取正常，结束。")
            else:
                resp = client.post(api_url, headers=headers, json=body)
                elapsed = time.perf_counter() - t0
                print(f"耗时: {elapsed:.2f}s  HTTP {resp.status_code}")
                print(resp.text[:800])
                if resp.status_code != 200:
                    sys.exit(1)
    except httpx.ConnectTimeout:
        print("失败: ConnectTimeout（10s 内无法建立连接，与线上一致）")
        sys.exit(2)
    except httpx.ConnectError as e:
        print(f"失败: ConnectError — {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()