"""app/core/pipeline.py — Async queue-based pipeline: RateLimitManager + workers.

Architecture:
  Scraper Worker  ──→  asyncio.Queue  ──→  Unsender Worker
        │                                         │
        └──────────────── SQLite ─────────────────┘
                     (archival + resume)

Both workers run as asyncio tasks inside Textual's event loop via @work.
No new_event_loop() is ever created — everything is truly async.
"""
from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import Callable

from app.config.settings import BASE_URL
from app.models.schemas import FilterSet, ScrapeProgress, UnsendProgress

log = logging.getLogger(__name__)

# ── Rate-limit backoff schedule ────────────────────────────────────────────────
_BACKOFF_S: list[int] = [30, 60, 120, 300, 600]


class RateLimitManager:
    """Centralised exponential backoff with jitter and per-second UI callbacks."""

    def jittered_wait(self, idx: int) -> float:
        base = _BACKOFF_S[min(idx, len(_BACKOFF_S) - 1)]
        return base * random.uniform(0.8, 1.2)

    async def wait(
        self,
        idx      : int,
        tick_cb  : Callable[[int, int], None] | None = None,
        stop_flag: Callable[[], bool]         | None = None,
    ) -> int:
        """
        Wait with jitter. Calls tick_cb(remaining_secs, idx) every second.
        Returns the next cooldown index.
        """
        wait_s = int(self.jittered_wait(idx))
        log.info("Rate limit hit — waiting %ds (cooldown #%d)", wait_s, idx)
        for remaining in range(wait_s, 0, -1):
            if stop_flag and stop_flag():
                break
            if tick_cb:
                tick_cb(remaining, idx)
            await asyncio.sleep(1.0)
        return min(idx + 1, len(_BACKOFF_S) - 1)


# ── Scraper worker ─────────────────────────────────────────────────────────────

_THREAD_URL = f"{BASE_URL}/api/v1/direct_v2/threads/{{tid}}/"


class ScrapedMessageItem(dict):
    """Wrapper around message dictionary to provide sent_by_current_user property."""
    @property
    def sent_by_current_user(self) -> bool:
        return bool(self.get("is_sent_by_viewer"))


def strip_text_and_captions(d: dict | list | str | int | float | bool | None) -> None:
    """Recursively strip 'text', 'caption', and 'caption_text' keys from dictionary payloads."""
    if isinstance(d, dict):
        for key in ["text", "caption", "caption_text"]:
            if key in d:
                del d[key]
        for v in d.values():
            strip_text_and_captions(v)
    elif isinstance(d, list):
        for item in d:
            strip_text_and_captions(item)


async def scrape_worker(
    client      : "IGHttpClient",  # noqa: F821
    thread_id   : str,
    queue       : asyncio.Queue,
    filters     : FilterSet,
    progress_cb : Callable[[ScrapeProgress], None] | None,
    stop_flag   : Callable[[], bool] | None,
    resume_cursor: str | None = None,
) -> ScrapeProgress:
    """
    Fetches all pages of a thread, writes to SQLite (archival), and pushes
    filtered items into *queue* for the unsend worker to consume in parallel.
    """
    from app.core.db import (
        get_scrape_state, save_scrape_state, insert_message,
    )

    state     = get_scrape_state(thread_id)
    cursor    = resume_cursor or state.get("cursor")
    if state.get("finished") and not resume_cursor:
        # Already done — push sentinel and return
        prog          = ScrapeProgress(thread_id=thread_id, finished=True)
        await queue.put(None)  # sentinel
        if progress_cb:
            progress_cb(prog)
        return prog

    prog       = ScrapeProgress(thread_id=thread_id, cursor=cursor)
    t_start    = time.monotonic()
    rl_manager = RateLimitManager()
    rl_idx     = 0

    def _emit() -> None:
        elapsed = time.monotonic() - t_start
        prog.speed = prog.written / elapsed if elapsed > 0 else 0.0
        if progress_cb:
            progress_cb(prog)

    try:
        while True:
            if stop_flag and stop_flag():
                break

            url  = _THREAD_URL.format(tid=thread_id)
            url += f"?cursor={cursor}" if cursor else ""
            data = await client.get(url)

            # Rate-limited?
            if data.get("_rate_limited"):
                rl_idx = await rl_manager.wait(rl_idx, stop_flag=stop_flag)
                continue

            # Bad response / session expired
            if data.get("status") == "fail" or "thread" not in data:
                prog.error = data.get("message", "API error")
                break

            items = data["thread"].get("items", [])
            if not items:
                break

            for item in items:
                if stop_flag and stop_flag():
                    break

                item_wrapped = ScrapedMessageItem(item)

                if not item_wrapped.sent_by_current_user:
                    continue

                itype   = item_wrapped.get("item_type", "unknown")
                item_id = item_wrapped.get("item_id", "")
                if not item_id:
                    continue

                # Apply mode-specific filtering
                if not filters.is_enabled(itype):
                    continue

                # Prepare the payload
                payload = dict(item_wrapped)
                if filters.mode == "A":
                    strip_text_and_captions(payload)

                # Archival write to SQLite
                inserted = insert_message(
                    thread_id =thread_id,
                    message_id=item_id,
                    item_type =itype,
                    payload   =payload,
                )
                if inserted:
                    prog.written += 1

                # Push to pipeline queue
                await queue.put({
                    "id"     : item_id,
                    "type"   : itype,
                    "payload": payload,
                })
                prog.queued += 1

            oldest = data["thread"].get("oldest_cursor")
            cursor = oldest if (oldest and oldest != "0") else None
            save_scrape_state(thread_id, cursor, finished=False)
            prog.cursor = cursor
            prog.pages += 1
            _emit()

            if not cursor:
                break

            await asyncio.sleep(1.2)

    except asyncio.CancelledError:
        log.info("Scraper cancelled for thread %s", thread_id)
    except Exception as exc:
        log.exception("Scraper error")
        prog.error = str(exc)
        _emit()

    save_scrape_state(thread_id, cursor, finished=True)
    prog.finished = True
    _emit()

    # Push sentinel so unsender knows scraping is done
    await queue.put(None)
    return prog


# ── Unsend worker ──────────────────────────────────────────────────────────────

_DELETE = f"{BASE_URL}/api/v1/direct_v2/threads/{{tid}}/items/{{iid}}/delete/"


async def unsend_worker(
    client      : "IGHttpClient",  # noqa: F821
    thread_id   : str,
    queue       : asyncio.Queue,
    progress_cb : Callable[[UnsendProgress], None] | None,
    stop_flag   : Callable[[], bool] | None,
    message_ids : set[str] | None = None,
) -> UnsendProgress:
    """
    Consumes items from *queue* (produced by scraper_worker) and deletes them.
    Falls back to SQLite for resuming after a restart.

    message_ids: if provided, only those IDs are deleted (selective unsend).
    None = delete everything that comes through.
    """
    from app.core.db import (
        get_unsend_state, save_unsend_state,
        get_next_undeleted_message, get_next_undeleted_message_in_set,
        mark_message_deleted, get_message_counts,
    )

    ustate       = get_unsend_state(thread_id)
    cooldown_idx = ustate.get("cooldown_idx", 0)
    rl_manager   = RateLimitManager()

    prog    = UnsendProgress(thread_id=thread_id)
    t_start = time.monotonic()
    scraper_done = False

    def _emit() -> None:
        elapsed      = (time.monotonic() - t_start) / 60  # minutes
        prog.speed   = prog.deleted / elapsed if elapsed > 0 else 0.0
        if progress_cb:
            progress_cb(prog)

    def _rl_tick(remaining: int, idx: int) -> None:
        prog.rate_limited = True
        prog.wait_secs    = remaining
        prog.cooldown_idx = idx
        _emit()

    def _next_from_db() -> dict | None:
        if message_ids is not None:
            return get_next_undeleted_message_in_set(thread_id, message_ids)
        return get_next_undeleted_message(thread_id)

    try:
        while True:
            if stop_flag and stop_flag():
                break

            # Try to get next item — first from live queue, then from DB
            msg: dict | None = None

            if not scraper_done:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=2.0)
                    if item is None:
                        # Sentinel received — scraper finished
                        scraper_done = True
                    else:
                        mid = item["id"]
                        if message_ids is None or mid in message_ids:
                            msg = {"id": mid, "type": item["type"]}
                except asyncio.TimeoutError:
                    # Queue dry for now — try DB for any already-scraped items
                    msg = _next_from_db()

            else:
                # Scraper done — drain remaining from DB
                msg = _next_from_db()
                if not msg:
                    break  # All done

            if not msg:
                await asyncio.sleep(0.5)
                continue

            prog.current_id = msg["id"]
            total, deleted, pending = get_message_counts(thread_id)
            prog.total     = total
            prog.deleted   = deleted
            prog.remaining = pending
            _emit()

            # Delete loop with rate-limit handling
            while True:
                if stop_flag and stop_flag():
                    prog.finished = True
                    _emit()
                    return prog

                url  = _DELETE.format(tid=thread_id, iid=msg["id"])
                resp = await client.post(url)

                if resp.get("status") == "ok":
                    mark_message_deleted(thread_id, msg["id"])
                    if message_ids is not None:
                        message_ids.discard(msg["id"])
                    cooldown_idx = 0
                    save_unsend_state(thread_id, cooldown_idx)

                    prog.rate_limited = False
                    prog.wait_secs    = 0
                    prog.current_id   = ""

                    total, deleted, pending = get_message_counts(thread_id)
                    prog.total     = total
                    prog.deleted   = deleted
                    prog.remaining = pending
                    _emit()

                    await asyncio.sleep(random.uniform(0.6, 1.2))
                    break

                elif resp.get("_rate_limited") or resp.get("status") == "fail":
                    cooldown_idx = await rl_manager.wait(
                        cooldown_idx, tick_cb=_rl_tick, stop_flag=stop_flag
                    )
                    save_unsend_state(thread_id, cooldown_idx)
                    prog.rate_limited = False
                    prog.wait_secs    = 0
                    _emit()
                else:
                    # Unknown error — skip this message
                    log.warning("Unexpected delete response for %s: %s", msg["id"], resp)
                    break

    except asyncio.CancelledError:
        log.info("Unsender cancelled for thread %s", thread_id)
    except Exception as exc:
        log.exception("Unsender error")
        prog.error = str(exc)
        _emit()

    prog.finished = True
    _emit()
    return prog
