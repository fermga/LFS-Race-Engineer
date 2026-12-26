"""The user manual is reachable from the Help menu (RED-02)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QTextBrowser

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets.manual_dialog import ManualDialog
from tests.studio._workbook_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def test_help_menu_offers_the_user_manual(qapp, tmp_path: Path):
    win = MainWindow(tmp_path)
    try:
        texts = [
            action.text()
            for top in win.menuBar().actions()
            if top.menu() is not None
            for action in top.menu().actions()
        ]
        assert tr("User manual…") in texts
    finally:
        dispose(win)


def test_manual_dialog_shows_the_bundled_manual(qapp):
    dlg = ManualDialog()
    try:
        browser = dlg.findChild(QTextBrowser)
        assert browser is not None
        assert len(browser.toPlainText()) > 1000, "the manual text was not found or is empty"
    finally:
        dispose(dlg)


@pytest.mark.parametrize(
    ("language", "index", "section"),
    [
        ("en", "#contents", "#10-the-overlay-tab"),
        ("es", "#índice", "#10-la-pestaña-overlay"),
        ("fr", "#sommaire", "#10-onglet-overlay"),
        ("de", "#inhalt", "#10-der-tab-overlay"),
        ("it", "#indice", "#10-scheda-overlay"),
        ("pt", "#índice", "#10-o-separador-overlay"),
        ("ru", "#содержание", "#10-вкладка-оверлей"),
        ("zh", "#目录", "#10-叠加层标签页"),
        ("tr", "#bölümler", "#10-overlay-sekmesi"),
    ],
)
def test_contents_and_return_links_work_in_the_offline_manual(
    qapp, monkeypatch, language, index, section
):
    from lfs_telemetry.studio.widgets import manual_dialog

    monkeypatch.setattr(manual_dialog, "current_language", lambda: language)
    dialog = ManualDialog()
    try:
        dialog.show()
        qapp.processEvents()
        browser = dialog.findChild(QTextBrowser)
        bar = browser.verticalScrollBar()
        original = browser.toPlainText()
        browser.setSource(QUrl(section))
        qapp.processEvents()
        position = bar.value()
        assert position > browser.height()
        browser.setSource(QUrl(index))
        qapp.processEvents()
        assert 0 < bar.value() < position
        assert browser.toPlainText() == original
    finally:
        dispose(dialog)
