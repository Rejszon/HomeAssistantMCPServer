"""Shared configuration and Home Assistant data for offline tests."""

from unittest.mock import AsyncMock

import pytest
from pydantic import AnyHttpUrl, SecretStr

from ha_mcp.config.settings import Settings
from ha_mcp.domain.contract import HomeAssistantClientContract
from ha_mcp.domain.exceptions import EntityNotFoundError
from ha_mcp.external.ha_models import HAEntityState


@pytest.fixture
def anyio_backend() -> str:
    """Run asynchronous tests on the backend used by FastMCP."""
    return "asyncio"


@pytest.fixture
def settings() -> Settings:
    """Use explicit test settings without loading a local .env file."""
    return Settings(
        ha_url=AnyHttpUrl("http://homeassistant.test:8123"),
        ha_token=SecretStr("test-token"),
        read_only=True,
        _env_file=None,
    )


@pytest.fixture
def ha_state() -> HAEntityState:
    """Provide a raw light state with values that must survive normalization."""
    return HAEntityState.model_validate(
        {
            "entity_id": "light.kitchen",
            "state": "on",
            "attributes": {
                "friendly_name": "  Kitchen light  ",
                "brightness": 128,
                "supported_color_modes": ["brightness"],
                "color_mode": "brightness",
                "supported_features": 32,
                "optional_value": None,
                "assumed_state": False,
                "zero": 0,
                "details": {"levels": [0, 128]},
            },
            "last_changed": "2026-12-11T08:00:00+00:00",
            "last_updated": "2026-12-11T08:05:00+00:00",
        }
    )


@pytest.fixture
def ha_states(ha_state: HAEntityState) -> list[HAEntityState]:
    """Cover discovery across domains, numeric states and a missing name."""
    return [
        ha_state,
        ha_state.model_copy(
            update={
                "entity_id": "sensor.room_temperature",
                "state": "21.5",
                "attributes": {"friendly_name": "Room temperature", "unit_of_measurement": "°C"},
            },
            deep=True,
        ),
        ha_state.model_copy(
            update={
                "entity_id": "binary_sensor.kitchen_window",
                "attributes": {"friendly_name": "Kitchen window", "device_class": "window"},
            },
            deep=True,
        ),
        ha_state.model_copy(
            update={
                "entity_id": "switch.coffee_machine",
                "state": "off",
                "attributes": {"assumed_state": False},
            },
            deep=True,
        ),
    ]


@pytest.fixture
def ha_client(ha_states: list[HAEntityState]) -> AsyncMock:
    """Mock the client contract without depending on the temporary fake client."""
    client = AsyncMock(spec=HomeAssistantClientContract)
    client.get_states.return_value = ha_states

    async def get_state(entity_id: str) -> HAEntityState:
        for state in ha_states:
            if state.entity_id == entity_id:
                return state
        raise EntityNotFoundError(entity_id)

    client.get_state.side_effect = get_state
    return client
