"""The LFS_RACE_ENGINEER_HOME switch relocates every piece of user state."""

from __future__ import annotations

from pathlib import Path

from lfs_telemetry import lfs_paths, user_dirs
from lfs_telemetry.studio import workbooks
from lfs_telemetry.telemetry import car_calibration, lap_cache
from lfs_telemetry.telemetry.track import overlay


def test_home_override_unset_returns_none(monkeypatch):
    monkeypatch.delenv(user_dirs.ENV_HOME, raising=False)
    assert user_dirs.home_override() is None
    monkeypatch.setenv(user_dirs.ENV_HOME, "   ")
    assert user_dirs.home_override() is None


def test_every_user_location_follows_the_override(tmp_path: Path, monkeypatch):
    home = tmp_path / "portable"
    monkeypatch.setenv(user_dirs.ENV_HOME, str(home))
    monkeypatch.delenv("LFS_TELEMETRY_CAR_STORE", raising=False)

    assert lap_cache.cache_dir() == home / "cache"
    assert workbooks.user_workbooks_dir() == home / "workbooks"
    assert car_calibration.default_store_path() == home / "cars.json"
    assert overlay.user_overlay_config_path().parent == home


def test_settings_are_an_ini_file_under_the_override(tmp_path: Path, monkeypatch):
    home = tmp_path / "portable"
    monkeypatch.setenv(user_dirs.ENV_HOME, str(home))

    s = lfs_paths.settings()
    s.setValue("probe/value", "42")
    s.sync()

    assert Path(s.fileName()) == home / "settings.ini"
    assert (home / "settings.ini").is_file()
    assert lfs_paths.settings().value("probe/value", "", type=str) == "42"


def test_each_test_starts_with_empty_settings():
    # The autouse fixture in conftest gives every test a fresh home, so a
    # value written by any other test must not be visible here.
    assert lfs_paths.settings().allKeys() == []
