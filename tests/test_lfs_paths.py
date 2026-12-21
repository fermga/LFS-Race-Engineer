"""Paths are owned by the application and follow its home override."""

from lfs_telemetry import lfs_paths, user_dirs


def test_track_layers_live_in_the_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("LFS_RACE_ENGINEER_HOME", str(tmp_path))
    assert lfs_paths.smx_dir() == user_dirs.data_dir() / "smx"
    assert lfs_paths.knw_dir() == user_dirs.data_dir() / "knw"
    assert not lfs_paths.smx_dir().exists()
    assert not lfs_paths.knw_dir().exists()


def test_settings_values_are_read_back_from_text():
    """An INI file hands back text: one conversion each for the whole application."""
    assert lfs_paths.settings_bool("true", False) is True
    assert lfs_paths.settings_bool("0", True) is False
    assert lfs_paths.settings_bool(None, True) is True
    assert lfs_paths.settings_bool(True, False) is True

    assert lfs_paths.settings_float("0.5", 1.0) == 0.5
    assert lfs_paths.settings_float(3, 1.0) == 3.0
    assert lfs_paths.settings_float(None, 0.85) == 0.85
    assert lfs_paths.settings_float("not a number", 0.85) == 0.85
    assert lfs_paths.settings_float(object(), 80.0) == 80.0

    assert lfs_paths.settings_int("3", 0) == 3
    assert lfs_paths.settings_int(2.7, 0) == 2
    assert lfs_paths.settings_int("", 0) == 0
    assert lfs_paths.settings_int(None, 4) == 4
    assert lfs_paths.settings_int("x", 0) == 0
    assert lfs_paths.settings_int(float("inf"), 0) == 0
