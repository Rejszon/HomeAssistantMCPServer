"""HTTP client configured for Home Assistant."""

import httpx

from ha_mcp.config.settings import Settings
from ha_mcp.external.ha_models import HAEntityState


class HomeAssistantClient:
    """Own HTTP resources used to communicate with Home Assistant."""

    http: httpx.AsyncClient

    def __init__(self, settings: Settings) -> None:
        self.http = httpx.AsyncClient(
            base_url=str(settings.ha_url),
            headers={
                "Authorization": f"Bearer {settings.ha_token.get_secret_value()}",
            },
            timeout=10.0,
        )

    async def get_states(self) -> list[HAEntityState]:
        """Read GET /api/states; HTTP implementation is not available yet.

        Use FakeHomeAssistantClient for offline development in the meantime.
        """
        raise NotImplementedError("HTTP state retrieval is not implemented yet")

    async def get_state(self, entity_id: str) -> HAEntityState:
        """Read GET /api/states/{entity_id}; HTTP implementation is pending."""
        raise NotImplementedError("HTTP state retrieval is not implemented yet")

    async def aclose(self) -> None:
        """Close HTTP resources."""
        await self.http.aclose()
