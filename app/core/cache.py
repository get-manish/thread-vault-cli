"""app/core/cache.py — Atomic file I/O."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import orjson

from app.config.settings import (
    CACHE_DIR, DATA_DIR, INBOX_CACHE, SESSION_FILE
)


def ensure_dirs() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def thread_data_dir(thread_id: str) -> Path:
    d = DATA_DIR / f"{thread_id}_saved"
    d.mkdir(parents=True, exist_ok=True)
    return d


def safe_read(path: Path, fallback: Any = None) -> Any:
    if not path.exists():
        return fallback
    try:
        return orjson.loads(path.read_bytes())
    except Exception:
        return fallback


def atomic_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        tmp.write_bytes(orjson.dumps(data, option=orjson.OPT_INDENT_2))
        tmp.replace(path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as f:
        f.write(orjson.dumps(record) + b"\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out: list[dict] = []
    for line in path.read_bytes().split(b"\n"):
        line = line.strip()
        if line:
            try:
                out.append(orjson.loads(line))
            except Exception:
                pass
    return out


def load_session_raw() -> dict | None:
    return safe_read(SESSION_FILE)


def save_session_raw(data: dict) -> None:
    ensure_dirs()
    atomic_write(SESSION_FILE, data)


def clear_session() -> None:
    SESSION_FILE.unlink(missing_ok=True)


def load_inbox_cache() -> list[dict] | None:
    return safe_read(INBOX_CACHE)


def save_inbox_cache(threads: list[dict]) -> None:
    ensure_dirs()
    atomic_write(INBOX_CACHE, threads)


def clear_inbox_cache() -> None:
    """Delete the cached inbox_cache.json file if it exists."""
    INBOX_CACHE.unlink(missing_ok=True)
