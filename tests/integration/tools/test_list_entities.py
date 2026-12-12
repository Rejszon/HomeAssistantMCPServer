"""Tests of discovery results and errors at the MCP tool boundary."""

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport

pytestmark = pytest.mark.anyio


async def test_returns_entity_summaries_in_structured_content(
    mcp_client: Client[FastMCPTransport],
) -> None:
    result = await mcp_client.call_tool("list_entities", {})

    assert not result.is_error
    assert result.structured_content == {
        "result": [
            {"entity_id": "light.kitchen", "domain": "light", "name": "Kitchen light"},
            {
                "entity_id": "sensor.room_temperature",
                "domain": "sensor",
                "name": "Room temperature",
            },
            {
                "entity_id": "binary_sensor.kitchen_window",
                "domain": "binary_sensor",
                "name": "Kitchen window",
            },
            {
                "entity_id": "switch.coffee_machine",
                "domain": "switch",
                "name": "coffee machine",
            },
        ]
    }


@pytest.mark.parametrize(
    ("domain", "expected_ids"),
    [("sensor", ["sensor.room_temperature"]), ("vacuum", [])],
)
async def test_domain_argument_filters_results(
    mcp_client: Client[FastMCPTransport], domain: str, expected_ids: list[str]
) -> None:
    result = await mcp_client.call_tool("list_entities", {"domain": domain})

    assert not result.is_error
    assert result.structured_content is not None
    assert [entity["entity_id"] for entity in result.structured_content["result"]] == expected_ids
