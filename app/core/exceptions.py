"""
Custom exception hierarchy for Thread Vault CLI.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class ThreadVaultError(Exception):
    """
    Base exception for all application-specific errors.
    """

    def __init__(
        self,
        message: str,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.context = dict(context or {})
        super().__init__(message)

    def __str__(self) -> str:
        if not self.context:
            return self.message

        context_repr = ", ".join(f"{key}={value!r}" for key, value in self.context.items())
        return f"{self.message} ({context_repr})"


class ConfigurationError(ThreadVaultError):
    """
    Raised when application configuration is invalid.
    """


class AuthenticationError(ThreadVaultError):
    """
    Raised when Instagram authentication fails.
    """


class AuthorizationError(ThreadVaultError):
    """
    Raised when a request lacks required permissions.
    """


class InstagramAPIError(ThreadVaultError):
    """
    Raised when Instagram returns an unexpected API response.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        response_data: Mapping[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.response_data = dict(response_data or {})

        super().__init__(
            message=message,
            context={
                "status_code": status_code,
            },
        )


class RateLimitError(InstagramAPIError):
    """
    Raised when Instagram rate limits a request.
    """

    def __init__(
        self,
        message: str = "Instagram rate limit encountered.",
        *,
        retry_after_seconds: float | None = None,
        status_code: int | None = None,
        response_data: Mapping[str, Any] | None = None,
    ) -> None:
        self.retry_after_seconds = retry_after_seconds

        super().__init__(
            message=message,
            status_code=status_code,
            response_data=response_data,
        )


class ResourceNotFoundError(ThreadVaultError):
    """
    Raised when a requested resource cannot be found.
    """


class PersistenceError(ThreadVaultError):
    """
    Raised when persistent storage operations fail.
    """


class CacheError(PersistenceError):
    """
    Raised when cache operations fail.
    """


class StateError(PersistenceError):
    """
    Raised when workflow state operations fail.
    """


class SerializationError(PersistenceError):
    """
    Raised when serialization or deserialization fails.
    """


class ValidationError(ThreadVaultError):
    """
    Raised when model or input validation fails.
    """


class WorkflowError(ThreadVaultError):
    """
    Raised for workflow orchestration failures.
    """


class ScraperError(WorkflowError):
    """
    Raised when scraper execution fails.
    """


class UnsenderError(WorkflowError):
    """
    Raised when unsender execution fails.
    """


class GracefulShutdown(SystemExit):
    """
    Internal exception used for cooperative shutdown signaling.
    """

    def __init__(self, code: int = 0) -> None:
        self.code = code
        super().__init__(code)
