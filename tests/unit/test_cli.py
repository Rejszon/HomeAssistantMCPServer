"""Verify CLI overrides and the settings shared with environment-based startup."""

import sys
from pathlib import Path

import pytest

from ha_mcp.config.cli import load_settings


def test_cli_overrides_only_explicit_settings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("HA_TOKEN", raising=False)
    monkeypatch.setenv("HA_URL", "http://from-env.test:8123")
    monkeypatch.setenv("TOOL_LOG_LEVEL", "WARNING")
    monkeypatch.delenv("SYSTEM_LOG_LEVEL", raising=False)
    monkeypatch.delenv("READ_ONLY", raising=False)
    monkeypatch.delenv("BLOCKED_DOMAINS", raising=False)
    tmp_path.joinpath(".env").write_text(
        "HA_URL=http://from-dotenv.test:8123\n"
        "HA_TOKEN=dotenv-token\n"
        "TOOL_LOG_LEVEL=ERROR\n"
        "SYSTEM_LOG_LEVEL=OFF\n"
        "READ_ONLY=true\n"
        'BLOCKED_DOMAINS=["lock"]\n',
        encoding="utf-8",
    )

    monkeypatch.setattr(sys, "argv", ["ha-mcp"])
    settings = load_settings()
    assert str(settings.ha_url) == "http://from-env.test:8123/"
    assert settings.tool_log_level == "WARNING"
    assert settings.read_only is True
    assert settings.blocked_domains == {"lock"}

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "ha-mcp",
            "--tool-log=DEBUG",
            "--ha-url=http://from-cli.test:8123",
            "--read-only=false",
            "--blocked-domains=[]",
        ],
    )
    settings = load_settings()
    assert str(settings.ha_url) == "http://from-cli.test:8123/"
    assert settings.tool_log_level == "DEBUG"
    assert settings.system_log_level == "OFF"
    assert settings.ha_token.get_secret_value() == "dotenv-token"
    assert settings.read_only is False
    assert settings.blocked_domains == frozenset()


def test_ha_token_is_not_a_cli_option(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["ha-mcp", "--ha-token=test-token"])

    with pytest.raises(SystemExit) as error:
        load_settings()

    assert error.value.code == 2
    assert "unrecognized arguments: --ha-token" in capsys.readouterr().err
