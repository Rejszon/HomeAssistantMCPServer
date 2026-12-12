"""Tests of application resource cleanup."""

from contextlib import nullcontext
from unittest.mock import AsyncMock

import pytest

from ha_mcp.api.context import AppContext
from ha_mcp.api.server import create_server
from ha_mcp.config.settings import Settings


@pytest.mark.anyio
@pytest.mark.parametrize("raise_error", [False, True], ids=["normal-exit", "exception"])
async def test_lifespan_closes_client(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, raise_error: bool
) -> None:
    """The client is closed exactly once, including after an exception."""
    server = create_server(settings)

    with (
        pytest.raises(RuntimeError, match="Test lifespan failure") if raise_error else nullcontext()
    ):
        async with server._lifespan(server) as context:
            app: AppContext = context["app"]
            close_client = AsyncMock(wraps=app.client.aclose)
            monkeypatch.setattr(app.client, "aclose", close_client)

            await app.client.get_states()
            close_client.assert_not_awaited()

            if raise_error:
                raise RuntimeError("Test lifespan failure")

    close_client.assert_awaited_once_with()
    with pytest.raises(RuntimeError, match="closed"):
        await app.client.get_states()
