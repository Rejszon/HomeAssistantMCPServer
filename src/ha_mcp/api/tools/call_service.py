"""Tool for calling a Home Assistant service."""

from typing import Any

from fastmcp import Context

from ha_mcp.api.context import AppContext


async def call_service(
    ctx: Context,
    domain: str,
    action: str,
    data: dict[str, Any] | None = None,
) -> str:
    """Return a placeholder without executing a Home Assistant action.

    This MVP stub does not change entity states or contact Home Assistant.

    Args:
        domain: Action domain, for example "light".
        action: Action name within the domain, for example "turn_on".
        data: Optional service arguments, for example
            {"entity_id": "light.kitchen"}.

    Returns:
        A diagnostic message confirming that no action was performed.
    """
    app: AppContext = ctx.lifespan_context["app"]
    return await app.service.execute_action(domain, action, data)
