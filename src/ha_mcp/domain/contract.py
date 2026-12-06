"""Contracts required by domain services."""

from typing import Protocol


class HomeAssistantClientContract(Protocol):
    """Describe operations required from a Home Assistant client."""
