from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Read from the environment first, then from `.env` at the repo root."""

    model_config = SettingsConfigDict(
        env_prefix="SMART_LENS_",
        env_file=REPO_ROOT / ".env",
        # .env.example has names and no values, so a fresh copy must mean "use the defaults".
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
    )

    vlm_provider: Literal["mock", "gemini", "local_mlx"] = "mock"
    cloud_consent: bool = False
    # The alias replaces the prefix: this one is read as GEMINI_API_KEY.
    gemini_api_key: SecretStr | None = Field(default=None, validation_alias="GEMINI_API_KEY")


@lru_cache
def get_settings() -> Settings:
    return Settings()
