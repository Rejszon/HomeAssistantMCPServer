"""Domain service definitions and results returned by MCP tools."""

from typing import NotRequired, TypedDict

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from ha_mcp.domain.models.json_types import JsonObject, JsonOutputValue


class ServiceDefinition(BaseModel):
    """Normalized HA action definition before applying profile overrides."""

    model_config = ConfigDict(extra="forbid")

    domain: str
    service: str
    name: str | None = None
    description: str | None = None
    fields: dict[str, JsonValue] = Field(default_factory=dict)
    target: dict[str, JsonValue] | None = None


class ServiceSummary(BaseModel):
    """Compact action identity, display name and description for discovery."""

    model_config = ConfigDict(extra="forbid")

    domain: str = Field(description="Home Assistant service domain, such as light.")
    service: str = Field(description="Exact service name within the domain, such as turn_on.")
    name: str | None = Field(
        default=None,
        description="Display name from the server profile or Home Assistant, when available.",
    )
    description: str | None = Field(
        default=None,
        description="Explanation from the server profile or Home Assistant, when available.",
    )


class ServiceParameterDefinition(BaseModel):
    """HA field with its own conditions and those inherited from its sections."""

    field: dict[str, JsonValue]
    filters: tuple[JsonValue, ...] = ()


class ServiceParameterResult(TypedDict):
    """Selector metadata and optional hints for a single action parameter."""

    required: bool
    selector_type: str | None
    field_details: JsonObject
    description: NotRequired[str]
    default: NotRequired[JsonOutputValue]
    example: NotRequired[JsonOutputValue]


class ServiceSchemaResult(ServiceSummary):
    """Flat action parameters, optionally narrowed to a specific entity."""

    entity_id: str | None = Field(
        description="Entity used for filtering, or null for a general schema."
    )
    parameters: dict[str, ServiceParameterResult] = Field(
        description="Data fields keyed by exact argument name, with selector types and options."
    )


class CallServiceResult(BaseModel):
    """Observed changes to the single target of an accepted action."""

    model_config = ConfigDict(extra="forbid")

    domain: str
    service: str
    entity_id: str
    state: str | None = Field(
        description="State after the action, or null if Home Assistant did not return this entity."
    )
    changed_attributes: JsonObject = Field(
        description="New values of observed attribute changes, selected by the entity profile."
    )
    removed_attributes: list[str] = Field(
        description="Names of selected attributes that disappeared from the observed state."
    )
