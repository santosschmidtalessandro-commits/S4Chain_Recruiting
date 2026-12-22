"""Application settings, read from environment variables or a .env file."""

import secrets
import warnings
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_", env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    environment: Literal["development", "production"] = "development"
    database_url: str = f"sqlite:///{(BASE_DIR / 'app.db').as_posix()}"
    secret_key: str = ""
    token_minutes: int = 480
    cors_origins: list[str] = []
    retention_days: int = 180
    availability_check_days: int = 60
    timezone: str = "Europe/Berlin"
    ted_api_url: str = "https://api.ted.europa.eu/v3/notices/search"
    ted_query: str = (
        "FT~(SAP) AND buyer-country IN (DEU AUT CHE) "
        "AND notice-type IN (cn-standard cn-social cn-desg pin-cfc-standard pin-cfc-social pin-only)"
    )
    ted_max_notices: int = 500

    def model_post_init(self, _context: object) -> None:
        if len(self.secret_key) >= 32:
            return
        if self.environment == "production":
            raise ValueError("APP_SECRET_KEY must be set to at least 32 characters in production.")
        warnings.warn(
            "APP_SECRET_KEY is not set. A temporary key is used, so sign-ins end when the server restarts.",
            stacklevel=2,
        )
        self.secret_key = secrets.token_urlsafe(48)


@lru_cache
def get_settings() -> Settings:
    return Settings()
