"""Closing the main window with unsaved workbook edits (ERR-41, ERR-42)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QMessageBox

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.main_window import MainWindow
from tests.studio._workbook_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def window(qapp, tmp_path: Path, monkeypatch):
    ws = tmp_path / "captures"
    ws.mkdir()
    win = MainWindow(ws)
    win.show()
    yield win
    # Make sure the window really goes away whatever the test left behind.
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard)
    dispose(win)


def _answer(monkeypatch, button):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: button)


def test_close_is_refused_when_the_save_does_not_happen(window, monkeypatch):
    tab = window._charts
    tab._dirty = True
    shutdowns: list[bool] = []
    monkeypatch.setattr(window._loader, "shutdown", lambda: shutdowns.append(True))
    # The user picks Save, but the save fails or its name prompt is dismissed.
    _answer(monkeypatch, QMessageBox.StandardButton.Save)
    monkeypatch.setattr(tab, "_save_workbook", lambda **kwargs: False)

    assert window.close() is False

    assert window.isVisible(), "the window must stay open so the edits are not lost"
    assert tab._dirty is True
    assert shutdowns == [], "nothing may be torn down while the window stays open"


def test_close_is_refused_on_cancel(window, monkeypatch):
    window._charts._dirty = True
    _answer(monkeypatch, QMessageBox.StandardButton.Cancel)

    assert window.close() is False
    assert window.isVisible()


def test_close_proceeds_and_shuts_down_on_discard(window, monkeypatch):
    window._charts._dirty = True
    shutdowns: list[bool] = []
    real_shutdown = window._loader.shutdown
    monkeypatch.setattr(
        window._loader, "shutdown", lambda: (shutdowns.append(True), real_shutdown())[1]
    )
    _answer(monkeypatch, QMessageBox.StandardButton.Discard)

    assert window.close() is True

    assert not window.isVisible()
    assert shutdowns == [True]


def test_window_opens_with_a_foreign_csv_in_the_workspace(qapp, tmp_path: Path):
    """ERR-41: a non-UTF-8 CSV used to stop Studio from starting at all."""
    ws = tmp_path / "captures"
    ws.mkdir()
    (ws / "notas.csv").write_bytes("año;señal\n2026;sí\n".encode("cp1252"))

    win = MainWindow(ws)
    try:
        assert win.centralWidget() is not None
    finally:
        dispose(win)
