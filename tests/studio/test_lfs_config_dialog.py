"""The "Configure LFS" dialog: InSim at every start, through LFS's start-up script."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMessageBox

from lfs_telemetry import lfs_config
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets.lfs_config_dialog import LfsConfigDialog
from tests.studio._workbook_fixtures import dispose, forbid_modal_dialogs

STOCK = (
    b"// This script is run when LFS reaches the main entry screen\r\n"
    b"// You can use it for initialisations, running scripts, etc.\r\n"
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


@pytest.fixture
def lfs_dir(tmp_path: Path, monkeypatch) -> Path:
    folder = tmp_path / "LFS"
    (folder / "data" / "script").mkdir(parents=True)
    (folder / "cfg.txt").write_bytes(b"OutSim Mode 0\r\nOutGauge Mode 0\r\n")
    (folder / "data" / "script" / "autoexec.lfs").write_bytes(STOCK)
    monkeypatch.setattr(lfs_config, "is_lfs_running", lambda: False)
    return folder


def _script(folder: Path) -> bytes:
    return (folder / "data" / "script" / "autoexec.lfs").read_bytes()


def test_the_box_writes_the_line_and_takes_it_out_again(qapp, lfs_dir):
    dialog = LfsConfigDialog(insim_port=30123)
    try:
        dialog._path_edit.setText(str(lfs_dir))
        box = dialog._insim_auto
        assert box.isEnabled() and not box.isChecked()
        assert box.text() == tr("Open InSim every time LFS starts")
        assert "/insim 30123" in box.toolTip()

        box.click()

        assert _script(lfs_dir).endswith(b"/insim 30123\r\n")
        assert box.isChecked()
        assert dialog._status_label.text() == tr(
            "LFS will open InSim on port {port} the next time it starts."
        ).format(port=30123)

        box.click()

        assert _script(lfs_dir) == STOCK
        assert not box.isChecked()
        assert dialog._status_label.text() == tr("LFS will no longer open InSim by itself.")
    finally:
        dispose(dialog)


def test_the_box_shows_what_the_script_says(qapp, lfs_dir):
    lfs_config.enable_insim_autostart(lfs_dir, 29999)
    same_port = LfsConfigDialog(insim_port=29999)
    other_port = LfsConfigDialog(insim_port=30123)
    try:
        same_port._path_edit.setText(str(lfs_dir))
        other_port._path_edit.setText(str(lfs_dir))
        assert same_port._insim_auto.isChecked()
        # The script opens another port than the capture uses: not ticked, and
        # ticking it sets the port of the line that is there.
        assert not other_port._insim_auto.isChecked()
        other_port._insim_auto.click()
        assert _script(lfs_dir).count(b"/insim") == 1
        assert lfs_config.insim_autostart_port(lfs_dir) == 30123
    finally:
        dispose(same_port)
        dispose(other_port)


def test_no_lfs_folder_no_box(qapp, tmp_path):
    dialog = LfsConfigDialog()
    try:
        for text in ("", str(tmp_path / "nothing here")):
            dialog._path_edit.setText(text)
            assert not dialog._insim_auto.isEnabled()
            assert not dialog._insim_auto.isChecked()
    finally:
        dispose(dialog)


def test_patching_with_the_box_ticked_no_longer_asks_to_type_insim(qapp, lfs_dir, monkeypatch):
    told: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "information", lambda _parent, _title, text, *a, **k: told.append(text)
    )
    dialog = LfsConfigDialog(insim_port=30123)
    try:
        dialog._path_edit.setText(str(lfs_dir))
        dialog._insim_auto.click()
        dialog._on_patch()
    finally:
        dispose(dialog)

    [text] = told
    assert text.endswith(
        tr(
            "\n\nDone. Launch LFS and enter a session: it opens InSim on port {port} by itself."
        ).format(port=30123)
    )
    assert "type /insim" not in text


def test_a_script_that_cannot_be_written_is_reported_and_the_box_goes_back(
    qapp, lfs_dir, monkeypatch
):
    errors: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "critical", lambda _parent, _title, text, *a, **k: errors.append(text)
    )

    def refuse(*_args, **_kwargs):
        raise PermissionError(13, "Access is denied")

    dialog = LfsConfigDialog(insim_port=30123)
    try:
        dialog._path_edit.setText(str(lfs_dir))
        monkeypatch.setattr(
            "lfs_telemetry.studio.widgets.lfs_config_dialog.enable_insim_autostart", refuse
        )
        dialog._insim_auto.click()

        assert len(errors) == 1 and "Access is denied" in errors[0]
        assert not dialog._insim_auto.isChecked()
        assert _script(lfs_dir) == STOCK
    finally:
        dispose(dialog)
