"""Check the security policy through the MCP interface."""

from unittest.mock import AsyncMock

import pytest
from fastmcp import Client
from fastmcp.client.transports import FastMCPTransport

from ha_mcp.external.ha_models import HAServiceDefinition, HAServiceDomain

pytestmark = pytest.mark.anyio


async def test_blocked_domain_is_hidden_and_direct_requests_are_rejected(
    mcp_client: Client[FastMCPTransport], ha_client: AsyncMock, ha_services: list[HAServiceDomain]
) -> None:
    ha_services.append(
        HAServiceDomain(
            domain="homeassistant", services={"turn_on": HAServiceDefinition(target={})}
        )
    )

    catalog = await mcp_client.call_tool("list_services", {})
    assert catalog.structured_content is not None
    assert {item["domain"] for item in catalog.structured_content["result"]} == {"climate", "light"}

    filtered = await mcp_client.call_tool("list_services", {"domain": "homeassistant"})
    assert filtered.structured_content == {"result": []}

    arguments = {"domain": "homeassistant", "service": "turn_on", "entity_id": "light.kitchen"}
    for tool in ("get_service_schema", "call_service"):
        result = await mcp_client.call_tool(tool, arguments, raise_on_error=False)
        assert result.is_error
        assert any(
            block.type == "text" and "Action domain 'homeassistant' is blocked" in block.text
            for block in result.content
        )

    ha_client.get_services.assert_awaited_once_with()
    ha_client.get_state.assert_not_awaited()
    ha_client.call_service.assert_not_awaited()
