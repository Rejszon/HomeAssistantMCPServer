"""Check action execution through the MCP client."""

from unittest.mock import AsyncMock

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport

from ha_mcp.external.ha_models import HAEntityState

pytestmark = pytest.mark.anyio


async def test_posts_action_and_returns_changes_for_the_target(
    mcp_client: Client[FastMCPTransport], ha_client: AsyncMock, ha_state: HAEntityState
) -> None:
    ha_state.attributes["color_temp_kelvin"] = 2700
    attributes = {**ha_state.attributes, "brightness": 153, "friendly_name": "Updated"}
    del attributes["color_temp_kelvin"]
    changed = ha_state.model_copy(update={"attributes": attributes})
    unrelated = ha_state.model_copy(update={"entity_id": "light.other", "state": "off"})
    ha_client.call_service.return_value = [unrelated, changed]

    result = await mcp_client.call_tool(
        "call_service",
        {
            "domain": "light",
            "service": "turn_on",
            "entity_id": "light.kitchen",
            "data": {"brightness_pct": 60},
        },
    )

    ha_client.get_state.assert_awaited_once_with("light.kitchen")
    ha_client.call_service.assert_awaited_once_with(
        "light", "turn_on", {"entity_id": "light.kitchen", "brightness_pct": 60}
    )
    assert result.structured_content == {
        "domain": "light",
        "service": "turn_on",
        "entity_id": "light.kitchen",
        "state": "on",
        "changed_attributes": {"brightness": 153},
        "removed_attributes": ["color_temp_kelvin"],
    }


async def test_action_in_unprofiled_domain_can_return_no_observed_change(
    mcp_client: Client[FastMCPTransport], ha_client: AsyncMock, ha_state: HAEntityState
) -> None:
    ha_client.get_state.side_effect = None
    ha_client.get_state.return_value = ha_state.model_copy(update={"entity_id": "climate.kitchen"})

    result = await mcp_client.call_tool(
        "call_service",
        {
            "domain": "climate",
            "service": "set_temperature",
            "entity_id": "climate.kitchen",
            "data": {"temperature": 22},
        },
    )

    ha_client.call_service.assert_awaited_once_with(
        "climate", "set_temperature", {"entity_id": "climate.kitchen", "temperature": 22}
    )
    assert result.structured_content == {
        "domain": "climate",
        "service": "set_temperature",
        "entity_id": "climate.kitchen",
        "state": None,
        "changed_attributes": {},
        "removed_attributes": [],
    }
