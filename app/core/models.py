"""core/models.py — Typed data schemas."""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


class Session(BaseModel):
    session_id: str
    csrf_token: str = ""
    user_pk: str = ""

    @classmethod
    def from_session_id(cls, session_id: str) -> "Session":
        user_pk = session_id.split(":")[0] if ":" in session_id else ""
        return cls(session_id=session_id, user_pk=user_pk)


class Thread(BaseModel):
    id: str
    title: str
    updated_at: int = 0
    message_count: int = 0


class Message(BaseModel):
    id: str
    thread_id: str
    sender_id: str = ""
    content: str = ""
    timestamp: int = 0
    is_media: int = 0
    media_placeholder: str = ""
    item_type: str = "text"


class SyncState(BaseModel):
    thread_id: str
    cursor: Optional[str] = None
    finished: bool = False
    pages_fetched: int = 0
    messages_written: int = 0
    messages_deleted: int = 0
    rate_limited: bool = False
    rate_limit_wait: int = 0


MEDIA_TYPES: dict[str, str] = {
    "media": "Photo",
    "voice_media": "Voice Note",
    "animated_media": "GIF",
    "clip": "Reel",
    "media_share": "Shared Media",
    "reel_share": "Shared Reel",
    "link": "Link",
    "raven_media": "Disappearing Media",
    "story_share": "Story",
    "felix_share": "IGTV",
    "video_call_event": "Video Call",
    "action_log": "Action Log",
}

ALL_SUPPORTED_TYPES = set(MEDIA_TYPES.keys()) | {"text"}
