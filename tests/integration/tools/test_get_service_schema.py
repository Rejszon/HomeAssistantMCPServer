"""Check the service schema contract through the MCP client."""

from unittest.mock import AsyncMock

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport

pytestmark = pytest.mark.anyio


async def test_light_profile_and_full_entity_capabilities_shape_the_result(
    mcp_client: Client[FastMCPTransport],
    ha_client: AsyncMock,
) -> None:
    arguments = {"domain": "light", "service": "turn_on", "entity_id": "light.kitchen"}
    result = await mcp_client.call_tool("get_service_schema", arguments)

    assert not result.is_error
    data = result.structured_content
    assert data is not None
    assert data["name"] == "Turn on light"
    assert data["entity_id"] == "light.kitchen"
    assert "target" not in data
    parameters = data["parameters"]
    # The entity profile hides supported_features, but the schema still needs its bits.
    assert set(parameters) == {"brightness_pct", "transition"}
    assert parameters["brightness_pct"]["selector_type"] == "number"
    assert parameters["brightness_pct"]["field_details"] == {
        "min": 0,
        "max": 100,
        "unit_of_measurement": "%",
    }
    assert parameters["brightness_pct"]["description"]
    assert all("filter" not in parameter for parameter in parameters.values())
    ha_client.get_state.assert_awaited_once_with("light.kitchen")


async def test_unprofiled_service_returns_general_schema(
    mcp_client: Client[FastMCPTransport],
) -> None:
    result = await mcp_client.call_tool(
        "get_service_schema", {"domain": "climate", "service": "set_temperature"}
    )

    assert result.structured_content is not None
    data = result.structured_content
    assert data["entity_id"] is None
    assert "target" not in data
    assert data["parameters"] == {
        "temperature": {
            "required": False,
            "selector_type": "number",
            "field_details": {"min": 5, "max": 30},
        }
    }


async def test_invalid_entity_id_is_rejected_before_fetching_catalog(
    mcp_client: Client[FastMCPTransport],
    ha_client: AsyncMock,
) -> None:
    result = await mcp_client.call_tool(
        "get_service_schema",
        {"domain": "light", "service": "turn_on", "entity_id": "kitchen"},
        raise_on_error=False,
    )

    assert result.is_error
    ha_client.get_services.assert_not_awaited()
