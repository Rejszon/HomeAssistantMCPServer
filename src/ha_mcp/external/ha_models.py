"""Home Assistant API payloads used by the HTTP client."""

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, JsonValue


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


class HAServiceDefinition(BaseModel):
    """One HA action description, retaining nested field and target definitions."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    description: str | None = None
    fields: dict[str, JsonValue] = Field(default_factory=dict)
    target: dict[str, JsonValue] | None = None
    response: dict[str, JsonValue] | None = None


class HAServiceDomain(BaseModel):
    """One domain group returned by GET /api/services.

    Service names are the keys of ``services``. Their definitions retain all
    JSON metadata, including fields, selectors, targets, response information
    and any available names or descriptions. Profiles are applied separately.
    """

    model_config = ConfigDict(extra="allow")

    domain: str
    services: dict[str, HAServiceDefinition]
