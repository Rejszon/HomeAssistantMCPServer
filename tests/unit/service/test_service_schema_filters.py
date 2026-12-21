"""Check capability matching against full HA state attributes."""

import pytest

from ha_mcp.domain.exceptions import ServiceTargetError
from ha_mcp.domain.mappers.entity_mapper import map_ha_entity_state
from ha_mcp.domain.mappers.service_schema_mapper import (
    flatten_service_fields,
    map_service_schema_result,
)
from ha_mcp.domain.models.service_models import ServiceDefinition
from ha_mcp.domain.service_schema_filters import (
    filter_parameters_for_entity,
    matches_field_filter,
    validate_service_target,
)
from ha_mcp.external.ha_models import HAEntityState


def test_feature_alternatives_and_groups_use_the_full_bitmask(ha_state: HAEntityState) -> None:
    entity = map_ha_entity_state(ha_state)
    entity.attributes["supported_features"] = 36

    assert matches_field_filter({"supported_features": [8, 32]}, entity)
    assert matches_field_filter({"supported_features": [[4, 32]]}, entity)
    assert not matches_field_filter({"supported_features": [[8, 32]]}, entity)
    del entity.attributes["supported_features"]
    assert not matches_field_filter({"supported_features": [32]}, entity)


def test_target_accepts_a_matching_alternative_and_rejects_unverifiable_rules(
    ha_state: HAEntityState,
) -> None:
    entity = map_ha_entity_state(ha_state)
    validate_service_target({"entity": [{"domain": "fan"}, {"domain": ["light"]}]}, entity)
    with pytest.raises(ServiceTargetError, match="does not match"):
        validate_service_target({"entity": {"domain": "light", "supported_features": [4]}}, entity)
    with pytest.raises(ServiceTargetError, match="Cannot verify"):
        validate_service_target({"entity": {"integration": "demo"}}, entity)
    with pytest.raises(ServiceTargetError, match="no entity target"):
        validate_service_target(None, entity)


def test_field_conditions_filter_parameters_without_changing_action_bounds(
    ha_state: HAEntityState,
) -> None:
    entity = map_ha_entity_state(ha_state)
    entity.state = "off"
    entity.attributes.update(supported_color_modes=["hs", "color_temp"], min_color_temp_kelvin=2700)
    action = ServiceDefinition(
        domain="demo",
        service="set",
        target={"entity": {"domain": "light"}},
        fields={
            "advanced": {
                "filter": {"attribute": {"supported_color_modes": ["color_temp"]}},
                "fields": {
                    "color_temp_kelvin": {
                        "filter": {"supported_features": [32]},
                        "selector": {"color_temp": {"unit": "kelvin", "min": 2000, "max": 6500}},
                    }
                },
            }
        },
    )
    fields = flatten_service_fields(action.fields)
    selected = filter_parameters_for_entity(fields, entity)
    result = map_service_schema_result(action, selected, None, entity.entity_id)
    temperature = result.parameters["color_temp_kelvin"]
    assert temperature == {
        "required": False,
        "selector_type": "color_temp",
        "field_details": {"unit": "kelvin", "min": 2000, "max": 6500},
    }
    entity.attributes["supported_color_modes"] = ["brightness"]
    assert filter_parameters_for_entity(fields, entity) == {}


def test_unknown_filter_only_blocks_entity_specific_schema(ha_state: HAEntityState) -> None:
    action = ServiceDefinition(
        domain="demo", service="set", target={}, fields={"value": {"filter": {"unknown": True}}}
    )

    fields = flatten_service_fields(action.fields)
    assert "value" in map_service_schema_result(action, fields, None).parameters
    with pytest.raises(ServiceTargetError, match="Unsupported field filter"):
        filter_parameters_for_entity(fields, map_ha_entity_state(ha_state))
