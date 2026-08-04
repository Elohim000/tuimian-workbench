import asyncio
import json
from datetime import datetime

import httpx

from .config import (
    GITHUB_SOURCE_ID,
    GITHUB_SOURCE_NAME,
    GITHUB_SOURCES,
    MAX_NOTICE_SOURCE_BYTES,
    NOTICE_SOURCE_ID,
    NOTICE_SOURCE_NAME,
    NOTICE_SOURCE_URL,
)
from .db import log_sync, upsert_notices
from .parser import merge_notice_sources, parse_notice_markdown, parse_xingke_payload


REQUEST_HEADERS = {
    "Accept": "application/json, text/plain",
    "User-Agent": "TuimianWorkbench/1.3 (public notice sync)",
}
TIMEOUT = httpx.Timeout(60.0, connect=15.0)


async def _download_payload() -> dict:
    async with httpx.AsyncClient(
        headers=REQUEST_HEADERS, timeout=TIMEOUT, follow_redirects=True
    ) as client:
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


async def _download_github_sources(synced_at: str) -> tuple[list[dict], list[str]]:
    notices: list[dict] = []
    errors: list[str] = []

    async def fetch_one(client: httpx.AsyncClient, discipline: str, url: str) -> list[dict]:
        response = await client.get(url, headers={"Accept": "text/plain"})
        response.raise_for_status()
        if len(response.content) > MAX_NOTICE_SOURCE_BYTES:
            raise ValueError("远端通知数据超出安全大小限制")
        return parse_notice_markdown(
            response.text,
            discipline,
            synced_at=synced_at,
            source_provider=GITHUB_SOURCE_ID,
        )

    async with httpx.AsyncClient(
        headers=REQUEST_HEADERS, timeout=TIMEOUT, follow_redirects=True
    ) as client:
        results = await asyncio.gather(
            *(fetch_one(client, discipline, url) for discipline, url in GITHUB_SOURCES.items()),
            return_exceptions=True,
        )
    for discipline, result in zip(GITHUB_SOURCES, results):
        if isinstance(result, Exception):
            errors.append(f"{GITHUB_SOURCE_NAME}/{discipline}: {type(result).__name__}: {result}")
        else:
            notices.extend(result)
    return notices, errors


async def sync_all_sources() -> dict:
    xingke_synced_at = datetime.now().isoformat(timespec="seconds")
    github_synced_at = datetime.now().isoformat(timespec="seconds")
    source_errors: list[str] = []
    notices: list[dict] = []

    xingke_result, github_result = await asyncio.gather(
        _download_payload(),
        _download_github_sources(github_synced_at),
        return_exceptions=True,
    )
    cleanup_providers: set[str] = set()

    if isinstance(xingke_result, Exception):
        source_errors.append(f"{NOTICE_SOURCE_NAME}: {type(xingke_result).__name__}: {xingke_result}")
    else:
        try:
            xingke_notices = parse_xingke_payload(xingke_result, synced_at=xingke_synced_at)
            if xingke_notices:
                notices.extend(xingke_notices)
                cleanup_providers.add(NOTICE_SOURCE_ID)
            else:
                source_errors.append(f"{NOTICE_SOURCE_NAME}: 没有解析到有效通知")
        except Exception as exc:
            source_errors.append(f"{NOTICE_SOURCE_NAME}: {type(exc).__name__}: {exc}")

    if isinstance(github_result, Exception):
        source_errors.append(f"{GITHUB_SOURCE_NAME}: {type(github_result).__name__}: {github_result}")
    else:
        github_notices, github_errors = github_result
        notices.extend(github_notices)
        source_errors.extend(github_errors)
        if github_notices and not github_errors:
            cleanup_providers.add(GITHUB_SOURCE_ID)

    notices = merge_notice_sources(notices)
    if not notices:
        detail = "; ".join(source_errors)[:1000] or "没有解析到有效通知"
        log_sync("failed", "combined", 0, detail)
        raise RuntimeError("同步失败，已继续使用本地通知；请稍后重试")

    count = upsert_notices(notices, cleanup_providers=cleanup_providers)
    source_counts = {discipline: 0 for discipline in ("理工类", "经管类", "文法类", "医农类")}
    provider_counts = {NOTICE_SOURCE_ID: 0, GITHUB_SOURCE_ID: 0}
    for notice in notices:
        source_counts[notice["discipline"]] += 1
        provider_counts.setdefault(notice["source_provider"], 0)
        provider_counts[notice["source_provider"]] += 1

    message = (
        f"已合并{NOTICE_SOURCE_NAME} {provider_counts.get(NOTICE_SOURCE_ID, 0)} 条、"
        f"GitHub 原始仓库 {provider_counts.get(GITHUB_SOURCE_ID, 0)} 条，去重后共 {count} 条公开通知"
    )
    if source_errors:
        message += "；部分来源同步失败，已保留其本地缓存"
    log_sync("success", "combined", count, message)
    return {
        "status": "success",
        "source": "combined",
        "source_name": "星刻保研网 + GitHub 原始仓库",
        "item_count": count,
        "source_counts": source_counts,
        "provider_counts": provider_counts,
        "partial": bool(source_errors),
        "message": message,
    }
