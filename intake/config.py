"""Settings, read from environment variables (a local .env file is supported)."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Shared secret that Power Automate sends in the X-API-Key header.
    INTAKE_API_KEY: str | None = None

    # OpenAI. Without a key the API still works, using the rule-based engine.
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-6-luna"
    # Sent as reasoning.effort. Leave empty for models that do not take a reasoning setting.
    OPENAI_REASONING_EFFORT: str = "low"
    OPENAI_TIMEOUT_SECONDS: float = Field(default=20.0, gt=0, le=120)

    # Used in drafted replies.
    BUSINESS_NAME: str = "Upward Forge"
    SENDER_NAME: str = "Praise Ekpo"
    BOOKING_LINK: str | None = None

    INTAKE_ENABLE_DOCS: bool = False
    RATE_LIMIT_PER_MINUTE: int = Field(default=30, ge=1, le=1000)
    MAX_BODY_BYTES: int = Field(default=32_000, ge=1_000, le=1_000_000)
    LOG_LEVEL: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
