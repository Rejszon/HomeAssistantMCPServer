"""Validated application settings loaded from environment variables and `.env`."""

from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL", "OFF"]


class Settings(BaseSettings):
    """Application configuration; HA credentials are required at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    ha_url: AnyHttpUrl
    ha_token: SecretStr
    ha_timeout: float = Field(default=10.0, gt=0)
    read_only: bool = False
    blocked_domains: frozenset[str] = frozenset({"homeassistant"})
    tool_log_level: LogLevel = "INFO"
    system_log_level: LogLevel = "INFO"
