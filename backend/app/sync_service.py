import asyncio

import httpx

from .config import SOURCES
from .db import log_sync, upsert_notices
from .parser import parse_notice_markdown


async def _fetch_source(client: httpx.AsyncClient, discipline: str, url: str) -> tuple[str, list[dict], str | None]:
    try:
        response = await client.get(url)
        response.raise_for_status()
        return discipline, parse_notice_markdown(response.text, discipline), None
    except Exception as exc:  # 网络层必须允许部分失败
        return discipline, [], str(exc)


async def sync_all_sources() -> dict:
    headers = {"User-Agent": "BaoyanAssistant/1.0 (+local course demo)"}
    timeout = httpx.Timeout(20.0, connect=10.0)
    async with httpx.AsyncClient(headers=headers, timeout=timeout, follow_redirects=True) as client:
        results = await asyncio.gather(
            *[_fetch_source(client, discipline, url) for discipline, url in SOURCES.items()]
        )

    all_notices: list[dict] = []
    errors: list[str] = []
    source_counts: dict[str, int] = {}
    for discipline, notices, error in results:
        source_counts[discipline] = len(notices)
        all_notices.extend(notices)
        if error:
            errors.append(f"{discipline}: {error}")

    if not all_notices:
        message = "；".join(errors) or "没有解析到有效通知"
        log_sync("failed", "github", 0, message[:1000])
        raise RuntimeError("同步失败，正在继续使用本地缓存")

    count = upsert_notices(all_notices)
    status = "partial" if errors else "success"
    message = "；".join(errors)[:1000] if errors else "四个学科数据源同步成功"
    log_sync(status, "github", count, message)
    return {"status": status, "item_count": count, "source_counts": source_counts, "message": message}

