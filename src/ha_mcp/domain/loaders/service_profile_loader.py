"""Load and validate bundled service profiles when the domain service starts."""

import re
from collections.abc import Mapping
from importlib.resources import files
from types import MappingProxyType

from pydantic import ValidationError

from ha_mcp.domain.models.service_profile_models import ServiceProfile


class ServiceProfileConfigurationError(ValueError):
    """A bundled service profile cannot be read or contains invalid configuration."""


def load_service_profiles() -> Mapping[str, ServiceProfile]:
    """Return validated profiles keyed by domain, independent of the cwd.

    Missing domains have no entry and use the generic fallback. A broken
    existing profile stops startup rather than silently enabling that fallback.
    No runtime reload is performed.
    """
    try:
        resources = sorted(
            files("ha_mcp.domain").joinpath("service_profiles").iterdir(),
            key=lambda resource: resource.name,
        )
    except OSError as error:
        raise ServiceProfileConfigurationError(f"Cannot list service profiles: {error}") from error

    profiles: dict[str, ServiceProfile] = {}
    for resource in resources:
        if not resource.is_file() or not resource.name.endswith(".json"):
            continue

        domain = resource.name.removesuffix(".json")
        if re.fullmatch(r"[a-z0-9_]+", domain) is None:
            raise ServiceProfileConfigurationError(
                f"Invalid service profile filename: {resource.name}; expected a domain name"
            )

        try:
            profile = ServiceProfile.model_validate_json(resource.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, ValidationError) as error:
            raise ServiceProfileConfigurationError(
                f"Invalid service profile {resource.name}: {error}"
            ) from error
        profiles[domain] = profile

    return MappingProxyType(profiles)
