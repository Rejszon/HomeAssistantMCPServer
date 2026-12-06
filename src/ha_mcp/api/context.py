"""Dependencies shared during the server lifecycle."""

from dataclasses import dataclass

from ha_mcp.domain.service import HomeAssistantService
from ha_mcp.external.ha_client import HomeAssistantClient


@dataclass(frozen=True)
class AppContext:
    """Hold application dependencies created at startup."""

    client: HomeAssistantClient
    service: HomeAssistantService
