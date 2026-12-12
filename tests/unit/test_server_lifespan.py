"""Tests of application resource cleanup."""

from contextlib import nullcontext
from unittest.mock import AsyncMock

import pytest

from ha_mcp.api.server import create_server
from ha_mcp.config.settings import Settings


@pytest.mark.anyio
@pytest.mark.parametrize("raise_error", [False, True], ids=["normal-exit", "exception"])
async def test_lifespan_closes_client(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    raise_error: bool,
    ha_client: AsyncMock,
) -> None:
    """The client is closed exactly once, including after an exception."""
    monkeypatch.setattr(
        "ha_mcp.api.server.HomeAssistantClient",
        lambda settings: ha_client,
    )
    server = create_server(settings)

    with (
        pytest.raises(RuntimeError, match="Test lifespan failure") if raise_error else nullcontext()
    ):
        async with server._lifespan(server) as context:
            assert context["app"].client is ha_client
            ha_client.aclose.assert_not_awaited()

            if raise_error:
                raise RuntimeError("Test lifespan failure")

    ha_client.aclose.assert_awaited_once_with()
