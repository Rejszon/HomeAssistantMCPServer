"""Exercise discovery through the MCP boundary and bundled profiles."""

from unittest.mock import AsyncMock

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport

pytestmark = pytest.mark.anyio


async def test_returns_compact_summaries_with_bundled_profile_overrides(
    mcp_client: Client[FastMCPTransport],
    ha_client: AsyncMock,
) -> None:
    result = await mcp_client.call_tool("list_services", {})

    assert not result.is_error
    assert result.structured_content is not None
    summaries = result.structured_content["result"]
    assert [(item["domain"], item["service"]) for item in summaries] == [
        ("climate", "set_temperature"),
        ("light", "turn_off"),
        ("light", "turn_on"),
    ]
    assert all(set(item) == {"domain", "service", "name", "description"} for item in summaries)
    assert summaries[0]["name"] == "Set temperature"
    assert summaries[0]["description"] == "Set the target temperature"
    assert summaries[1]["name"] == "HA turn off"
    assert summaries[2]["name"] == "Turn on light"
    assert summaries[2]["description"]
    assert summaries[2]["description"] != "HA turn on description"
    ha_client.get_services.assert_awaited_once_with()


@pytest.mark.parametrize(
    ("domain", "expected_ids"),
    [
        ("light", [("light", "turn_off"), ("light", "turn_on")]),
        ("climate", [("climate", "set_temperature")]),
        ("missing", []),
    ],
)
async def test_domain_argument_filters_results(
    mcp_client: Client[FastMCPTransport],
    domain: str,
    expected_ids: list[tuple[str, str]],
) -> None:
    result = await mcp_client.call_tool("list_services", {"domain": domain})

    assert not result.is_error
    assert result.structured_content is not None
    assert [
        (item["domain"], item["service"]) for item in result.structured_content["result"]
    ] == expected_ids


async def test_empty_ha_catalog_returns_an_empty_result(
    mcp_client: Client[FastMCPTransport],
    ha_client: AsyncMock,
) -> None:
    ha_client.get_services.return_value = []

    result = await mcp_client.call_tool("list_services", {})

    assert not result.is_error
    assert result.structured_content == {"result": []}


async def test_invalid_domain_type_is_rejected_before_calling_ha(
    mcp_client: Client[FastMCPTransport],
    ha_client: AsyncMock,
) -> None:
    result = await mcp_client.call_tool("list_services", {"domain": 42}, raise_on_error=False)

    assert result.is_error
    ha_client.get_services.assert_not_awaited()
