"""app/tui/screens/execution.py — Live Pipeline Execution Monitor Screen."""
from __future__ import annotations

import asyncio
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widgets import Button, Static, Header, Footer

from app.models.schemas import SessionModel, ThreadEntry, ScrapeProgress, UnsendProgress
from app.tui.widgets import QueueMonitor, RateLimitWidget, ActivityLogWidget
from app.tui.messages import ScrapeUpdate, UnsendUpdate
from app.tui.helpers import trunc


class ExecutionScreen(Screen):
    """Full-screen operation center displaying real-time dual scraper and unsend metrics."""

    BINDINGS = [
        Binding("escape", "app.pop_screen", "Back"),
        Binding("q",      "quit",           "Quit"),
        Binding("f5",     "refresh",        "Refresh"),
    ]

    def __init__(
        self,
        session    : SessionModel,
        entry      : ThreadEntry,
        mode_label : str,
        op_title   : str,
        **kw,
    ):
        super().__init__(**kw)
        self._session   = session
        self._entry     = entry
        self._mode_label= mode_label
        self._op_title  = op_title
        self._sp = ScrapeProgress(thread_id=entry.thread_id)
        self._up = UnsendProgress(thread_id=entry.thread_id)
        self._scraper_state  = "idle"
        self._unsender_state = "idle"
        self._queue_depth    = 0
        self._rl_total       = 0
        self._review_scr     = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="exec-wrap"):

            # ── Header Strip ──────────────────────────────────────────────────
            with Vertical(id="exec-header"):
                with Horizontal(id="exec-hdr-row1"):
                    yield Static(f"◈  {self._op_title}", classes="eh-title")
                    yield Static("│", classes="eh-sep")
                    yield Static(
                        trunc(self._entry.thread_title or "Unknown Chat", 36),
                        classes="eh-thread",
                    )
                with Horizontal(id="exec-hdr-row2"):
                    yield Static(f"MODE: {self._mode_label}", classes="eh-mode")
                    yield Static("│", classes="eh-sep")
                    yield Static("",  id="exec-elapsed", classes="eh-mode")
                    yield Static("│", classes="eh-sep")
                    yield Static("",  id="exec-overall-status", classes="eh-mode")

            with Horizontal(id="exec-body"):
                # ── Left: Metrics & Queue Visualiser ──────────────────────────
                with Vertical(id="exec-metrics"):
                    yield Static("◈ PIPELINE METRICS", classes="msec-title")
                    with Horizontal(classes="mrow"):
                        yield Static("Threads",    classes="mk")
                        yield Static("1",           id="em-threads", classes="mv mv-ct")
                    with Horizontal(classes="mrow"):
                        yield Static("Scraped",    classes="mk")
                        yield Static("0",           id="em-scraped", classes="mv mv-ct")
                    with Horizontal(classes="mrow"):
                        yield Static("Queued",     classes="mk")
                        yield Static("0",           id="em-queued",  classes="mv")
                    with Horizontal(classes="mrow"):
                        yield Static("Unsent",     classes="mk")
                        yield Static("0",           id="em-unsent",  classes="mv mv-ct")
                    with Horizontal(classes="mrow"):
                        yield Static("Rate",       classes="mk")
                        yield Static("—",           id="em-rate",    classes="mv")
                    with Horizontal(classes="mrow"):
                        yield Static("Scraper",    classes="mk")
                        yield Static("◌ idle",      id="em-scraper", classes="mv mv-id")
                    with Horizontal(classes="mrow"):
                        yield Static("Unsender",   classes="mk")
                        yield Static("◌ idle",      id="em-unsender",classes="mv mv-id")

                    # Queue visualiser
                    with Container(id="exec-queue-viz"):
                        yield QueueMonitor(id="queue-monitor")

                    # Rate limit widget
                    yield RateLimitWidget(id="rl-widget")

                # ── Center: activity log stream ───────────────────────────────
                with Vertical(id="exec-center"):
                    with Horizontal(id="exec-log-hdr"):
                        yield Static("◈ ACTIVITY LOG — STREAMING", classes="panel-title-text")
                    yield ActivityLogWidget(id="exec-log", max_lines=500)

                # ── Right: control panel ──────────────────────────────────────
                with Vertical(id="exec-ctrl"):
                    with Horizontal(id="exec-ctrl-hdr"):
                        yield Static("◈ CONTROLS", classes="panel-title-text")
                    with Vertical(id="exec-ctrl-body"):
                        yield Button("← Back",       id="btn-ex-back",  classes="ctrl-btn")
                        yield Button("⟳ Refresh",    id="btn-ex-refresh",classes="ctrl-btn -primary")
                        yield Button("✗ Stop",       id="btn-ex-stop",  classes="ctrl-btn -danger")
                        yield Button("⊗ Quit",       id="btn-ex-quit",  classes="ctrl-btn")

        yield Footer()

    def on_mount(self) -> None:
        try: self.query_one("#exec-overall-status", Static).update("● INITIALISING")
        except NoMatches: pass
        self._emit_log("INFO", f"Execution monitor ready — {self._op_title}")
        self._emit_log("INFO", f"Target: {self._entry.thread_title or 'Unknown Chat'}")
        self._emit_log("INFO", f"Mode: {self._mode_label}")
        self._apply_responsive()

    def on_resize(self, _) -> None:
        self._apply_responsive()

    def _apply_responsive(self) -> None:
        w = self.app.size.width
        try:
            self.query_one("#exec-metrics").display  = (w >= 100)
            self.query_one("#exec-ctrl").display = (w >= 160)
        except NoMatches:
            pass

    def start_scrape_pipeline(self, review_scr: any) -> None:
        self._review_scr = review_scr
        self._scraper_state = "running"
        self._emit_log("INFO", "Initiating scraper worker pipeline…")
        q = asyncio.Queue(maxsize=1000)
        review_scr.run_scrape_background(q, self)

    def start_unsend_pipeline(self, review_scr: any, message_ids: set[str] | None) -> None:
        self._review_scr = review_scr
        self._unsender_state = "running"
        self._emit_log("INFO", "Initiating unsend worker pipeline…")
        q = asyncio.Queue()
        q.put_nowait(None)
        review_scr.run_unsend_background(q, message_ids, self)

    def start_dual_pipeline(self, review_scr: any) -> None:
        self._review_scr = review_scr
        self._scraper_state = "running"
        self._unsender_state = "running"
        self._emit_log("INFO", "Initiating dual parallel workflow pipeline…")
        q = asyncio.Queue(maxsize=500)
        review_scr.run_scrape_background(q, self)
        review_scr.run_unsend_background(q, None, self)

    def _emit_log(self, level: str, msg: str) -> None:
        try: self.query_one(ActivityLogWidget).emit(level, msg)
        except NoMatches: pass

    def _update_metric(self, wid: str, text: str, cls: str = "mv") -> None:
        try:
            w = self.query_one(f"#{wid}", Static)
            w.update(text)
            w.set_classes(f"mv {cls}")
        except NoMatches: pass

    @on(ScrapeUpdate)
    def _on_scrape(self, e: ScrapeUpdate) -> None:
        p = e.prog
        self._sp = p
        state = "done" if p.finished else ("error" if p.error else "running")
        self._scraper_state = state
        self._update_metric("em-scraped", str(p.written), "mv-ct")
        self._update_metric("em-queued",  str(p.queued))
        self._update_metric("em-rate",    f"{p.speed:.2f} msg/s")
        badge = "✓ done" if p.finished else ("✗ error" if p.error else "● running")
        cls   = ("ok" if p.finished else ("mv-er" if p.error else "mv-rl"))
        self._update_metric("em-scraper", badge, cls)
        try: self.query_one(QueueMonitor).update_state(
            state, self._unsender_state, p.queued
        )
        except NoMatches: pass
        
        if p.error:
            self._emit_log("ERROR", f"Scraper error encountered: {p.error}")
        elif p.finished:
            self._emit_log("SUCCESS", f"Scraper finished cleanly. Discovered {p.written} targets.")
            try: self.query_one("#exec-overall-status", Static).update("✓ SCRAPE COMPLETE")
            except NoMatches: pass
        else:
            self._emit_log("INFO", f"Scraped page {p.pages} (found {p.written} messages)")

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
        
        if p.rate_limited:
            self._emit_log("WARNING", f"Rate limit detected! Wait: {p.wait_secs}s")
            try:
                self.query_one(RateLimitWidget).show_limit(
                    p.wait_secs, p.cooldown_idx, self._rl_total or p.wait_secs
                )
            except NoMatches: pass
        else:
            try: self.query_one(RateLimitWidget).hide()
            except NoMatches: pass
            
        try: self.query_one(QueueMonitor).update_state(
            self._scraper_state, state, self._sp.queued
        )
        except NoMatches: pass

        if p.error:
            self._emit_log("ERROR", f"Unsender error: {p.error}")
        elif p.finished:
            self._emit_log("SUCCESS", f"Unsender finished cleanly. Deleted {p.deleted} messages.")
            try: self.query_one("#exec-overall-status", Static).update("✓ PIPELINE OPERATION SUCCESSFUL")
            except NoMatches: pass
        elif p.deleted > 0 and not p.rate_limited:
            self._emit_log("SUCCESS", f"Successfully deleted message ID: {p.current_id}")

    @on(Button.Pressed, "#btn-ex-back")
    def _bk(self,_): self.app.pop_screen()
    @on(Button.Pressed, "#btn-ex-refresh")
    def _br(self,_): self.action_refresh()
    @on(Button.Pressed, "#btn-ex-stop")
    def _bs(self, _):
        if self._review_scr:
            self._review_scr._stop_flag = True
            self._emit_log("WARNING", "Pipeline cancellation request sent to workers.")
    @on(Button.Pressed, "#btn-ex-quit")
    def _bq(self,_): self.action_quit()

    def action_refresh(self) -> None:
        self._emit_log("INFO", "Executing manual console telemetry refresh")

    def action_quit(self) -> None:
        if self._review_scr:
            self._review_scr._stop_flag = True
        self.app.exit()
