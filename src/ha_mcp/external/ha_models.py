"""Home Assistant API payloads used by the HTTP client."""

from pydantic import AwareDatetime, BaseModel, ConfigDict, JsonValue


class HAEntityState(BaseModel):
    """One HA state, also used for items returned by GET /api/states.

    State values stay textual, including numeric sensor readings, ``unknown``
    and ``unavailable``. Domain-specific attributes and additional metadata
    are preserved without applying the MCP server's entity profiles.
    """

    model_config = ConfigDict(extra="allow")

    entity_id: str
    state: str
    attributes: dict[str, JsonValue]
    last_changed: AwareDatetime
    last_updated: AwareDatetime
    last_reported: AwareDatetime | None = None
