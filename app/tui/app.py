"""app/tui/app.py — Root TUI Application Class."""
from __future__ import annotations

from textual import on
from textual.app import App
from textual.binding import Binding

from app.core.cache import ensure_dirs
from app.tui.theme import MAIN_CSS
from app.tui.screens.auth import AuthScreen, StartupScreen
from app.tui.screens.explorer import ThreadExplorerScreen
from app.tui.messages import SessionReady


class VaultApp(App):
    """Root application class managing screen stack lifecycle and initialization."""

    TITLE    = "THREAD VAULT  ◈  Intelligence Console  v1.0"
    CSS      = MAIN_CSS
    BINDINGS = [Binding("ctrl+c", "quit", "Quit", show=False)]

    def on_mount(self) -> None:
        ensure_dirs()
        from app.core.db import init_db
        init_db()
        self.push_screen(StartupScreen())

    @on(SessionReady)
    def on_session_ready(self, e: SessionReady) -> None:
        """Named on_session_ready — NOT _ready (Textual internal)."""
        while len(self.screen_stack) > 1:
            self.pop_screen()
        self.push_screen(ThreadExplorerScreen(e.session, force_refresh=False))

    def action_quit(self) -> None:
        self.exit()

