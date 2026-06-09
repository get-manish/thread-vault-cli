"""app/tui/screens/auth.py — Authentication screens (GUI/Manual/Validate)."""
from __future__ import annotations

import time
from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Button, Input, Label, Static, Header, Footer

from app.models.schemas import SessionModel
from app.tui.widgets import LogoWidget, SessionStatusWidget
from app.tui.messages import SessionReady
from app.tui.helpers import datetime_str, db_size

_VERSION = "v1.0"
_APP_TITLE = "THREAD VAULT"
_APP_SUBTITLE = "Instagram Direct Message Archive & Erasure Console"


class StartupScreen(Screen):
    """Initial startup screen that performs background session validation before entering the main app."""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Container(id="startup-wrap"):
            yield LogoWidget(id="startup-logo")
            yield Static(_APP_TITLE, id="startup-title")
            yield Static(_APP_SUBTITLE, id="startup-subtitle")
            yield Static("◌  INITIALISING SECURITY CONSOLE  ◌", id="startup-status")
            yield Static("Validating existing authentication session…", id="startup-detail")
        yield Footer()

    def on_mount(self) -> None:
        self._check_session()

    @work
    async def _check_session(self) -> None:
        from app.core.auth import load_cached_session, validate_session, logout
        
        # 1. Attempt to load cached session
        cached = load_cached_session()
        if not cached:
            # Missing credentials -> go to AuthScreen
            self.app.switch_screen(AuthScreen(reauth=True))
            return

        # 2. Probe API / Validate session
        enriched = await validate_session(cached)
        if not enriched:
            # Invalid/expired/failed validation -> clear and go to AuthScreen
            logout()
            self.app.switch_screen(AuthScreen(reauth=True))
            return

        # 3. Validated successfully -> enter main app
        self.app.post_message(SessionReady(enriched))


class AuthScreen(Screen):
    """Authentication screen featuring Browser Login and Session ID Manual Entry."""
    
    BINDINGS = [
        Binding("enter", "activate_card",  "Launch"),
        Binding("tab",   "focus_next",     "Next"),
        Binding("q",     "quit",           "Quit"),
        Binding("escape","quit",           "Quit", show=False),
    ]

    def __init__(self, reauth: bool = False, **kw):
        super().__init__(**kw)
        self._session: SessionModel | None = None
        self.reauth = reauth

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="auth-body"):
            # ── Left Panel: Cyberpunk Brand & Status Dashboard ─────────────────
            with Vertical(id="auth-left"):
                yield LogoWidget(id="auth-logo")
                yield Static(_APP_TITLE,         id="auth-app-title")
                yield Static(_APP_SUBTITLE,      id="auth-app-sub")
                with Vertical(id="auth-status-box"):
                    yield Static("◈  SYSTEM STATUS", classes="panel-title")
                    with Horizontal(classes="ast-row"):
                        yield Static("Session",  classes="ast-key")
                        yield SessionStatusWidget("◌ checking…", id="auth-sess-badge")
                    with Horizontal(classes="ast-row"):
                        yield Static("Database", classes="ast-key")
                        yield Static("",          id="auth-db-status", classes="ast-val")
                    with Horizontal(classes="ast-row"):
                        yield Static("Cache",    classes="ast-key")
                        yield Static("",          id="auth-cache-status", classes="ast-val")
                    with Horizontal(classes="ast-row"):
                        yield Static("Account",  classes="ast-key")
                        yield Static("—",         id="auth-account",   classes="ast-val ast-usr")
                    with Horizontal(classes="ast-row"):
                        yield Static("Version",  classes="ast-key")
                        yield Static(_VERSION,   classes="ast-val")
                    with Horizontal(classes="ast-row"):
                        yield Static("Last Login",classes="ast-key")
                        yield Static("—",         id="auth-last-login", classes="ast-val dim")
                yield Static(f"◈ THREAD VAULT {_VERSION}  ◈  INTELLIGENCE CONSOLE", id="auth-version")

            # ── Right Panel: Authenticators action control center ──────────────
            with Vertical(id="auth-right"):
                yield Static("◈  AUTHENTICATION CONTROL CENTRE", id="auth-right-title")
                yield Static("",  id="auth-err")
                yield Static("◌ Initialising…", id="auth-spin")

                with Vertical(classes="acard", id="card-launch"):
                    yield Static("[ A ]  LAUNCH INSTAGRAM LOGIN",    classes="acard-title")
                    yield Static("Open a Chromium browser window",   classes="acard-sub")
                    yield Button("▶  Launch Browser", id="btn-gui", classes="-primary ctrl-btn")

                with Vertical(classes="acard", id="card-manual"):
                    yield Static("[ B ]  MANUAL SESSION INJECT",     classes="acard-title")
                    yield Static("Paste sessionid from DevTools",    classes="acard-sub")
                    yield Button("⌗  Paste Session ID", id="btn-manual", classes="ctrl-btn")

                with Horizontal(id="auth-state-bar"):
                    yield SessionStatusWidget("◌  NOT AUTHENTICATED", id="auth-state-text")

                with Horizontal(id="auth-shortcuts"):
                    yield Static("[ENTER]",  classes="sk")
                    yield Static("Launch  ", classes="sl")
                    yield Static("[TAB]",    classes="sk")
                    yield Static("Next  ",   classes="sl")
                    yield Static("[Q]",      classes="sk")
                    yield Static("Quit",     classes="sl")
        yield Footer()

    def on_mount(self) -> None:
        self._populate_status()
        self._apply_responsive()
        self._set_session_state("none")
        self._spin("")
        if self.reauth:
            self._err("⚠  Existing session could not be validated — re-authentication required.")

    def on_resize(self, _) -> None:
        self._apply_responsive()

    def _apply_responsive(self) -> None:
        w = self.app.size.width
        try:
            self.query_one("#auth-left").display = (w >= 100)
        except NoMatches:
            pass

    def _populate_status(self) -> None:
        from app.config.settings import DATA_DIR, CACHE_DIR
        db_ok    = (DATA_DIR  / "vault.db").exists()
        cache_ok = (CACHE_DIR / "inbox_cache.json").exists()
        try:
            self.query_one("#auth-db-status", Static).update(
                f"✓ vault.db ({db_size()})" if db_ok else "— not found"
            )
            self.query_one("#auth-db-status").set_classes(
                "ast-val ok" if db_ok else "ast-val dim"
            )
            self.query_one("#auth-cache-status", Static).update(
                "✓ inbox_cache.json" if cache_ok else "— not found"
            )
            self.query_one("#auth-cache-status").set_classes(
                "ast-val ok" if cache_ok else "ast-val dim"
            )
        except NoMatches:
            pass

    def _set_session_state(self, state: str) -> None:
        try:
            self.query_one("#auth-sess-badge",   SessionStatusWidget).set_state(state)
            self.query_one("#auth-state-text",  SessionStatusWidget).set_state(state)
        except NoMatches:
            pass

    def _spin(self, msg: str) -> None:
        try: self.query_one("#auth-spin", Static).update(msg)
        except NoMatches: pass

    def _err(self, msg: str) -> None:
        try: self.query_one("#auth-err", Static).update(msg)
        except NoMatches: pass

    @on(Button.Pressed, "#btn-gui")
    def _press_gui(self) -> None:
        try:
            self.query_one("#btn-gui",      Button).disabled = True
            self.query_one("#btn-manual",   Button).disabled = True
        except NoMatches: pass
        self._err("")
        self._spin("◌ Browser opening — log in to Instagram…")
        self._do_gui()

    @work(thread=True)
    def _do_gui(self) -> None:
        from app.core.auth import start_gui_login
        login = start_gui_login()
        ok    = login.wait()

        def _done() -> None:
            try:
                self.query_one("#btn-gui",      Button).disabled = False
                self.query_one("#btn-manual",   Button).disabled = False
            except NoMatches: pass
            self._spin("")
            if ok and login.session:
                self._err("")
                self._set_session_state("valid")
                display = f"@{login.session.username}" if login.session.username else f"pk:{login.session.user_pk}"
                try: self.query_one("#auth-account", Static).update(display)
                except NoMatches: pass
                
                # Clear all scraped data, thread directories, and inbox caches from previous sessions
                from app.core.db import clear_all_scraped_data, clear_thread_directory
                from app.core.cache import clear_inbox_cache
                clear_all_scraped_data()
                clear_thread_directory()
                clear_inbox_cache()

                self.app.post_message(SessionReady(login.session))
            else:
                err = login.error or "Login cancelled or timed out."
                if "Executable doesn't exist" in err or "not installed" in err.lower():
                    err = "Playwright not installed — run: uv run playwright install chromium"
                self._err(f"✗  {err}")

        self.app.call_from_thread(_done)

    @on(Button.Pressed, "#btn-manual")
    def _press_manual(self) -> None:
        self.app.push_screen(ManualLoginScreen())

    def action_activate_card(self) -> None:
        self._press_gui()

    def action_quit(self) -> None:
        self.app.exit()


class ManualLoginScreen(Screen):
    """Fallback terminal overlay console for manual session cookie entry."""
    
    BINDINGS = [Binding("escape", "app.pop_screen", "Back")]

    def compose(self) -> ComposeResult:
        with Container(id="ml-wrap"):
            with Vertical(id="ml-box"):
                yield Label("◈  SESSION INJECTION CONSOLE")
                yield Static(
                    "Open Instagram.com → F12 → Application → Cookies → copy sessionid value",
                    classes="hint",
                )
                yield Input(placeholder="Paste sessionid here…", id="sid-input", password=True)
                with Horizontal(id="ml-btns"):
                    yield Button("◈  Authenticate", id="btn-auth",   classes="-primary")
                    yield Button("← Back",          id="btn-back-l")
                yield Static("", id="ml-err")

    def on_mount(self) -> None:
        self.query_one("#sid-input", Input).focus()

    @on(Button.Pressed, "#btn-auth")
    def _auth(self) -> None: self._try()
    @on(Input.Submitted)
    def _submit(self, _: Input.Submitted) -> None: self._try()
    @on(Button.Pressed, "#btn-back-l")
    def _bk(self) -> None: self.app.pop_screen()

    def _try(self) -> None:
        from app.core.auth import manual_login
        raw = self.query_one("#sid-input", Input).value
        try:
            s = manual_login(raw)
            
            # Clear all scraped data, thread directories, and inbox caches from previous sessions
            from app.core.db import clear_all_scraped_data, clear_thread_directory
            from app.core.cache import clear_inbox_cache
            clear_all_scraped_data()
            clear_thread_directory()
            clear_inbox_cache()

            self.app.post_message(SessionReady(s))
        except ValueError as exc:
            self.query_one("#ml-err", Static).update(f"✗  {exc}")
