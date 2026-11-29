"""Tool for reading a Home Assistant entity state."""

from fastmcp import Context

from ha_mcp.api.context import AppContext


async def get_entity_state(ctx: Context, entity_id: str) -> str:
    """Return a placeholder for reading one Home Assistant entity state.

    This MVP stub does not contact Home Assistant or return a real state.

    Args:
        entity_id: Full entity identifier, for example "light.kitchen".

    Returns:
        A diagnostic message identifying the requested entity.
    """
    app: AppContext = ctx.lifespan_context["app"]
    return await app.service.get_entity_state(entity_id)
