"""Tool for listing Home Assistant entities."""

from fastmcp import Context
from fastmcp.exceptions import ToolError

from ha_mcp.api.context import AppContext
from ha_mcp.domain.errors import HomeAssistantClientError
from ha_mcp.domain.models.entity_models import EntitySummary


async def list_entities(ctx: Context, domain: str | None = None) -> list[EntitySummary]:
    """Discover Home Assistant entities and their exact identifiers.

    Args:
        domain: Optional exact entity domain, such as "light" or "sensor".
            Omit it to request entities from all domains.

    Returns:
        Entity identifiers, domains and display names. Names fall back to a
        readable object ID when friendly_name is missing or blank. Returns
        an empty list when no entities match the requested domain.
    """
    app: AppContext = ctx.lifespan_context["app"]
    try:
        return await app.service.list_entities(domain)
    except HomeAssistantClientError as error:
        raise ToolError(str(error)) from error
