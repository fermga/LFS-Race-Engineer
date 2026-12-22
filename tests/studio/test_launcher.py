"""Which folder Studio opens, and opening a capture file directly (ERR-58)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry import lfs_paths, user_dirs
from lfs_telemetry.studio import __main__ as launcher
from lfs_telemetry.studio.__main__ import resolve_workspace
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.telemetry.replay import SCHEMA_HEADER

_CAPTURE = (
    f"{SCHEMA_HEADER}\n"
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


@pytest.mark.parametrize(
    ("language", "title", "open_picker"),
    [
        ("en", "Capture folder unavailable", False),
        ("es", "Carpeta de capturas no disponible", True),
    ],
)
def test_launcher_can_cancel_an_unavailable_folder_in_either_language(
    qapp, tmp_path, monkeypatch, language, title, open_picker
):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    from lfs_telemetry import logging_setup
    from lfs_telemetry.studio import i18n, main_window

    monkeypatch.chdir(tmp_path)
    blocked = user_dirs.default_captures_dir()
    blocked.write_text("unchanged", encoding="utf-8")
    messages = []
    pickers = []

    def warning(parent, caption, message, buttons):
        messages.append((caption, message))
        return QMessageBox.StandardButton.Ok if open_picker else QMessageBox.StandardButton.Cancel

    def choose(parent, caption):
        pickers.append(caption)
        return ""

    monkeypatch.setattr(QMessageBox, "warning", warning)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", choose)
    monkeypatch.setattr(launcher, "_hold_app_mutex", lambda: None)
    monkeypatch.setattr(logging_setup, "configure_logging", lambda *_a, **_k: tmp_path / "log")
    monkeypatch.setattr(logging_setup, "install_qt_message_handler", lambda: None)
    monkeypatch.setattr(main_window, "MainWindow", lambda *_: pytest.fail("unexpected launch"))
    previous_language = i18n.current_language()
    try:
        i18n.set_language(language)
        assert launcher.main([]) == 1
        assert len(messages) == 1
        assert messages[0][0] == title
        assert str(blocked) in messages[0][1]
        assert len(pickers) == int(open_picker)
        assert blocked.read_text(encoding="utf-8") == "unchanged"
        assert not lfs_paths.settings().contains(lfs_paths.KEY_LAST_WORKSPACE)
    finally:
        i18n.set_language(previous_language)
        i18n.install_translator(qapp)


def test_startup_retries_unreadable_folder_without_reopening_the_wrong_capture(
    qapp, tmp_path, monkeypatch
):
    import os

    from PySide6.QtWidgets import QFileDialog, QMessageBox

    capture = tmp_path / "lap01.csv"
    capture.write_text(_CAPTURE, encoding="utf-8")
    replacement = tmp_path / "good folder"
    replacement.mkdir()
    before = os.scandir
    warnings = []
    answers = iter([str(tmp_path), str(replacement)])

    def inaccessible(path):
        if path == tmp_path:
            raise PermissionError("access denied")
        return before(path)

    def retry(parent, title, message, buttons):
        warnings.append(message)
        return QMessageBox.StandardButton.Ok

    monkeypatch.setattr(os, "scandir", inaccessible)
    monkeypatch.setattr(QMessageBox, "warning", retry)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: next(answers))
    assert launcher._startup_workspace(str(capture), None) == (replacement.resolve(), None)
    assert len(warnings) == 2
    assert all("access denied" in text for text in warnings)
    assert capture.read_text(encoding="utf-8") == _CAPTURE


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
