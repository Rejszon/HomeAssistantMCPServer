"""Orchestration of Home Assistant operations."""

from collections.abc import Mapping

from pydantic import JsonValue

from ha_mcp.domain.contract import HomeAssistantClientContract
from ha_mcp.domain.exceptions import (
    ServiceNotAllowedError,
    ServiceNotFoundError,
    ServiceParameterError,
)
from ha_mcp.domain.loaders.entity_profile_loader import load_entity_profiles
from ha_mcp.domain.loaders.service_profile_loader import load_service_profiles
from ha_mcp.domain.mappers.entity_mapper import (
    map_entity_state_result,
    map_entity_summary,
    map_ha_entity_state,
)
from ha_mcp.domain.mappers.service_mapper import (
    map_call_service_result,
    map_ha_service,
    map_ha_service_domain,
    map_service_summary,
)
from ha_mcp.domain.mappers.service_schema_mapper import (
    flatten_service_fields,
    map_service_schema_result,
)
from ha_mcp.domain.models.entity_models import EntityState, EntityStateResult, EntitySummary
from ha_mcp.domain.models.entity_profile_models import EntityProfile
from ha_mcp.domain.models.service_models import (
    CallServiceResult,
    ServiceDefinition,
    ServiceParameterDefinition,
    ServiceSchemaResult,
    ServiceSummary,
)
from ha_mcp.domain.models.service_profile_models import ServiceActionProfile, ServiceProfile
from ha_mcp.domain.security import SecurityPolicy
from ha_mcp.domain.service_schema_filters import (
    filter_parameters_for_entity,
    select_profile_parameters,
    validate_service_target,
)

_TARGET_FIELDS = frozenset(
    {"entity_id", "device_id", "area_id", "floor_id", "label_id", "target", "exclude"}
)


def _service_fields(
    definition: ServiceDefinition,
    action_profile: ServiceActionProfile | None,
    entity: EntityState | None,
) -> dict[str, ServiceParameterDefinition]:
    fields = flatten_service_fields(definition.fields)
    parameter_profile = action_profile.parameter_schema if action_profile else None
    fields = select_profile_parameters(fields, parameter_profile)
    if entity is not None:
        validate_service_target(definition.target, entity)
        fields = filter_parameters_for_entity(fields, entity)
    return fields


class HomeAssistantService:
    """Coordinate operations and delegate domain-specific actions."""

    client: HomeAssistantClientContract
    entity_profiles: Mapping[str, EntityProfile]
    service_profiles: Mapping[str, ServiceProfile]

    def __init__(self, client: HomeAssistantClientContract, security: SecurityPolicy) -> None:
        self.client = client
        self.security = security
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
        """List actions allowed by the security policy and service profiles."""
        if domain is not None and not self.security.allows_domain(domain):
            return []

        groups = await self.client.get_services()
        summaries: list[ServiceSummary] = []
        for group in groups:
            if domain is not None and group.domain != domain:
                continue
            if not self.security.allows_domain(group.domain):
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
        self.security.ensure_domain_allowed(domain)
        definition, action_profile = await self._get_service_definition(domain, service)
        entity = (
            map_ha_entity_state(await self.client.get_state(entity_id))
            if entity_id is not None
            else None
        )
        fields = _service_fields(definition, action_profile, entity)
        return map_service_schema_result(definition, fields, action_profile, entity_id)

    async def execute_action(
        self,
        domain: str,
        service: str,
        entity_id: str,
        data: dict[str, JsonValue] | None = None,
    ) -> CallServiceResult:
        """Validate and execute one allowed action against a single entity."""
        self.security.ensure_call_allowed(domain)
        arguments = data if data is not None else {}
        target_fields = _TARGET_FIELDS.intersection(arguments)
        if target_fields:
            names = ", ".join(sorted(target_fields))
            raise ServiceParameterError(
                f"Set the target using entity_id outside data. Remove: {names}."
            )

        definition, action_profile = await self._get_service_definition(domain, service)
        before = map_ha_entity_state(await self.client.get_state(entity_id))
        fields = _service_fields(definition, action_profile, before)
        unavailable = arguments.keys() - fields.keys()
        if unavailable:
            names = ", ".join(sorted(unavailable))
            raise ServiceParameterError(
                f"Parameters unavailable for '{domain}.{service}' on '{entity_id}': {names}."
            )
        missing = sorted(
            name
            for name, parameter in fields.items()
            if parameter.field.get("required") is True and name not in arguments
        )
        if missing:
            names = ", ".join(missing)
            raise ServiceParameterError(
                f"Missing required parameters for '{domain}.{service}': {names}."
            )

        changed_states = await self.client.call_service(
            domain, service, {"entity_id": entity_id, **arguments}
        )
        target_state = next(
            (state for state in changed_states if state.entity_id == entity_id), None
        )
        after = map_ha_entity_state(target_state) if target_state is not None else None
        return map_call_service_result(
            definition, before, after, self.entity_profiles.get(before.domain)
        )

    async def _get_service_definition(
        self, domain: str, service: str
    ) -> tuple[ServiceDefinition, ServiceActionProfile | None]:
        groups = await self.client.get_services()
        group = next((group for group in groups if group.domain == domain), None)
        if group is None or service not in group.services:
            raise ServiceNotFoundError(domain, service)

        profile = self.service_profiles.get(domain)
        if profile is not None and not profile.allows(service):
            raise ServiceNotAllowedError(domain, service)
        action_profile = profile.services.get(service) if profile else None
        definition = map_ha_service(domain, service, group.services[service])
        return definition, action_profile
