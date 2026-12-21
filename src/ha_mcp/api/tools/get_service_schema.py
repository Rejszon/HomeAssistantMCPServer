"""Discover data parameters for one Home Assistant action."""

from typing import Annotated

from fastmcp import Context
from fastmcp.exceptions import ToolError
from pydantic import Field

from ha_mcp.api.context import AppContext
from ha_mcp.domain.exceptions import HomeAssistantError
from ha_mcp.domain.models.service_models import ServiceSchemaResult


async def get_service_schema(
    ctx: Context,
    domain: str,
    service: str,
    entity_id: Annotated[str, Field(pattern=r"^[a-z0-9_]+\.[a-z0-9_]+$")] | None = None,
) -> ServiceSchemaResult:
    """Describe the allowed data parameters for one Home Assistant action.

    Args:
        domain: Exact domain returned by list_services, for example "light".
        service: Service name without the domain, for example "turn_on".
        entity_id: Optional target from list_entities, for example "light.kitchen".
            Omit it for a general schema that may include unsupported parameters.

    Returns:
        A flat map of data parameters with Home Assistant selector types and options.
        When an entity is given, its capabilities narrow the available fields.
    """
    app: AppContext = ctx.lifespan_context["app"]
    try:
        return await app.service.get_service_schema(domain, service, entity_id)
    except HomeAssistantError as error:
        raise ToolError(str(error)) from error
