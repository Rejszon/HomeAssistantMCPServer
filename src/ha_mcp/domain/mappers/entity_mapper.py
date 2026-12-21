"""Normalize complete entities and prepare their profile-based tool results."""

from copy import deepcopy

from pydantic import JsonValue

from ha_mcp.domain.models.entity_models import EntityState, EntityStateResult, EntitySummary
from ha_mcp.domain.models.entity_profile_models import EntityProfile
from ha_mcp.external.ha_models import HAEntityState


def map_ha_entity_state(state: HAEntityState) -> EntityState:
    """Derive identity and name while retaining all attribute values.

    A missing, non-textual or blank friendly_name falls back to the object ID
    with underscores replaced by spaces. The source payload is not modified.
    """
    domain, separator, object_id = state.entity_id.partition(".")
    if not separator or not domain or not object_id or "." in object_id:
        raise ValueError(f"Invalid entity ID, expected domain.object_id: {state.entity_id}")

    friendly_name = state.attributes.get("friendly_name")
    name = (
        friendly_name.strip()
        if isinstance(friendly_name, str) and friendly_name.strip()
        else object_id.replace("_", " ")
    )

    return EntityState(
        entity_id=state.entity_id,
        domain=domain,
        name=name,
        state=state.state,
        attributes=deepcopy(state.attributes),
    )


def map_entity_summary(entity: EntityState) -> EntitySummary:
    """Select identity fields for discovery without exposing state attributes."""
    return EntitySummary(entity_id=entity.entity_id, domain=entity.domain, name=entity.name)


def select_entity_attributes(
    entity: EntityState, profile: EntityProfile | None
) -> dict[str, JsonValue]:
    """Select the attributes exposed by the profile, or all attributes by default."""
    if profile is not None and not profile.include_unlisted_attributes:
        return {
            name: value for name, value in entity.attributes.items() if name in profile.attributes
        }
    return entity.attributes


def map_entity_state_result(
    entity: EntityState,
    profile: EntityProfile | None,
) -> EntityStateResult:
    """Project a full entity into an independent result for the model.

    No profile means all attributes are returned. Existing profiles may select
    attributes or retain unlisted ones. Only descriptions of returned fields
    are included; absent attributes remain absent and explicit nulls survive.
    """
    attributes = select_entity_attributes(entity, profile)

    descriptions = (
        {
            name: attribute.description
            for name, attribute in profile.attributes.items()
            if name in attributes and attribute.description is not None
        }
        if profile is not None
        else {}
    )

    return EntityStateResult(
        entity_id=entity.entity_id,
        domain=entity.domain,
        name=entity.name,
        state=entity.state,
        attributes=deepcopy(attributes),
        attribute_descriptions=descriptions,
    )
