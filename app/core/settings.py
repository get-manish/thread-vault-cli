from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False
    )

    app_name: str = "thread-vault-cli"

    debug: bool = False

    cache_dir: str = "cache"
    data_dir: str = "data"
    logs_dir: str = "logs"

    request_timeout: int = 30

    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/121 Safari/537.36"
    )
