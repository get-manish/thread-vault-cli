"""
Application configuration management using pydantic-settings.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import (
    DEFAULT_APP_ID,
    DEFAULT_CACHE_DIRECTORY,
    DEFAULT_DATA_DIRECTORY,
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_LOG_DIRECTORY,
    DEFAULT_PAGE_SIZE,
    DEFAULT_USER_AGENT,
)
from app.core.exceptions import ConfigurationError


class Settings(BaseSettings):
    """
    Strongly-typed application settings loaded from environment variables.
    """

    instagram_session_id: str = Field(
        default="",
        alias="THREAD_VAULT_INSTAGRAM_SESSION_ID",
        description="Instagram sessionid cookie value.",
    )

    instagram_app_id: str = Field(
        default=DEFAULT_APP_ID,
        alias="THREAD_VAULT_INSTAGRAM_APP_ID",
        description="Instagram X-IG-App-ID header value.",
    )

    user_agent: str = Field(
        default=DEFAULT_USER_AGENT,
        alias="THREAD_VAULT_USER_AGENT",
        description="HTTP user-agent for Instagram requests.",
    )

    base_data_directory: Path = Field(
        default=DEFAULT_DATA_DIRECTORY,
        alias="THREAD_VAULT_DATA_DIR",
        description="Persistent workflow data directory.",
    )

    base_cache_directory: Path = Field(
        default=DEFAULT_CACHE_DIRECTORY,
        alias="THREAD_VAULT_CACHE_DIR",
        description="Persistent cache directory.",
    )

    base_log_directory: Path = Field(
        default=DEFAULT_LOG_DIRECTORY,
        alias="THREAD_VAULT_LOG_DIR",
        description="Structured logging directory.",
    )

    request_timeout_seconds: float = Field(
        default=DEFAULT_HTTP_TIMEOUT_SECONDS,
        alias="THREAD_VAULT_REQUEST_TIMEOUT_SECONDS",
        ge=1.0,
        le=300.0,
        description="HTTP request timeout.",
    )

    inbox_page_size: int = Field(
        default=DEFAULT_PAGE_SIZE,
        alias="THREAD_VAULT_INBOX_PAGE_SIZE",
        ge=1,
        le=100,
        description="Inbox pagination size.",
    )

    max_retry_attempts: int = Field(
        default=5,
        alias="THREAD_VAULT_MAX_RETRY_ATTEMPTS",
        ge=1,
        le=20,
        description="Maximum retry attempts for recoverable failures.",
    )

    concurrency_limit: int = Field(
        default=5,
        alias="THREAD_VAULT_CONCURRENCY_LIMIT",
        ge=1,
        le=100,
        description="Maximum async concurrency limit.",
    )

    scraper_poll_interval_seconds: float = Field(
        default=1.2,
        alias="THREAD_VAULT_SCRAPER_POLL_INTERVAL_SECONDS",
        ge=0.1,
        le=60.0,
        description="Delay between scraper page fetches.",
    )

    unsender_idle_wait_seconds: float = Field(
        default=3.0,
        alias="THREAD_VAULT_UNSENDER_IDLE_WAIT_SECONDS",
        ge=0.1,
        le=60.0,
        description="Idle wait when unsender queue is empty.",
    )

    missing_queue_wait_seconds: float = Field(
        default=2.0,
        alias="THREAD_VAULT_MISSING_QUEUE_WAIT_SECONDS",
        ge=0.1,
        le=60.0,
        description="Wait duration when queue file is unavailable.",
    )

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = Field(
        default="INFO",
        alias="THREAD_VAULT_LOG_LEVEL",
        description="Application log verbosity.",
    )

    json_logging: bool = Field(
        default=False,
        alias="THREAD_VAULT_JSON_LOGGING",
        description="Enable JSON structured logging output.",
    )

    dry_run: bool = Field(
        default=False,
        alias="THREAD_VAULT_DRY_RUN",
        description="Prevent destructive unsend operations.",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_assignment=True,
    )

    @property
    def user_pk(self) -> str:
        """
        Derive the Instagram user primary key from the session id.
        """

        if ":" not in self.instagram_session_id:
            raise ConfigurationError(
                "Invalid Instagram session id format.",
                context={
                    "expected": "<user_pk>:<session_token>",
                },
            )

        return self.instagram_session_id.split(":", maxsplit=1)[0]

    @property
    def inbox_cache_path(self) -> Path:
        """
        Full inbox cache file path.
        """

        return self.base_cache_directory / "inbox_cache.json"

    @property
    def user_cache_path(self) -> Path:
        """
        Full user cache file path.
        """

        return self.base_cache_directory / "user.json"

    @field_validator(
        "base_data_directory",
        "base_cache_directory",
        "base_log_directory",
        mode="before",
    )
    @classmethod
    def _expand_directory(cls, value: str | Path) -> Path:
        """
        Normalize and expand filesystem paths.
        """

        return Path(value).expanduser().resolve()

    @field_validator("instagram_session_id")
    @classmethod
    def _strip_session_id(cls, value: str) -> str:
        """
        Normalize whitespace from session identifiers.
        """

        return value.strip()

    def ensure_directories(self) -> None:
        """
        Ensure all required filesystem directories exist.
        """

        directories = (
            self.base_data_directory,
            self.base_cache_directory,
            self.base_log_directory,
        )

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Cached application settings factory.
    """

    settings = Settings()
    settings.ensure_directories()
    return settings
