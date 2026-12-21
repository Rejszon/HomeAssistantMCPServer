"""Offline tests for the Home Assistant REST client using RESPX."""

import json
import traceback
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Literal

import httpx
import pytest
import respx
from pydantic import JsonValue

from ha_mcp.config.settings import Settings
from ha_mcp.domain.exceptions import (
    EntityNotFoundError,
    HomeAssistantAPIError,
    HomeAssistantAuthenticationError,
    HomeAssistantConnectionError,
    HomeAssistantError,
    HomeAssistantNotFoundError,
    HomeAssistantServerError,
    HomeAssistantTimeoutError,
)
from ha_mcp.external.ha_client import HomeAssistantClient
from ha_mcp.external.ha_models import HAEntityState, HAServiceDomain

Operation = Literal["get_states", "get_state", "call_service", "get_services"]
STATE_ENDPOINTS: list[tuple[Operation, str, str]] = [
    ("get_states", "GET", "/api/states"),
    ("get_state", "GET", "/api/states/light.kitchen"),
    ("call_service", "POST", "/api/services/light/turn_on"),
]
ENDPOINTS: list[tuple[Operation, str, str]] = [
    *STATE_ENDPOINTS,
    ("get_services", "GET", "/api/services"),
]


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio."""
    return "asyncio"


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Use test credentials without reading the developer's local dotenv file."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    return Settings.model_validate(
        {
            "ha_url": "http://homeassistant.test:8123",
            "ha_token": "unit-test-token",
            "ha_timeout": 2.5,
        }
    )


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[HomeAssistantClient]:
    """Always close HTTP resources, including when assertions fail."""
    async with HomeAssistantClient(settings) as instance:
        yield instance


@pytest.fixture
def state_payload() -> dict[str, JsonValue]:
    """Provide a realistic HA state with attributes and extra metadata."""
    return {
        "entity_id": "light.kitchen",
        "state": "on",
        "attributes": {"friendly_name": "Kitchen", "brightness": 120, "supported_features": 0},
        "last_changed": "2026-12-12T10:15:00+00:00",
        "last_updated": "2026-12-12T10:16:00+00:00",
        "last_reported": "2026-12-12T10:17:00+00:00",
        "context": {"id": "test-context", "parent_id": None, "user_id": None},
    }


async def _call_endpoint(
    client: HomeAssistantClient, operation: Operation
) -> HAEntityState | list[HAEntityState] | list[HAServiceDomain]:
    """Exercise the same error contract on each public REST method."""
    if operation == "get_states":
        return await client.get_states()
    if operation == "get_state":
        return await client.get_state("light.kitchen")
    if operation == "get_services":
        return await client.get_services()
    return await client.call_service("light", "turn_on")


@pytest.mark.anyio
async def test_get_states_returns_models_without_filtering(
    client: HomeAssistantClient, state_payload: dict[str, JsonValue], respx_mock: respx.MockRouter
) -> None:
    """The state list is validated, preserving attributes and extra metadata."""
    route = respx_mock.get("http://homeassistant.test:8123/api/states").respond(
        200, json=[state_payload]
    )

    states = await client.get_states()

    assert states == [HAEntityState.model_validate(state_payload)]
    assert states[0].attributes == state_payload["attributes"]
    assert states[0].model_extra == {"context": state_payload["context"]}
    assert states[0].last_updated == datetime(2026, 12, 12, 10, 16, tzinfo=UTC)
    assert route.calls.last.request.content == b""


@pytest.mark.anyio
async def test_get_state_encodes_identifier(
    client: HomeAssistantClient, state_payload: dict[str, JsonValue], respx_mock: respx.MockRouter
) -> None:
    """Identifiers are encoded as a URL component, not interpolated verbatim."""
    entity_id = "sensor.room temperature"
    state_payload["entity_id"] = entity_id
    route = respx_mock.get(
        "http://homeassistant.test:8123/api/states/sensor.room%20temperature"
    ).respond(200, json=state_payload)

    state = await client.get_state(entity_id)

    assert state.entity_id == entity_id
    assert isinstance(state, HAEntityState)
    assert route.calls.last.request.url.raw_path == b"/api/states/sensor.room%20temperature"


@pytest.mark.anyio
@pytest.mark.parametrize("data", [None, {}, {"entity_id": "light.kitchen", "brightness": 120}])
async def test_call_service_posts_json_and_returns_changed_states(
    client: HomeAssistantClient,
    state_payload: dict[str, JsonValue],
    respx_mock: respx.MockRouter,
    data: dict[str, JsonValue] | None,
) -> None:
    """POST sends service data and parses the list of changed states."""
    route = respx_mock.post("http://homeassistant.test:8123/api/services/light/turn_on").respond(
        200, json=[state_payload]
    )

    states = await client.call_service("light", "turn_on", data)

    assert states == [HAEntityState.model_validate(state_payload)]
    assert json.loads(route.calls.last.request.content) == (data if data is not None else {})
    assert route.calls.last.request.headers["Content-Type"] == "application/json"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("response", "expected"),
    [
        pytest.param(
            httpx.Response(
                400,
                json={"message": "The selected preset is unavailable. Reference: unit-test-token"},
            ),
            "Home Assistant rejected 'climate.set_preset_mode' for 'climate.kitchen' (HTTP 400). "
            "The selected preset is unavailable. Reference: [redacted]",
            id="json-message",
        ),
        pytest.param(
            httpx.Response(400, text="400: Bad Request"),
            "Home Assistant rejected 'climate.set_preset_mode' for 'climate.kitchen' (HTTP 400). "
            "Check the supplied values against the action schema.",
            id="generic-bad-request",
        ),
        pytest.param(
            httpx.Response(500, json={"message": "Internal integration failure"}),
            "Home Assistant returned a server error.",
            id="internal-error",
        ),
    ],
)
async def test_call_service_reports_action_validation_errors(
    client: HomeAssistantClient,
    respx_mock: respx.MockRouter,
    response: httpx.Response,
    expected: str,
) -> None:
    respx_mock.post("http://homeassistant.test:8123/api/services/climate/set_preset_mode").mock(
        return_value=response
    )

    with pytest.raises(HomeAssistantAPIError) as caught:
        await client.call_service(
            "climate", "set_preset_mode", {"entity_id": "climate.kitchen", "preset_mode": "boost"}
        )

    assert str(caught.value) == expected
    assert caught.value.status_code == response.status_code


@pytest.mark.anyio
@pytest.mark.parametrize("operation,method,path", ENDPOINTS)
async def test_request_inherits_authorization_and_timeout(
    client: HomeAssistantClient,
    state_payload: dict[str, JsonValue],
    service_catalog_payload: list[dict[str, JsonValue]],
    respx_mock: respx.MockRouter,
    operation: Operation,
    method: str,
    path: str,
) -> None:
    """Prepared requests retain the shared client's token and timeout settings."""
    payload = (
        service_catalog_payload
        if operation == "get_services"
        else state_payload
        if operation == "get_state"
        else [state_payload]
    )
    route = respx_mock.request(method, f"http://homeassistant.test:8123{path}").respond(
        200, json=payload
    )

    await _call_endpoint(client, operation)

    request = route.calls.last.request
    assert request.headers["Authorization"] == "Bearer unit-test-token"
    assert request.extensions["timeout"] == {"connect": 2.5, "read": 2.5, "write": 2.5, "pool": 2.5}


@pytest.mark.anyio
@pytest.mark.parametrize("operation,method,path", ENDPOINTS)
@pytest.mark.parametrize(
    "status_code,exception_type",
    [
        (302, HomeAssistantAPIError),
        (400, HomeAssistantAPIError),
        (401, HomeAssistantAuthenticationError),
        (403, HomeAssistantAPIError),
        (404, HomeAssistantNotFoundError),
        (405, HomeAssistantAPIError),
        (429, HomeAssistantAPIError),
        (500, HomeAssistantServerError),
        (503, HomeAssistantServerError),
    ],
)
async def test_http_failures_are_mapped_before_parsing(
    client: HomeAssistantClient,
    respx_mock: respx.MockRouter,
    operation: Operation,
    method: str,
    path: str,
    status_code: int,
    exception_type: type[HomeAssistantError],
) -> None:
    """All endpoints map statuses even for non-JSON error bodies and redirects."""
    route = respx_mock.request(method, f"http://homeassistant.test:8123{path}").respond(
        status_code, text="private-error-body", headers={"Location": "/other"}
    )
    expected = (
        EntityNotFoundError if operation == "get_state" and status_code == 404 else exception_type
    )

    with pytest.raises(expected) as caught:
        await _call_endpoint(client, operation)

    assert type(caught.value) is expected
    assert route.call_count == 1
    assert "private-error-body" not in str(caught.value)
    if isinstance(caught.value, HomeAssistantAPIError):
        assert caught.value.status_code == status_code
    if isinstance(caught.value, EntityNotFoundError):
        assert caught.value.entity_id == "light.kitchen"


@pytest.mark.anyio
@pytest.mark.parametrize("operation,method,path", ENDPOINTS)
@pytest.mark.parametrize(
    "error_type,expected",
    [
        (httpx.ConnectTimeout, HomeAssistantTimeoutError),
        (httpx.ReadTimeout, HomeAssistantTimeoutError),
        (httpx.WriteTimeout, HomeAssistantTimeoutError),
        (httpx.PoolTimeout, HomeAssistantTimeoutError),
        (httpx.ConnectError, HomeAssistantConnectionError),
        (httpx.ReadError, HomeAssistantConnectionError),
        (httpx.RemoteProtocolError, HomeAssistantConnectionError),
    ],
)
async def test_transport_failures_are_mapped(
    client: HomeAssistantClient,
    respx_mock: respx.MockRouter,
    operation: Operation,
    method: str,
    path: str,
    error_type: type[httpx.RequestError],
    expected: type[HomeAssistantError],
) -> None:
    """No endpoint exposes HTTPX request errors to its caller."""
    respx_mock.request(method, f"http://homeassistant.test:8123{path}").mock(
        side_effect=error_type("transport failure")
    )

    with pytest.raises(expected):
        await _call_endpoint(client, operation)


@pytest.mark.anyio
@pytest.mark.parametrize("operation,method,path", ENDPOINTS)
@pytest.mark.parametrize(
    "body", [b"not-json", b"null", b"42", b'{"state":"private-value"}', b"[{}]"]
)
async def test_invalid_payloads_are_mapped_without_exposing_values(
    client: HomeAssistantClient,
    respx_mock: respx.MockRouter,
    operation: Operation,
    method: str,
    path: str,
    body: bytes,
) -> None:
    """Invalid JSON and schema mismatches produce sanitized client exceptions."""
    respx_mock.request(method, f"http://homeassistant.test:8123{path}").respond(200, content=body)

    with pytest.raises(HomeAssistantAPIError) as caught:
        await _call_endpoint(client, operation)

    assert caught.value.status_code == 200
    formatted = "".join(traceback.format_exception(caught.value))
    assert "private-value" not in formatted
    assert "ValidationError" not in formatted


@pytest.mark.anyio
@pytest.mark.parametrize("operation,method,path", STATE_ENDPOINTS)
@pytest.mark.parametrize(
    "field,value",
    [("state", 21), ("attributes", []), ("last_changed", "private-value")],
)
async def test_invalid_state_fields_are_mapped(
    client: HomeAssistantClient,
    state_payload: dict[str, JsonValue],
    respx_mock: respx.MockRouter,
    operation: Operation,
    method: str,
    path: str,
    field: str,
    value: JsonValue,
) -> None:
    """Endpoint parsing validates state fields, not just the outer JSON shape."""
    state_payload[field] = value
    payload = state_payload if operation == "get_state" else [state_payload]
    respx_mock.request(method, f"http://homeassistant.test:8123{path}").respond(200, json=payload)

    with pytest.raises(HomeAssistantAPIError) as caught:
        await _call_endpoint(client, operation)

    assert "private-value" not in "".join(traceback.format_exception(caught.value))


@pytest.mark.anyio
async def test_empty_lists_are_valid(
    client: HomeAssistantClient, respx_mock: respx.MockRouter
) -> None:
    """An empty home or a service with no changed states is a valid response."""
    respx_mock.get("http://homeassistant.test:8123/api/states").respond(200, json=[])
    respx_mock.post("http://homeassistant.test:8123/api/services/light/turn_on").respond(
        200, json=[]
    )

    assert await client.get_states() == []
    assert await client.call_service("light", "turn_on") == []

    respx_mock.get("http://homeassistant.test:8123/api/services").respond(200, json=[])
    assert await client.get_services() == []


@pytest.mark.anyio
async def test_get_services_preserves_catalog_without_applying_profiles(
    client: HomeAssistantClient,
    service_catalog_payload: list[dict[str, JsonValue]],
    respx_mock: respx.MockRouter,
) -> None:
    route = respx_mock.get("http://homeassistant.test:8123/api/services").respond(
        200, json=service_catalog_payload
    )

    groups = await client.get_services()

    assert [
        group.model_dump(mode="json", exclude_unset=True) for group in groups
    ] == service_catalog_payload
    assert "toggle" in groups[0].services
    assert route.calls.last.request.content == b""


@pytest.mark.anyio
@pytest.mark.parametrize(
    "group",
    [
        {"domain": "light"},
        {"domain": "light", "services": {"turn_on": None}},
        {"domain": "light", "services": {"turn_on": {"fields": []}}},
    ],
    ids=["missing-services", "invalid-definition", "invalid-fields"],
)
async def test_get_services_maps_invalid_catalog_structure(
    client: HomeAssistantClient, respx_mock: respx.MockRouter, group: dict[str, JsonValue]
) -> None:
    respx_mock.get("http://homeassistant.test:8123/api/services").respond(200, json=[group])

    with pytest.raises(HomeAssistantAPIError) as caught:
        await client.get_services()

    assert caught.value.status_code == 200
    assert str(caught.value) == "Home Assistant returned an invalid service catalog."


@pytest.mark.anyio
@pytest.mark.parametrize("raise_error", [False, True])
async def test_context_manager_closes_session(settings: Settings, raise_error: bool) -> None:
    """The shared session is closed on normal exit and on exceptions."""
    client = HomeAssistantClient(settings)
    try:
        async with client as entered:
            assert entered is client
            assert not client.http.is_closed
            if raise_error:
                raise ValueError("test failure")
    except ValueError:
        if not raise_error:
            raise

    assert client.http.is_closed
    await client.aclose()
    assert client.http.is_closed
