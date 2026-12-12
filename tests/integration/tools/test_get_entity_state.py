"""Tests of entity state output, input validation and MCP tool errors."""

from unittest.mock import AsyncMock

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport

from ha_mcp.external.ha_models import HAEntityState

pytestmark = pytest.mark.anyio


async def test_returns_profiled_state_with_attribute_descriptions(
    mcp_client: Client[FastMCPTransport],
) -> None:
    result = await mcp_client.call_tool("get_entity_state", {"entity_id": "light.kitchen"})

    assert not result.is_error
    assert result.structured_content is not None
    assert result.structured_content["entity_id"] == "light.kitchen"
    assert result.structured_content["domain"] == "light"
    assert result.structured_content["name"] == "Kitchen light"
    assert result.structured_content["state"] == "on"
    assert result.structured_content["attributes"] == {
        "brightness": 128,
        "supported_color_modes": ["brightness"],
        "color_mode": "brightness",
    }
    descriptions = result.structured_content["attribute_descriptions"]
    assert set(descriptions) == {"brightness", "supported_color_modes", "color_mode"}
    assert all(
        isinstance(description, str) and description for description in descriptions.values()
    )
    assert "last_changed" not in result.structured_content
    assert "last_updated" not in result.structured_content


async def test_domain_without_profile_returns_all_attributes(
    mcp_client: Client[FastMCPTransport],
) -> None:
    result = await mcp_client.call_tool(
        "get_entity_state", {"entity_id": "sensor.room_temperature"}
    )

    assert not result.is_error
    assert result.structured_content == {
        "entity_id": "sensor.room_temperature",
        "domain": "sensor",
        "name": "Room temperature",
        "state": "21.5",
        "attributes": {"friendly_name": "Room temperature", "unit_of_measurement": "°C"},
        "attribute_descriptions": {},
    }


@pytest.mark.parametrize("state", ["unknown", "unavailable"])
async def test_unknown_and_unavailable_are_successful_states(
    mcp_client: Client[FastMCPTransport], ha_client: AsyncMock, ha_state: HAEntityState, state: str
) -> None:
    ha_client.get_state.side_effect = None
    ha_client.get_state.return_value = ha_state.model_copy(update={"state": state})

    result = await mcp_client.call_tool("get_entity_state", {"entity_id": "light.kitchen"})

    assert not result.is_error
    assert result.structured_content is not None
    assert result.structured_content["state"] == state


@pytest.mark.parametrize("entity_id", ["kitchen", "light.", "light.kitchen.extra", "Light.kitchen"])
async def test_invalid_entity_id_is_rejected_before_calling_ha(
    mcp_client: Client[FastMCPTransport], ha_client: AsyncMock, entity_id: str
) -> None:
    result = await mcp_client.call_tool(
        "get_entity_state", {"entity_id": entity_id}, raise_on_error=False
    )

    assert result.is_error
    ha_client.get_state.assert_not_awaited()


async def test_missing_entity_is_an_mcp_tool_error(mcp_client: Client[FastMCPTransport]) -> None:
    result = await mcp_client.call_tool(
        "get_entity_state", {"entity_id": "light.missing"}, raise_on_error=False
    )

    assert result.is_error
    assert any(
        block.type == "text" and "Home Assistant entity not found: light.missing" in block.text
        for block in result.content
    )
