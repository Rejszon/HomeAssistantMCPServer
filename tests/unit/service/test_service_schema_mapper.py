"""Test field normalization and parameter policies independently of HTTP."""

import pytest
from pydantic import JsonValue

from ha_mcp.domain.exceptions import ServiceSchemaError
from ha_mcp.domain.mappers.service_schema_mapper import (
    flatten_service_fields,
    map_service_schema_result,
)
from ha_mcp.domain.models.service_models import ServiceDefinition
from ha_mcp.domain.models.service_profile_models import ServiceActionProfile
from ha_mcp.domain.service_schema_filters import select_profile_parameters


def test_nested_sections_keep_defaults_and_do_not_flatten_selector_contents() -> None:
    selector: dict[str, JsonValue] = {"object": {"fields": {"nested": {"selector": {"text": {}}}}}}
    action = ServiceDefinition.model_validate(
        {
            "domain": "demo",
            "service": "set",
            "fields": {
                "options": {
                    "fields": {
                        "extra": {
                            "fields": {
                                "data": {"selector": selector, "default": None, "required": True},
                                "enabled": {"selector": {"boolean": None}, "default": False},
                            }
                        }
                    }
                },
                "level": {"selector": {"number": {"min": -1, "step": 0.1}}, "example": 0},
            },
        }
    )
    before = action.model_dump()

    result = map_service_schema_result(action, flatten_service_fields(action.fields), None)

    assert result.parameters == {
        "data": {
            "selector_type": "object",
            "field_details": selector["object"],
            "required": True,
            "default": None,
        },
        "enabled": {
            "selector_type": "boolean",
            "field_details": {},
            "required": False,
            "default": False,
        },
        "level": {
            "selector_type": "number",
            "field_details": {"min": -1, "step": 0.1},
            "required": False,
            "example": 0,
        },
    }
    assert action.model_dump() == before


def test_duplicate_field_across_sections_is_rejected() -> None:
    action = ServiceDefinition(
        domain="demo", service="set", fields={"x": {}, "advanced": {"fields": {"x": {}}}}
    )
    with pytest.raises(ServiceSchemaError, match="Duplicate parameter 'x'"):
        flatten_service_fields(action.fields)


def test_unknown_selector_keeps_its_options() -> None:
    action = ServiceDefinition(
        domain="demo",
        service="set",
        fields={
            "custom": {"selector": {"future_selector": {"options": ["low", "high"]}}},
            "plain": {},
        },
    )
    result = map_service_schema_result(action, flatten_service_fields(action.fields), None)

    assert result.parameters == {
        "custom": {
            "required": False,
            "selector_type": "future_selector",
            "field_details": {"options": ["low", "high"]},
        },
        "plain": {"required": False, "selector_type": None, "field_details": {}},
    }


@pytest.mark.parametrize("include_unlisted", [True, False])
def test_profile_selects_existing_fields_and_overrides_only_the_description(
    include_unlisted: bool,
) -> None:
    action = ServiceDefinition(
        domain="demo",
        service="set",
        fields={
            "level": {
                "name": "Level",
                "description": "Original description",
                "selector": {"number": {"min": 0, "max": 100}},
            },
            "other": {},
        },
    )
    profile = ServiceActionProfile.model_validate(
        {
            "schema": {
                "include_unlisted_parameters": include_unlisted,
                "parameters": {
                    "level": {"description": "Intensity"},
                    "missing": {},
                },
            }
        }
    )
    fields = flatten_service_fields(action.fields)
    selected = select_profile_parameters(fields, profile.parameter_schema)
    result = map_service_schema_result(action, selected, profile)

    assert set(result.parameters) == ({"level", "other"} if include_unlisted else {"level"})
    assert result.parameters["level"] == {
        "required": False,
        "description": "Intensity",
        "selector_type": "number",
        "field_details": {"min": 0, "max": 100},
    }
    original = map_service_schema_result(action, fields, None)
    assert original.parameters["level"]["description"] == "Original description"


def test_profile_cannot_hide_required_parameter() -> None:
    action = ServiceDefinition(
        domain="demo",
        service="set",
        fields={
            "level": {"required": True, "selector": {"number": {"max": 100}}},
        },
    )
    profile = ServiceActionProfile.model_validate({"schema": {}})

    with pytest.raises(ServiceSchemaError, match="level"):
        select_profile_parameters(flatten_service_fields(action.fields), profile.parameter_schema)
