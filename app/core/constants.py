"""
Application-wide constants for Thread Vault CLI.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

APP_NAME: Final[str] = "thread-vault-cli"
APP_VERSION: Final[str] = "0.1.0"

INSTAGRAM_BASE_URL: Final[str] = "https://www.instagram.com"
INSTAGRAM_API_BASE_URL: Final[str] = f"{INSTAGRAM_BASE_URL}/api/v1"

DEFAULT_APP_ID: Final[str] = "936619743392459"

DEFAULT_USER_AGENT: Final[str] = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36"
)

DEFAULT_HTTP_TIMEOUT_SECONDS: Final[float] = 30.0
DEFAULT_PAGE_SIZE: Final[int] = 20

SCRAPER_POLL_INTERVAL_SECONDS: Final[float] = 1.2
UNSENDER_IDLE_WAIT_SECONDS: Final[float] = 3.0
MISSING_QUEUE_WAIT_SECONDS: Final[float] = 2.0

MESSAGE_FILE_NAME: Final[str] = "messages.jsonl"
INBOX_CACHE_FILE_NAME: Final[str] = "inbox_cache.json"
USER_CACHE_FILE_NAME: Final[str] = "user.json"
SCRAPE_STATE_FILE_NAME: Final[str] = "scrape_state.json"
UNSEND_STATE_FILE_NAME: Final[str] = "unsend_state.json"

RATE_LIMIT_COOLDOWNS_MS: Final[tuple[int, ...]] = (
    60_000,
    180_000,
    300_000,
    600_000,
)

SUPPORTED_MEDIA_TYPES: Final[frozenset[str]] = frozenset(
    {
        "media",
        "voice_media",
        "animated_media",
        "clip",
        "media_share",
        "reel_share",
        "link",
        "raven_media",
        "story_share",
        "felix_share",
    }
)

SUPPORTED_ALL_MESSAGE_TYPES: Final[frozenset[str]] = frozenset(
    {
        *SUPPORTED_MEDIA_TYPES,
        "text",
    }
)

LOG_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"

DEFAULT_DATA_DIRECTORY: Final[Path] = Path("data")
DEFAULT_CACHE_DIRECTORY: Final[Path] = Path("cache")
DEFAULT_LOG_DIRECTORY: Final[Path] = Path("logs")

HTTP_HEADER_X_IG_APP_ID: Final[str] = "X-IG-App-ID"
HTTP_HEADER_X_CSRF_TOKEN: Final[str] = "X-CSRFToken"

THREAD_INBOX_ENDPOINT: Final[str] = f"{INSTAGRAM_API_BASE_URL}/direct_v2/inbox/"

THREAD_DETAILS_ENDPOINT_TEMPLATE: Final[str] = (
    f"{INSTAGRAM_API_BASE_URL}/direct_v2/threads/{{thread_id}}/"
)

THREAD_DELETE_ITEM_ENDPOINT_TEMPLATE: Final[str] = (
    f"{INSTAGRAM_API_BASE_URL}/direct_v2/threads/{{{{thread_id}}}}/items/{{{{item_id}}}}/delete/"
)

EXIT_SUCCESS: Final[int] = 0
EXIT_FAILURE: Final[int] = 1
EXIT_INTERRUPTED: Final[int] = 130
