"""Tests of loading profile configuration from isolated temporary resources."""

from pathlib import Path

import pytest

from ha_mcp.domain.loaders.entity_profile_loader import (
    EntityProfileConfigurationError,
    load_entity_profiles,
)


@pytest.fixture
def profile_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "entity_profiles"
    directory.mkdir()
    monkeypatch.setattr(
        "ha_mcp.domain.loaders.entity_profile_loader.files", lambda package: tmp_path
    )
    return directory


def test_loads_profile_under_its_domain_independently_of_cwd(
    profile_directory: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (profile_directory / "light.json").write_text(
        '{"attributes": {"brightness": {"description": "Current brightness."}, "color_mode": {}}}',
        encoding="utf-8",
    )
    working_directory = tmp_path / "other"
    working_directory.mkdir()
    monkeypatch.chdir(working_directory)

    profiles = load_entity_profiles()

    assert set(profiles) == {"light"}
    assert profiles["light"].include_unlisted_attributes is False
    assert profiles["light"].attributes["brightness"].description == "Current brightness."
    assert profiles["light"].attributes["color_mode"].description is None
    assert profiles.get("sensor") is None


@pytest.mark.parametrize(
    "contents",
    [
        "{invalid json",
        '{"unexpected_field": true}',
        '{"include_unlisted_attributes": "false"}',
        '{"attributes": {"brightness": {"description": 42}}}',
    ],
    ids=["invalid-json", "unknown-field", "invalid-flag", "invalid-description"],
)
def test_invalid_configuration_reports_the_profile_file(
    profile_directory: Path, contents: str
) -> None:
    (profile_directory / "light.json").write_text(contents, encoding="utf-8")

    with pytest.raises(
        EntityProfileConfigurationError, match=r"Invalid entity profile light\.json"
    ):
        load_entity_profiles()


@pytest.mark.parametrize("filename", ["Light.json", "light-domain.json"])
def test_invalid_domain_filename_is_rejected(profile_directory: Path, filename: str) -> None:
    (profile_directory / filename).write_text("{}", encoding="utf-8")

    with pytest.raises(EntityProfileConfigurationError, match="Invalid entity profile filename"):
        load_entity_profiles()


def test_non_json_files_and_directories_are_ignored(profile_directory: Path) -> None:
    (profile_directory / "notes.txt").write_text("not a profile", encoding="utf-8")
    (profile_directory / "nested.json").mkdir()

    assert load_entity_profiles() == {}
