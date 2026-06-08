"""app/tui/widgets/logo.py — Responsive ASCII Logo Widget."""
from __future__ import annotations
from textual.widget import Widget
from textual.widgets import Static

_FULL_LOGO = (
    "████████╗██╗  ██╗██████╗ ███████╗ █████╗ ██████╗\n"
    "╚══██╔══╝██║  ██║██╔══██╗██╔════╝██╔══██╗██╔══██╗\n"
    "   ██║   ███████║██████╔╝█████╗  ███████║██║  ██║\n"
    "   ██║   ██╔══██║██╔══██╗██╔══╝  ██╔══██║██║  ██║\n"
    "   ██║   ██║  ██║██║  ██║███████╗██║  ██║██████╔╝\n"
    "   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═════╝ \n"
    "          ██╗   ██╗ █████╗ ██╗   ██╗██╗  ████████╗\n"
    "          ██║   ██║██╔══██╗██║   ██║██║  ╚══██╔══╝\n"
    "          ██║   ██║███████║██║   ██║██║     ██║   \n"
    "          ╚██╗ ██╔╝██╔══██║██║   ██║██║     ██║   \n"
    "           ╚████╔╝ ██║  ██║╚██████╔╝███████╗██║   \n"
    "            ╚═══╝  ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  "
)

_COMPACT_LOGO = (
    "═╦═╦ ╦╦═╗╔═╗╔═╗╔╦╗  ╦  ╦╔═╗╦ ╦╦  ╔╦╗\n"
    " ║ ║ ║╠╦╝║╣ ╠═╣ ║║  ╚╗╔╝╠═╣║ ║║   ║ \n"
    " ╩ ╚═╝╩╚═╚═╝╩ ╩═╩╝   ╚╝ ╩ ╩╚═╝╩═╜ ╩ "
)

_NARROW_LOGO = (
    "⚡ THREAD VAULT ⚡"
)

class LogoWidget(Static):
    """Responsive logo that renders appropriate ASCII art depending on container width."""

    def on_mount(self) -> None:
        self.watch(self, "size", self._update_logo)

    def _update_logo(self) -> None:
        width = self.size.width
        if width <= 0:
            # Fallback to left panel width limit on startup
            width = 44

        # Select logo based on container width
        if width >= 54:
            self.update(_FULL_LOGO)
        elif width >= 38:
            self.update(_COMPACT_LOGO)
        else:
            self.update(_NARROW_LOGO)
