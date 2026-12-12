"""Configuration of the service actions exposed for a Home Assistant domain."""

from pydantic import BaseModel, ConfigDict, Field


class ServiceActionProfile(BaseModel):
    """An included action with optional display name and description overrides."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    name: str | None = None
    description: str | None = None


class ServiceProfile(BaseModel):
    """Select actions exposed for a domain and describe their behavior.

    An empty action entry allows that service without providing name or
    description overrides. Missing domain profiles use the generic fallback;
    an explicitly empty profile may intentionally allow no services.
    """

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    include_unlisted_services: bool = False
    services: dict[str, ServiceActionProfile] = Field(default_factory=dict)
