"""Composition and entry point of the Home Assistant MCP server."""

import logging
from collections.abc import AsyncIterator

import anyio
from fastmcp import FastMCP
from fastmcp.server.lifespan import lifespan

from ha_mcp.api.context import AppContext
from ha_mcp.api.middleware.tool_logging import ToolLoggingMiddleware
from ha_mcp.api.tools import register_tools
from ha_mcp.config.cli import load_settings
from ha_mcp.config.logging import configure_logging
from ha_mcp.config.settings import Settings
from ha_mcp.domain.security import SecurityPolicy
from ha_mcp.domain.service import HomeAssistantService
from ha_mcp.external.ha_client import HomeAssistantClient

logger = logging.getLogger(__name__)


def create_server(settings: Settings) -> FastMCP:
    """Create and configure the server."""

    @lifespan
    async def app_lifespan(_: FastMCP) -> AsyncIterator[dict[str, AppContext]]:
        """Create shared dependencies and close them when the server stops."""
        client = HomeAssistantClient(settings)

        try:
            app = AppContext(
                client=client,
                service=HomeAssistantService(
                    client=client,
                    security=SecurityPolicy(
                        read_only=settings.read_only,
                        blocked_domains=settings.blocked_domains,
                    ),
                ),
            )
            logger.info("Server initialized")
            yield {"app": app}
        finally:
            with anyio.CancelScope(shield=True):
                await client.aclose()

            logger.info("Server closed")

    server = FastMCP(
        name="Home Assistant MCP",
        instructions=(
            "This server provides access to Home Assistant entities and actions. "
            "Use its tools to discover entities, read their current states, and execute "
            "actions requested by the user. "
            "Use list_entities to discover available entities and their exact entity IDs. "
            "Use get_entity_state to retrieve the current state of a specific entity. "
            "Use list_services to discover available service domains, exact action names "
            "and any available display names and descriptions. "
            "Use get_service_schema with the domain and service from list_services to inspect "
            "action parameters. Include entity_id to check a specific target's capabilities. "
            "Use call_service to invoke a Home Assistant action with domain, service "
            "and one entity_id. Pass action parameters in data. "
            "Use exact identifiers returned by the tools. Do not invent entity IDs or "
            "claim to know current states without retrieving them. If the requested "
            "target or action is ambiguous, ask the user to clarify before executing it."
        ),
        lifespan=app_lifespan,
        middleware=[ToolLoggingMiddleware()],
    )

    register_tools(server)
    return server


def main() -> None:
    """Load configuration and run the MCP server."""
    settings = load_settings()
    configure_logging(
        tool_level=settings.tool_log_level,
        system_level=settings.system_log_level,
    )
    server = create_server(settings)
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
