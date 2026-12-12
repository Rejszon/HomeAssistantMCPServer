"""Tests of entity normalization and profile-based output selection."""

import pytest
from pydantic import JsonValue

from ha_mcp.domain.mappers.entity_mapper import (
    map_entity_state_result,
    map_entity_summary,
    map_ha_entity_state,
)
from ha_mcp.domain.models.entity_profile_models import EntityAttributeProfile, EntityProfile
from ha_mcp.external.ha_models import HAEntityState


def test_normalization_retains_identity_state_and_all_attributes(ha_state: HAEntityState) -> None:
    entity = map_ha_entity_state(ha_state)

    assert entity.entity_id == "light.kitchen"
    assert entity.domain == "light"
    assert entity.name == "Kitchen light"
    assert entity.state == "on"
    assert entity.attributes == ha_state.attributes


@pytest.mark.parametrize("friendly_name", [None, "", "  ", 42, False])
def test_invalid_friendly_name_uses_readable_object_id(
    ha_state: HAEntityState, friendly_name: JsonValue
) -> None:
    ha_state.entity_id = "switch.coffee_machine"
    ha_state.attributes["friendly_name"] = friendly_name

    assert map_ha_entity_state(ha_state).name == "coffee machine"


def test_missing_friendly_name_uses_readable_object_id(ha_state: HAEntityState) -> None:
    ha_state.attributes.pop("friendly_name")

    assert map_ha_entity_state(ha_state).name == "kitchen"


@pytest.mark.parametrize("entity_id", ["light", ".kitchen", "light.", "light.kitchen.extra"])
def test_malformed_entity_id_is_rejected(ha_state: HAEntityState, entity_id: str) -> None:
    ha_state.entity_id = entity_id

    with pytest.raises(ValueError, match="Invalid entity ID"):
        map_ha_entity_state(ha_state)


def test_summary_exposes_only_discovery_fields(ha_state: HAEntityState) -> None:
    summary = map_entity_summary(map_ha_entity_state(ha_state))

    assert summary.model_dump() == {
        "entity_id": "light.kitchen",
        "domain": "light",
        "name": "Kitchen light",
    }


def test_profile_selects_existing_attributes_and_their_descriptions(
    ha_state: HAEntityState,
) -> None:
    profile = EntityProfile(
        attributes={
            "brightness": EntityAttributeProfile(description="Current brightness."),
            "color_mode": EntityAttributeProfile(),
            "rgb_color": EntityAttributeProfile(description="Current RGB color."),
        }
    )

    result = map_entity_state_result(map_ha_entity_state(ha_state), profile)

    assert result.attributes == {"brightness": 128, "color_mode": "brightness"}
    assert result.attribute_descriptions == {"brightness": "Current brightness."}


@pytest.mark.parametrize("include_unlisted", [False, True])
def test_profile_controls_unlisted_attributes(
    ha_state: HAEntityState, include_unlisted: bool
) -> None:
    profile = EntityProfile(
        include_unlisted_attributes=include_unlisted,
        attributes={"brightness": EntityAttributeProfile(description="Current brightness.")},
    )

    result = map_entity_state_result(map_ha_entity_state(ha_state), profile)

    assert result.attributes == (ha_state.attributes if include_unlisted else {"brightness": 128})
    assert result.attribute_descriptions == {"brightness": "Current brightness."}


def test_no_profile_preserves_all_values_without_descriptions(ha_state: HAEntityState) -> None:
    result = map_entity_state_result(map_ha_entity_state(ha_state), None)

    assert result.attributes == ha_state.attributes
    assert result.attributes["optional_value"] is None
    assert result.attributes["assumed_state"] is False
    assert result.attributes["zero"] == 0
    assert result.attributes["details"] == {"levels": [0, 128]}
    assert result.attribute_descriptions == {}


def test_profile_preserves_explicit_null_false_and_zero(ha_state: HAEntityState) -> None:
    profile = EntityProfile(
        attributes={
            name: EntityAttributeProfile() for name in ("optional_value", "assumed_state", "zero")
        }
    )

    result = map_entity_state_result(map_ha_entity_state(ha_state), profile)

    assert result.attributes == {"optional_value": None, "assumed_state": False, "zero": 0}


def test_empty_profile_exposes_no_attributes(ha_state: HAEntityState) -> None:
    result = map_entity_state_result(map_ha_entity_state(ha_state), EntityProfile())

    assert result.attributes == {}
    assert result.attribute_descriptions == {}


@pytest.mark.parametrize("with_profile", [False, True])
def test_result_mutations_do_not_change_full_entity_or_ha_payload(
    ha_state: HAEntityState, with_profile: bool
) -> None:
    original = ha_state.model_dump()
    entity = map_ha_entity_state(ha_state)
    profile = (
        EntityProfile(attributes={"details": EntityAttributeProfile()}) if with_profile else None
    )
    result = map_entity_state_result(entity, profile)

    details = result.attributes["details"]
    assert isinstance(details, dict)
    levels = details["levels"]
    assert isinstance(levels, list)
    levels.append(255)

    assert entity.attributes["details"] == {"levels": [0, 128]}
    assert ha_state.model_dump() == original


def test_domain_mutations_do_not_change_ha_payload(ha_state: HAEntityState) -> None:
    entity = map_ha_entity_state(ha_state)
    details = entity.attributes["details"]
    assert isinstance(details, dict)
    details["new_value"] = True

    assert ha_state.attributes["details"] == {"levels": [0, 128]}
