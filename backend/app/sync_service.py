import json

import httpx

from .config import (
    MAX_NOTICE_SOURCE_BYTES,
    NOTICE_SOURCE_ID,
    NOTICE_SOURCE_NAME,
    NOTICE_SOURCE_URL,
)
from .db import log_sync, upsert_notices
from .parser import parse_xingke_payload


async def _download_payload() -> dict:
    headers = {
        "Accept": "application/json",
        "User-Agent": "TuimianWorkbench/1.3 (public notice sync)",
    }
    timeout = httpx.Timeout(60.0, connect=15.0)
    async with httpx.AsyncClient(headers=headers, timeout=timeout, follow_redirects=True) as client:
        async with client.stream("GET", NOTICE_SOURCE_URL) as response:
            response.raise_for_status()
            content_length = int(response.headers.get("content-length", 0) or 0)
            if content_length > MAX_NOTICE_SOURCE_BYTES:
                raise ValueError("远端通知数据超出安全大小限制")
            chunks: list[bytes] = []
            received = 0
            async for chunk in response.aiter_bytes():
                received += len(chunk)
                if received > MAX_NOTICE_SOURCE_BYTES:
                    raise ValueError("远端通知数据超出安全大小限制")
                chunks.append(chunk)
    return json.loads(b"".join(chunks).decode("utf-8-sig"))


async def sync_all_sources() -> dict:
    try:
        payload = await _download_payload()
        notices = parse_xingke_payload(payload)
        if not notices:
            raise ValueError("没有解析到有效通知")
    except Exception as exc:
        detail = f"{type(exc).__name__}: {exc}"[:1000]
        log_sync("failed", NOTICE_SOURCE_ID, 0, detail)
        raise RuntimeError("同步失败，已继续使用本地通知；请稍后重试") from exc

    count = upsert_notices(notices)
    source_counts = {discipline: 0 for discipline in ("理工类", "经管类", "文法类", "医农类")}
    for notice in notices:
        source_counts[notice["discipline"]] += 1
    message = f"已从{NOTICE_SOURCE_NAME}整理 {count} 条公开通知"
    log_sync("success", NOTICE_SOURCE_ID, count, message)
    return {
        "status": "success",
        "source": NOTICE_SOURCE_ID,
        "source_name": NOTICE_SOURCE_NAME,
        "item_count": count,
        "source_counts": source_counts,
        "message": message,
    }

