"""One folder for all per-user state, and the move from the old layout."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from lfs_telemetry import lfs_paths, user_dirs
from lfs_telemetry.studio import workbooks
from lfs_telemetry.telemetry import car_calibration, lap_cache
from lfs_telemetry.telemetry.track import overlay


def test_home_override_unset_returns_none(monkeypatch):
    monkeypatch.delenv(user_dirs.ENV_HOME, raising=False)
    assert user_dirs.home_override() is None
    monkeypatch.setenv(user_dirs.ENV_HOME, "   ")
    assert user_dirs.home_override() is None


def test_every_user_location_is_inside_the_data_dir(tmp_path: Path, monkeypatch):
    home = tmp_path / "portable"
    monkeypatch.setenv(user_dirs.ENV_HOME, str(home))
    monkeypatch.delenv("LFS_TELEMETRY_CAR_STORE", raising=False)

    assert user_dirs.data_dir() == home
    assert lap_cache.cache_dir() == home / "cache"
    assert workbooks.user_workbooks_dir() == home / "workbooks"
    assert car_calibration.default_store_path() == home / "cars.json"
    assert overlay.user_overlay_config_path() == home / "track_overlays.json"
    assert user_dirs.logs_dir() == home / "logs"
    assert user_dirs.settings_path() == home / "settings.ini"
    assert user_dirs.default_captures_dir() == home / "captures"


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows layout")
def test_default_data_dir_on_windows_is_local_appdata(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(user_dirs.ENV_HOME, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert user_dirs.data_dir() == tmp_path / "Local" / "LFS Race Engineer"


def test_default_captures_dir_is_under_documents(monkeypatch):
    monkeypatch.delenv(user_dirs.ENV_HOME, raising=False)
    captures = user_dirs.default_captures_dir()
    assert captures.name == user_dirs.APP_NAME
    assert captures.parent == user_dirs.documents_dir()


def test_settings_are_an_ini_file_in_the_data_dir(tmp_path: Path, monkeypatch):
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


# --- migration of the pre-0.6 layout ----------------------------------------


def _legacy_layout(root: Path) -> dict[str, Path]:
    viewer = root / "Local" / "lfs-telemetry-viewer"
    (viewer / "cache").mkdir(parents=True)
    (viewer / "cache" / "a.pkl").write_bytes(b"x" * 100)
    (viewer / "cache" / "b.pkl").write_bytes(b"y" * 100)
    (viewer / "track_overlays.json").write_text('{"BL": {"scale": 1.1}}', encoding="utf-8")
    wb = root / "Local" / "LFS-Race-Engineer" / "LFS Telemetry Studio" / "workbooks"
    wb.mkdir(parents=True)
    (wb / "Mine.json").write_text("{}", encoding="utf-8")
    home = root / "home" / ".lfs-telemetry"
    home.mkdir(parents=True)
    (home / "cars.json").write_text('{"XFG": {}}', encoding="utf-8")
    return {"viewer": viewer, "workbooks": wb, "home": home}


def test_migration_moves_files_and_drops_the_old_cache(tmp_path: Path):
    legacy = _legacy_layout(tmp_path)
    target = tmp_path / "Local" / "LFS Race Engineer"

    report = user_dirs.migrate_legacy_files(legacy=legacy, target=target)

    assert (target / "track_overlays.json").read_text(encoding="utf-8") == '{"BL": {"scale": 1.1}}'
    assert (target / "cars.json").is_file()
    assert (target / "workbooks" / "Mine.json").is_file()
    assert len(report.moved) == 3
    # The disposable cache is deleted, not carried over, and the emptied
    # legacy folders are gone.
    assert not legacy["viewer"].exists()
    assert not legacy["home"].exists()
    assert not (tmp_path / "Local" / "LFS-Race-Engineer").exists()
    assert not (target / "cache").exists()
    assert report.errors == []


def test_migration_never_overwrites_and_is_idempotent(tmp_path: Path):
    legacy = _legacy_layout(tmp_path)
    target = tmp_path / "Local" / "LFS Race Engineer"
    target.mkdir(parents=True)
    (target / "cars.json").write_text('{"current": true}', encoding="utf-8")

    user_dirs.migrate_legacy_files(legacy=legacy, target=target)
    second = user_dirs.migrate_legacy_files(legacy=legacy, target=target)

    assert (target / "cars.json").read_text(encoding="utf-8") == '{"current": true}'
    assert (legacy["home"] / "cars.json").is_file(), "the old file stays when the new one exists"
    assert not second


def test_migration_is_skipped_in_portable_mode(tmp_path: Path, monkeypatch):
    monkeypatch.setenv(user_dirs.ENV_HOME, str(tmp_path / "portable"))
    assert not user_dirs.migrate_legacy_files()


def test_settings_migrate_once_from_the_old_store(tmp_path: Path):
    from PySide6.QtCore import QSettings

    old = QSettings(str(tmp_path / "old.ini"), QSettings.Format.IniFormat)
    old.setValue("lfs/install_dir", "C:/LFS")
    old.setValue("overlay/fullscreen_compat", True)
    old.sync()
    lfs_paths.settings().setValue("overlay/fullscreen_compat", False)

    copied = lfs_paths.migrate_legacy_settings(legacy=[old])

    assert copied == ["lfs/install_dir"], "values already present are kept"
    assert lfs_paths.settings().value("lfs/install_dir", "", type=str) == "C:/LFS"
    assert old.allKeys() == [], "the old store is emptied"
    # A second run does nothing, even if the old store is filled again.
    old.setValue("x", 1)
    assert lfs_paths.migrate_legacy_settings(legacy=[old]) == []


def test_settings_migration_keeps_originals_when_the_ini_cannot_sync(tmp_path: Path, monkeypatch):
    from PySide6.QtCore import QSettings

    old = QSettings(str(tmp_path / "old.ini"), QSettings.Format.IniFormat)
    old.setValue("ui/language", "es")
    old.sync()
    # A file in the way reliably prevents saving, even under an administrator account.
    blocked = tmp_path / "blocked"
    blocked.write_text("unchanged", encoding="utf-8")
    failed = QSettings(str(blocked / "settings.ini"), QSettings.Format.IniFormat)
    with monkeypatch.context() as patch:
        patch.setattr(lfs_paths, "_settings", lambda: failed)
        assert lfs_paths.migrate_legacy_settings(legacy=[old]) == []
    assert failed.status() == QSettings.Status.AccessError
    assert not failed.contains(lfs_paths._KEY_MIGRATED)
    assert blocked.read_text(encoding="utf-8") == "unchanged"
    assert old.value("ui/language") == "es"

    assert lfs_paths.migrate_legacy_settings(legacy=[old]) == ["ui/language"]
    assert lfs_paths.settings().value("ui/language") == "es"
    assert old.allKeys() == []


@pytest.mark.parametrize("broken_destination", [True, False])
def test_invalid_settings_do_not_trigger_partial_migration(tmp_path: Path, broken_destination):
    from PySide6.QtCore import QSettings

    first = QSettings(str(tmp_path / "first.ini"), QSettings.Format.IniFormat)
    first.setValue("ui/language", "es")
    first.sync()
    path = user_dirs.settings_path() if broken_destination else tmp_path / "old.ini"
    path.write_text("[broken", encoding="utf-8")
    stores = [first]
    if not broken_destination:
        stores.append(QSettings(str(path), QSettings.Format.IniFormat))

    assert lfs_paths.migrate_legacy_settings(legacy=stores) == []
    assert first.value("ui/language") == "es"
    assert path.read_text(encoding="utf-8") == "[broken"
    assert lfs_paths.settings().allKeys() == []


def test_legacy_cleanup_can_retry_without_overwriting_changed_preferences(tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings

    old = QSettings(str(tmp_path / "old.ini"), QSettings.Format.IniFormat)
    old.setValue("ui/language", "es")
    old.sync()
    current = lfs_paths.settings()

    def deny_cleanup():
        assert current.value("ui/language") == "es"
        assert user_dirs.settings_path().is_file()
        patch.setattr(old, "status", lambda: QSettings.Status.AccessError)

    with monkeypatch.context() as patch:
        patch.setattr(old, "clear", deny_cleanup)
        assert lfs_paths.migrate_legacy_settings(legacy=[old]) == ["ui/language"]
    assert old.value("ui/language") == "es"
    assert not current.contains(lfs_paths._KEY_MIGRATED)

    current.setValue("ui/language", "en")
    current.sync()
    assert lfs_paths.migrate_legacy_settings(legacy=[old]) == []
    assert current.value("ui/language") == "en"
    assert current.contains(lfs_paths._KEY_MIGRATED)
    assert old.allKeys() == []
