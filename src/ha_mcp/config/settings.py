"""Validated application settings loaded from environment variables and `.env`."""

from pydantic import AnyHttpUrl, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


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
    read_only: bool = True
