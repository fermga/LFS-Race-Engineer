"""The settings of the capture are stored, and edited in a dialog.

They were a form on the Capture tab that went back to its defaults at
every start. Every field goes from the dialog to the settings file and
back, and a value that cannot be used is the default.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QCheckBox, QDialogButtonBox, QLabel, QLineEdit, QSpinBox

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
)

_OTHER = CaptureSettings(
    stem="endurance",
    insim_host="192.168.1.20",
    insim_port=30123,
    outsim_port=31000,
    outgauge_port=31001,
    overlay_only=True,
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
    # The fields the tab had, and no other (a spin box holds a line edit of its own).
    spin_boxes = dialog.findChildren(QSpinBox)
    assert len(spin_boxes) == 3
    assert len(dialog.findChildren(QLineEdit)) - len(spin_boxes) == 2
    assert [box.text() for box in dialog.findChildren(QCheckBox)] == [
        tr("Overlay only (no CSV recording)")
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
