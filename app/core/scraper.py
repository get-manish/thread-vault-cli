"""app/core/scraper.py — Inbox + thread scraper. Pure async, queue-aware."""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Callable

from app.config.settings import BASE_URL
from app.core.cache import load_inbox_cache, save_inbox_cache
from app.core.http import IGHttpClient
from app.models.schemas import FilterSet, ScrapeProgress, ThreadEntry

log = logging.getLogger(__name__)

_INBOX_URL  = f"{BASE_URL}/api/v1/direct_v2/inbox/?limit=20"


async def fetch_inbox(
    client     : IGHttpClient,
    progress_cb: Callable[[int, int], None] | None = None,
) -> list[ThreadEntry]:
    """Paginate through inbox and return a deduplicated ordered list of ThreadEntry."""
    from app.core.db import upsert_thread

    threads: list[ThreadEntry] = []
    seen   : set[str]          = set()
    cursor : str | None        = None
    page                       = 1

    while True:
        url  = _INBOX_URL + (f"&cursor={cursor}" if cursor else "")
        data = await client.get(url)

        if data.get("_rate_limited"):
            log.warning("Inbox fetch rate-limited on page %d", page)
            await asyncio.sleep(60)
            continue

        raw_threads = data.get("inbox", {}).get("threads", [])

        for t in raw_threads:
            tid = t.get("thread_id", "")
            if not tid:
                continue
            if tid in seen:
                log.debug("Duplicate thread_id in inbox API response: %s", tid)
                continue
            seen.add(tid)
            entry = ThreadEntry.from_api(t)
            threads.append(entry)
            # Persist to threads table for stable ID↔name mapping
            upsert_thread(entry)

        cursor = data.get("inbox", {}).get("oldest_cursor")
        if progress_cb:
            progress_cb(len(threads), page)
        if not cursor or cursor == "0" or not raw_threads:
            break
        page += 1
        await asyncio.sleep(1.0)

    return threads


async def get_inbox(
    client       : IGHttpClient,
    force_refresh: bool = False,
    progress_cb  : Callable[[int, int], None] | None = None,
) -> list[ThreadEntry]:
    """Load threads from cache or fetch fresh. Always returns ThreadEntry list."""
    from app.core.db import get_all_threads

    if not force_refresh:
        cached = load_inbox_cache()
        if cached:
            return [ThreadEntry.from_dict(t) for t in cached]
        
        # Fallback 1: cache file missing/empty, load from SQLite if available
        db_threads = get_all_threads()
        if db_threads:
            save_inbox_cache([t.to_dict() for t in db_threads])
            return db_threads

    # Fetch fresh from Instagram
    try:
        threads = await fetch_inbox(client, progress_cb)
        if threads:
            save_inbox_cache([t.to_dict() for t in threads])
            return threads
    except Exception as exc:
        log.exception("Failed to fetch fresh inbox")

    # Fallback 2: fetch failed or returned empty, return SQLite threads as last resort
    db_threads = get_all_threads()
    if db_threads:
        return db_threads

    return []


# scrape_worker lives in pipeline.py — import it from there for the TUI.
# scraper.py keeps only inbox-related helpers so responsibilities are clean.
