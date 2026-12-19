"""Flatten HA field sections and build the public schema from selected fields."""

from collections.abc import Mapping

from pydantic import JsonValue

from ha_mcp.domain.exceptions import ServiceSchemaError
from ha_mcp.domain.mappers.service_mapper import map_service_summary
from ha_mcp.domain.models.service_models import (
    ServiceDefinition,
    ServiceParameterDefinition,
    ServiceParameterResult,
    ServiceSchemaResult,
)
from ha_mcp.domain.models.service_profile_models import (
    ServiceActionProfile,
    ServiceParameterProfile,
)


def flatten_service_fields(
    fields: dict[str, JsonValue],
) -> dict[str, ServiceParameterDefinition]:
    """Expand only HA field sections. Selector contents are data, not sections."""
    parameters: dict[str, ServiceParameterDefinition] = {}

    def visit(fields: dict[str, JsonValue], inherited: tuple[JsonValue, ...]) -> None:
        for key, field in fields.items():
            if not isinstance(field, dict):
                raise ServiceSchemaError(f"Invalid definition for field '{key}'.")
            filters = inherited
            if "filter" in field:
                filters += (field["filter"],)
            if "fields" in field:
                children = field["fields"]
                if not isinstance(children, dict):
                    raise ServiceSchemaError(f"Invalid fields in section '{key}'.")
                visit(children, filters)
                continue
            if key in parameters:
                raise ServiceSchemaError(f"Duplicate parameter '{key}' in the service schema.")
            parameters[key] = ServiceParameterDefinition(field=field, filters=filters)

    visit(fields, ())
    return parameters


def _map_parameter_result(
    field: dict[str, JsonValue], profile: ServiceParameterProfile | None
) -> ServiceParameterResult:
    """Select public metadata, preserving explicit nulls in examples and defaults."""
    result: ServiceParameterResult = {
        "required": field.get("required") is True,
        "selector_type": None,
        "field_details": {},
    }
    selector = field.get("selector")
    if isinstance(selector, dict) and len(selector) == 1:
        selector_type, options = next(iter(selector.items()))
        result["selector_type"] = selector_type
        if isinstance(options, dict):
            result["field_details"] = options

    description = (
        profile.description
        if profile and profile.description is not None
        else field.get("description")
    )
    if isinstance(description, str):
        result["description"] = description
    if "default" in field:
        result["default"] = field["default"]
    if "example" in field:
        result["example"] = field["example"]
    return result


def map_service_schema_result(
    action: ServiceDefinition,
    fields: Mapping[str, ServiceParameterDefinition],
    profile: ServiceActionProfile | None,
    entity_id: str | None = None,
) -> ServiceSchemaResult:
    """Build the public result from fields selected by the domain service."""
    summary = map_service_summary(action, profile)
    policy = profile.parameter_schema if profile else None
    overrides = policy.parameters if policy else {}
    parameters = {
        key: _map_parameter_result(parameter.field, overrides.get(key))
        for key, parameter in fields.items()
    }
    return ServiceSchemaResult(
        **summary.model_dump(),
        entity_id=entity_id,
        parameters=parameters,
    )
