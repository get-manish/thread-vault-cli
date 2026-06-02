"""app/config/settings.py — Central configuration."""
from __future__ import annotations

from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT       = Path(__file__).parent.parent.parent   # project root
ASSETS_DIR = ROOT / "assets"
CACHE_DIR  = ROOT / "cache"
DATA_DIR   = ROOT / "data"

SESSION_FILE  = CACHE_DIR / "session.json"
INBOX_CACHE   = CACHE_DIR / "inbox_cache.json"

LOGO_FILE = ASSETS_DIR / "logo.txt"

# ── Instagram API ─────────────────────────────────────────────────────────────
APP_ID     = "936619743392459"
BASE_URL   = "https://www.instagram.com"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/121.0.0.0 Safari/537.36"
)
LOGIN_URL  = f"{BASE_URL}/accounts/login/"
ME_URL     = f"{BASE_URL}/api/v1/accounts/current_user/?edit=true"

# ── Rate limiting (mirrors Node COOLDOWNS in ms → s) ─────────────────────────
COOLDOWNS_S: list[int] = [60, 180, 300, 600]

# ── Playwright ────────────────────────────────────────────────────────────────
BROWSER_TIMEOUT_S = 300    # 5 min max for user to log in
COOKIE_POLL_MS    = 800    # how often JS checks for session cookie
