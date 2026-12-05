from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_DIR / ".env", extra="ignore")

    # Postgres connection strings: pooled for request traffic, direct (unpooled) for bulk
    # loads and DDL. Locally .env points both at the Postgres from compose.yaml (`make db`);
    # on Vercel the Neon integration sets them (with a database branch per preview).
    database_url: str | None = None
    database_url_unpooled: str | None = None

    cors_origins: list[str] = ["http://localhost:5173"]
    # "json" on Vercel (set automatically, see observability.py), "text" locally.
    log_format: Literal["json", "text"] | None = None
    log_level: str = "INFO"
    # Vercel Cron sends `Authorization: Bearer $CRON_SECRET`.
    cron_secret: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
