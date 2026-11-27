"""Smoke tests for the initial project scaffold."""

import ha_mcp


def test_package_is_importable() -> None:
    """The application package can be imported."""
    assert ha_mcp.__doc__ == "Home Assistant MCP server."
