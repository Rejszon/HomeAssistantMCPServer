"""Tests of the server's public MCP interface."""

import pytest
from fastmcp import Client

from ha_mcp.api.server import create_server
from ha_mcp.config.settings import Settings


@pytest.mark.anyio
async def test_server_exposes_expected_tools(settings: Settings) -> None:
    """An MCP client can connect and discover the expected application tools."""
    async with Client(create_server(settings)) as client:
        tools = await client.list_tools()

    assert sorted(tool.name for tool in tools) == [
        "call_service",
        "get_entity_state",
        "get_service_schema",
        "list_entities",
        "list_services",
    ]
