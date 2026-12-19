"""What the application says matches what it does (CON-11).

The Configure LFS dialog, the About box and the status tip said cfg.txt
needs InSim entries (the patch writes none); Ctrl+Q did nothing on
Windows; the channels dock had the same title as the central tab; and the
VR tooltip promised the desktop layout and opacity.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QCheckBox, QDialog, QLabel, QMessageBox

from lfs_telemetry import lfs_config
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import _ES, tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets.help_dialog import HelpDialog
from lfs_telemetry.studio.widgets.lfs_config_dialog import LfsConfigDialog
from lfs_telemetry.studio.widgets.manual_dialog import ManualDialog
from tests.studio._workbook_fixtures import dispose, forbid_modal_dialogs


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    """An unexpected modal dialog fails the test instead of hanging the run."""
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


@pytest.fixture(autouse=True)
def _no_real_lfs_folder(monkeypatch):
    """The Configure LFS dialog must not find (let alone patch) a real install."""
    from lfs_telemetry.studio.widgets import lfs_config_dialog

    monkeypatch.setattr(lfs_config_dialog, "autodetect_lfs_dir", lambda: None)


@pytest.fixture
def window(qapp, tmp_path: Path):
    workspace = tmp_path / "captures"
    workspace.mkdir()
    win = MainWindow(workspace)
    yield win
    dispose(win)


def _actions(win: MainWindow) -> dict[str, QAction]:
    """Every menu action of the window by its text."""
    return {
        action.text(): action
        for top in win.menuBar().actions()
        if top.menu() is not None
        for action in top.menu().actions()
        if action.text()
    }


def _said(monkeypatch, kind: str = "information") -> list[str]:
    """Collect the text of the message boxes of ``kind`` instead of showing them."""
    texts: list[str] = []

    def show(_parent, _title, text, *_args, **_kwargs):
        texts.append(text)
        return QMessageBox.StandardButton.Ok

    monkeypatch.setattr(QMessageBox, kind, staticmethod(show))
    return texts


# ---------------------------------------------------------------------------
# cfg.txt holds OutSim and OutGauge; InSim is "/insim <port>"
# ---------------------------------------------------------------------------


def _intro(dialog: LfsConfigDialog) -> str:
    labels = [label.text() for label in dialog.findChildren(QLabel)]
    return next(text for text in labels if "cfg.txt" in text and "<b>" in text)


def test_the_configure_dialog_does_not_ask_for_insim_entries(qapp):
    dialog = LfsConfigDialog(insim_port=30123)
    try:
        intro = _intro(dialog)
    finally:
        dispose(dialog)
    assert "<b>OutSim</b>" in intro and "<b>OutGauge</b>" in intro
    assert "<code>/insim 30123</code>" in intro and "<code>/insim=30123</code>" in intro
    # InSim is named once, as the thing that is NOT in cfg.txt.
    assert intro.count("<b>InSim</b>") == 1
    assert intro.index("<b>InSim</b>") > intro.index("<b>OutGauge</b>")
    # The snippet offered for pasting has no InSim line either.
    assert "InSim" not in lfs_config.manual_instructions()


def test_patching_ends_with_the_insim_step(qapp, tmp_path, monkeypatch):
    lfs_dir = tmp_path / "LFS"
    lfs_dir.mkdir()
    (lfs_dir / "cfg.txt").write_bytes(b"OutSim Mode 0\r\nOutGauge Mode 0\r\n")
    monkeypatch.setattr(lfs_config, "is_lfs_running", lambda: False)
    told = _said(monkeypatch)
    dialog = LfsConfigDialog(insim_port=30123)
    try:
        dialog._path_edit.setText(str(lfs_dir))
        dialog._on_patch()
    finally:
        dispose(dialog)

    assert len(told) == 1
    step = tr(
        "\n\nDone. Launch LFS, type /insim {port} in the chat (or start LFS "
        "with /insim={port}) and enter a session."
    ).format(port=30123)
    assert told[0].endswith(step) and "/insim 30123" in told[0]
    patched = (lfs_dir / "cfg.txt").read_text(encoding="latin-1")
    assert "OutSim Mode 2" in patched and "InSim" not in patched.replace("OutSim", "")


def test_the_about_box_and_the_status_tip_agree_with_the_patch(window, monkeypatch):
    told = _said(monkeypatch)

    window._action_about()

    assert len(told) == 1
    about = told[0]
    port = window._capture.ports()["insim"]
    assert f"/insim {port}" in about
    assert "OutSim/OutGauge/InSim" not in about
    tip = _actions(window)[tr("Configure LFS…")].statusTip()
    assert tip == tr(
        "Write the OutSim and OutGauge settings the capture needs "
        "into LFS cfg.txt. InSim is switched on inside LFS with /insim."
    )
    assert "OutSim/OutGauge/InSim" not in tip


# ---------------------------------------------------------------------------
# Window furniture
# ---------------------------------------------------------------------------


def test_ctrl_q_quits(window):
    quit_action = _actions(window)[tr("&Quit")]
    # The portable "Quit" key sequence is empty on Windows.
    assert quit_action.shortcut().toString() == "Ctrl+Q"
    window.show()

    quit_action.trigger()

    assert not window.isVisible()


def test_the_channels_dock_is_not_called_like_the_central_tab(window):
    assert window._channels_dock.windowTitle() == tr("Channels")
    tabs = [window._center.tabText(i) for i in range(window._center.count())]
    # The pages that answer a question come first, the free workbook after them.
    assert tabs[0] == tr("Summary")
    assert window._center.tabText(window._center.indexOf(window._center.charts)) == tr("Workbook")
    docks = [
        dock.windowTitle()
        for dock in (
            window._captures_dock,
            window._channels_dock,
            window._track_dock,
            window._elev_dock,
            window._dash_dock,
        )
    ]
    assert len(set(docks + tabs)) == len(docks) + len(tabs), "every panel has its own name"
    assert _ES["Channels"] == "Canales"


def test_the_vr_tooltip_promises_what_the_mirror_does(window):
    label = tr("Mirror overlays to VR (SteamVR / OpenVR)")
    (box,) = [box for box in window.findChildren(QCheckBox) if box.text() == label]
    tip = box.toolTip()
    assert tip == tr(
        "Show the same overlay modules inside your VR headset "
        "via SteamVR. Requires SteamVR running and the optional "
        "'openvr' Python package. Each module shows the same "
        "content as on the desktop, at a fixed place in front of "
        "the seat: the position, size and opacity chosen on the "
        "desktop do not apply in VR."
    )
    # The claim that was not true, in either language.
    assert "identical" not in tip and "idénticos" not in tip


# ---------------------------------------------------------------------------
# Dialogs do not pile up as hidden children of the window
# ---------------------------------------------------------------------------


def _flush_deletions() -> None:
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def test_modal_dialogs_are_deleted_once_closed(window, monkeypatch):
    monkeypatch.setattr(QDialog, "exec", lambda self: QDialog.DialogCode.Rejected)

    for _ in range(3):
        window._action_channel_guide()
        window._action_configure_lfs()
    _flush_deletions()

    assert window.findChildren(HelpDialog) == []
    assert window.findChildren(LfsConfigDialog) == []


def test_the_manual_window_is_deleted_when_closed(window):
    window._action_user_manual()
    (manual,) = window.findChildren(ManualDialog)
    assert not manual.isModal()
    assert manual.testAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

    manual.close()
    _flush_deletions()

    assert window.findChildren(ManualDialog) == []


def test_a_manual_that_cannot_be_decoded_is_reported_in_the_window(qapp, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QTextBrowser

    from lfs_telemetry.studio.widgets import manual_dialog

    broken = tmp_path / "MANUAL.en.md"
    broken.write_bytes(b"# Manual\n\xff\xfe not UTF-8\n")
    monkeypatch.setattr(manual_dialog, "_resolve_manual_path", lambda _lang: broken)

    dialog = ManualDialog()
    try:
        shown = dialog.findChild(QTextBrowser).toPlainText()
    finally:
        dispose(dialog)

    assert shown.startswith(tr("Could not open user manual: {err}").split("{")[0])
