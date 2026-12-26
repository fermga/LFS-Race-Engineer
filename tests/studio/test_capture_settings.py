"""The settings of the capture are stored, and edited in a dialog.

They were a form on the Capture tab that went back to its defaults at
every start. Every field goes from the dialog to the settings file and
back, and a value that cannot be used is the default.
"""

from __future__ import annotations

import sys
from functools import partial
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGroupBox,
    QLabel,
    QLineEdit,
    QSpinBox,
)

from lfs_telemetry.languages import AVAILABLE_LANGS
from lfs_telemetry.lfs_paths import settings as app_settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets import capture_settings_dialog as module
from lfs_telemetry.studio.widgets.capture_settings_dialog import (
    CaptureSettings,
    CaptureSettingsDialog,
)
from lfs_telemetry.telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from tests.studio._workbook_fixtures import dispose

_KEYS = (
    module.KEY_STEM,
    module.KEY_INSIM_HOST,
    module.KEY_INSIM_PORT,
    module.KEY_OUTSIM_PORT,
    module.KEY_OUTGAUGE_PORT,
    module.KEY_OVERLAY_ONLY,
    module.KEY_SHARE_CREW_CHIEF,
    module.KEY_CREW_CHIEF_EXE,
    module.KEY_SHARE_SIMHUB,
    module.KEY_FORWARD_OUTSIM,
    module.KEY_FORWARD_OUTGAUGE,
)

_OTHER = CaptureSettings(
    stem="endurance",
    insim_host="192.168.1.20",
    insim_port=30123,
    outsim_port=31000,
    outgauge_port=31001,
    overlay_only=True,
    share_crew_chief=True,
    crew_chief_exe="D:/Crew Chief/CrewChiefV4.exe",
    share_simhub=True,
    forward_outsim="4445, 192.168.1.30:30000",
    forward_outgauge="4444",
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def dialog_for(qapp, tmp_path):
    made: list[CaptureSettingsDialog] = []

    def build(settings: CaptureSettings) -> CaptureSettingsDialog:
        dialog = CaptureSettingsDialog(settings, tmp_path)
        made.append(dialog)
        return dialog

    yield build
    for dialog in made:
        dispose(dialog)


def _fill(dialog: CaptureSettingsDialog, settings: CaptureSettings) -> None:
    """Type ``settings`` into the form, field by field."""
    dialog._stem.setText(settings.stem)
    dialog._insim_host.setText(settings.insim_host)
    dialog._insim_port.setValue(settings.insim_port)
    dialog._outsim_port.setValue(settings.outsim_port)
    dialog._outgauge_port.setValue(settings.outgauge_port)
    dialog._overlay_only.setChecked(settings.overlay_only)
    dialog._crew_chief_exe = settings.crew_chief_exe  # chosen in a file dialog
    dialog._share_crew_chief.setChecked(settings.share_crew_chief)
    dialog._share_simhub.setChecked(settings.share_simhub)
    dialog._forward_outsim.setText(settings.forward_outsim)
    dialog._forward_outgauge.setText(settings.forward_outgauge)


# ---------------------------------------------------------------------------
# The stored settings
# ---------------------------------------------------------------------------


def test_nothing_stored_is_the_defaults_of_the_capture():
    assert not any(app_settings().contains(key) for key in _KEYS)
    assert CaptureSettings.load() == CaptureSettings(
        stem="stint",
        insim_host="127.0.0.1",
        insim_port=INSIM_DEFAULT_PORT,
        outsim_port=OUTSIM_DEFAULT_PORT,
        outgauge_port=OUTGAUGE_DEFAULT_PORT,
        overlay_only=False,
    )


def test_every_field_comes_back_from_the_settings_file():
    _OTHER.save()
    assert all(app_settings().contains(key) for key in _KEYS)
    assert CaptureSettings.load() == _OTHER
    assert _OTHER.ports() == {"insim": 30123, "outsim": 31000, "outgauge": 31001}

    CaptureSettings().save()
    assert CaptureSettings.load() == CaptureSettings()


@pytest.mark.parametrize("stored", ["", "abc", "0", "-5", "65536", "70000"])
def test_a_port_that_cannot_be_one_is_the_default(stored):
    store = app_settings()
    for key in (module.KEY_INSIM_PORT, module.KEY_OUTSIM_PORT, module.KEY_OUTGAUGE_PORT):
        store.setValue(key, stored)
    store.setValue(module.KEY_STEM, "   ")
    store.setValue(module.KEY_INSIM_HOST, "")
    store.sync()

    assert CaptureSettings.load() == CaptureSettings()


# ---------------------------------------------------------------------------
# The dialog
# ---------------------------------------------------------------------------


def test_the_dialog_shows_the_settings_it_is_given(dialog_for, tmp_path):
    dialog = dialog_for(_OTHER)

    assert dialog.windowTitle() == tr("Capture settings")
    assert dialog._stem.text() == "endurance"
    assert dialog._insim_host.text() == "192.168.1.20"
    assert dialog._insim_port.value() == 30123
    assert dialog._outsim_port.value() == 31000
    assert dialog._outgauge_port.value() == 31001
    assert dialog._overlay_only.isChecked()
    assert dialog.values() == _OTHER
    # The fields the tab had, and those of sharing with other programs (a
    # spin box holds a line edit of its own, and one shows where Crew Chief is).
    spin_boxes = dialog.findChildren(QSpinBox)
    assert len(spin_boxes) == 3
    assert len(dialog.findChildren(QLineEdit)) - len(spin_boxes) == 5
    assert [box.text() for box in dialog.findChildren(QCheckBox)] == [
        tr("Overlay only (no CSV recording)"),
        tr("Crew Chief"),
        tr("SimHub"),
    ]
    # Where the capture will be written.
    labels = [label.text() for label in dialog.findChildren(QLabel)]
    assert tr("Workspace: {path}").format(path=tmp_path) in labels


def test_every_field_goes_round_through_the_dialog_and_the_settings(dialog_for):
    first = dialog_for(CaptureSettings.load())
    assert first.values() == CaptureSettings()

    _fill(first, _OTHER)
    first.values().save()  # what the capture bar does when the dialog is accepted

    second = dialog_for(CaptureSettings.load())
    assert second.values() == _OTHER

    _fill(second, CaptureSettings())
    second.values().save()
    assert dialog_for(CaptureSettings.load()).values() == CaptureSettings()


def test_an_empty_name_or_host_is_its_default(dialog_for):
    dialog = dialog_for(_OTHER)
    dialog._stem.setText("  ")
    dialog._insim_host.setText("")

    values = dialog.values()
    assert (values.stem, values.insim_host) == ("stint", "127.0.0.1")


def test_a_port_cannot_leave_the_range_of_ports(dialog_for):
    dialog = dialog_for(CaptureSettings())
    for box in (dialog._insim_port, dialog._outsim_port, dialog._outgauge_port):
        assert (box.minimum(), box.maximum()) == (1, 65535)


def test_ok_accepts_and_cancel_rejects(dialog_for):
    dialog = dialog_for(CaptureSettings())
    buttons = dialog.findChild(QDialogButtonBox)
    results: list[int] = []
    dialog.finished.connect(results.append)

    buttons.button(QDialogButtonBox.StandardButton.Cancel).click()
    buttons.button(QDialogButtonBox.StandardButton.Ok).click()

    assert results == [
        CaptureSettingsDialog.DialogCode.Rejected.value,
        CaptureSettingsDialog.DialogCode.Accepted.value,
    ]


# ---------------------------------------------------------------------------
# Sharing the telemetry with other programs
# ---------------------------------------------------------------------------


def test_addresses_written_in_a_field():
    assert module.forward_targets("") == []
    assert module.forward_targets(" 30000 ") == ["30000"]
    assert module.forward_targets("4445, 192.168.1.20:30000;pit-wall:31000  63393") == [
        "4445",
        "192.168.1.20:30000",
        "pit-wall:31000",
        "63393",
    ]
    for wrong in ("crew chief", "30000:", "127.0.0.1", "0", "70000", "1.2.3.4:x"):
        with pytest.raises(ValueError):
            module.forward_targets(wrong)


def test_what_a_capture_is_asked_to_pass_on():
    assert CaptureSettings().forwards() == ([], [])
    # On this PC Crew Chief shares port 30000 with the capture, on an address of its own.
    # From another PC LFS reaches the capture on every address, and so a port has to move.
    assert CaptureSettings(share_crew_chief=True).forwards() == (["127.0.0.2:30000"], [])
    away = CaptureSettings(share_crew_chief=True, insim_host="192.168.1.20")
    assert away.forwards() == (["30000"], [])
    assert CaptureSettings(share_simhub=True).forwards() == (["63393"], ["63392"])
    both = CaptureSettings(
        share_crew_chief=True,
        share_simhub=True,
        forward_outsim="4445, 30000",  # Crew Chief's again: once is enough
        forward_outgauge="4444",
    )
    assert both.forwards() == (["127.0.0.2:30000", "63393", "4445"], ["63392", "4444"])
    # OutGauge on that port has nothing to do with Crew Chief: it is passed on.
    assert CaptureSettings(share_crew_chief=True, forward_outgauge="30000").forwards()[1] == [
        "30000"
    ]
    # A settings file edited by hand must not keep the capture from starting.
    assert CaptureSettings(forward_outsim="not a port").forwards() == ([], [])


@pytest.mark.parametrize("installed", [False, True])
def test_one_box_is_all_crew_chief_needs_on_the_pc_of_lfs(
    dialog_for, monkeypatch, tmp_path, installed
):
    monkeypatch.setattr(module.crew_chief, "find", lambda _="": tmp_path if installed else None)
    dialog = dialog_for(CaptureSettings())
    dialog._share_crew_chief.setChecked(True)

    # No port moves, so LFS keeps the cfg.txt it has.
    assert dialog.values().ports() == CaptureSettings().ports()
    assert dialog.values().port_clash() == ""
    notice = dialog._share_notice.text()
    assert (": " in notice) == installed, "where to choose what it says"
    assert ("CrewChiefV4.exe" in notice) != installed
    dialog.accept()
    assert dialog.result() == QDialog.DialogCode.Accepted

    dialog._share_crew_chief.setChecked(False)
    assert dialog._share_notice.text() == ""


def test_without_crew_chief_the_dialog_offers_its_installer_until_it_is_here(
    qapp, dialog_for, monkeypatch, tmp_path
):
    opened: list[str] = []
    monkeypatch.setattr(
        module.QDesktopServices, "openUrl", lambda url: opened.append(url.toString())
    )
    dialog = dialog_for(CaptureSettings())
    dialog.show()
    qapp.processEvents()
    row, get, where = dialog._crew_chief_row, dialog._get_crew_chief, dialog._crew_chief_path
    assert row.isHidden(), "nothing about it while its box is clear"

    dialog._share_crew_chief.setChecked(True)
    assert get.isVisible() and dialog._choose_crew_chief.isVisible() and not where.isVisible()
    get.click()
    assert opened == ["https://thecrewchief.org/downloads.php"]

    exe = tmp_path / "CrewChiefV4.exe"
    qapp.sendEvent(dialog, QEvent(QEvent.Type.ActivationChange))
    assert get.isVisible(), "back without installing it"
    monkeypatch.setattr(module.crew_chief, "find", lambda _="": exe)
    qapp.sendEvent(dialog, QEvent(QEvent.Type.ActivationChange))
    assert not get.isVisible() and where.isVisible() and where.text() == str(exe)
    assert "CrewChiefV4.exe" not in dialog._share_notice.text(), "it is not missing any more"
    assert dialog.values().crew_chief_exe == "", "the installed one is found by itself"

    dialog._share_crew_chief.setChecked(False)
    assert row.isHidden()

    # A box that was ticked and opens nothing says so as soon as the dialog opens.
    monkeypatch.setattr(module.crew_chief, "find", lambda _="": None)
    again = dialog_for(CaptureSettings(share_crew_chief=True))
    assert "CrewChiefV4.exe" in again._share_notice.text() and not again._crew_chief_row.isHidden()


def test_the_user_can_say_where_crew_chief_is(dialog_for, monkeypatch, tmp_path):
    installed, copy = tmp_path / "installed" / "CrewChiefV4.exe", tmp_path / "CrewChiefV4.exe"
    here = {copy, installed}
    monkeypatch.setattr(
        module.crew_chief, "find", lambda exe="": Path(exe) if Path(exe) in here else installed
    )
    chosen = ""
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_a: (chosen, ""))
    dialog = dialog_for(CaptureSettings(share_crew_chief=True))
    assert dialog._crew_chief_path.text() == str(installed)
    assert dialog._get_crew_chief.isHidden() and dialog._share_notice.text() == ""

    dialog._choose_crew_chief.click()  # and cancels
    assert dialog.values().crew_chief_exe == "" and dialog._share_notice.text() == ""
    chosen = copy.as_posix()  # as Qt writes it
    dialog._choose_crew_chief.click()
    assert dialog.values().crew_chief_exe == str(copy) == dialog._crew_chief_path.text()

    # Something else changes nothing, and the dialog says what it wants.
    chosen = (tmp_path / "notepad.exe").as_posix()
    dialog._choose_crew_chief.click()
    assert dialog.values().crew_chief_exe == str(copy) == dialog._crew_chief_path.text()
    assert dialog._share_notice.text() == tr("Choose the local CrewChiefV4.exe file.")

    # Its choice is kept for the next time, and the installed one needs no note.
    dialog.values().save()
    again = dialog_for(CaptureSettings.load())
    assert again._crew_chief_path.text() == str(copy)
    chosen = installed.as_posix()
    again._choose_crew_chief.click()
    assert again.values().crew_chief_exe == ""


def test_with_lfs_on_another_pc_the_capture_leaves_crew_chief_its_port(dialog_for):
    """Both cannot have port 30000 then: the capture moves and says what to do next."""
    dialog = dialog_for(CaptureSettings(insim_host="192.168.1.20"))
    assert dialog._outsim_port.value() == 30000 and dialog._share_notice.text() == ""

    dialog._share_crew_chief.setChecked(True)

    assert dialog._outsim_port.value() == 30002
    assert dialog._outgauge_port.value() == 30001  # nobody else wants it
    assert dialog._share_notice.text() == tr(
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. "
        "Save these settings, then update cfg.txt in Configure LFS… automatically "
        "on Windows or manually."
    ).format(outsim=30002, outgauge=30001)
    assert dialog.values().port_clash() == ""
    assert dialog.values().forwards() == (["30000"], [])

    # A capture that already has ports of its own is left where it is.
    apart = dialog_for(CaptureSettings(outsim_port=31000, outgauge_port=31001))
    apart._share_simhub.setChecked(True)
    assert apart._share_notice.text() == ""
    apart._share_crew_chief.setChecked(True)
    assert (apart._outsim_port.value(), apart._outgauge_port.value()) == (31000, 31001)


@pytest.mark.parametrize("language", AVAILABLE_LANGS)
def test_short_dialog_keeps_the_port_change_notice_readable(
    qapp, dialog_for, monkeypatch, language
):
    monkeypatch.setattr(module, "tr", partial(tr, language=language))
    dialog = dialog_for(CaptureSettings(insim_host="192.168.1.20"))
    dialog.resize(460, 420)
    dialog.show()
    qapp.processEvents()
    dialog._share_crew_chief.setChecked(True)
    qapp.processEvents()

    notice = dialog._share_notice
    configure = tr("Configure LFS…", language=language)
    for hint in (notice.text(), dialog._insim_port.toolTip()):
        assert configure in hint
        assert f"→ {configure}" not in hint
    assert "30002" in notice.text()
    assert not notice.visibleRegion().isEmpty()
    for label in dialog.findChildren(QLabel):
        if label.wordWrap() and label.text():
            assert label.height() >= label.heightForWidth(label.width()), label.text()


def test_the_row_of_crew_chief_leaves_the_text_above_it_whole(qapp, dialog_for):
    """The form gave the text the height of a wider dialog, and its last lines were cut."""
    dialog = dialog_for(CaptureSettings())
    labels = dialog.findChild(QGroupBox).findChildren(QLabel)
    (text,) = (label for label in labels if label.wordWrap())
    # Long enough to need more lines here than at the width the form would like.
    text.setText(" ".join([text.text()] * 5))
    dialog.resize(460, 420)
    dialog.show()
    qapp.processEvents()
    assert text.height() >= text.heightForWidth(text.width())

    dialog._share_crew_chief.setChecked(True)
    qapp.processEvents()
    assert dialog._crew_chief_row.isVisible()
    assert text.height() >= text.heightForWidth(text.width())


def test_udp_listeners_need_distinct_ports_but_insim_uses_tcp(dialog_for):
    dialog = dialog_for(CaptureSettings(insim_port=30000, outsim_port=30000, outgauge_port=30000))
    dialog.accept()
    assert dialog.result() != CaptureSettingsDialog.DialogCode.Accepted
    assert "OutGauge" in dialog._share_notice.text()
    dialog._outgauge_port.setValue(30001)
    dialog.accept()
    assert dialog.result() == CaptureSettingsDialog.DialogCode.Accepted


def test_the_dialog_does_not_store_what_would_keep_the_capture_from_starting(dialog_for):
    dialog = dialog_for(CaptureSettings())
    dialog._forward_outsim.setText("crewchief")
    dialog.accept()
    assert dialog.result() != CaptureSettingsDialog.DialogCode.Accepted
    assert "crewchief" in dialog._share_notice.text()

    # One of the capture's own ports: it would send its packets to itself.
    dialog._forward_outsim.setText("30001")
    dialog.accept()
    assert dialog.result() != CaptureSettingsDialog.DialogCode.Accepted
    assert "30001" in dialog._share_notice.text()

    dialog._forward_outsim.setText("192.168.1.20:30001")  # another machine: fine
    dialog.accept()
    assert dialog.result() == CaptureSettingsDialog.DialogCode.Accepted
