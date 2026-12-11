"""Configuration of the attributes exposed for an entity domain."""

from pydantic import BaseModel, ConfigDict, Field


class EntityAttributeProfile(BaseModel):
    """An attribute included in a profile, with an optional explanation."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    description: str | None = None


class EntityProfile(BaseModel):
    """Select attributes for a domain without transforming their values.

    An empty attribute definition includes that attribute without adding a
    description. Missing profiles are handled separately by the generic
    fallback; an explicitly empty profile may intentionally expose no attributes.
    """

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    include_unlisted_attributes: bool = False
    attributes: dict[str, EntityAttributeProfile] = Field(default_factory=dict)
