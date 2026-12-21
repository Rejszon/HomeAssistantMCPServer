"""Asynchronous REST client for Home Assistant."""

from typing import Self
from urllib.parse import quote

import httpx
from pydantic import JsonValue, TypeAdapter, ValidationError

from ha_mcp.config.settings import Settings
from ha_mcp.domain.exceptions import (
    EntityNotFoundError,
    HomeAssistantAPIError,
    HomeAssistantAuthenticationError,
    HomeAssistantConnectionError,
    HomeAssistantNotFoundError,
    HomeAssistantServerError,
    HomeAssistantTimeoutError,
)
from ha_mcp.external.ha_models import HAEntityState, HAServiceDomain

_STATES_ADAPTER = TypeAdapter(list[HAEntityState])
_SERVICES_ADAPTER = TypeAdapter(list[HAServiceDomain])


def _action_error_detail(response: httpx.Response) -> str | None:
    media_type, _, _ = response.headers.get("Content-Type", "").partition(";")
    if media_type.strip().lower() != "application/json":
        return None

    try:
        body = response.json()
    except (ValueError, RecursionError):
        return None

    message = body.get("message") if isinstance(body, dict) else None
    if not isinstance(message, str):
        return None

    token = response.request.headers.get("Authorization", "").removeprefix("Bearer ")
    if token:
        message = message.replace(token, "[redacted]")
    return " ".join(message.split()) or None


class HomeAssistantClient:
    """Own a shared HTTP session and expose Home Assistant REST operations."""

    def __init__(self, settings: Settings) -> None:
        """Create the shared HTTP session using validated application settings."""
        self.http = httpx.AsyncClient(
            base_url=f"{str(settings.ha_url).rstrip('/')}/",
            headers={"Authorization": f"Bearer {settings.ha_token.get_secret_value()}"},
            timeout=settings.ha_timeout,
        )

    async def __aenter__(self) -> Self:
        """Return this client from an async context manager."""
        return self

    async def __aexit__(self, *_: object) -> None:
        """Close the shared HTTP session when leaving an async context manager."""
        await self.aclose()

    async def aclose(self) -> None:
        """Close the shared HTTP session."""
        await self.http.aclose()

    async def get_states(self) -> list[HAEntityState]:
        """Fetch and validate all readable entity states from GET /api/states."""
        request = self.http.build_request("GET", "api/states")
        response = await self._send(request)
        try:
            return _STATES_ADAPTER.validate_json(response.content)
        except ValidationError:
            raise HomeAssistantAPIError(
                "Home Assistant returned an invalid entity list.", status_code=response.status_code
            ) from None

    async def get_state(self, entity_id: str) -> HAEntityState:
        """Return the state for one entity, raising if that entity does not exist."""
        path = f"api/states/{quote(entity_id, safe='')}"
        request = self.http.build_request("GET", path)
        try:
            response = await self._send(request)
        except HomeAssistantNotFoundError:
            raise EntityNotFoundError(entity_id) from None
        try:
            return HAEntityState.model_validate_json(response.content)
        except ValidationError:
            raise HomeAssistantAPIError(
                "Home Assistant returned an invalid entity state.", status_code=response.status_code
            ) from None

    async def get_services(self) -> list[HAServiceDomain]:
        """Fetch and validate the full service catalog from GET /api/services."""
        request = self.http.build_request("GET", "api/services")
        response = await self._send(request)
        try:
            return _SERVICES_ADAPTER.validate_json(response.content)
        except ValidationError:
            raise HomeAssistantAPIError(
                "Home Assistant returned an invalid service catalog.",
                status_code=response.status_code,
            ) from None

    async def call_service(
        self,
        domain: str,
        service: str,
        data: dict[str, JsonValue] | None = None,
    ) -> list[HAEntityState]:
        path = f"api/services/{quote(domain, safe='')}/{quote(service, safe='')}"
        request = self.http.build_request("POST", path, json=data if data is not None else {})
        action = f"'{domain}.{service}'"
        entity_id = data.get("entity_id") if data is not None else None
        if isinstance(entity_id, str):
            action = f"{action} for '{entity_id}'"
        response = await self._send(request, action=action)
        try:
            return _STATES_ADAPTER.validate_json(response.content)
        except ValidationError:
            raise HomeAssistantAPIError(
                "Home Assistant returned an invalid changed-state list.",
                status_code=response.status_code,
            ) from None

    async def _send(self, request: httpx.Request, *, action: str | None = None) -> httpx.Response:
        try:
            response = await self.http.send(request)
        except httpx.TimeoutException as exc:
            raise HomeAssistantTimeoutError("Home Assistant request timed out.") from exc
        except httpx.RequestError as exc:
            raise HomeAssistantConnectionError("Could not connect to Home Assistant.") from exc

        status_code = response.status_code
        if status_code == httpx.codes.UNAUTHORIZED:
            raise HomeAssistantAuthenticationError(
                "Home Assistant rejected the configured credentials."
            )
        if status_code == httpx.codes.NOT_FOUND:
            raise HomeAssistantNotFoundError("The requested Home Assistant resource was not found.")
        if response.is_server_error:
            raise HomeAssistantServerError(
                "Home Assistant returned a server error.", status_code=status_code
            )
        if status_code == httpx.codes.BAD_REQUEST and action is not None:
            detail = (
                _action_error_detail(response)
                or "Check the supplied values against the action schema."
            )
            raise HomeAssistantAPIError(
                f"Home Assistant rejected {action} (HTTP {status_code}). {detail}",
                status_code=status_code,
            )
        if not response.is_success:
            raise HomeAssistantAPIError(
                "Home Assistant rejected the request.", status_code=status_code
            )
        return response
