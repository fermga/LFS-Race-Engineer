"""Test both setup paths without a live installation or the user's clipboard."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
)

from lfs_telemetry import lfs_config
from lfs_telemetry.app import replay_launch
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.lfs_link import CAMERA_OUTSIDE, CONNECTED, INSIM_CLOSED, LinkState
from lfs_telemetry.studio.widgets import _automatic_setup, lfs_config_dialog
from lfs_telemetry.studio.widgets.capture_settings_dialog import CaptureSettings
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


def test_spectator_guide_only_needs_insim_and_does_not_change_capture(qapp):
    dialog = LfsConfigDialog()
    try:
        dialog.show()
        dialog.set_link_state(LinkState(INSIM_CLOSED))
        assert "/insim 29999" in dialog._status.text()
        dialog.set_link_state(LinkState(CONNECTED, track="BL1", camera=CAMERA_OUTSIDE))
        assert tr("Connected") in dialog._status.text()
        assert "OutSim" in dialog._status.text()
        dialog.findChild(QPushButton, "spectatorGuide").click()
        assert "BL1" in dialog._status.text() and "OutSim" not in dialog._status.text()
        assert dialog._command.isVisible() and not dialog._block.isVisible()
        assert not dialog._compare.isVisible()
        dialog.findChild(QPushButton, "driverGuide").click()
        assert dialog._block.isVisible() and "OutSim" in dialog._status.text()
        assert dialog._block.toPlainText() == lfs_config.manual_instructions()
    finally:
        dispose(dialog)


def test_only_check_on_request_and_never_repeat_unrelated_clipboard_text(qapp, monkeypatch):
    reads = []
    sample = "unrelated clipboard text"

    def read():
        reads.append(True)
        return sample

    clipboard = SimpleNamespace(text=read, setText=lambda text: None)
    monkeypatch.setattr(
        lfs_config_dialog, "QGuiApplication", SimpleNamespace(clipboard=lambda: clipboard)
    )
    dialog = LfsConfigDialog()
    try:
        dialog.findChild(QPushButton, "manualSetup").click()
        dialog._copy_cfg.click()
        assert not reads
        dialog._compare.click()
        assert len(reads) == 1 and sample not in dialog._feedback.text()
        sample = dialog._block.toPlainText().replace("30000", "private-value")
        dialog._compare.click()
        assert (
            "OutSim Port" in dialog._feedback.text()
            and "private-value" not in dialog._feedback.text()
        )
        assert len(dialog._block.extraSelections()) == 1
        sample = dialog._block.toPlainText()
        dialog._compare.click()
        assert not dialog._block.extraSelections()
        assert dialog._feedback.text() == tr("The copied lines match Studio.")
    finally:
        dispose(dialog)


def test_saved_port_conflict_and_remote_host_do_not_report_false_success(qapp):
    dialog = LfsConfigDialog()
    try:
        dialog.show()
        dialog.update_settings(CaptureSettings(outsim_port=31000, outgauge_port=31000))
        assert dialog._conflict.isVisible()
        assert not dialog._copy_cfg.isEnabled() and not dialog._compare.isEnabled()
        assert dialog.findChild(QPushButton, "captureSettings").isEnabled()
        dialog.set_link_state(LinkState(CONNECTED))
        dialog.update_settings(CaptureSettings(insim_host="192.168.10.70"))
        assert not dialog._compare.isVisible() and dialog._remote_hint.isVisible()
        assert tr("Connected") not in dialog._status.text()
        assert dialog._copy_cfg.isEnabled() and not dialog._conflict.isVisible()
        dialog.findChild(QPushButton, "spectatorGuide").click()
        assert not dialog._launcher_tip.isVisible()
    finally:
        dispose(dialog)


@pytest.fixture
def driver_install(qapp, tmp_path, monkeypatch):
    folder = tmp_path.resolve() / "Live For Speed"
    folder.mkdir()
    (folder / "LFS.exe").write_bytes(b"fixture")
    cfg = folder / "cfg.txt"
    cfg.write_bytes(b"OutSim Mode 0\r\nOther field\r\n")
    monkeypatch.setattr(replay_launch, "_running", lambda: False)
    monkeypatch.setattr(lfs_config_dialog, "sys", SimpleNamespace(platform="win32"))
    browse = Mock(return_value=str(folder))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", browse)
    prompt = Mock(return_value=QMessageBox.StandardButton.Cancel)
    monkeypatch.setattr(QMessageBox, "exec", prompt)
    worker = Mock()
    worker.return_value.poll.return_value = None
    monkeypatch.setattr(_automatic_setup, "_supervisor", worker)
    return cfg, browse, prompt, worker


def test_setup_needs_explicit_folder_and_confirmation_then_can_undo(driver_install):
    cfg, browse, prompt, worker = driver_install
    before = cfg.read_bytes()
    dialog = LfsConfigDialog(outsim_port=32000, outgauge_port=32001)
    try:
        dialog.show()
        setup = dialog._setup
        assert setup.isVisible() and not dialog._manual.isVisible()
        browse.assert_not_called()
        setup._choose.click()
        assert setup._jobs.wait() and setup._apply.isVisible()
        assert len(dialog._block.extraSelections()) == 11
        assert cfg.read_bytes() == before
        setup._apply.click()
        assert prompt.called and cfg.read_bytes() == before
        prompt.return_value = QMessageBox.StandardButton.Yes
        setup._apply.click()
        assert setup._jobs.wait() and setup.ready
        assert (
            b"OutSim Port 32000" in cfg.read_bytes() and b"OutGauge Port 32001" in cfg.read_bytes()
        )
        assert setup._undo.isVisible() and setup._launch.isVisible()
        assert not dialog._manual_start.isVisible()
        setup._undo.click()
        assert setup._jobs.wait() and cfg.read_bytes() == before
        assert not setup.ready and not setup._undo.isVisible()
        worker.assert_not_called()
    finally:
        dispose(dialog)


@pytest.mark.parametrize(
    "index,extra", [(0, ()), (1, ("--windowed", "yes")), (2, ("--windowed", "no"))]
)
def test_reopen_and_launch_without_rechecking_cfg_or_enabling_spectator_options(
    driver_install, monkeypatch, index, extra
):
    cfg, browse, prompt, worker = driver_install
    cfg.write_text(lfs_config.manual_instructions(), encoding="ascii")
    dialog = LfsConfigDialog()
    try:
        dialog._setup._choose.click()
        assert dialog._setup._jobs.wait() and dialog._setup.ready
    finally:
        dispose(dialog)
    inspect = Mock(side_effect=AssertionError("No auto-scan on startup or launch"))
    monkeypatch.setattr(_automatic_setup.config, "inspect_config", inspect)
    capturing = Mock(return_value=True)
    dialog = LfsConfigDialog(capturing=capturing, insim_port=31090)
    try:
        dialog.show()
        setup = dialog._setup
        assert setup._launch.isVisible() and dialog._display_options.isVisible()
        assert setup._display.currentIndex() == 0
        setup._display.setCurrentIndex(index)
        setup._launch.click()
        worker.assert_not_called()
        capturing.return_value = False
        setup._launch.click()
        setup._launch.click()
        worker.assert_called_once_with(str(cfg.with_name("LFS.exe")), "--insim", "31090", *extra)
        assert browse.call_count == 1
        inspect.assert_not_called()
        prompt.assert_not_called()
    finally:
        dispose(dialog)


def test_updating_ports_or_a_failed_check_invalidates_review(driver_install, monkeypatch):
    cfg, _, prompt, worker = driver_install
    dialog = LfsConfigDialog()
    try:
        dialog.show()
        setup = dialog._setup
        setup._choose.click()
        assert setup._jobs.wait() and setup._apply.isVisible()
        dialog.update_settings(CaptureSettings(outsim_port=32000))
        assert not setup._apply.isVisible() and not setup.ready
        monkeypatch.setattr(replay_launch, "_running", lambda: True)
        setup._refresh.click()
        assert setup._jobs.wait()
        assert setup._status.text() == tr("LFS is already open. Close it before using this button.")
        assert not setup._apply.isVisible() and not setup.ready
        assert cfg.read_bytes().startswith(b"OutSim Mode 0")
        prompt.assert_not_called()
        worker.assert_not_called()
    finally:
        dispose(dialog)
