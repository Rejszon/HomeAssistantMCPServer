"""Tool for calling a Home Assistant service."""

from typing import Annotated

from fastmcp import Context
from fastmcp.exceptions import ToolError
from pydantic import Field

from ha_mcp.api.context import AppContext
from ha_mcp.domain.exceptions import HomeAssistantError
from ha_mcp.domain.models.json_types import JsonObject
from ha_mcp.domain.models.service_models import CallServiceResult


async def call_service(
    ctx: Context,
    domain: str,
    service: str,
    entity_id: Annotated[str, Field(pattern=r"^[a-z0-9_]+\.[a-z0-9_]+$")],
    data: JsonObject | None = None,
) -> CallServiceResult:
    """Execute a Home Assistant action on one entity.

    Args:
        domain: Exact domain returned by list_services, for example "light".
        service: Service name without the domain, for example "turn_on".
        entity_id: One exact target returned by list_entities, for example "light.kitchen".
        data: Optional parameters from get_service_schema for this entity.
            Supply the target only in entity_id.

    Returns:
        Observed changes to the target, with attributes selected by the entity profile.
        The state is null if Home Assistant did not return this entity after the action.
    """
    app: AppContext = ctx.lifespan_context["app"]
    try:
        return await app.service.execute_action(domain, service, entity_id, data)
    except HomeAssistantError as error:
        raise ToolError(str(error)) from error
