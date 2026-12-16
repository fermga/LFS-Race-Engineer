"""Which folder Studio opens, and opening a capture file directly (ERR-58)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry import lfs_paths, user_dirs
from lfs_telemetry.studio.__main__ import resolve_workspace
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.telemetry.replay import _SCHEMA_HEADER

_CAPTURE = (
    f"{_SCHEMA_HEADER}\n"
    "time_ms,car,ctx_track,current_lap_dist_m,speed_ms\n"
    "0,XFG,BL1,0.0,10.0\n"
    "10,XFG,BL1,0.1,10.0\n"
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def test_folder_argument_is_the_workspace(tmp_path: Path):
    assert resolve_workspace(str(tmp_path)) == (tmp_path.resolve(), None)


def test_file_argument_opens_its_folder_and_selects_the_file(tmp_path: Path):
    csv = tmp_path / "stint" / "lap01.csv"
    csv.parent.mkdir()
    csv.write_text(_CAPTURE, encoding="utf-8")
    assert resolve_workspace(str(csv)) == (csv.parent.resolve(), csv.resolve())


def test_last_used_workspace_wins_when_it_still_exists(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    last = tmp_path / "last"
    last.mkdir()
    assert resolve_workspace(None, str(last)) == (last, None)
    # A workspace that was deleted since falls back to the default.
    assert resolve_workspace(None, str(tmp_path / "gone")) == (
        user_dirs.default_captures_dir(),
        None,
    )


def test_old_captures_folder_next_to_the_program_is_kept(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    old = tmp_path / "captures" / "stint_1"
    old.mkdir(parents=True)
    (old / "lap01.csv").write_text(_CAPTURE, encoding="utf-8")
    assert resolve_workspace(None) == (tmp_path / "captures", None)


def test_default_is_not_relative_to_the_current_directory(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # no ./captures here
    workspace, _ = resolve_workspace(None)
    assert workspace == user_dirs.default_captures_dir()
    assert tmp_path not in workspace.parents or user_dirs.home_override() is not None


def test_changing_workspace_is_remembered(qapp, tmp_path: Path):
    first = tmp_path / "a"
    second = tmp_path / "b"
    first.mkdir()
    second.mkdir()
    win = MainWindow(first)
    try:
        win.set_workspace(second)
        assert lfs_paths.settings().value(lfs_paths.KEY_LAST_WORKSPACE, "", type=str) == str(second)
    finally:
        win.close()


def test_open_capture_selects_the_row(qapp, tmp_path: Path):
    ws = tmp_path / "captures"
    ws.mkdir()
    one = ws / "lap01.csv"
    two = ws / "lap02.csv"
    one.write_text(_CAPTURE, encoding="utf-8")
    two.write_text(_CAPTURE, encoding="utf-8")
    win = MainWindow(ws)
    try:
        assert win.open_capture(two) is True
        assert win._captures.selected_paths() == [two]
        assert win.open_capture(ws / "missing.csv") is False
    finally:
        win.close()


def test_installer_and_application_agree_on_the_mutex_name():
    """Setup refuses to run while the app holds this mutex: the names must match."""
    from lfs_telemetry.studio.__main__ import APP_MUTEX_NAME

    iss = Path(__file__).resolve().parents[2] / "installer" / "lfs-race-engineer.iss"
    text = iss.read_text(encoding="utf-8-sig")
    assert f"AppMutex={APP_MUTEX_NAME}" in text
