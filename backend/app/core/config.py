"""Application settings, read from environment variables or a .env file."""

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
    cors_origins: list[str] = []
    timezone: str = "Europe/Berlin"


@lru_cache
def get_settings() -> Settings:
    return Settings()
