"""app/tui/screens/review.py — Scrape Review Content Browser & Inspector."""
from __future__ import annotations

import json
import asyncio
from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widgets import Button, Input, Static, DataTable, Header, Footer, Select

from app.models.schemas import SessionModel, ThreadEntry, FilterSet, ScrapeProgress, UnsendProgress, KNOWN_TYPES
from app.tui.helpers import trunc, humanize_ts
from app.tui.widgets import RateLimitWidget, ActivityLogWidget, QueueMonitor
from app.tui.messages import ScrapeUpdate, UnsendUpdate

_SEL_ON  = "●"
_SEL_OFF = "○"
_BLANK   = " "


class ScrapeReviewScreen(Screen):
    """Detailed metadata and content inspector for managing targeted unsend workflows."""

    BINDINGS = [
        Binding("escape",  "back",          "Back"),
        Binding("p",       "pipeline",      "Automatic"),
        Binding("s",       "scrape",        "Scrape (Man)"),
        Binding("u",       "unsend",        "Unsend (Man)"),
        Binding("ctrl+a",  "select_all",    "Toggle All"),
        Binding("r",       "reload",        "Reload"),
        Binding("space",   "toggle_select", "Toggle"),
        Binding("ctrl+f",  "focus_search",  "Search"),
        Binding("x",       "rescrape",      "Re-scrape"),
        Binding("f1",      "help",          "Help", show=False),
        Binding("q",       "quit",          "Quit"),
    ]

    def __init__(
        self,
        session    : SessionModel,
        entry      : ThreadEntry,
        filter_set : FilterSet,
        mode_label : str,
        **kw,
    ):
        super().__init__(**kw)
        self._session          = session
        self._entry            = entry
        self._filter_set       = filter_set
        self._mode_label       = mode_label
        self._msgs           : list[dict] = []
        self._filtered_msgs  : list[dict] = []
        self._selected_ids   : set[str]   = set()
        self._id_filter      : str        = ""
        self._active_types   : set[str]   = set(filter_set.enabled)
        self._scrape_active    = False
        self._unsend_active    = False
        self._scrape_done_flag = False
        self._stop_flag        = False
        self._sp : ScrapeProgress  = ScrapeProgress(thread_id=entry.thread_id)
        self._up : UnsendProgress  = UnsendProgress(thread_id=entry.thread_id)
        self._scraper_state  = "idle"
        self._unsender_state = "idle"
        self._queue  : asyncio.Queue | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="rv-wrap"):
            with Horizontal(id="rv-body"):
                # ── Left: Controls & Selection ───────────────────────────────
                with ScrollableContainer(id="rv-left"):
                    # Target chat info
                    with Vertical(classes="ctrl-sec"):
                        yield Static("◈ TARGET DETAIL", classes="ctrl-sec-title")
                        with Horizontal(classes="mrow"):
                            yield Static("Target Chat", classes="mk")
                            yield Static(trunc(self._entry.thread_title or 'Unknown Chat', 18), classes="mv")
                        with Horizontal(classes="mrow"):
                            yield Static("Scope Mode", classes="mk")
                            yield Static(trunc(self._mode_label.split(" — ")[0], 18), classes="mv")

                    # Operational workflows
                    with Vertical(classes="ctrl-sec"):
                        yield Static("◈ AUTOMATIC PIPELINE", classes="ctrl-sec-title")
                        yield Button("⚡ Start Auto Pipeline", id="btn-rv-pipe", classes="-amber ctrl-btn")

                    with Vertical(classes="ctrl-sec"):
                        yield Static("◈ MANUAL OPERATIONS", classes="ctrl-sec-title")
                        yield Button("⬇ Scrape Content", id="btn-rv-scrape", classes="-primary ctrl-btn")
                        yield Button("⊗ Unsend Selected", id="btn-rv-unsend", classes="-danger ctrl-btn")
                        yield Button("● Toggle Select All", id="btn-rv-selall", classes="-sel ctrl-btn")
                        yield Button("✗ Stop Pipeline", id="btn-rv-stop", classes="-danger ctrl-btn")
                        
                        with Horizontal(classes="mrow"):
                            yield Static("Selected count", classes="mk")
                            yield Static("0 items", id="rv-sel-status", classes="mv st-sel-left")

                    # Filtering & Search
                    with Vertical(classes="ctrl-sec"):
                        yield Static("◈ SEARCH & FILTER", classes="ctrl-sec-title")
                        yield Input(
                            placeholder="⌕ Filter message ID...",
                            id="rv-filter-input",
                        )
                        yield Select(
                            options=[("All Types", "all")],
                            value="all",
                            id="rv-filter-dropdown",
                            allow_blank=False,
                        )

                    # Maintenance / Navigation
                    with Vertical(classes="ctrl-sec"):
                        yield Static("◈ SYSTEM ACTIONS", classes="ctrl-sec-title")
                        with Horizontal(classes="maint-row"):
                            yield Button("↺ Reset", id="btn-rv-rescrape", classes="ctrl-btn-half")
                            yield Button("⟳ Reload", id="btn-rv-reload", classes="ctrl-btn-half")
                        yield Button("← Back to Explorer", id="btn-rv-back", classes="ctrl-btn")

                # ── Center: Live Scraped Items ────────────────────────────────
                with Vertical(id="rv-center"):
                    yield Static("◈ LIVE SCRAPED DM MESSAGES", classes="panel-title-text")
                    yield DataTable(id="rv-table", cursor_type="row")
                    with Horizontal(id="rv-stats"):
                        yield Static("✗ del 0",  id="rv-ms-del", classes="st-del")
                        yield Static("│", classes="st-sep")
                        yield Static("· pen 0",  id="rv-ms-pen", classes="st-pen")
                        yield Static("│", classes="st-sep")
                        yield Static("∑ tot 0",  id="rv-ms-tot", classes="st-tot")
                        yield Static("",          id="rv-ms-status", classes="st-sel")

                # ── Right: Console & Activity Logs ────────────────────────────
                with Vertical(id="rv-right"):
                    yield Static("◈ PIPELINE TELEMETRY & METRICS", classes="panel-title-text")
                    with Vertical(id="rv-job-metrics"):
                        with Horizontal(classes="mrow"):
                            yield Static("Pipeline State", classes="mk")
                            yield Static("◌ idle", id="em-overall", classes="mv mv-id")
                        with Horizontal(classes="mrow"):
                            yield Static("Scraper", classes="mk")
                            yield Static("◌ idle", id="em-scraper", classes="mv mv-id")
                        with Horizontal(classes="mrow"):
                            yield Static("Unsender", classes="mk")
                            yield Static("◌ idle", id="em-unsender", classes="mv mv-id")
                        with Horizontal(classes="mrow"):
                            yield Static("Pages Scraped", classes="mk")
                            yield Static("0", id="em-pages", classes="mv")
                        with Horizontal(classes="mrow"):
                            yield Static("Scrape Speed", classes="mk")
                            yield Static("—", id="em-rate", classes="mv")
                        with Horizontal(classes="mrow"):
                            yield Static("Total Scraped", classes="mk")
                            yield Static("0", id="em-scraped", classes="mv mv-ct")
                        with Horizontal(classes="mrow"):
                            yield Static("Total Deleted", classes="mk")
                            yield Static("0", id="em-unsent", classes="mv mv-ct")
                        with Horizontal(classes="mrow"):
                            yield Static("Queue Depth", classes="mk")
                            yield Static("0", id="em-queued", classes="mv")
                    
                    # Queue monitor
                    yield QueueMonitor(id="queue-monitor")

                    # Rate limit widget
                    yield RateLimitWidget(id="rl-widget")
                    
                    with Horizontal(id="exec-log-hdr"):
                        yield Static("◈ SYSTEM ACTIVITY LOG", classes="panel-title-text")
                    yield ActivityLogWidget(id="exec-log", max_lines=500)

        yield Footer()

    def on_mount(self) -> None:
        tbl = self.query_one(DataTable)
        tbl.add_column("",           width=2)
        tbl.add_column("Status",     width=10)
        tbl.add_column("Type",       width=16)
        tbl.add_column("Message ID", width=32)
        tbl.add_column("Time",       width=10)
        
        try: self.query_one(RateLimitWidget).hide()
        except NoMatches: pass

        self._apply_responsive()
        self._load_msgs()

        # Initialize telemetry log streams
        self._log("INFO", "Review & Monitoring Dashboard Initialized")
        self._log("INFO", f"Target Thread: {self._entry.thread_title or 'Unknown Chat'}")
        self._log("INFO", f"Scope: {self._mode_label}")

    def on_resize(self, _) -> None:
        self._apply_responsive()

    def _apply_responsive(self) -> None:
        w = self.app.size.width
        try:
            self.query_one("#rv-right").display = (w >= 110)
        except NoMatches:
            pass

    def _load_msgs(self) -> None:
        from app.core.db import get_messages, get_distinct_types
        self._msgs = get_messages(self._entry.thread_id)
        
        # Populate type filter dropdown dynamically
        discovered = get_distinct_types(self._entry.thread_id)
        from app.models.schemas import TYPE_LABELS as _TL
        label_map = dict(_TL)
        options = [("All Types", "all")]
        for t in sorted(discovered):
            options.append((label_map.get(t, t.capitalize()), t))
        
        try:
            sel_widget = self.query_one("#rv-filter-dropdown", Select)
            sel_widget.set_options(options)
        except NoMatches:
            pass
        self._apply_filters()

    def _apply_filters(self) -> None:
        q = self._id_filter.lower()
        active = self._active_types
        filtered = [
            r for r in self._msgs
            if (not active or r.get("type","") in active or r.get("type","") not in KNOWN_TYPES)
        ]
        if q:
            filtered = [
                r for r in filtered
                if q in r.get("id","").lower() or q in r.get("type","").lower()
            ]
        self._filtered_msgs = filtered
        self._render_msgs()

    def _render_msgs(self) -> None:
        from app.core.db import get_message_counts
        tbl    = self.query_one(DataTable)
        tbl.clear()
        for r in self._filtered_msgs:
            mid    = r.get("id",   "?")
            mtype  = r.get("type", "?")
            is_del = bool(r.get("is_deleted", 0))
            ts_raw = 0
            try:
                ts_raw = int(mid[:10]) if len(mid) >= 10 else 0
            except (ValueError, TypeError):
                ts_raw = 0
            ts_str = humanize_ts(ts_raw) if ts_raw > 1000000000 else "—"
            status = "✗ deleted" if is_del else "· pending"
            sel    = " " if is_del else (_SEL_ON if mid in self._selected_ids else _SEL_OFF)
            tbl.add_row(sel, status, mtype, mid[:32], ts_str, key=mid)

        total, deleted, pending = get_message_counts(self._entry.thread_id)
        n_sel = len(self._selected_ids)
        try:
            self.query_one("#rv-ms-del", Static).update(f"✗ del {deleted}")
            self.query_one("#rv-ms-pen", Static).update(f"· pen {pending}")
            self.query_one("#rv-ms-tot", Static).update(
                f"∑ tot {total}" if total else "∑ tot 0 — click Scrape to start"
            )
            # Update selection status label in left panel
            self.query_one("#rv-sel-status", Static).update(
                f"{n_sel} items" if n_sel else "0 items"
            )
            # Disable Unsend button when no items selected
            self.query_one("#btn-rv-unsend", Button).disabled = (n_sel == 0)
        except NoMatches: pass

    @on(DataTable.RowSelected)
    def _row_click(self, _: DataTable.RowSelected) -> None:
        self.action_toggle_select()

    @on(Input.Changed, "#rv-filter-input")
    def _id_filter(self, e: Input.Changed) -> None:
        self._id_filter = e.value
        self._apply_filters()

    @on(Select.Changed, "#rv-filter-dropdown")
    def _on_dropdown_filter(self, e: Select.Changed) -> None:
        val = e.value
        if val == "all" or not val:
            self._active_types = set()
        else:
            self._active_types = {val}
        self._apply_filters()

    # ── Left panel button events ──────────────────────────────────────────────
    @on(Button.Pressed, "#btn-rv-scrape")   
    def _bsc(self) -> None: self.action_scrape()
    @on(Button.Pressed, "#btn-rv-unsend")   
    def _bun(self) -> None: self.action_unsend()
    @on(Button.Pressed, "#btn-rv-pipe")     
    def _bpi(self) -> None: self.action_pipeline()
    @on(Button.Pressed, "#btn-rv-selall")   
    def _bsa(self) -> None: self.action_select_all()
    @on(Button.Pressed, "#btn-rv-rescrape") 
    def _brs(self) -> None: self.action_rescrape()
    @on(Button.Pressed, "#btn-rv-reload")   
    def _brl(self) -> None: self.action_reload()
    @on(Button.Pressed, "#btn-rv-back")     
    def _bbk(self) -> None: self.action_back()
    @on(Button.Pressed, "#btn-rv-stop")     
    def _bstop(self) -> None: self.action_stop_pipeline()

    # ── Actions ───────────────────────────────────────────────────────────────

    def on_unmount(self) -> None:
        """Lifecycle hook: clear scraped items when leaving the review dashboard."""
        self._stop_flag = True
        
        # 1. Purge all scraped messages and progress from SQLite database
        from app.core.db import clear_all_scraped_data
        clear_all_scraped_data()
        
        # 2. Release local in-memory content collections
        self._msgs.clear()
        self._filtered_msgs.clear()
        self._selected_ids.clear()

    def action_back(self) -> None:
        self._stop_flag = True
        self.app.pop_screen()

    def action_quit(self) -> None:
        self._stop_flag = True
        self.app.exit()

    def action_reload(self) -> None:
        self._load_msgs()
        self._status("⟳ Message table loaded from DB")
        self._log("INFO", "Telemetry list reloaded manually")

    def action_rescrape(self) -> None:
        from app.core.db import reset_scrape_state
        reset_scrape_state(self._entry.thread_id)
        self._status("◌ Scrape cursor reset — starts from page 1")
        self._log("WARNING", "SQLite scraping cursor reset to page 1")

    def action_focus_search(self) -> None:
        try: self.query_one("#rv-filter-input", Input).focus()
        except NoMatches: pass

    def action_help(self) -> None:
        pass

    def action_stop_pipeline(self) -> None:
        self._stop_flag = True
        self._log("WARNING", "Pipeline cancellation requested by user")
        self._status("✗ Pipeline stopping...")

    def action_toggle_select(self) -> None:
        mid = self._cur_id()
        if not mid: return
        # Verify message is not deleted before selecting
        r = next((x for x in self._msgs if x.get("id") == mid), None)
        if r and r.get("is_deleted", 0):
            self._status("✗ Cannot select already deleted message")
            return
            
        if mid in self._selected_ids:
            self._selected_ids.discard(mid)
        else:
            self._selected_ids.add(mid)
        self._render_msgs()

    def action_select_all(self) -> None:
        pending_filtered = {
            r["id"] for r in self._filtered_msgs if not r.get("is_deleted", 0)
        }
        if not pending_filtered:
            return
        
        if pending_filtered.issubset(self._selected_ids):
            self._selected_ids -= pending_filtered
            self._status("○ Selection cleared for filtered items")
            self._log("INFO", f"Cleared selection for {len(pending_filtered)} filtered items")
        else:
            self._selected_ids.update(pending_filtered)
            self._status(f"● {len(pending_filtered)} filtered items selected")
            self._log("INFO", f"Selected {len(pending_filtered)} filtered items")
            
        self._render_msgs()

    # ── Workers ───────────────────────────────────────────────────────────────

    def action_scrape(self) -> None:
        if self._scrape_active:
            self._status("◌ Scraper already running")
            self._log("WARNING", "Scraper already active")
            return
        
        self._scraper_state = "running"
        self._log("INFO", "Initiating manual scraper workflow…")
        q = asyncio.Queue(maxsize=1000)
        self._queue = q
        self.run_scrape_background(q)

    def action_unsend(self) -> None:
        if self._unsend_active:
            self._status("◌ Unsender already running")
            self._log("WARNING", "Unsender already active")
            return
        if not self._selected_ids:
            self._status("✗ No items selected for erasure")
            self._log("WARNING", "Unsend triggered with zero checked messages")
            return
        
        self._unsender_state = "running"
        self._log("INFO", f"Initiating manual erasure of {len(self._selected_ids)} checked messages…")
        q = asyncio.Queue()
        q.put_nowait(None)
        self._queue = q
        self.run_unsend_background(q, set(self._selected_ids))

    def action_pipeline(self) -> None:
        if self._scrape_active or self._unsend_active:
            self._status("◌ Pipeline already running")
            self._log("WARNING", "Automatic pipeline triggers blocked: job in progress")
            return
        
        self._scraper_state = "running"
        self._unsender_state = "running"
        self._log("INFO", "Initiating automatic parallel dual-workflow pipeline…")
        q = asyncio.Queue(maxsize=500)
        self._queue = q
        self.run_scrape_background(q)
        self.run_unsend_background(q, None)

    # ── Background Process Operations ─────────────────────────────────────────

    @work(exclusive=False)
    async def run_scrape_background(self, queue: asyncio.Queue) -> None:
        from app.core.http import IGHttpClient
        from app.core.pipeline import scrape_worker
        from app.tui.messages import ScrapeUpdate

        def _cb(p: ScrapeProgress) -> None:
            self.post_message(ScrapeUpdate(p))

        self._scrape_active = True
        self._stop_flag = False
        async with IGHttpClient(self._session.session_id, self._session.user_pk) as c:
            await scrape_worker(
                client     =c,
                thread_id  =self._entry.thread_id,
                queue      =queue,
                filters    =self._filter_set,
                progress_cb=_cb,
                stop_flag  =lambda: self._stop_flag,
            )
        self._scrape_done_flag = True
        self._scrape_active    = False
        self.call_later(self._load_msgs)

    @work(exclusive=False)
    async def run_unsend_background(self, queue: asyncio.Queue, message_ids: set[str] | None) -> None:
        from app.core.http import IGHttpClient
        from app.core.pipeline import unsend_worker
        from app.tui.messages import UnsendUpdate

        def _cb(p: UnsendProgress) -> None:
            self.post_message(UnsendUpdate(p))

        self._unsend_active = True
        self._stop_flag = False
        async with IGHttpClient(self._session.session_id, self._session.user_pk) as c:
            await unsend_worker(
                client     =c,
                thread_id  =self._entry.thread_id,
                queue      =queue,
                progress_cb=_cb,
                stop_flag  =lambda: self._stop_flag,
                message_ids=message_ids,
            )
        self._unsend_active = False
        self._selected_ids.clear()
        self.call_later(self._load_msgs)

    # ── Progress handlers ──────────────────────────────────────────────────────

    @on(ScrapeUpdate)
    def _on_scrape(self, e: ScrapeUpdate) -> None:
        p = e.prog
        self._sp = p
        state = "done" if p.finished else ("error" if p.error else "running")
        self._scraper_state = state
        
        self._update_metric("em-scraped", str(p.written), "mv-ct")
        self._update_metric("em-queued",  str(p.queued))
        self._update_metric("em-rate",    f"{p.speed:.2f} msg/s")
        self._update_metric("em-pages",   str(p.pages))
        
        badge = "✓ done" if p.finished else ("✗ error" if p.error else "● running")
        cls   = ("ok" if p.finished else ("mv-er" if p.error else "mv-rl"))
        self._update_metric("em-scraper", badge, cls)
        
        self._update_overall_status()

        if p.error:
            self._log("ERROR", f"Scraper error: {p.error}")
        elif p.finished:
            self._log("SUCCESS", f"Scraper finished cleanly. Discovered {p.written} targets.")
        else:
            if p.pages % 3 == 0 or p.pages == 1:
                self._log("INFO", f"Scraped page {p.pages} (found {p.written} messages)")
        
        try: self.query_one(QueueMonitor).update_state(
            state, self._unsender_state, p.queued
        )
        except NoMatches: pass

        if p.pages % 3 == 0 or p.finished:
            self._load_msgs()

    @on(UnsendUpdate)
    def _on_unsend(self, e: UnsendUpdate) -> None:
        p = e.prog
        self._up = p
        state = "done" if p.finished else ("error" if p.error else "running")
        self._unsender_state = state
        
        self._update_metric("em-unsent", str(p.deleted), "mv-ct")
        
        badge = "✓ done" if p.finished else ("✗ error" if p.error else "● running")
        cls   = ("ok" if p.finished else ("mv-er" if p.error else "mv-rl"))
        self._update_metric("em-unsender", badge, cls)
        
        self._update_overall_status()

        if p.rate_limited:
            self._log("WARNING", f"Rate limit detected! Wait: {p.wait_secs}s")
            try:
                self.query_one(RateLimitWidget).show_limit(
                    p.wait_secs, p.cooldown_idx, p.wait_secs
                )
            except NoMatches: pass
        else:
            try: self.query_one(RateLimitWidget).hide()
            except NoMatches: pass

        if p.error:
            self._log("ERROR", f"Unsender error: {p.error}")
        elif p.finished:
            self._log("SUCCESS", f"Unsender finished cleanly. Deleted {p.deleted} messages.")
        elif p.deleted > 0 and not p.rate_limited:
            self._log("SUCCESS", f"Successfully deleted message ID: {p.current_id}")

        try: self.query_one(QueueMonitor).update_state(
            self._scraper_state, state, self._sp.queued
        )
        except NoMatches: pass

        if p.finished or (not p.rate_limited and p.deleted > 0):
            self._load_msgs()

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _update_metric(self, wid: str, text: str, cls: str = "mv") -> None:
        try:
            w = self.query_one(f"#{wid}", Static)
            w.update(text)
            w.set_classes(f"mv {cls}")
        except NoMatches: pass

    def _log(self, level: str, msg: str) -> None:
        try: self.query_one(ActivityLogWidget).emit(level, msg)
        except NoMatches: pass

    def _update_overall_status(self) -> None:
        s_act = self._scrape_active
        u_act = self._unsend_active
        
        if s_act and u_act:
            status_text = "⚡ AUTO PIPELINE"
            status_cls = "badge-run"
        elif s_act:
            status_text = "● SCRAPING"
            status_cls = "badge-run"
        elif u_act:
            status_text = "● UNSENDING"
            status_cls = "badge-run"
        else:
            status_text = "◌ idle"
            status_cls = "badge-idle"
            
        try:
            w = self.query_one("#em-overall", Static)
            w.update(status_text)
            w.set_classes(f"mv {status_cls}")
        except NoMatches: pass

    def _cur_id(self) -> str | None:
        tbl = self.query_one(DataTable)
        if tbl.cursor_row is not None and 0 <= tbl.cursor_row < len(self._filtered_msgs):
            return self._filtered_msgs[tbl.cursor_row].get("id")
        return None

    def _status(self, msg: str) -> None:
        try: self.query_one("#rv-ms-status", Static).update(f"  {msg}")
        except NoMatches: pass
