"""Client errors independent of the HTTP transport and MCP presentation."""


class HomeAssistantClientError(Exception):
    """Base error reported by a Home Assistant client."""


class EntityNotFoundError(HomeAssistantClientError):
    """The requested entity does not exist, unlike an unavailable entity."""

    def __init__(self, entity_id: str) -> None:
        self.entity_id = entity_id
        super().__init__(f"Home Assistant entity not found: {entity_id}")


class HomeAssistantConnectionError(HomeAssistantClientError):
    """Home Assistant could not be reached or did not respond in time."""
