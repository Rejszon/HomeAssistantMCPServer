"""Tool for listing Home Assistant entities."""

from fastmcp import Context

from ha_mcp.api.context import AppContext


async def list_entities(ctx: Context, domain: str | None = None) -> str:
    """Return a placeholder for listing Home Assistant entities.

    This MVP stub does not contact Home Assistant or return real entities.

    Args:
        domain: Optional entity domain, such as "light" or "sensor".
            Omit it to request entities from all domains.

    Returns:
        A diagnostic message describing the requested operation.
    """
    app: AppContext = ctx.lifespan_context["app"]
    return await app.service.list_entities(domain)
