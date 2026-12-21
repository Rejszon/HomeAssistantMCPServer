"""Validate service profiles using isolated temporary resources."""

from pathlib import Path

import pytest

from ha_mcp.domain.loaders.service_profile_loader import (
    ServiceProfileConfigurationError,
    load_service_profiles,
)


@pytest.fixture
def profile_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "service_profiles"
    directory.mkdir()
    monkeypatch.setattr(
        "ha_mcp.domain.loaders.service_profile_loader.files", lambda package: tmp_path
    )
    return directory


def test_loads_profile_under_its_domain_independently_of_cwd(
    profile_directory: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (profile_directory / "light.json").write_text(
        '{"include_unlisted_services": true, "services": {'
        '"turn_on": {"name": "Turn on", "description": "Update the light.",'
        '"schema": {"parameters": {"transition": {}}}}, "turn_off": {}}}',
        encoding="utf-8-sig",
    )
    working_directory = tmp_path / "other"
    working_directory.mkdir()
    monkeypatch.chdir(working_directory)

    profiles = load_service_profiles()

    assert set(profiles) == {"light"}
    assert profiles["light"].include_unlisted_services is True
    assert profiles["light"].services["turn_on"].name == "Turn on"
    assert profiles["light"].services["turn_on"].description == "Update the light."
    schema = profiles["light"].services["turn_on"].parameter_schema
    assert schema is not None and not schema.include_unlisted_parameters
    assert set(schema.parameters) == {"transition"}
    assert profiles["light"].services["turn_off"].parameter_schema is None
    assert profiles["light"].services["turn_off"].name is None
    assert profiles["light"].services["turn_off"].description is None
    assert profiles.get("climate") is None


def test_empty_profile_is_present_with_a_closed_allowlist(profile_directory: Path) -> None:
    (profile_directory / "light.json").write_text("{}", encoding="utf-8")

    profiles = load_service_profiles()

    assert profiles["light"].include_unlisted_services is False
    assert profiles["light"].services == {}


@pytest.mark.parametrize(
    "contents",
    [
        "{invalid json",
        '{"unexpected_field": true}',
        '{"include_unlisted_services": "false"}',
        '{"services": []}',
        '{"services": {"turn_on": {"unexpected_field": true}}}',
        '{"services": {"turn_on": {"name": 42}}}',
        '{"services": {"turn_on": {"description": 42}}}',
        '{"services": {"turn_on": {"schema": {"parameters": {"brightness": false}}}}}',
        '{"services":{"turn_on":{"schema":{"parameters":{"brightness":{"value_schema":{}}}}}}}',
    ],
    ids=[
        "invalid-json",
        "unknown-field",
        "invalid-flag",
        "invalid-services",
        "unknown-action-field",
        "invalid-name",
        "invalid-description",
        "invalid-parameter",
        "unsupported-value-schema",
    ],
)
def test_invalid_configuration_reports_the_profile_file(
    profile_directory: Path, contents: str
) -> None:
    (profile_directory / "light.json").write_text(contents, encoding="utf-8")

    with pytest.raises(
        ServiceProfileConfigurationError, match=r"Invalid service profile light\.json"
    ):
        load_service_profiles()


@pytest.mark.parametrize("filename", ["Light.json", "light-domain.json"])
def test_invalid_domain_filename_is_rejected(profile_directory: Path, filename: str) -> None:
    (profile_directory / filename).write_text("{}", encoding="utf-8")

    with pytest.raises(ServiceProfileConfigurationError, match="Invalid service profile filename"):
        load_service_profiles()


def test_non_json_files_and_directories_are_ignored(profile_directory: Path) -> None:
    (profile_directory / "notes.txt").write_text("not a profile", encoding="utf-8")
    (profile_directory / "nested.json").mkdir()

    assert load_service_profiles() == {}
