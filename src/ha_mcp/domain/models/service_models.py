"""Full domain service definitions and separate discovery results."""

from pydantic import BaseModel, ConfigDict, Field, JsonValue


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
