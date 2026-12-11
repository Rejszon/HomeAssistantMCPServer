"""Dependencies shared during the server lifecycle."""

from dataclasses import dataclass

from ha_mcp.domain.contract import HomeAssistantClientContract
from ha_mcp.domain.service import HomeAssistantService


@dataclass(frozen=True)
class AppContext:
    """Hold application dependencies created at startup."""

    client: HomeAssistantClientContract
    service: HomeAssistantService
