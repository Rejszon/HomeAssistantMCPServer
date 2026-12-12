"""Run tool integration tests through MCP using a mocked HA boundary."""

from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport

from ha_mcp.api.server import create_server
from ha_mcp.config.settings import Settings
from ha_mcp.domain.contract import HomeAssistantClientContract


@pytest.fixture
async def mcp_client(
    settings: Settings, ha_client: AsyncMock, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[Client[FastMCPTransport]]:
    def create_client(settings: Settings) -> HomeAssistantClientContract:
        return ha_client

    monkeypatch.setattr("ha_mcp.api.server.FakeHomeAssistantClient", create_client)
    async with Client(FastMCPTransport(create_server(settings))) as client:
        yield client
