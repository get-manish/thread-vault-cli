"""app/tui/widgets/thread_list.py — Polished and robust thread list component."""
from __future__ import annotations
from rich.text import Text
from textual.widgets import DataTable
from app.tui.helpers import ltr, trunc, humanize_ts

class ThreadListTable(DataTable):
    """Consistent, robust table for listing thread targets with high typography standards."""

    def on_mount(self) -> None:
        self.cursor_type = "row"
        self.add_column("Icon", width=3)
        self.add_column("Name", width=None)
        self.add_column("Thread ID", width=22)
        self.add_column("Active Time", width=16)

    def populate_threads(self, threads: list[dict] | list[any]) -> None:
        """Populate the table with a standardized row formatting.

        Handles RTL issues, truncates overflow dynamically, and ensures alignment.
        """
        self.clear()
        
        # Calculate available width for name column dynamically
        width = self.size.width or self.app.size.width
        if width <= 0:
            width = 120  # standard fallback
        
        # Subtract width of other columns and table borders/padding
        non_name_width = 3 + 22 + 16 + 6
        available_name_width = max(15, width - non_name_width)
        # Limit max name width to 36 to maintain layout proportions
        name_limit = min(36, available_name_width)

        for e in threads:
            if isinstance(e, dict):
                tid = e.get("thread_id", "")
                title = e.get("thread_title", "Unknown Chat")
                users = e.get("users", [])
                last_active = e.get("last_activity_at", 0)
            else:
                tid = getattr(e, "thread_id", "")
                title = getattr(e, "thread_title", "Unknown Chat")
                users = getattr(e, "users", [])
                last_active = getattr(e, "last_activity_at", 0)

            # Group vs individual icon
            icon_char = "◈" if len(users) >= 2 else "◎"
            icon_style = "bold #bf00ff" if len(users) >= 2 else "bold #00e5c8"
            icon = Text(icon_char, style=icon_style, justify="center")

            # Name primary field - wrapped with bidirectional isolation
            name_text = trunc(ltr(title), name_limit)
            name = Text(name_text, style="bold #00e5c8")

            # Thread ID secondary field
            tid_text = trunc(str(tid), 20)
            tid_val = Text(tid_text, style="#1e3344")

            # Active time right-aligned
            ts_str = humanize_ts(last_active) if last_active else "—"
            active_time = Text(ts_str, style="#00aa88", justify="right")

            self.add_row(icon, name, tid_val, active_time, key=str(tid))
