"""app/tui/widgets/common.py — Common TUI Widgets."""
from __future__ import annotations

from textual.containers import Container, Horizontal, ScrollableContainer
from textual.css.query import NoMatches
from textual.message import Message
from textual.widget import Widget
from textual.widgets import Checkbox, Log, Static, Button

from app.models.schemas import FilterSet, TYPE_LABELS, KNOWN_TYPES
from app.tui.helpers import now


# ── Session Status Badge ───────────────────────────────────────────────────────

class SessionStatusWidget(Static):
    """Colour-coded session badge: VALID / EXPIRED / NOT AUTHENTICATED."""

    _STATES = {
        "valid":   ("◈  VALID SESSION",       "badge-ok"),
        "expired": ("⚠  EXPIRED SESSION",     "badge-warn"),
        "none":    ("✗  NOT AUTHENTICATED",   "badge-err"),
    }

    def set_state(self, state: str) -> None:
        text, cls = self._STATES.get(state, self._STATES["none"])
        self.update(text)
        self.remove_class("badge-ok", "badge-warn", "badge-err")
        self.add_class(cls)


# ── Queue Monitor ──────────────────────────────────────────────────────────────

class QueueMonitor(Widget):
    """Pipeline visualiser: Scraper Worker → SQLite Archive → Unsend Worker."""

    _scraper_state: str = "idle"
    _unsender_state: str = "idle"
    _queue_depth: int = 0

    def compose(self):
        yield Static("◌ SCRAPER WORKER",  id="qv-scraper",  classes="qv-node -idle")
        yield Static("│",                  classes="qv-arrow")
        yield Static("▼  queue: 0",        id="qv-depth",   classes="qv-depth")
        yield Static("│",                  classes="qv-arrow")
        yield Static("◈ SQLITE ARCHIVE",  id="qv-sqlite",  classes="qv-node")
        yield Static("│",                  classes="qv-arrow")
        yield Static("◌ UNSEND WORKER",   id="qv-unsender", classes="qv-node -idle")

    def update_state(self, scraper: str, unsender: str, depth: int) -> None:
        self._scraper_state = scraper
        self._unsender_state = unsender
        self._queue_depth = depth

        _icons = {"running": "●", "done": "✓", "error": "✗"}
        _cls   = {"running": "-active", "done": "-done", "error": "-idle"}
        s_icon = _icons.get(scraper,  "◌")
        u_icon = _icons.get(unsender, "◌")
        s_cls  = _cls.get(scraper,  "-idle")
        u_cls  = _cls.get(unsender, "-idle")
        try:
            self.query_one("#qv-scraper",  Static).update(f"{s_icon} SCRAPER WORKER")
            self.query_one("#qv-scraper").set_classes(f"qv-node {s_cls}")
            self.query_one("#qv-depth",    Static).update(f"▼  queue: {depth}")
            self.query_one("#qv-unsender", Static).update(f"{u_icon} UNSEND WORKER")
            self.query_one("#qv-unsender").set_classes(f"qv-node {u_cls}")
        except NoMatches:
            pass


# ── Rate Limit Widget ──────────────────────────────────────────────────────────

class RateLimitWidget(Widget):
    """Live rate-limit countdown display with progress bar."""

    def compose(self):
        with Container(id="rl-widget"):
            yield Static("◈  RATE LIMIT DETECTED", id="rl-title")
            yield Static("",                         id="rl-countdown")
            yield Static("",                         id="rl-bar")
            yield Static("",                         id="rl-details")

    def show_limit(self, remaining: int, idx: int, total: int = 0) -> None:
        try:
            self.query_one("#rl-widget").add_class("-vis")
            total    = total or remaining
            filled   = max(0, 20 - int(20 * remaining / max(total, 1)))
            bar      = "█" * filled + "░" * (20 - filled)
            self.query_one("#rl-countdown", Static).update(f"Cooldown Remaining:  {remaining}s")
            self.query_one("#rl-bar",       Static).update(f"[{bar}]")
            self.query_one("#rl-details",   Static).update(
                f"Retry #{idx + 1}  ·  Backoff Level {idx + 1}"
            )
        except NoMatches:
            pass

    def hide(self) -> None:
        try:
            self.query_one("#rl-widget").remove_class("-vis")
        except NoMatches:
            pass


# ── Activity Log ───────────────────────────────────────────────────────────────

class ActivityLogWidget(Log):
    """Streaming log with severity icons prepended to each entry."""

    _ICONS = {
        "INFO":       "◌",
        "SUCCESS":    "✓",
        "WARNING":    "⚠",
        "ERROR":      "✗",
        "RATE_LIMIT": "⏳",
    }

    def emit(self, level: str, msg: str) -> None:
        icon = self._ICONS.get(level, "·")
        self.write_line(f"[{now()}]  {icon}  {msg}")


# ── Dynamic Type Filter ────────────────────────────────────────────────────────

class DynamicTypeFilter(Widget):
    """Checkbox strip whose options are built from actual discovered message types."""

    class FilterChanged(Message):
        def __init__(self, enabled: set[str]) -> None:
            super().__init__()
            self.enabled = enabled

    def __init__(self, **kw):
        super().__init__(**kw)
        self._filter = FilterSet()
        self._types: list[tuple[str, str]] = list(TYPE_LABELS)
        self._pop_count = 0

    def compose(self):
        with Horizontal(id="rv-filters"):
            yield Static("TYPES", classes="fstrip-label")
            yield Button("All",  id="btn-fall",  classes="-primary")
            yield Button("None", id="btn-fnone", classes="-danger")
            with ScrollableContainer(id="ftype-scroll"):
                with Horizontal(id="ftype-inner"):
                    for tid, label in self._types:
                        yield Checkbox(label, value=True, id=f"tcb-{tid}-0", classes="ftype-cb")

    def populate_from_types(self, types: list[str]) -> None:
        """Rebuild checkboxes from the types actually present in the database."""
        from app.models.schemas import TYPE_LABELS as _TL
        label_map = dict(_TL)
        new_types = [(t, label_map.get(t, t)) for t in sorted(types)]
        if new_types == self._types:
            return
        self._types = new_types
        self._pop_count += 1
        try:
            inner = self.query_one("#ftype-inner")
            inner.remove_children()
            self._filter.enabled = {t for t, _ in new_types}
            for tid, label in new_types:
                inner.mount(Checkbox(label, value=True, id=f"tcb-{tid}-{self._pop_count}", classes="ftype-cb"))
        except NoMatches:
            pass

    from textual import on

    @on(Checkbox.Changed)
    def _cb_changed(self, e: Checkbox.Changed) -> None:
        if not e.checkbox.id:
            return
        parts = e.checkbox.id.split("-")
        if len(parts) < 2:
            return
        tid = parts[1]
        if e.value:
            self._filter.enabled.add(tid)
        else:
            self._filter.enabled.discard(tid)
        self.post_message(self.FilterChanged(set(self._filter.enabled)))

    @on(Button.Pressed, "#btn-fall")
    def _all(self) -> None:
        for tid, _ in self._types:
            self._filter.enabled.add(tid)
            try:
                self.query_one(f"#tcb-{tid}-{self._pop_count}", Checkbox).value = True
            except NoMatches:
                pass
        self.post_message(self.FilterChanged(set(self._filter.enabled)))

    @on(Button.Pressed, "#btn-fnone")
    def _none(self) -> None:
        self._filter.enabled.clear()
        for tid, _ in self._types:
            try:
                self.query_one(f"#tcb-{tid}-{self._pop_count}", Checkbox).value = False
            except NoMatches:
                pass
        self.post_message(self.FilterChanged(set()))

    @property
    def filter_set(self) -> FilterSet:
        return self._filter
