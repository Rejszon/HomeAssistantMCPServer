"""HTTP client configured for Home Assistant."""

import httpx

from ha_mcp.config.settings import Settings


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

    async def aclose(self) -> None:
        """Close HTTP resources."""
        await self.http.aclose()
