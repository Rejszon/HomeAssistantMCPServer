"""Contracts required by domain services."""

from typing import Protocol

from ha_mcp.external.ha_models import HAEntityState, HAServiceDomain


class HomeAssistantClientContract(Protocol):
    """Describe operations required from a Home Assistant client."""

    async def get_states(self) -> list[HAEntityState]:
        """Return all readable states before applying entity profiles.

        Raises HomeAssistantConnectionError if HA cannot be reached.
        """
        ...

    async def get_state(self, entity_id: str) -> HAEntityState:
        """Return one state before applying entity profiles.

        Raises EntityNotFoundError if the entity does not exist, or
        HomeAssistantConnectionError if HA cannot be reached. States
        ``unknown`` and ``unavailable`` are valid results, not errors.
        """
        ...

    async def get_services(self) -> list[HAServiceDomain]:
        """Return the complete service catalog before applying service profiles.

        Raises HomeAssistantConnectionError if HA cannot be reached, or another
        HomeAssistantError for rejected requests and invalid responses.
        """
        ...

    async def aclose(self) -> None:
        """Release client resources; repeated calls are safe.

        Reading from a closed client raises RuntimeError.
        """
        ...
