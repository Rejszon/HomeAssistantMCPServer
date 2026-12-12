"""Validation of HA payloads without filtering domain attributes."""

import pytest
from pydantic import JsonValue, ValidationError

from ha_mcp.external.ha_models import HAEntityState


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


@pytest.mark.parametrize(
    "field", ["entity_id", "state", "attributes", "last_changed", "last_updated"]
)
def test_required_fields_are_validated(payload: dict[str, JsonValue], field: str) -> None:
    """Incomplete state objects are not accepted as valid HA responses."""
    del payload[field]

    with pytest.raises(ValidationError):
        HAEntityState.model_validate(payload)
