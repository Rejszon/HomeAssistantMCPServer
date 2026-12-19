"""Select service fields according to the profile and HA entity capabilities."""

from pydantic import JsonValue

from ha_mcp.domain.exceptions import ServiceSchemaError, ServiceTargetError
from ha_mcp.domain.models.entity_models import EntityState
from ha_mcp.domain.models.service_models import ServiceParameterDefinition
from ha_mcp.domain.models.service_profile_models import ServiceSchemaProfile


def select_profile_parameters(
    fields: dict[str, ServiceParameterDefinition], profile: ServiceSchemaProfile | None
) -> dict[str, ServiceParameterDefinition]:
    """Keep the fields allowed by the action profile."""
    if profile is None or profile.include_unlisted_parameters:
        return fields

    selected: dict[str, ServiceParameterDefinition] = {}
    for key, parameter in fields.items():
        if key in profile.parameters:
            selected[key] = parameter
        elif parameter.field.get("required") is True:
            raise ServiceSchemaError(f"Service profile excludes required parameter '{key}'.")
    return selected


def filter_parameters_for_entity(
    fields: dict[str, ServiceParameterDefinition], entity: EntityState
) -> dict[str, ServiceParameterDefinition]:
    """Keep fields whose own and inherited HA filters match the entity."""
    return {
        key: parameter
        for key, parameter in fields.items()
        if all(matches_field_filter(condition, entity) for condition in parameter.filters)
    }


def _matches_features(required: JsonValue, entity: EntityState) -> bool:
    """Outer alternatives are OR, each nested group requires all its bits."""
    features = entity.attributes.get("supported_features")
    if type(features) is not int or features < 0:
        return False
    if not isinstance(required, list) or not required:
        raise ServiceTargetError("Unsupported feature filter. Omit entity_id for a general schema.")
    for alternative in required:
        masks = alternative if isinstance(alternative, list) else [alternative]
        if not masks:
            raise ServiceTargetError("Invalid feature mask in the service definition.")
        combined = 0
        for mask in masks:
            if type(mask) is not int or mask <= 0:
                raise ServiceTargetError("Invalid feature mask in the service definition.")
            combined |= mask
        if features & combined == combined:
            return True
    return False


def matches_field_filter(condition: JsonValue, entity: EntityState) -> bool:
    """An attribute can be a scalar or a list of supported values."""
    if isinstance(condition, dict):
        if condition.keys() == {"supported_features"}:
            return _matches_features(condition["supported_features"], entity)
        attribute = condition.get("attribute")
        if (
            condition.keys() == {"attribute"}
            and isinstance(attribute, dict)
            and len(attribute) == 1
        ):
            name, expected = next(iter(attribute.items()))
            if name not in entity.attributes:
                return False
            actual = entity.attributes[name]
            values = actual if isinstance(actual, list) else [actual]
            choices = expected if isinstance(expected, list) else [expected]
            return any(value in choices for value in values)
    raise ServiceTargetError("Unsupported field filter. Omit entity_id for a general schema.")


def validate_service_target(target: dict[str, JsonValue] | None, entity: EntityState) -> None:
    """Accept an unrestricted target or any matching entity alternative."""
    if target is None:
        raise ServiceTargetError("This service has no entity target. Omit entity_id.")
    if not target:
        return

    alternatives = target.get("entity")
    rules = alternatives if isinstance(alternatives, list) else [alternatives]
    unknown = False
    for rule in rules:
        if not isinstance(rule, dict):
            unknown = True
            continue
        if "domain" in rule:
            domains = rule["domain"]
            if entity.domain not in (domains if isinstance(domains, list) else [domains]):
                continue
        if "supported_features" in rule and not _matches_features(
            rule["supported_features"], entity
        ):
            continue
        if rule.keys() - {"domain", "supported_features"} or target.keys() - {"entity"}:
            unknown = True
            continue
        return
    if unknown:
        raise ServiceTargetError("Cannot verify this target from entity state. Omit entity_id.")
    raise ServiceTargetError(f"Entity '{entity.entity_id}' does not match the service target.")
