"""app/core/unsend.py — Thin shim. Core logic lives in pipeline.unsend_worker."""
from __future__ import annotations

# Re-export for backward compatibility with any direct imports
from app.core.pipeline import unsend_worker, RateLimitManager

__all__ = ["unsend_worker", "RateLimitManager"]
