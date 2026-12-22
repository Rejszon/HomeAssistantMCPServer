"""Test catalog filtering, profile policies and profile lifetime."""

from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import JsonValue

from ha_mcp.domain.exceptions import (
    ServiceNotAllowedError,
    ServiceNotFoundError,
    ServiceParameterError,
    ServiceSecurityError,
)
from ha_mcp.domain.models.service_profile_models import ServiceActionProfile, ServiceProfile
from ha_mcp.domain.security import SecurityPolicy
from ha_mcp.domain.service import HomeAssistantService
from ha_mcp.external.ha_models import HAServiceDefinition, HAServiceDomain

pytestmark = pytest.mark.anyio


@pytest.fixture
def profile_loader(monkeypatch: pytest.MonkeyPatch) -> Mock:
    loader = Mock(
        return_value={
            "light": ServiceProfile(
                services={
                    "turn_on": ServiceActionProfile(name="Custom name", description="Custom text"),
                    "turn_off": ServiceActionProfile(),
                    "not_in_ha": ServiceActionProfile(),
                }
            )
        }
    )
    monkeypatch.setattr("ha_mcp.domain.service.load_entity_profiles", lambda: {})
    monkeypatch.setattr("ha_mcp.domain.service.load_service_profiles", loader)
    return loader


@pytest.fixture
def service(
    ha_client: AsyncMock, profile_loader: Mock, security_policy: SecurityPolicy
) -> HomeAssistantService:
    return HomeAssistantService(client=ha_client, security=security_policy)


@pytest.mark.parametrize(
    ("domain", "expected_ids"),
    [
        (None, [("climate", "set_temperature"), ("light", "turn_off"), ("light", "turn_on")]),
        ("light", [("light", "turn_off"), ("light", "turn_on")]),
        ("climate", [("climate", "set_temperature")]),
        ("missing", []),
        ("li", []),
    ],
)
async def test_filters_exact_domains_and_sorts_by_domain_and_service(
    service: HomeAssistantService,
    ha_client: AsyncMock,
    domain: str | None,
    expected_ids: list[tuple[str, str]],
) -> None:
    result = await service.list_services(domain)

    assert [(item.domain, item.service) for item in result] == expected_ids
    ha_client.get_services.assert_awaited_once_with()


@pytest.mark.parametrize(
    ("profile_data", "expected_services"),
    [
        (None, ["toggle", "turn_off", "turn_on"]),
        ({}, []),
        ({"include_unlisted_services": False, "services": {"turn_off": {}}}, ["turn_off"]),
        ({"include_unlisted_services": False, "services": {"toggle": {}}}, ["toggle"]),
        ({"include_unlisted_services": True}, ["toggle", "turn_off", "turn_on"]),
        (
            {"include_unlisted_services": True, "services": {"turn_on": {}, "not_in_ha": {}}},
            ["toggle", "turn_off", "turn_on"],
        ),
        ({"services": {"not_in_ha": {}}}, []),
    ],
    ids=[
        "no-profile",
        "empty-closed-profile",
        "empty-action-entry",
        "explicit-toggle",
        "include-unlisted",
        "include-unlisted-with-absent-action",
        "only-absent-action",
    ],
)
async def test_profile_controls_availability_without_inventing_ha_actions(
    ha_client: AsyncMock,
    profile_loader: Mock,
    security_policy: SecurityPolicy,
    profile_data: dict[str, JsonValue] | None,
    expected_services: list[str],
) -> None:
    profile_loader.return_value = (
        {} if profile_data is None else {"light": ServiceProfile.model_validate(profile_data)}
    )
    service = HomeAssistantService(client=ha_client, security=security_policy)

    result = await service.list_services("light")

    assert [item.service for item in result] == expected_services


async def test_applies_overrides_and_falls_back_to_ha_text_for_empty_entries(
    service: HomeAssistantService,
) -> None:
    turn_off, turn_on = await service.list_services("light")

    assert (turn_on.name, turn_on.description) == ("Custom name", "Custom text")
    assert (turn_off.name, turn_off.description) == ("HA turn off", "HA turn off description")


async def test_profiles_are_loaded_once_but_each_call_fetches_a_fresh_catalog(
    ha_client: AsyncMock,
    profile_loader: Mock,
    security_policy: SecurityPolicy,
    ha_services: list[HAServiceDomain],
) -> None:
    service = HomeAssistantService(client=ha_client, security=security_policy)
    profile_loader.assert_called_once_with()
    profile_loader.side_effect = AssertionError("Profiles must not be reloaded")
    ha_client.get_services.side_effect = [ha_services, []]

    first = await service.list_services()
    second = await service.list_services()

    assert [(item.domain, item.service) for item in first] == [
        ("climate", "set_temperature"),
        ("light", "turn_off"),
        ("light", "turn_on"),
    ]
    assert second == []
    assert ha_client.get_services.await_count == 2
    profile_loader.assert_called_once_with()


async def test_general_schema_uses_catalog_and_action_profile_without_reading_state(
    service: HomeAssistantService,
    ha_client: AsyncMock,
) -> None:
    result = await service.get_service_schema("light", "turn_on")

    assert result.name == "Custom name"
    assert result.entity_id is None
    assert set(result.parameters) == {"brightness", "brightness_pct", "rgb_color", "transition"}
    ha_client.get_services.assert_awaited_once_with()
    ha_client.get_state.assert_not_awaited()


@pytest.mark.parametrize(
    ("action", "error"),
    [("toggle", ServiceNotAllowedError), ("not_in_ha", ServiceNotFoundError)],
)
async def test_unavailable_action_stops_before_entity_lookup(
    service: HomeAssistantService,
    ha_client: AsyncMock,
    action: str,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        await service.get_service_schema("light", action, "light.kitchen")

    ha_client.get_state.assert_not_awaited()


@pytest.mark.parametrize(
    ("action", "data", "error", "message"),
    [
        ("toggle", {}, ServiceNotAllowedError, "excluded by the profile"),
        ("turn_on", {"rgb_color": [255, 0, 0]}, ServiceParameterError, "unavailable.*rgb_color"),
        ("turn_on", {"area_id": "kitchen"}, ServiceParameterError, "Remove: area_id"),
        ("turn_on", {}, ServiceParameterError, "Missing required.*brightness_pct"),
    ],
)
async def test_invalid_action_is_rejected_before_posting(
    service: HomeAssistantService,
    ha_client: AsyncMock,
    ha_services: list[HAServiceDomain],
    action: str,
    data: dict[str, JsonValue],
    error: type[Exception],
    message: str,
) -> None:
    ha_services[0].services["turn_on"].fields["brightness_pct"] = {"required": True}

    with pytest.raises(error, match=message):
        await service.execute_action("light", action, "light.kitchen", data)

    ha_client.call_service.assert_not_awaited()


async def test_read_only_rejects_calls_before_contacting_ha(
    ha_client: AsyncMock, profile_loader: Mock
) -> None:
    security = SecurityPolicy(read_only=True, blocked_domains=frozenset())
    service = HomeAssistantService(client=ha_client, security=security)

    with pytest.raises(ServiceSecurityError, match="read-only mode"):
        await service.execute_action("light", "turn_on", "light.kitchen")

    ha_client.get_services.assert_not_awaited()
    ha_client.get_state.assert_not_awaited()
    ha_client.call_service.assert_not_awaited()

    state = await service.get_entity_state("light.kitchen")
    assert state.state == "on"


async def test_domain_policy_checks_the_action_domain(
    ha_client: AsyncMock, profile_loader: Mock
) -> None:
    security = SecurityPolicy(read_only=False, blocked_domains=frozenset({"light"}))
    service = HomeAssistantService(client=ha_client, security=security)
    ha_client.get_services.return_value = [
        HAServiceDomain(
            domain="homeassistant", services={"turn_on": HAServiceDefinition(target={})}
        )
    ]

    await service.execute_action("homeassistant", "turn_on", "light.kitchen")

    ha_client.call_service.assert_awaited_once_with(
        "homeassistant", "turn_on", {"entity_id": "light.kitchen"}
    )
