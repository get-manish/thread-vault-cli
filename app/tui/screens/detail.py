"""app/tui/screens/detail.py — Thread Detail Mode Selector Screen."""
from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widgets import Button, Static, Header, Footer

from app.models.schemas import SessionModel, ThreadEntry, FilterSet, MEDIA_TYPES
from app.tui.screens.review import ScrapeReviewScreen


class ThreadDetailScreen(Screen):
    """Operational mode selector for scoping the action queue."""

    BINDINGS = [
        Binding("escape", "app.pop_screen", "Back"),
        Binding("1",      "select_a",       "Mode A"),
        Binding("2",      "select_b",       "Mode B"),
        Binding("3",      "select_c",       "Mode C"),
        Binding("q",      "quit",           "Quit"),
    ]

    def __init__(self, session: SessionModel, entry: ThreadEntry, **kw):
        super().__init__(**kw)
        self._session = session
        self._entry   = entry

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="detail-wrap"):
            yield Static("◈  OPERATIONAL SCOPE SELECTION", id="detail-header")
            yield Static(
                f"Target: {self._entry.thread_title or 'Unknown Chat'}",
                id="detail-target",
            )
            with Horizontal(id="detail-cards"):
                # Mode A — Media
                with Vertical(classes="mcard", id="mode-card-a"):
                    yield Static("[ A ]",                  classes="mcard-label")
                    yield Static("MEDIA ARCHIVE OPS",      classes="mcard-title")
                    yield Static("─" * 22,                 classes="mcard-line")
                    yield Static("◈ Images & Videos",      classes="mcard-line")
                    yield Static("◈ Voice Notes",          classes="mcard-line")
                    yield Static("◈ Stories & Reels",      classes="mcard-line")
                    yield Static("◈ Links & Attachments",  classes="mcard-line")
                    yield Static("◈ Disappearing Media",   classes="mcard-line")
                    yield Static("◈ Shared Posts",         classes="mcard-line")
                    yield Static("Press [1] to select",   classes="mcard-hint")
                    yield Button("▶  Select Mode A", id="btn-mode-a", classes="-primary")

                # Mode B — Text
                with Vertical(classes="mcard", id="mode-card-b"):
                    yield Static("[ B ]",                       classes="mcard-label")
                    yield Static("TEXT & UNCLASSIFIED",         classes="mcard-title")
                    yield Static("─" * 22,                      classes="mcard-line")
                    yield Static("◈ Text Messages",             classes="mcard-line")
                    yield Static("◈ System Events",             classes="mcard-line")
                    yield Static("◈ Fallback Content",          classes="mcard-line")
                    yield Static("◈ Unknown Payload Types",     classes="mcard-line")
                    yield Static("◈ Unclassified Types",        classes="mcard-line")
                    yield Static("",                            classes="mcard-line")
                    yield Static("Press [2] to select",        classes="mcard-hint")
                    yield Button("▶  Select Mode B", id="btn-mode-b", classes="-amber")

                # Mode C — All
                with Vertical(classes="mcard", id="mode-card-c"):
                    yield Static("[ C ]",                  classes="mcard-label")
                    yield Static("ALL CONTENT",            classes="mcard-title")
                    yield Static("─" * 22,                 classes="mcard-line")
                    yield Static("◈ No type filtering",    classes="mcard-line")
                    yield Static("◈ Complete archive",     classes="mcard-line")
                    yield Static("◈ Every message type",   classes="mcard-line")
                    yield Static("",                       classes="mcard-line")
                    yield Static("",                       classes="mcard-line")
                    yield Static("",                       classes="mcard-line")
                    yield Static("Press [3] to select",   classes="mcard-hint")
                    yield Button("▶  Select Mode C", id="btn-mode-c", classes="-sel")

            with Horizontal(id="detail-cache"):
                yield Static("", id="detail-cache-text")
            yield Button("← Back to Directory", id="btn-detail-back")

        yield Footer()

    def on_mount(self) -> None:
        self._check_cache()
        try: self.query_one("#detail-cache").display = False
        except NoMatches: pass

    def _check_cache(self) -> None:
        from app.core.db import get_message_counts
        total, _, _ = get_message_counts(self._entry.thread_id)
        if total > 0:
            try:
                self.query_one("#detail-cache").display = True
                self.query_one("#detail-cache-text", Static).update(
                    f"◈  Cached data found: {total} messages stored  ·  "
                    "Select mode to review cached content or re-scrape on the next screen"
                )
            except NoMatches: pass

    @on(Button.Pressed, "#btn-mode-a")
    def _mode_a(self) -> None: self.action_select_a()
    @on(Button.Pressed, "#btn-mode-b")
    def _mode_b(self) -> None: self.action_select_b()
    @on(Button.Pressed, "#btn-mode-c")
    def _mode_c(self) -> None: self.action_select_c()
    @on(Button.Pressed, "#btn-detail-back")
    def _back(self) -> None: self.app.pop_screen()

    def action_select_a(self) -> None:
        from app.core.db import clear_all_scraped_data
        clear_all_scraped_data()
        fset = FilterSet(mode="A", enabled=set(MEDIA_TYPES))
        self.app.push_screen(ScrapeReviewScreen(self._session, self._entry, fset, "Mode A — Media Archive"))

    def action_select_b(self) -> None:
        from app.core.db import clear_all_scraped_data
        clear_all_scraped_data()
        fset = FilterSet(mode="B", enabled=set(MEDIA_TYPES) | {"text"})
        self.app.push_screen(ScrapeReviewScreen(self._session, self._entry, fset, "Mode B — Text & Unclassified"))

    def action_select_c(self) -> None:
        from app.core.db import clear_all_scraped_data
        clear_all_scraped_data()
        fset = FilterSet(mode="C")  # all enabled
        self.app.push_screen(ScrapeReviewScreen(self._session, self._entry, fset, "Mode C — All Content"))

    def action_quit(self) -> None:
        self.app.exit()
