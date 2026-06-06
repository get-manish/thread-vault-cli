"""app/tui/helpers.py — UI utility functions shared across all screens."""
from __future__ import annotations

import time
from pathlib import Path

_LOGO_PATH = Path(__file__).parent.parent.parent / "assets" / "logo.txt"


def logo() -> str:
    """Load ASCII logo from assets/logo.txt, or return a compact fallback."""
    try:
        return _LOGO_PATH.read_text("utf-8")
    except Exception:
        return (
            "████████╗██╗  ██╗██████╗ ███████╗\n"
            "   ██║   ██║  ██║██╔══██╗██╔════╝\n"
            "   ██║   ███████║██████╔╝█████╗  \n"
            "   ██║   ██╔══██║██╔══██╗██╔══╝  \n"
            "   ██║   ██║  ██║██║  ██║███████╗\n"
            "   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝\n"
            "██╗   ██╗ █████╗ ██╗   ██╗██╗  ████████╗\n"
            "██║   ██║██╔══██╗██║   ██║██║  ╚══██╔══╝\n"
            "██║   ██║███████║██║   ██║██║     ██║   \n"
            "╚██╗ ██╔╝██╔══██║██║   ██║██║     ██║   \n"
            " ╚████╔╝ ██║  ██║╚██████╔╝███████╗██║   \n"
            "  ╚═══╝  ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  "
        )


def now() -> str:
    return time.strftime("%H:%M:%S")


def datetime_str() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def humanize_ts(epoch: int) -> str:
    """Convert a Unix epoch to a compact human-readable string."""
    if not epoch:
        return "—"
    today = time.strftime("%Y-%m-%d")
    day   = time.strftime("%Y-%m-%d", time.localtime(epoch))
    if day == today:
        return time.strftime("%H:%M", time.localtime(epoch))
    return time.strftime("%m/%d %H:%M", time.localtime(epoch))


def trunc(s: str, n: int) -> str:
    """Truncate *s* to at most *n* chars, appending '…' if clipped."""
    if not s:
        return ""
    return s if len(s) <= n else s[: n - 1] + "…"


def ltr(s: str) -> str:
    """Wrap *s* in Left-to-Right Isolation (LRI) markers to strictly isolate bi-directional text cells."""
    return f"\u2066{s}\u2069"


def db_size() -> str:
    """Return a human-readable size string for vault.db, or '—' if absent."""
    from app.config.settings import DATA_DIR
    db = DATA_DIR / "vault.db"
    if not db.exists():
        return "—"
    sz = db.stat().st_size
    if sz < 1024:
        return f"{sz} B"
    if sz < 1024 ** 2:
        return f"{sz // 1024} KB"
    return f"{sz / 1024 / 1024:.1f} MB"
