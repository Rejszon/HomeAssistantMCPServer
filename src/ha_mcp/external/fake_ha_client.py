"""Fixture-backed Home Assistant client for offline development and tests."""

from importlib.resources import files

from pydantic import TypeAdapter

from ha_mcp.config.settings import Settings
from ha_mcp.domain.errors import EntityNotFoundError, HomeAssistantConnectionError
from ha_mcp.external.ha_models import HAEntityState

_STATES_ADAPTER = TypeAdapter(list[HAEntityState])


class FakeHomeAssistantClient:
    """Read bundled HA states without creating HTTP resources.

    Accept Settings like the HTTP client, but use no HA connection or credentials.
    Fixtures are loaded once during construction, independently of the cwd.
    Set ``connection_error`` to a message to simulate an outage for both read
    methods. Set it back to ``None`` to restore normal operation.
    """

    def __init__(self, settings: Settings) -> None:
        fixture = files("ha_mcp.external").joinpath("fixtures", "states.json")
        states = _STATES_ADAPTER.validate_json(fixture.read_text(encoding="utf-8-sig"))
        self._states: dict[str, HAEntityState] = {}
        for state in states:
            if state.entity_id in self._states:
                raise ValueError(f"Duplicate fixture entity: {state.entity_id}")
            self._states[state.entity_id] = state.model_copy(deep=True)
        self.connection_error: str | None = None
        self._is_closed = False

    @property
    def is_closed(self) -> bool:
        """Whether the client has been closed."""
        return self._is_closed

    async def get_states(self) -> list[HAEntityState]:
        """Return independent copies of all fixture states in source order."""
        self._ensure_available()
        return [state.model_copy(deep=True) for state in self._states.values()]

    async def get_state(self, entity_id: str) -> HAEntityState:
        """Return a state or report a missing entity using the shared error."""
        self._ensure_available()
        try:
            state = self._states[entity_id]
        except KeyError:
            raise EntityNotFoundError(entity_id) from None
        return state.model_copy(deep=True)

    async def aclose(self) -> None:
        """Close the client without network access; safe to call repeatedly."""
        self._is_closed = True

    def _ensure_available(self) -> None:
        if self._is_closed:
            raise RuntimeError("Cannot read from a closed Home Assistant client")
        if self.connection_error is not None:
            raise HomeAssistantConnectionError(self.connection_error)
