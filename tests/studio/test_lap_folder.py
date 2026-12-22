"""Selecting the lap folder from the captures dock, through the real window."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QFileDialog

from lfs_telemetry import lfs_paths
from lfs_telemetry.studio.__main__ import resolve_workspace
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from tests.lap_builders import drive, write_capture
from tests.studio._workbook_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _lap(path: Path) -> Path:
    return write_capture(path, drive(start_m=0.0, end_m=20.0))


@pytest.fixture
def window(qapp, tmp_path):
    root = tmp_path / "original"
    _lap(root / "practice_lap01.csv")
    win = MainWindow(root)
    try:
        win.show()
        qapp.processEvents()
        win._lap_drawer.reveal()
        assert win._captures.wait_until_indexed()
        yield win
    finally:
        dispose(win)


def _choose(window, monkeypatch, folder: Path | None) -> None:
    previous = window._workspace.workspace
    dialog = Mock(return_value=str(folder) if folder is not None else "")
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", dialog)
    window._captures._folder_button.click()
    dialog.assert_called_once_with(window, tr("Choose workspace folder"), str(previous))
    assert window._captures.wait_until_indexed()


def _saved_folder() -> str:
    return lfs_paths.settings().value(lfs_paths.KEY_LAST_WORKSPACE, "", type=str)


def test_folder_button_switches_the_list_and_capture_destination(window, tmp_path, monkeypatch):
    dock = window._captures
    assert dock._folder_button.isVisible() and dock._folder_button.text() == tr("Open folder…")
    assert dock._folder_path.isReadOnly()
    assert dock._folder_path.text() == str(tmp_path / "original")
    dock._search.setText("practice")
    new = tmp_path / "Race weekend"
    first = _lap(new / "race_lap01.csv")
    second = _lap(new / "Saturday" / "session 2" / "race_lap02.csv")
    changed = []
    window._signals.workspace_changed.connect(changed.append)

    _choose(window, monkeypatch, new)

    assert changed == [new]
    assert window._capture._workspace == new
    assert dock._folder_path.text() == dock._folder_path.toolTip() == str(new)
    assert dock._search.text() == ""
    assert {row.path for row in dock._model.captures()} == {first, second}
    assert dock._view.isVisible() and dock._view.model().rowCount() == 2
    assert dock._empty.isHidden()
    assert _saved_folder() == str(new)
    assert resolve_workspace(None, _saved_folder()) == (new, None)


def test_empty_folder_and_unmatched_filter_give_different_guidance(window, tmp_path, monkeypatch):
    dock = window._captures
    dock._search.setText("unmatched")
    assert dock._empty.isVisible() and dock._view.isHidden()
    assert dock._empty.text() == tr("No laps match the filter.")
    dock._search.clear()
    assert dock._empty.isHidden() and dock._view.isVisible()

    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "unrelated.csv").write_text("item,price\ncoffee,2\n", encoding="utf-8")
    _choose(window, monkeypatch, empty)
    assert dock._empty.isVisible() and dock._view.isHidden()
    assert dock._empty.text() == tr(
        "No laps found. Open a folder with lap CSVs or start a capture."
    )
    _lap(empty / "new_lap01.csv")
    dock.refresh_action.trigger()
    assert dock.wait_until_indexed()
    assert dock._view.isVisible() and dock._empty.isHidden()


@pytest.mark.parametrize("cancel", [True, False], ids=["cancel", "same-folder"])
def test_cancel_or_reopen_preserves_the_filter_and_selection(window, monkeypatch, cancel):
    dock = window._captures
    root = window._workspace.workspace
    selected = root / "practice_lap01.csv"
    dock._search.setText("practice")
    assert window.open_capture(selected)
    saved = _saved_folder()
    changed = []
    window._signals.workspace_changed.connect(changed.append)
    _lap(root / "practice_lap02.csv")

    _choose(window, monkeypatch, None if cancel else root)

    assert not changed and _saved_folder() == saved
    assert window._workspace.workspace == root
    assert dock._folder_path.text() == str(root)
    assert dock._search.text() == "practice"
    assert dock.selected_paths() == [selected]
    # Choosing the same folder scans again, cancelling does nothing.
    assert dock._view.model().rowCount() == (1 if cancel else 2)
