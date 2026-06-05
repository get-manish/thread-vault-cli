"""app/models/schemas.py — Typed data schemas."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from pydantic import BaseModel


# ── Instagram message types ────────────────────────────────────────────────────
MEDIA_TYPES: list[str] = [
    "media", "voice_media", "animated_media", "clip",
    "media_share", "reel_share", "link", "raven_media",
    "story_share", "felix_share", "placeholder",
]
ALL_TYPES: list[str] = MEDIA_TYPES + ["text"]

# Human-readable labels for all known message types (used by checkbox filter)
TYPE_LABELS: list[tuple[str, str]] = [
    ("text",           "Text"),
    ("media",          "Photo/Video"),
    ("voice_media",    "Voice"),
    ("clip",           "Reels"),
    ("reel_share",     "Reel Share"),
    ("story_share",    "Story Share"),
    ("link",           "Links"),
    ("animated_media", "GIF/Sticker"),
    ("media_share",    "Media Share"),
    ("raven_media",    "Disappearing"),
    ("felix_share",    "IGTV"),
    ("placeholder",    "Placeholder"),
]
KNOWN_TYPES: set[str] = {t for t, _ in TYPE_LABELS}


class SessionModel(BaseModel):
    session_id  : str
    csrf_token  : str  = ""
    user_pk     : str  = ""
    username    : str  = ""   # populated after validation

    @classmethod
    def from_sid(cls, sid: str) -> "SessionModel":
        return cls(
            session_id=sid,
            user_pk=sid.split(":")[0] if ":" in sid else "",
        )

    @property
    def display(self) -> str:
        return self.username or self.user_pk or "unknown"


@dataclass
class ThreadEntry:
    """Normalised, deduplicated thread model. Keyed on thread_id only."""
    thread_id       : str
    thread_title    : str
    users           : list[str] = field(default_factory=list)
    last_activity_at: int       = 0

    def to_dict(self) -> dict:
        return {
            "thread_id"       : self.thread_id,
            "thread_title"    : self.thread_title,
            "users"           : self.users,
            "last_activity_at": self.last_activity_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ThreadEntry":
        return cls(
            thread_id       =d["thread_id"],
            thread_title    =d.get("thread_title", "Unknown Chat"),
            users           =d.get("users", []),
            last_activity_at=d.get("last_activity_at", 0),
        )

    @classmethod
    def from_api(cls, raw: dict) -> "ThreadEntry":
        """Build from a raw Instagram inbox API thread dict."""
        title = (
            raw.get("thread_title")
            or ", ".join(u.get("username", "?") for u in raw.get("users", []))
            or "Unknown Chat"
        )
        users = [u.get("username", "?") for u in raw.get("users", [])]
        return cls(
            thread_id       =raw["thread_id"],
            thread_title    =title,
            users           =users,
            last_activity_at=int(raw.get("last_activity_at", 0)) // 1000,
        )


# Back-compat alias so old code using ThreadRef still works
class ThreadRef(BaseModel):
    id         : str
    title      : str
    updated_at : int = 0

    @classmethod
    def from_entry(cls, e: ThreadEntry) -> "ThreadRef":
        return cls(id=e.thread_id, title=e.thread_title, updated_at=e.last_activity_at)


@dataclass
class FilterSet:
    """Which message types are included in scrape + unsend queue."""
    mode: str = "C"  # "A", "B", or "C"
    enabled: set[str] = field(default_factory=lambda: set(t for t, _ in TYPE_LABELS))

    def is_enabled(self, item_type: str) -> bool:
        if self.mode == "A":
            return item_type in MEDIA_TYPES
        elif self.mode == "B":
            return item_type in MEDIA_TYPES or item_type == "text"
        else:
            return True

    def to_list(self) -> list[str]:
        return sorted(self.enabled)


class ScrapeState(BaseModel):
    cursor  : Optional[str] = None
    finished: bool          = False


class UnsendState(BaseModel):
    last_line   : int = 0
    cooldown_idx: int = 0


@dataclass
class ScrapeProgress:
    thread_id : str
    pages     : int            = 0
    written   : int            = 0
    queued    : int            = 0   # items pushed to pipeline queue
    cursor    : str | None     = None
    speed     : float          = 0.0  # msgs/sec
    finished  : bool           = False
    error     : str | None     = None


@dataclass
class UnsendProgress:
    thread_id   : str
    deleted     : int   = 0
    total       : int   = 0
    remaining   : int   = 0
    current_id  : str   = ""
    speed       : float = 0.0   # deletes/min
    cooldown_idx: int   = 0
    rate_limited: bool  = False
    wait_secs   : int   = 0
    finished    : bool  = False
    error       : str | None = None
