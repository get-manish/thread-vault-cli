"""app/tui/dashboard.py — Monolithic entry-point backward compatibility proxy."""
from __future__ import annotations

# Re-export core root application
from app.tui.app import VaultApp

# Re-export screens
from app.tui.screens.auth import AuthScreen, ManualLoginScreen, StartupScreen
from app.tui.screens.explorer import ThreadExplorerScreen
from app.tui.screens.detail import ThreadDetailScreen
from app.tui.screens.review import ScrapeReviewScreen
from app.tui.screens.execution import ExecutionScreen

# Backward compatibility alias
InboxScreen = ThreadExplorerScreen

# Re-export widgets
from app.tui.widgets import (
    SessionStatusWidget,
    QueueMonitor,
    RateLimitWidget,
    ActivityLogWidget,
    DynamicTypeFilter,
    LogoWidget,
    ThreadListTable,
)

# Re-export messages
from app.tui.messages import SessionReady, ScrapeUpdate, UnsendUpdate, ThreadSelected

