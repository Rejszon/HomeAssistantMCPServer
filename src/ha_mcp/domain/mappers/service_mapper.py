"""Normalize HA service groups and prepare compact discovery results."""

from copy import deepcopy

from ha_mcp.domain.models.service_models import ServiceDefinition, ServiceSummary
from ha_mcp.domain.models.service_profile_models import ServiceActionProfile
from ha_mcp.external.ha_models import HAServiceDefinition, HAServiceDomain


def map_ha_service(domain: str, service: str, definition: HAServiceDefinition) -> ServiceDefinition:
    """Map one action without copying the rest of the catalog."""
    return ServiceDefinition(
        domain=domain,
        service=service,
        name=definition.name,
        description=definition.description,
        fields=deepcopy(definition.fields),
        target=deepcopy(definition.target),
    )


def map_ha_service_domain(group: HAServiceDomain) -> list[ServiceDefinition]:
    """Expand a domain group into definitions with independent JSON dictionaries."""
    return [
        map_ha_service(group.domain, service_name, definition)
        for service_name, definition in group.services.items()
    ]


def map_service_summary(
    definition: ServiceDefinition,
    profile: ServiceActionProfile | None,
) -> ServiceSummary:
    """Select discovery fields, applying profile name and description overrides.

    Each missing or null override falls back to the original HA value, which
    may itself be None. The full definition is not modified. Service
    availability is decided separately; this mapping does not filter actions.
    """
    name = definition.name
    description = definition.description
    if profile is not None:
        if profile.name is not None:
            name = profile.name
        if profile.description is not None:
            description = profile.description

    return ServiceSummary(
        domain=definition.domain,
        service=definition.service,
        name=name,
        description=description,
    )
