"""Unit tests for :mod:`lfs_telemetry.lfs_paths`."""

from __future__ import annotations

from pathlib import Path

import pytest

from lfs_telemetry import lfs_paths


@pytest.fixture(autouse=True)
def _isolated_settings(tmp_path, monkeypatch):
    """Replace ``lfs_paths._settings`` with a fresh per-test QSettings.

    Qt caches QSettings backends globally so simply changing
    ``QSettings.setPath`` between tests is not enough — the in-memory
    keys from a previous test leak into the next one. Patching the
    factory guarantees each test starts with an empty store.
    """
    from PySide6.QtCore import QSettings

    ini_path = tmp_path / "lfs-test.ini"
    monkeypatch.setattr(
        lfs_paths,
        "_settings",
        lambda: QSettings(str(ini_path), QSettings.Format.IniFormat),
    )
    yield


def _make_valid_lfs(tmp_path) -> Path:
    """Create a folder that looks like an LFS install."""
    root = tmp_path / "LFS"
    root.mkdir()
    (root / "LFS.exe").write_bytes(b"")
    (root / "cfg.txt").write_text("OutSim Mode 0\n", encoding="latin-1")
    return root


def test_is_valid_lfs_dir_accepts_folder_with_lfs_exe(tmp_path):
    root = _make_valid_lfs(tmp_path)
    assert lfs_paths.is_valid_lfs_dir(root)


def test_is_valid_lfs_dir_rejects_missing_markers(tmp_path):
    empty = tmp_path / "nope"
    empty.mkdir()
    assert not lfs_paths.is_valid_lfs_dir(empty)


def test_is_valid_lfs_dir_rejects_none():
    assert not lfs_paths.is_valid_lfs_dir(None)


def test_set_get_roundtrip(tmp_path):
    root = _make_valid_lfs(tmp_path)
    lfs_paths.set_lfs_dir(root)
    assert lfs_paths.get_lfs_dir() == root


def test_get_returns_none_when_saved_path_invalid(tmp_path):
    lfs_paths.set_lfs_dir(tmp_path / "ghost")
    assert lfs_paths.get_lfs_dir() is None


def test_autodetect_prefers_saved_path(tmp_path, monkeypatch):
    saved = _make_valid_lfs(tmp_path)
    lfs_paths.set_lfs_dir(saved)
    # Pretend none of the static candidates exist.
    monkeypatch.setattr(lfs_paths, "_STATIC_CANDIDATES", ())
    monkeypatch.setattr(lfs_paths, "_registry_lfs_dir", lambda: None)
    assert lfs_paths.autodetect_lfs_dir() == saved


def test_autodetect_falls_back_to_static_candidates(tmp_path, monkeypatch):
    candidate = _make_valid_lfs(tmp_path)
    monkeypatch.setattr(
        lfs_paths,
        "_STATIC_CANDIDATES",
        (tmp_path / "ghost", candidate),
    )
    monkeypatch.setattr(lfs_paths, "_registry_lfs_dir", lambda: None)
    assert lfs_paths.autodetect_lfs_dir() == candidate


def test_autodetect_candidates_dedup(tmp_path, monkeypatch):
    root = _make_valid_lfs(tmp_path)
    lfs_paths.set_lfs_dir(root)
    monkeypatch.setattr(lfs_paths, "_STATIC_CANDIDATES", (root, root))
    monkeypatch.setattr(lfs_paths, "_registry_lfs_dir", lambda: root)
    cands = lfs_paths.autodetect_candidates()
    assert cands.count(root) == 1


def test_path_helpers(tmp_path):
    root = _make_valid_lfs(tmp_path)
    assert lfs_paths.lfs_exe(root) == root / "LFS.exe"
    assert lfs_paths.data_dir(root) == root / "data"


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
