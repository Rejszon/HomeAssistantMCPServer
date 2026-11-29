"""Orchestration of Home Assistant operations."""

from pydantic import JsonValue

from ha_mcp.domain.contract import HomeAssistantClientContract


class HomeAssistantService:
    """Coordinate operations and delegate domain-specific actions."""

    client: HomeAssistantClientContract

    def __init__(self, client: HomeAssistantClientContract) -> None:
        self.client = client

    async def list_entities(self, domain: str | None = None) -> str:
        """List entities, optionally filtered by domain."""
        return f"STUB: list_entities(domain={domain!r})"

    async def get_entity_state(self, entity_id: str) -> str:
        """Retrieve the current state of an entity"""
        return f"STUB: get_entity_state(entity_id={entity_id!r})"

    async def execute_action(
        self,
        domain: str,
        action: str,
        data: dict[str, JsonValue] | None = None,
    ) -> str:
        """Execute an action."""
        return f"STUB: execute_action(domain={domain!r}, action={action!r}, data={data!r}). "
