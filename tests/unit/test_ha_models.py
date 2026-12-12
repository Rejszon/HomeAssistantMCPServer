"""Validation of HA payloads without filtering domain attributes."""

import pytest
from pydantic import JsonValue, ValidationError

from ha_mcp.external.ha_models import HAEntityState, HAServiceDefinition, HAServiceDomain


@pytest.fixture
def payload() -> dict[str, JsonValue]:
    """Provide the required state fields without the optional last_reported."""
    return {
        "entity_id": "sensor.temperature",
        "state": "21.4",
        "attributes": {"unit_of_measurement": "°C", "custom": [None, True, {"value": 1}]},
        "last_changed": "2026-12-12T12:00:00+01:00",
        "last_updated": "2026-12-12T12:00:01+01:00",
    }


@pytest.mark.parametrize("state", ["21.4", "unknown", "unavailable", "on", "off"])
def test_states_remain_textual(payload: dict[str, JsonValue], state: str) -> None:
    """The state model does not interpret values according to the entity domain."""
    payload["state"] = state

    entity = HAEntityState.model_validate(payload)

    assert entity.state == state
    assert entity.attributes == payload["attributes"]
    assert entity.last_changed.utcoffset() is not None
    assert entity.last_reported is None


@pytest.mark.parametrize("field", ["last_changed", "last_updated", "last_reported"])
def test_naive_timestamps_are_rejected(payload: dict[str, JsonValue], field: str) -> None:
    """HA timestamp fields must include timezone information."""
    payload[field] = "2026-12-12T12:00:00"

    with pytest.raises(ValidationError):
        HAEntityState.model_validate(payload)


def test_service_catalog_retains_typed_definitions_and_nested_metadata(
    service_catalog_payload: list[dict[str, JsonValue]],
) -> None:
    groups = [HAServiceDomain.model_validate(group) for group in service_catalog_payload]

    assert [
        group.model_dump(mode="json", exclude_unset=True) for group in groups
    ] == service_catalog_payload
    definition = groups[0].services["turn_on"]
    assert isinstance(definition, HAServiceDefinition)
    assert definition.name == "HA turn on"
    assert definition.description == "HA turn on description"
    assert definition.response == {"optional": False}
    assert definition.model_extra == {"custom": [None, False, 0, {"nested": ["value"]}]}


@pytest.mark.parametrize("data", [{}, {"fields": {}}], ids=["empty", "fields-only"])
def test_minimal_service_definition_uses_optional_defaults(data: dict[str, JsonValue]) -> None:
    definition = HAServiceDefinition.model_validate(data)

    assert definition.fields == {}
    assert definition.name is None
    assert definition.description is None
    assert definition.target is None
    assert definition.response is None


@pytest.mark.parametrize(
    ("field", "value"),
    [("name", 42), ("description", []), ("fields", []), ("target", []), ("response", "invalid")],
)
def test_invalid_service_definition_fields_are_rejected(field: str, value: JsonValue) -> None:
    with pytest.raises(ValidationError):
        HAServiceDefinition.model_validate({field: value})


@pytest.mark.parametrize(
    "data",
    [
        {"services": {}},
        {"domain": "light"},
        {"domain": 42, "services": {}},
        {"domain": "light", "services": []},
        {"domain": "light", "services": {"turn_on": None}},
    ],
    ids=[
        "missing-domain",
        "missing-services",
        "invalid-domain",
        "invalid-map",
        "invalid-definition",
    ],
)
def test_invalid_service_domain_is_rejected(data: dict[str, JsonValue]) -> None:
    with pytest.raises(ValidationError):
        HAServiceDomain.model_validate(data)


@pytest.mark.parametrize(
    "field", ["entity_id", "state", "attributes", "last_changed", "last_updated"]
)
def test_required_fields_are_validated(payload: dict[str, JsonValue], field: str) -> None:
    """Incomplete state objects are not accepted as valid HA responses."""
    del payload[field]

    with pytest.raises(ValidationError):
        HAEntityState.model_validate(payload)
