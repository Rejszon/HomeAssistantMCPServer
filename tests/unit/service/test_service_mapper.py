"""Test full service definitions and compact discovery results separately."""

from copy import deepcopy

import pytest
from pydantic import JsonValue

from ha_mcp.domain.mappers.service_mapper import map_ha_service_domain, map_service_summary
from ha_mcp.domain.models.service_profile_models import ServiceActionProfile
from ha_mcp.external.ha_models import HAServiceDefinition, HAServiceDomain


def test_maps_all_actions_without_filtering_or_overriding(
    ha_services: list[HAServiceDomain],
) -> None:
    group = ha_services[0]

    definitions = map_ha_service_domain(group)

    assert [definition.service for definition in definitions] == list(group.services)
    for definition in definitions:
        source = group.services[definition.service]
        assert definition.model_dump() == {
            "domain": "light",
            "service": definition.service,
            "name": source.name,
            "description": source.description,
            "fields": source.fields,
            "target": source.target,
        }


def test_nested_fields_and_targets_are_independent_copies(
    ha_services: list[HAServiceDomain],
) -> None:
    group = ha_services[0]
    before = deepcopy(group.model_dump())
    definition = next(item for item in map_ha_service_domain(group) if item.service == "turn_on")

    brightness = definition.fields["brightness"]
    assert isinstance(brightness, dict)
    selector = brightness["selector"]
    assert isinstance(selector, dict)
    number = selector["number"]
    assert isinstance(number, dict)
    number["max"] = 100

    assert definition.target is not None
    entities = definition.target["entity"]
    assert isinstance(entities, list)
    entity = entities[0]
    assert isinstance(entity, dict)
    entity["domain"] = "switch"

    assert group.model_dump() == before


@pytest.mark.parametrize("target", [None, {}], ids=["absent", "empty"])
def test_target_preserves_the_difference_between_absent_and_empty(
    target: dict[str, JsonValue] | None,
) -> None:
    group = HAServiceDomain(
        domain="light", services={"turn_on": HAServiceDefinition(target=target)}
    )

    assert map_ha_service_domain(group)[0].target == target


@pytest.mark.parametrize(
    ("profile_data", "expected_name", "expected_description"),
    [
        (None, "HA turn on", "HA turn on description"),
        ({}, "HA turn on", "HA turn on description"),
        ({"name": None, "description": None}, "HA turn on", "HA turn on description"),
        ({"name": "Custom name"}, "Custom name", "HA turn on description"),
        ({"description": "Custom description"}, "HA turn on", "Custom description"),
        (
            {"name": "Custom name", "description": "Custom description"},
            "Custom name",
            "Custom description",
        ),
    ],
    ids=["no-profile", "empty", "null-overrides", "name-only", "description-only", "both"],
)
def test_summary_overrides_each_text_field_independently_without_changing_definition(
    ha_services: list[HAServiceDomain],
    profile_data: dict[str, JsonValue] | None,
    expected_name: str,
    expected_description: str,
) -> None:
    definition = next(
        item for item in map_ha_service_domain(ha_services[0]) if item.service == "turn_on"
    )
    before = deepcopy(definition.model_dump())
    profile = (
        ServiceActionProfile.model_validate(profile_data) if profile_data is not None else None
    )

    summary = map_service_summary(definition, profile)

    assert summary.model_dump() == {
        "domain": "light",
        "service": "turn_on",
        "name": expected_name,
        "description": expected_description,
    }
    assert definition.model_dump() == before


def test_summary_preserves_missing_ha_text(ha_services: list[HAServiceDomain]) -> None:
    definition = map_ha_service_domain(ha_services[0])[0]

    summary = map_service_summary(definition, ServiceActionProfile())

    assert summary.name is None
    assert summary.description is None


def test_empty_domain_has_no_definitions() -> None:
    assert map_ha_service_domain(HAServiceDomain(domain="light", services={})) == []
