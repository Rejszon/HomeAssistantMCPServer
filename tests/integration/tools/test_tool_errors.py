"""Tests of error handling shared by tools that communicate with Home Assistant."""

from unittest.mock import AsyncMock

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport
from pydantic import JsonValue

from ha_mcp.domain.exceptions import HomeAssistantConnectionError

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("tool_name", "arguments", "client_method"),
    [
        pytest.param("list_entities", {}, "get_states", id="list_entities"),
        pytest.param("list_services", {}, "get_services", id="list_services"),
        pytest.param(
            "get_service_schema",
            {"domain": "light", "service": "turn_on"},
            "get_services",
            id="get_service_schema-catalog",
        ),
        pytest.param(
            "get_service_schema",
            {"domain": "light", "service": "turn_on", "entity_id": "light.kitchen"},
            "get_state",
            id="get_service_schema-state",
        ),
        pytest.param(
            "get_entity_state",
            {"entity_id": "light.kitchen"},
            "get_state",
            id="get_entity_state",
        ),
        pytest.param(
            "call_service",
            {"domain": "light", "service": "turn_on", "entity_id": "light.kitchen"},
            "call_service",
            id="call_service",
        ),
    ],
)
async def test_connection_failure_is_an_mcp_tool_error(
    mcp_client: Client[FastMCPTransport],
    ha_client: AsyncMock,
    tool_name: str,
    arguments: dict[str, JsonValue],
    client_method: str,
) -> None:
    getattr(ha_client, client_method).side_effect = HomeAssistantConnectionError(
        "Cannot connect to Home Assistant"
    )

    result = await mcp_client.call_tool(tool_name, arguments, raise_on_error=False)

    assert result.is_error
    assert any(
        block.type == "text" and "Cannot connect to Home Assistant" in block.text
        for block in result.content
    )
