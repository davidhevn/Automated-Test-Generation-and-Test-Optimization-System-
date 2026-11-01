"""Application settings loaded from environment variables / ``.env`` (pydantic-settings)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

APP_VERSION = "0.1.0"


class Settings(BaseSettings):
    """Runtime configuration. Defaults are safe for offline use (mock LLM, SQLite file)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: Literal["mock", "gemini"] = "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    database_url: str = "sqlite:///./autotestopt.db"
    faults: str = ""
    app_version: str = APP_VERSION

    @property
    def active_faults(self) -> frozenset[str]:
        """Normalised set of enabled seeded-fault IDs, e.g. ``{"F01", "F05"}``."""
        ids = (part.strip().upper().replace("-", "") for part in self.faults.split(","))
        return frozenset(i for i in ids if i)


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
