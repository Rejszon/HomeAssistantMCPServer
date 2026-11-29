"""Registration of the MVP tools."""

from fastmcp import FastMCP

from ha_mcp.api.tools.call_service import call_service
from ha_mcp.api.tools.get_entity_state import get_entity_state
from ha_mcp.api.tools.list_entities import list_entities


def register_tools(server: FastMCP) -> None:
    """Register all MVP tools on the given server."""
    server.tool(list_entities)
    server.tool(get_entity_state)
    server.tool(call_service)
