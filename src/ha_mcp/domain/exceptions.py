"""Domain exceptions for Home Assistant communication failures."""


class HomeAssistantError(Exception):
    """Base exception for expected Home Assistant errors."""


class HomeAssistantAuthenticationError(HomeAssistantError):
    """Raised when Home Assistant rejects the configured credentials."""


class HomeAssistantNotFoundError(HomeAssistantError):
    """Raised when a requested Home Assistant resource does not exist."""


class EntityNotFoundError(HomeAssistantNotFoundError):
    """Raised when the requested entity does not exist."""

    def __init__(self, entity_id: str) -> None:
        self.entity_id = entity_id
        super().__init__(f"Entity '{entity_id}' was not found.")


class HomeAssistantAPIError(HomeAssistantError):
    """Raised for unexpected HTTP statuses or invalid Home Assistant payloads."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        self.status_code = status_code
        super().__init__(message)


class HomeAssistantServerError(HomeAssistantAPIError):
    """Raised when Home Assistant responds with a 5xx status code."""


class HomeAssistantConnectionError(HomeAssistantError):
    """Raised when the HTTP request cannot reach Home Assistant."""


class HomeAssistantTimeoutError(HomeAssistantConnectionError):
    """Raised when a Home Assistant request exceeds its configured timeout."""
