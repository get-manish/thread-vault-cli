"""
Thread Vault CLI package.

Production-grade asynchronous Instagram DM management tooling with:
- Inbox discovery and caching
- Message scraping
- Parallel unsending workflows
- Persistent resumable state
- Structured logging
- Graceful shutdown orchestration
"""

from __future__ import annotations

__all__: list[str] = [
    "APP_NAME",
    "__version__",
]

__version__: str = "0.1.0"
APP_NAME: str = "thread-vault-cli"