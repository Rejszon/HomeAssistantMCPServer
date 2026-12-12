"""Tool for discovering Home Assistant service actions."""

from fastmcp import Context
from fastmcp.exceptions import ToolError

from ha_mcp.api.context import AppContext
from ha_mcp.domain.exceptions import HomeAssistantError
from ha_mcp.domain.models.service_models import ServiceSummary


async def list_services(ctx: Context, domain: str | None = None) -> list[ServiceSummary]:
    """Discover Home Assistant actions and their exact domain and service names.

    Args:
        domain: Optional exact service domain, such as "light" or "climate".
            Omit it to request actions from all domains.

    Returns:
        Actions allowed by the server's service profiles, sorted by domain and
        service name, with any available display names and descriptions.
        Returns an empty list when no allowed actions match the requested domain.
    """
    app: AppContext = ctx.lifespan_context["app"]
    try:
        return await app.service.list_services(domain)
    except HomeAssistantError as error:
        raise ToolError(str(error)) from error
