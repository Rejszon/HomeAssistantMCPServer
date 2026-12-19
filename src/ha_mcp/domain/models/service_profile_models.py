"""Configuration of the service actions exposed for a Home Assistant domain."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ServiceParameterProfile(BaseModel):
    """Optional description override for an existing HA parameter."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    description: str | None = None


class ServiceSchemaProfile(BaseModel):
    """An explicit empty schema allows no parameters by default."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    include_unlisted_parameters: bool = False
    parameters: dict[str, ServiceParameterProfile] = Field(default_factory=dict)


class ServiceActionProfile(BaseModel):
    """An included action. Omitting schema keeps all parameters reported by HA."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, populate_by_name=True)

    name: str | None = None
    description: str | None = None
    parameter_schema: ServiceSchemaProfile | None = Field(default=None, alias="schema")


class ServiceProfile(BaseModel):
    """Select actions exposed for a domain and describe their behavior.

    An empty action entry allows that service without providing name or
    description overrides. Missing domain profiles use the generic fallback;
    an explicitly empty profile may intentionally allow no services.
    """

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    include_unlisted_services: bool = False
    services: dict[str, ServiceActionProfile] = Field(default_factory=dict)

    def allows(self, service: str) -> bool:
        """Apply the same action policy to discovery and direct schema requests."""
        return self.include_unlisted_services or service in self.services
