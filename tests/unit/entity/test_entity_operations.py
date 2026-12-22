"""Tests of entity orchestration against the Home Assistant client contract."""

from unittest.mock import AsyncMock, Mock

import pytest

from ha_mcp.domain.models.entity_profile_models import EntityAttributeProfile, EntityProfile
from ha_mcp.domain.security import SecurityPolicy
from ha_mcp.domain.service import HomeAssistantService

pytestmark = pytest.mark.anyio


@pytest.fixture
def profile_loader(monkeypatch: pytest.MonkeyPatch) -> Mock:
    loader = Mock(
        return_value={
            "light": EntityProfile(
                attributes={"brightness": EntityAttributeProfile(description="Current brightness.")}
            )
        }
    )
    monkeypatch.setattr("ha_mcp.domain.service.load_entity_profiles", loader)
    return loader


@pytest.fixture
def service(
    ha_client: AsyncMock, profile_loader: Mock, security_policy: SecurityPolicy
) -> HomeAssistantService:
    return HomeAssistantService(client=ha_client, security=security_policy)


@pytest.mark.parametrize(
    ("domain", "expected_ids"),
    [
        (
            None,
            [
                "light.kitchen",
                "sensor.room_temperature",
                "binary_sensor.kitchen_window",
                "switch.coffee_machine",
            ],
        ),
        ("sensor", ["sensor.room_temperature"]),
        ("light", ["light.kitchen"]),
        ("vacuum", []),
    ],
)
async def test_list_entities_filters_exact_domains(
    service: HomeAssistantService, ha_client: AsyncMock, domain: str | None, expected_ids: list[str]
) -> None:
    result = await service.list_entities(domain)

    assert [entity.entity_id for entity in result] == expected_ids
    ha_client.get_states.assert_awaited_once_with()


async def test_list_entities_handles_an_empty_ha_response(
    service: HomeAssistantService, ha_client: AsyncMock
) -> None:
    ha_client.get_states.return_value = []

    assert await service.list_entities() == []


async def test_get_entity_state_applies_the_domain_profile(
    service: HomeAssistantService, ha_client: AsyncMock
) -> None:
    result = await service.get_entity_state("light.kitchen")

    assert result.entity_id == "light.kitchen"
    assert result.state == "on"
    assert result.attributes == {"brightness": 128}
    assert result.attribute_descriptions == {"brightness": "Current brightness."}
    ha_client.get_state.assert_awaited_once_with("light.kitchen")


async def test_get_entity_state_uses_fallback_without_a_domain_profile(
    service: HomeAssistantService,
) -> None:
    result = await service.get_entity_state("sensor.room_temperature")

    assert result.state == "21.5"
    assert result.attributes == {"friendly_name": "Room temperature", "unit_of_measurement": "°C"}
    assert result.attribute_descriptions == {}


async def test_profiles_are_loaded_only_at_service_construction(
    ha_client: AsyncMock, profile_loader: Mock, security_policy: SecurityPolicy
) -> None:
    service = HomeAssistantService(client=ha_client, security=security_policy)
    profile_loader.assert_called_once_with()
    profile_loader.side_effect = AssertionError("Profiles must not be reloaded")

    await service.list_entities()
    first = await service.get_entity_state("light.kitchen")
    second = await service.get_entity_state("light.kitchen")

    assert first.attributes == second.attributes == {"brightness": 128}
    profile_loader.assert_called_once_with()
