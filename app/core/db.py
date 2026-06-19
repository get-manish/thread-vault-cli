"""app/core/db.py — SQLite database interface. WAL mode, thread-safe."""
from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path
from app.config.settings import DATA_DIR

log = logging.getLogger(__name__)
DB_PATH = DATA_DIR / "vault.db"


def get_db_conn() -> sqlite3.Connection:
    """Get a connection with WAL mode and busy-timeout."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize schema + indexes. Idempotent."""
    with get_db_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS threads (
                thread_id        TEXT PRIMARY KEY,
                thread_title     TEXT NOT NULL,
                users            TEXT DEFAULT '[]',
                last_activity_at INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS scraped_messages (
                seq        INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id  TEXT NOT NULL,
                message_id TEXT NOT NULL,
                item_type  TEXT NOT NULL,
                payload    TEXT,
                is_deleted INTEGER DEFAULT 0,
                UNIQUE(thread_id, message_id)
            );

            CREATE TABLE IF NOT EXISTS scrape_progress (
                thread_id TEXT PRIMARY KEY,
                cursor    TEXT,
                finished  INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS unsend_progress (
                thread_id    TEXT PRIMARY KEY,
                cooldown_idx INTEGER DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_msg_thread_seq
                ON scraped_messages (thread_id, seq);

            CREATE INDEX IF NOT EXISTS idx_msg_thread_deleted
                ON scraped_messages (thread_id, is_deleted);

            CREATE INDEX IF NOT EXISTS idx_msg_thread_type
                ON scraped_messages (thread_id, item_type);
        """)


# ── Thread repository ──────────────────────────────────────────────────────────

def upsert_thread(entry: "ThreadEntry") -> None:  # noqa: F821
    """Insert or update a thread. Keyed on thread_id only — never mutates by title."""
    with get_db_conn() as conn:
        conn.execute(
            """INSERT INTO threads (thread_id, thread_title, users, last_activity_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(thread_id) DO UPDATE SET
                 thread_title     = excluded.thread_title,
                 users            = excluded.users,
                 last_activity_at = excluded.last_activity_at
            """,
            (entry.thread_id, entry.thread_title,
             json.dumps(entry.users), entry.last_activity_at)
        )


def get_all_threads() -> list["ThreadEntry"]:  # noqa: F821
    """Return all persisted threads ordered by last_activity_at DESC."""
    from app.models.schemas import ThreadEntry
    with get_db_conn() as conn:
        cur = conn.execute(
            "SELECT thread_id, thread_title, users, last_activity_at "
            "FROM threads ORDER BY last_activity_at DESC"
        )
        rows = cur.fetchall()
    result = []
    seen: set[str] = set()
    for row in rows:
        tid = row["thread_id"]
        if tid in seen:
            log.warning("Duplicate thread_id in DB: %s — skipping", tid)
            continue
        seen.add(tid)
        result.append(ThreadEntry(
            thread_id       =tid,
            thread_title    =row["thread_title"],
            users           =json.loads(row["users"] or "[]"),
            last_activity_at=row["last_activity_at"],
        ))
    return result


# ── Message repository ─────────────────────────────────────────────────────────

def insert_message(
    thread_id : str,
    message_id: str,
    item_type : str,
    payload   : dict,
) -> bool:
    """Insert a message, ignoring duplicates. Returns True if new."""
    with get_db_conn() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO scraped_messages "
            "(thread_id, message_id, item_type, payload) VALUES (?, ?, ?, ?)",
            (thread_id, message_id, item_type, json.dumps(payload))
        )
        return cur.rowcount > 0


def get_messages(thread_id: str, type_filter: str | None = None) -> list[dict]:
    """Return scraped messages, optionally filtered by item_type."""
    with get_db_conn() as conn:
        if type_filter:
            cur = conn.execute(
                "SELECT message_id as id, item_type as type, is_deleted "
                "FROM scraped_messages WHERE thread_id=? AND item_type=? ORDER BY seq ASC",
                (thread_id, type_filter)
            )
        else:
            cur = conn.execute(
                "SELECT message_id as id, item_type as type, is_deleted "
                "FROM scraped_messages WHERE thread_id=? ORDER BY seq ASC",
                (thread_id,)
            )
        return [dict(row) for row in cur.fetchall()]


def get_messages_by_types(thread_id: str, types: set[str]) -> list[dict]:
    """Return scraped messages whose type is in *types*."""
    if not types:
        return []
    with get_db_conn() as conn:
        placeholders = ",".join("?" * len(types))
        cur = conn.execute(
            f"SELECT message_id as id, item_type as type, is_deleted "
            f"FROM scraped_messages WHERE thread_id=? AND item_type IN ({placeholders}) ORDER BY seq ASC",
            (thread_id, *types)
        )
        return [dict(row) for row in cur.fetchall()]


def get_distinct_types(thread_id: str) -> list[str]:
    """Return the distinct item_types present in this thread's messages."""
    with get_db_conn() as conn:
        cur = conn.execute(
            "SELECT DISTINCT item_type FROM scraped_messages "
            "WHERE thread_id=? ORDER BY item_type ASC",
            (thread_id,)
        )
        return [row[0] for row in cur.fetchall()]


def get_next_undeleted_message(thread_id: str) -> dict | None:
    with get_db_conn() as conn:
        cur = conn.execute(
            "SELECT message_id as id, item_type as type "
            "FROM scraped_messages WHERE thread_id=? AND is_deleted=0 ORDER BY seq ASC LIMIT 1",
            (thread_id,)
        )
        row = cur.fetchone()
        return dict(row) if row else None


def get_next_undeleted_message_in_set(thread_id: str, message_ids: set[str]) -> dict | None:
    if not message_ids:
        return None
    with get_db_conn() as conn:
        placeholders = ",".join("?" * len(message_ids))
        cur = conn.execute(
            f"SELECT message_id as id, item_type as type "
            f"FROM scraped_messages "
            f"WHERE thread_id=? AND is_deleted=0 AND message_id IN ({placeholders}) "
            f"ORDER BY seq ASC LIMIT 1",
            (thread_id, *message_ids)
        )
        row = cur.fetchone()
        return dict(row) if row else None


def mark_message_deleted(thread_id: str, message_id: str) -> None:
    with get_db_conn() as conn:
        conn.execute(
            "UPDATE scraped_messages SET is_deleted=1 WHERE thread_id=? AND message_id=?",
            (thread_id, message_id)
        )


def get_message_counts(thread_id: str) -> tuple[int, int, int]:
    """Return (total, deleted, pending)."""
    with get_db_conn() as conn:
        cur = conn.execute(
            "SELECT COUNT(*), SUM(CASE WHEN is_deleted=1 THEN 1 ELSE 0 END) "
            "FROM scraped_messages WHERE thread_id=?",
            (thread_id,)
        )
        row = cur.fetchone()
        total   = row[0] if row else 0
        deleted = row[1] if (row and row[1] is not None) else 0
        return total, deleted, total - deleted


# ── Scrape / Unsend state ──────────────────────────────────────────────────────

def get_scrape_state(thread_id: str) -> dict:
    with get_db_conn() as conn:
        cur = conn.execute(
            "SELECT cursor, finished FROM scrape_progress WHERE thread_id=?",
            (thread_id,)
        )
        row = cur.fetchone()
        if row:
            return {"cursor": row["cursor"], "finished": bool(row["finished"])}
        return {"cursor": None, "finished": False}


def save_scrape_state(thread_id: str, cursor: str | None, finished: bool) -> None:
    with get_db_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO scrape_progress (thread_id, cursor, finished) "
            "VALUES (?, ?, ?)",
            (thread_id, cursor, 1 if finished else 0)
        )


def reset_scrape_state(thread_id: str) -> None:
    """Clear scrape state so the thread will be re-scraped from the beginning."""
    with get_db_conn() as conn:
        conn.execute(
            "DELETE FROM scrape_progress WHERE thread_id=?", (thread_id,)
        )


def get_unsend_state(thread_id: str) -> dict:
    with get_db_conn() as conn:
        cur = conn.execute(
            "SELECT cooldown_idx FROM unsend_progress WHERE thread_id=?",
            (thread_id,)
        )
        row = cur.fetchone()
        return {"cooldown_idx": row["cooldown_idx"]} if row else {"cooldown_idx": 0}


def save_unsend_state(thread_id: str, cooldown_idx: int) -> None:
    with get_db_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO unsend_progress (thread_id, cooldown_idx) VALUES (?, ?)",
            (thread_id, cooldown_idx)
        )


def clear_all_scraped_data() -> None:
    """Clear all scraped messages, scrape progress, and unsend progress from SQLite."""
    with get_db_conn() as conn:
        conn.execute("DELETE FROM scraped_messages;")
        conn.execute("DELETE FROM scrape_progress;")
        conn.execute("DELETE FROM unsend_progress;")


def clear_thread_directory() -> None:
    """Clear all thread metadata directory entries from SQLite."""
    with get_db_conn() as conn:
        conn.execute("DELETE FROM threads;")
