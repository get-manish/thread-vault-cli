"""app/tui/messages.py — Textual Message subclasses for inter-screen communication."""
from __future__ import annotations

from textual.message import Message

from app.models.schemas import ScrapeProgress, SessionModel, ThreadEntry, UnsendProgress


class SessionReady(Message):
    """Fired when authentication succeeds. Carries the validated session."""
    def __init__(self, session: SessionModel) -> None:
        super().__init__()
        self.session = session


class ScrapeUpdate(Message):
    """Fired by the scrape worker on each progress tick."""
    def __init__(self, prog: ScrapeProgress) -> None:
        super().__init__()
        self.prog = prog


class UnsendUpdate(Message):
    """Fired by the unsend worker on each progress tick."""
    def __init__(self, prog: UnsendProgress) -> None:
        super().__init__()
        self.prog = prog


class ThreadSelected(Message):
    """Fired when a thread target is selected in the explorer."""
    def __init__(self, entry: ThreadEntry) -> None:
        super().__init__()
        self.entry = entry

