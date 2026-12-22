"""Normalize HA services and prepare their MCP results."""

import json
from copy import deepcopy

from ha_mcp.domain.mappers.entity_mapper import select_entity_attributes
from ha_mcp.domain.models.entity_models import EntityState
from ha_mcp.domain.models.entity_profile_models import EntityProfile
from ha_mcp.domain.models.service_models import CallServiceResult, ServiceDefinition, ServiceSummary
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


def map_call_service_result(
    definition: ServiceDefinition,
    before: EntityState,
    after: EntityState | None,
    profile: EntityProfile | None,
) -> CallServiceResult:
    """Report changes to exposed attributes when HA returned the target's state."""
    changed = {}
    removed = []
    if after is not None:
        previous = select_entity_attributes(before, profile)
        current = select_entity_attributes(after, profile)
        changed = {
            name: value
            for name, value in current.items()
            if name not in previous
            or json.dumps(previous[name], sort_keys=True) != json.dumps(value, sort_keys=True)
        }
        removed = sorted(previous.keys() - current.keys())

    return CallServiceResult(
        domain=definition.domain,
        service=definition.service,
        entity_id=before.entity_id,
        state=after.state if after is not None else None,
        changed_attributes=changed,
        removed_attributes=removed,
    )
