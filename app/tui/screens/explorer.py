"""app/tui/screens/explorer.py — Thread Explorer Directory Screen."""
from __future__ import annotations

import logging
from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widgets import Button, Input, Static, Header, Footer

from app.models.schemas import SessionModel, ThreadEntry
from app.tui.widgets import ThreadListTable
from app.tui.helpers import trunc, humanize_ts, db_size, now
from app.tui.messages import ThreadSelected

log = logging.getLogger(__name__)


class ThreadExplorerScreen(Screen):
    """Interactive Directory screen showcasing thread lists and metadata previews."""

    BINDINGS = [
        Binding("escape",  "app.pop_screen", "Back"),
        Binding("r",       "refresh",        "Refresh"),
        Binding("enter",   "open_thread",    "Open"),
        Binding("ctrl+f",  "focus_search",   "Search"),
        Binding("f5",      "refresh",        "Refresh"),
        Binding("q",       "quit",           "Quit"),
    ]

    def __init__(self, session: SessionModel, force_refresh: bool = False, **kw):
        super().__init__(**kw)
        self._session        = session
        self._force_refresh  = force_refresh
        self._thread_map    : dict[str, ThreadEntry] = {}
        self._filtered_ids  : list[str]              = []
        self._selected_tid  : str | None             = None
        self._sort_key      : str                    = "activity"  # activity|name|count
        self._vis_filter    : str                    = "all"       # all|active|archived

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        # ── Header Strip ──────────────────────────────────────────────────────
        with Horizontal(id="exp-header"):
            yield Static("◈  THREAD DIRECTORY",   classes="exp-title")
            yield Static("",  id="exp-live-badge")
            yield Static("",  id="exp-count",      classes="exp-count")
            user_d = f"@{self._session.username}" if self._session.username else ""
            yield Static(user_d, classes="exp-user")
            yield Static("",  id="exp-dbsize",     classes="exp-db")

        with Horizontal(id="exp-body"):
            # ── Left: filters panel ───────────────────────────────────────────
            with Vertical(id="exp-left"):
                yield Static("◈ INTELLIGENCE FILTERS", classes="panel-title")
                with Horizontal(id="exp-search"):
                    yield Input(placeholder="⌕ Search targets…", id="exp-search-input")

                with Vertical(id="exp-filters"):
                    yield Static("SORT ORDER", classes="fsec-title")
                    yield Static("◈ Last Activity",   id="sort-activity", classes="fopt -active")
                    yield Static("◈ Thread Name",     id="sort-name",     classes="fopt")
                    yield Static("◈ Message Count",   id="sort-count",    classes="fopt")

                    yield Static("─" * 18, classes="fsep")
                    yield Static("VISIBILITY",  classes="fsec-title")
                    yield Static("◈ All",       id="vis-all",    classes="fopt -active")
                    yield Static("◈ Active",    id="vis-active", classes="fopt")
                    yield Static("◈ Archived",  id="vis-archived",classes="fopt")

                    yield Static("─" * 18, classes="fsep")
                    yield Button("↺ Refresh",   id="btn-exp-refresh", classes="-primary")

            # ── Center: thread list table ─────────────────────────────────────
            with Vertical(id="exp-center"):
                yield Static("◈ TARGETS", classes="panel-title")
                yield ThreadListTable(id="exp-table")
                with Horizontal(id="exp-foot"):
                    yield Static("", id="exp-foot-stat",   classes="exp-foot-stat")
                    yield Static("", id="exp-foot-status", classes="exp-foot-status")

            # ── Right: preview metadata panel ─────────────────────────────────
            with Vertical(id="exp-right"):
                yield Static("◈ THREAD PREVIEW", id="exp-preview-hdr")
                with ScrollableContainer(id="exp-preview-body"):
                    yield Static("Select a target to preview", id="exp-preview-empty")
                    with Horizontal(classes="prow", id="pr-name-row"):
                        yield Static("Name",         classes="pk")
                        yield Static("",              id="pr-name", classes="pv")
                    with Horizontal(classes="prow", id="pr-id-row"):
                        yield Static("Thread ID",    classes="pk")
                        yield Static("",              id="pr-id", classes="pv dim")
                    with Horizontal(classes="prow", id="pr-part-row"):
                        yield Static("Participants", classes="pk")
                        yield Static("",              id="pr-part", classes="pv")
                    with Horizontal(classes="prow", id="pr-ts-row"):
                        yield Static("Last Active",  classes="pk")
                        yield Static("",              id="pr-ts", classes="pv")
                    with Horizontal(classes="prow", id="pr-msgs-row"):
                        yield Static("Messages",     classes="pk")
                        yield Static("",              id="pr-msgs", classes="pv ok")
                    with Horizontal(classes="prow", id="pr-del-row"):
                        yield Static("Deleted",      classes="pk")
                        yield Static("",              id="pr-del", classes="pv err")
                    with Horizontal(classes="prow", id="pr-scrape-row"):
                        yield Static("Scraped",      classes="pk")
                        yield Static("",              id="pr-scrape", classes="pv")
                    with Horizontal(classes="prow", id="pr-unsend-row"):
                        yield Static("Unsend",       classes="pk")
                        yield Static("",              id="pr-unsend", classes="pv")
                yield Button("▶  Open Target →", id="btn-exp-open", classes="-primary")

        yield Footer()

    def on_mount(self) -> None:
        try:
            self.query_one("#exp-dbsize", Static).update(f"DB: {db_size()}")
            # Hide preview fields initially
            for wid in ("pr-name-row","pr-id-row","pr-part-row","pr-ts-row",
                        "pr-msgs-row","pr-del-row","pr-scrape-row","pr-unsend-row"):
                self.query_one(f"#{wid}").display = False
        except NoMatches:
            pass
        self._apply_responsive()
        self._fetch(force=self._force_refresh)

    def on_resize(self, _) -> None:
        self._apply_responsive()

    def _apply_responsive(self) -> None:
        w = self.app.size.width
        try:
            self.query_one("#exp-left").display  = (w >= 100)
            self.query_one("#exp-right").display = (w >= 160)
        except NoMatches:
            pass

    def _merge(self, entries: list[ThreadEntry]) -> None:
        seen: set[str] = set()
        for e in entries:
            tid = e.thread_id
            if tid in seen:
                log.warning("Duplicate thread_id: %s", tid); continue
            seen.add(tid)
            self._thread_map[tid] = e
        self._apply_sort_filter()

    def _apply_sort_filter(self) -> None:
        q = ""
        try:
            q = self.query_one("#exp-search-input", Input).value.lower()
        except NoMatches:
            pass

        entries = list(self._thread_map.values())

        # Visibility filter
        if self._vis_filter == "active":
            entries = [e for e in entries if len(e.users) > 0]
        elif self._vis_filter == "archived":
            entries = [e for e in entries if len(e.users) == 0]

        # Search filter
        if q:
            entries = [e for e in entries if q in e.thread_title.lower() or q in e.thread_id.lower()]

        # Sort
        if self._sort_key == "name":
            entries.sort(key=lambda e: e.thread_title.lower())
        elif self._sort_key == "count":
            from app.core.db import get_message_counts
            entries.sort(key=lambda e: get_message_counts(e.thread_id)[0], reverse=True)
        else:  # activity
            entries.sort(key=lambda e: e.last_activity_at, reverse=True)

        self._filtered_ids = [e.thread_id for e in entries]
        self._populate()

    def _populate(self) -> None:
        tbl = self.query_one(ThreadListTable)
        threads = [self._thread_map[tid] for tid in self._filtered_ids]
        tbl.populate_threads(threads)

        n = len(self._filtered_ids)
        try:
            self.query_one("#exp-count", Static).update(f"  {n} targets")
            self.query_one("#exp-foot-stat", Static).update(
                f"  {n} / {len(self._thread_map)} threads"
            )
        except NoMatches:
            pass

    @work
    async def _fetch(self, force: bool = False) -> None:
        from app.core.http import IGHttpClient
        from app.core.scraper import get_inbox

        def _prog(count: int, page: int) -> None:
            try:
                self.query_one("#exp-foot-status", Static).update(
                    f"  {count} loaded  (page {page})"
                )
            except NoMatches:
                pass

        try:
            self.query_one("#exp-foot-status", Static).update(
                "  ◌ Contacting Instagram…" if force else "  ◌ Loading cache…"
            )
        except NoMatches:
            pass

        async with IGHttpClient(self._session.session_id, self._session.user_pk) as c:
            entries = await get_inbox(c, force_refresh=force, progress_cb=_prog)

        self._merge(entries)
        badge  = "● LIVE"   if force else "◌ CACHED"
        cls    = "exp-badge" if force else "exp-badge-c"
        try:
            b = self.query_one("#exp-live-badge", Static)
            b.update(badge)
            b.set_classes(cls)
            self.query_one("#exp-foot-status", Static).update(
                f"  ✓ {len(self._filtered_ids)} loaded  {now()}"
            )
            self.query_one("#exp-dbsize", Static).update(f"DB: {db_size()}")
        except NoMatches:
            pass

    @on(Input.Changed, "#exp-search-input")
    def _search(self, e: Input.Changed) -> None:
        self._apply_sort_filter()

    @on(Button.Pressed, "#btn-exp-refresh")
    def _r_btn(self) -> None: self.action_refresh()

    def action_refresh(self) -> None:
        try: self.query_one("#exp-foot-status", Static).update("  ◌ Refreshing…")
        except NoMatches: pass
        self._fetch(force=True)

    @on(Button.Pressed, "#btn-exp-open")
    def _o_btn(self) -> None: self.action_open_thread()

    @on(ThreadListTable.RowHighlighted)
    def _row_highlighted(self, e: ThreadListTable.RowHighlighted) -> None:
        if e.row_key and e.row_key.value:
            self._preview_thread(str(e.row_key.value))

    @on(ThreadListTable.RowSelected)
    def _row_selected(self, _: ThreadListTable.RowSelected) -> None:
        self.action_open_thread()

    def _preview_thread(self, tid: str) -> None:
        e = self._thread_map.get(tid)
        if not e: return
        self._selected_tid = tid

        from app.core.db import get_message_counts, get_scrape_state
        total, deleted, pending = get_message_counts(tid)
        scrape_state = get_scrape_state(tid)
        scraped_ok   = scrape_state.get("finished", False)

        try:
            self.query_one("#exp-preview-empty").display = False
            for wid in ("pr-name-row","pr-id-row","pr-part-row","pr-ts-row",
                        "pr-msgs-row","pr-del-row","pr-scrape-row","pr-unsend-row"):
                self.query_one(f"#{wid}").display = True

            self.query_one("#pr-name",  Static).update(trunc(e.thread_title or "Unknown Chat", 22))
            self.query_one("#pr-id",    Static).update(trunc(tid, 22))
            self.query_one("#pr-part",  Static).update(
                ", ".join(e.users) if e.users else "—"
            )
            self.query_one("#pr-ts",    Static).update(
                humanize_ts(e.last_activity_at) if e.last_activity_at else "Unknown Activity"
            )
            self.query_one("#pr-msgs",  Static).update(str(total))
            self.query_one("#pr-del",   Static).update(str(deleted))
            self.query_one("#pr-scrape",Static).update(
                "✓ Complete" if scraped_ok else ("◌ Partial" if total > 0 else "— Not scraped")
            )
            self.query_one("#pr-scrape").set_classes(
                "pv pv-ok" if scraped_ok else ("pv pv-wrn" if total > 0 else "pv")
            )
            self.query_one("#pr-unsend",Static).update(
                f"✗ {deleted} deleted" if deleted > 0 else "— None deleted"
            )
        except NoMatches:
            pass

    def action_open_thread(self) -> None:
        tbl = self.query_one(ThreadListTable)
        if tbl.cursor_row is None: return
        idx = tbl.cursor_row
        if 0 <= idx < len(self._filtered_ids):
            tid = self._filtered_ids[idx]
            e   = self._thread_map.get(tid)
            if e:
                from app.tui.screens.detail import ThreadDetailScreen
                self.app.push_screen(ThreadDetailScreen(self._session, e))

    def action_focus_search(self) -> None:
        try: self.query_one("#exp-search-input", Input).focus()
        except NoMatches: pass

    def action_quit(self) -> None:
        self.app.exit()

    def on_click(self, event) -> None:
        """Handle clicks on static option widgets."""
        widget = event.widget
        if not widget or not widget.id:
            return
        wid = widget.id
        if wid in ("sort-activity", "sort-name", "sort-count"):
            self._sort_key = wid.removeprefix("sort-")
            for sid in ("sort-activity", "sort-name", "sort-count"):
                try:
                    w = self.query_one(f"#{sid}")
                    if sid == wid:
                        w.add_class("-active")
                    else:
                        w.remove_class("-active")
                except NoMatches:
                    pass
            self._apply_sort_filter()
        elif wid in ("vis-all", "vis-active", "vis-archived"):
            self._vis_filter = wid.removeprefix("vis-")
            for vid in ("vis-all", "vis-active", "vis-archived"):
                try:
                    w = self.query_one(f"#{vid}")
                    if vid == wid:
                        w.add_class("-active")
                    else:
                        w.remove_class("-active")
                except NoMatches:
                    pass
            self._apply_sort_filter()

