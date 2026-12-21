"""Domain exceptions for Home Assistant communication failures."""


class HomeAssistantError(Exception):
    """Base exception for expected Home Assistant errors."""


class HomeAssistantAuthenticationError(HomeAssistantError):
    """Raised when Home Assistant rejects the configured credentials."""


class ServiceSchemaError(HomeAssistantError):
    """The selected action cannot be described consistently."""


class ServiceTargetError(HomeAssistantError):
    """The supplied entity cannot be matched to the action or its parameters."""


class ServiceParameterError(HomeAssistantError):
    """Required action data is missing or supplied data is not allowed."""


class ServiceSecurityError(HomeAssistantError):
    """The server's security policy disallows a Home Assistant action."""


class HomeAssistantNotFoundError(HomeAssistantError):
    """Raised when a requested Home Assistant resource does not exist."""


class ServiceNotFoundError(HomeAssistantNotFoundError):
    """The requested domain or service is missing from the HA catalog."""

    def __init__(self, domain: str, service: str) -> None:
        self.domain = domain
        self.service = service
        super().__init__(f"Service '{domain}.{service}' was not found.")


class ServiceNotAllowedError(HomeAssistantError):
    """The service is excluded by the configured domain profile."""

    def __init__(self, domain: str, service: str) -> None:
        self.domain = domain
        self.service = service
        super().__init__(f"Service '{domain}.{service}' is excluded by the profile.")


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
