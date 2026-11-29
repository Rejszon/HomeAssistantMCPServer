"""Shared configuration for server tests."""

import pytest
from pydantic import AnyHttpUrl, SecretStr

from ha_mcp.config.settings import Settings


@pytest.fixture
def anyio_backend() -> str:
    """Run asynchronous tests on the backend used by FastMCP."""
    return "asyncio"


@pytest.fixture
def settings() -> Settings:
    """Use explicit test settings without loading a local .env file."""
    return Settings(
        ha_url=AnyHttpUrl("http://homeassistant.test:8123"),
        ha_token=SecretStr("test-token"),
        read_only=True,
        _env_file=None,
    )
