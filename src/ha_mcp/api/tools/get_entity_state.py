"""Tool for reading a Home Assistant entity state."""

from typing import Annotated

from fastmcp import Context
from fastmcp.exceptions import ToolError
from pydantic import Field

from ha_mcp.api.context import AppContext
from ha_mcp.domain.errors import HomeAssistantClientError
from ha_mcp.domain.models.entity_models import EntityStateResult


async def get_entity_state(
    ctx: Context,
    entity_id: Annotated[str, Field(pattern=r"^[a-z0-9_]+\.[a-z0-9_]+$")],
) -> EntityStateResult:
    """Read the current state and selected attributes of an exact HA entity.

    Args:
        entity_id: Full entity identifier returned by list_entities, for example
            "light.kitchen". Use the domain.object_id format.

    Returns:
        Entity identity, textual state, attributes selected by the domain
        profile and available attribute descriptions. Without a domain profile,
        all attributes are returned. States unknown and unavailable are valid
        results; a missing entity or connection failure is reported as an error.
    """
    app: AppContext = ctx.lifespan_context["app"]
    try:
        return await app.service.get_entity_state(entity_id)
    except HomeAssistantClientError as error:
        raise ToolError(str(error)) from error
