"""Centralized application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configurable application settings.

    Values are loaded from environment variables / a `.env` file.
    Never hardcode secrets here — this class only defines shape and defaults.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # AI
    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-6"
    claude_max_tokens: int = 2000

    # Database
    database_url: str = "postgresql+psycopg2://docai_user:docai_pass@localhost:5432/docai"

    # App
    app_env: str = "development"
    log_level: str = "INFO"
    max_upload_size_mb: int = 15
    upload_dir: str = "./data/uploads"

    # OCR
    tesseract_cmd: str = ""

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (avoids re-parsing env on every call)."""
    return Settings()
