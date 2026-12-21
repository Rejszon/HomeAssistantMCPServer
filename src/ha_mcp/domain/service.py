"""Orchestration of Home Assistant operations."""

from collections.abc import Mapping

from pydantic import JsonValue

from ha_mcp.domain.contract import HomeAssistantClientContract
from ha_mcp.domain.exceptions import ServiceNotAllowedError, ServiceNotFoundError
from ha_mcp.domain.loaders.entity_profile_loader import load_entity_profiles
from ha_mcp.domain.loaders.service_profile_loader import load_service_profiles
from ha_mcp.domain.mappers.entity_mapper import (
    map_entity_state_result,
    map_entity_summary,
    map_ha_entity_state,
)
from ha_mcp.domain.mappers.service_mapper import (
    map_ha_service,
    map_ha_service_domain,
    map_service_summary,
)
from ha_mcp.domain.mappers.service_schema_mapper import (
    flatten_service_fields,
    map_service_schema_result,
)
from ha_mcp.domain.models.entity_models import EntityStateResult, EntitySummary
from ha_mcp.domain.models.entity_profile_models import EntityProfile
from ha_mcp.domain.models.service_models import ServiceSchemaResult, ServiceSummary
from ha_mcp.domain.models.service_profile_models import ServiceProfile
from ha_mcp.domain.service_schema_filters import (
    filter_parameters_for_entity,
    select_profile_parameters,
    validate_service_target,
)


class HomeAssistantService:
    """Coordinate operations and delegate domain-specific actions."""

    client: HomeAssistantClientContract
    entity_profiles: Mapping[str, EntityProfile]
    service_profiles: Mapping[str, ServiceProfile]

    def __init__(self, client: HomeAssistantClientContract) -> None:
        self.client = client
        self.entity_profiles = load_entity_profiles()
        self.service_profiles = load_service_profiles()

    async def list_entities(self, domain: str | None = None) -> list[EntitySummary]:
        """List entity identities, optionally filtered by an exact domain."""
        states = await self.client.get_states()
        summaries: list[EntitySummary] = []
        for state in states:
            entity = map_ha_entity_state(state)
            if domain is not None and entity.domain != domain:
                continue
            summaries.append(map_entity_summary(entity))
        return summaries

    async def get_entity_state(self, entity_id: str) -> EntityStateResult:
        """Read an entity and prepare its state using the cached domain profile."""
        state = await self.client.get_state(entity_id)
        entity = map_ha_entity_state(state)
        profile = self.entity_profiles.get(entity.domain)
        return map_entity_state_result(entity, profile)

    async def list_services(self, domain: str | None = None) -> list[ServiceSummary]:
        """List allowed actions, applying an exact domain filter and cached profiles."""
        groups = await self.client.get_services()
        summaries: list[ServiceSummary] = []
        for group in groups:
            if domain is not None and group.domain != domain:
                continue

            profile = self.service_profiles.get(group.domain)
            for definition in map_ha_service_domain(group):
                if profile is not None and not profile.allows(definition.service):
                    continue
                action_profile = profile.services.get(definition.service) if profile else None
                summaries.append(map_service_summary(definition, action_profile))

        return sorted(summaries, key=lambda summary: (summary.domain, summary.service))

    async def get_service_schema(
        self, domain: str, service: str, entity_id: str | None = None
    ) -> ServiceSchemaResult:
        """Describe one allowed action, optionally using the full state of its target."""
        groups = await self.client.get_services()
        group = next((group for group in groups if group.domain == domain), None)
        if group is None or service not in group.services:
            raise ServiceNotFoundError(domain, service)

        profile = self.service_profiles.get(domain)
        if profile is not None and not profile.allows(service):
            raise ServiceNotAllowedError(domain, service)
        action_profile = profile.services.get(service) if profile else None
        definition = map_ha_service(domain, service, group.services[service])
        fields = flatten_service_fields(definition.fields)
        parameter_profile = action_profile.parameter_schema if action_profile else None
        fields = select_profile_parameters(fields, parameter_profile)

        if entity_id is not None:
            entity = map_ha_entity_state(await self.client.get_state(entity_id))
            validate_service_target(definition.target, entity)
            fields = filter_parameters_for_entity(fields, entity)
        return map_service_schema_result(definition, fields, action_profile, entity_id)

    async def execute_action(
        self,
        domain: str,
        action: str,
        data: dict[str, JsonValue] | None = None,
    ) -> str:
        """Execute an action."""
        return f"STUB: execute_action(domain={domain!r}, action={action!r}, data={data!r}). "
