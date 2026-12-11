"""Load and validate bundled entity profiles when the domain service starts."""

import re
from collections.abc import Mapping
from importlib.resources import files
from types import MappingProxyType

from pydantic import ValidationError

from ha_mcp.domain.models.entity_profile_models import EntityProfile


class EntityProfileConfigurationError(ValueError):
    """A bundled entity profile cannot be read or contains invalid configuration."""


def load_entity_profiles() -> Mapping[str, EntityProfile]:
    """Return a validated snapshot keyed by domain, independent of the cwd.

    Missing domains have no entry; callers use ``profiles.get(domain)`` to
    select the generic fallback. A broken existing profile stops startup
    instead of silently enabling the fallback. No runtime reload is performed.
    """
    try:
        resources = sorted(
            files("ha_mcp.domain").joinpath("entity_profiles").iterdir(),
            key=lambda resource: resource.name,
        )
    except OSError as error:
        raise EntityProfileConfigurationError(f"Cannot list entity profiles: {error}") from error

    profiles: dict[str, EntityProfile] = {}
    for resource in resources:
        if not resource.is_file() or not resource.name.endswith(".json"):
            continue

        domain = resource.name.removesuffix(".json")
        if re.fullmatch(r"[a-z0-9_]+", domain) is None:
            raise EntityProfileConfigurationError(
                f"Invalid entity profile filename: {resource.name}; expected a domain name"
            )

        try:
            profile = EntityProfile.model_validate_json(resource.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, ValidationError) as error:
            raise EntityProfileConfigurationError(
                f"Invalid entity profile {resource.name}: {error}"
            ) from error
        profiles[domain] = profile

    return MappingProxyType(profiles)
