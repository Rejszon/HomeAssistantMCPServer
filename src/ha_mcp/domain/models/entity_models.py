"""Full domain entities and the separate results returned by entity tools."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, JsonValue, WithJsonSchema


class EntityState(BaseModel):
    """Normalized entity used internally, retaining all original attributes.

    Profile selection and attribute descriptions belong to the result mapping.
    Result models intentionally do not inherit from this internal model.
    """

    model_config = ConfigDict(extra="forbid")

    entity_id: str
    domain: str
    name: str
    state: str
    attributes: dict[str, JsonValue]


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
    Domain mappers prepare these results without changing the full entity.
    """

    state: str = Field(
        description="State as text, including numeric readings, unknown and unavailable."
    )
    attributes: Annotated[
        dict[str, JsonValue],
        WithJsonSchema({"type": "object", "additionalProperties": True}),
    ] = Field(
        description="Entity attributes selected by the profile, or all attributes for the fallback."
    )
    attribute_descriptions: dict[str, str] = Field(
        default_factory=dict,
        description="Optional explanations keyed by the names of returned attributes.",
    )
