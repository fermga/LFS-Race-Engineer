"""Manual LFS connection. The clipboard and the snippet must agree."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QCheckBox, QFileDialog, QLabel, QLineEdit, QPlainTextEdit, QPushButton

from lfs_telemetry import lfs_config
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets import lfs_config_dialog
from lfs_telemetry.studio.widgets.lfs_config_dialog import LfsConfigDialog
from lfs_telemetry.telemetry.constants import INSIM_DEFAULT_PORT
from tests.studio._workbook_fixtures import dispose, forbid_modal_dialogs


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


def test_defaults_require_no_game_folder(qapp):
    dialog = LfsConfigDialog()
    try:
        assert not dialog.findChildren(QLineEdit)
        assert not dialog.findChildren(QCheckBox)
        assert not dialog.findChildren(QFileDialog)
        block = dialog.findChild(QPlainTextEdit, "cfgSnippet")
        assert block.isReadOnly()
        assert block.toPlainText() == lfs_config.manual_instructions()
        command = dialog.findChild(QLabel, "insimCommand")
        assert command.text() == f"/insim {INSIM_DEFAULT_PORT}"
    finally:
        dispose(dialog)


def test_copy_buttons_separate_the_cfg_lines_from_the_insim_command(qapp, monkeypatch):
    copied: list[str] = []
    clipboard = SimpleNamespace(setText=copied.append)
    monkeypatch.setattr(
        lfs_config_dialog, "QGuiApplication", SimpleNamespace(clipboard=lambda: clipboard)
    )
    dialog = LfsConfigDialog(outsim_port=31700, outgauge_port=31701, insim_port=31702)
    try:
        block = dialog.findChild(QPlainTextEdit, "cfgSnippet").toPlainText()
        assert "OutSim Port 31700" in block.splitlines()
        assert "OutGauge Port 31701" in block.splitlines()
        assert "insim" not in block.lower()
        dialog.findChild(QPushButton, "copyCfg").click()
        dialog.findChild(QPushButton, "copyInSim").click()
        assert copied == [block, "/insim 31702"]
    finally:
        dispose(dialog)


def test_no_clipboard_leaves_both_values_selectable(qapp, monkeypatch):
    monkeypatch.setattr(
        lfs_config_dialog, "QGuiApplication", SimpleNamespace(clipboard=lambda: None)
    )
    dialog = LfsConfigDialog()
    try:
        dialog.findChild(QPushButton, "copyInSim").click()
        assert dialog._feedback.text() == tr(
            "Clipboard unavailable. Select and copy the text manually."
        )
        command = dialog.findChild(QLabel, "insimCommand")
        command.setSelection(0, len(command.text()))
        assert command.selectedText() == command.text()
        block = dialog.findChild(QPlainTextEdit, "cfgSnippet")
        block.selectAll()
        assert block.textCursor().hasSelection()
    finally:
        dispose(dialog)
