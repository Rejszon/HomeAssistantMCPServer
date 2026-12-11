"""Domain models exposed by the entity discovery and state tools."""

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class EntitySummary(BaseModel):
    """Compact entity identity without its state or domain-specific attributes.

    The mapper selects a non-empty textual ``friendly_name`` when available.
    Otherwise it uses the object ID with underscores replaced by spaces.
    """

    model_config = ConfigDict(extra="forbid")

    entity_id: str = Field(description="Exact Home Assistant entity ID, such as light.kitchen.")
    domain: str = Field(description="Entity domain: the part of entity_id before the dot.")
    name: str = Field(description="Display name, with a readable object ID as the fallback.")


class EntityStateResult(EntitySummary):
    """Entity state after applying the server's attribute profile.

    Attribute values and units retain their original meaning. An absent
    attribute stays absent; an explicit null, false or zero is preserved.
    Mapping, profile filtering and description selection are performed by
    the domain service rather than by these result models.
    """

    state: str = Field(
        description="State as text, including numeric readings, unknown and unavailable."
    )
    attributes: dict[str, JsonValue] = Field(
        description="Entity attributes selected by the profile, or all attributes for the fallback."
    )
    attribute_descriptions: dict[str, str] = Field(
        default_factory=dict,
        description="Optional explanations keyed by the names of returned attributes.",
    )
