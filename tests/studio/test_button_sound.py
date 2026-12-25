"""Only mouse clicks inside the launched Studio window should play a sound."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QMainWindow, QMenu, QPushButton, QToolButton, QWidget

from lfs_telemetry.studio import button_sound, startup_sound
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets.personalization import PersonalizationMenu
from tests.studio._workbook_fixtures import dispose

_LEFT = Qt.MouseButton.LeftButton


@pytest.fixture
def studio(monkeypatch):
    backend = SimpleNamespace(
        SND_FILENAME=1, SND_ASYNC=2, SND_NODEFAULT=4, SND_NOSTOP=8, PlaySound=Mock()
    )
    monkeypatch.setattr(startup_sound, "winsound", backend)
    app = create_app([])
    window = QMainWindow()
    button = QPushButton("Test")
    window.setCentralWidget(button)
    window.show()
    app.processEvents()
    try:
        yield window, button, backend.PlaySound
    finally:
        dispose(window)


def _click_option(window):
    menu = PersonalizationMenu(window.menuBar())
    window.menuBar().addMenu(menu)
    return next(action for action in menu.actions() if action.text() == tr("Button clicks"))


def test_clicks_default_to_off_and_toggle_independently(studio):
    window, button, sound = studio
    option = _click_option(window)
    button_sound.install(window)
    assert option.isCheckable() and not option.isChecked()
    QTest.mouseClick(button, _LEFT)
    sound.assert_not_called()

    startup_sound.set_enabled(False)
    option.trigger()
    button_sound.install(window)
    assert button_sound.enabled() and not startup_sound.enabled()
    QTest.mouseClick(button, _LEFT)
    sound.assert_called_once()
    path, flags = sound.call_args.args
    assert Path(path).name == "click.wav"
    assert flags == 15
    option.trigger()
    QTest.mouseClick(button, _LEFT)
    assert sound.call_count == 1


def test_saved_preference_only_applies_in_the_launcher(studio):
    window, button, sound = studio
    button_sound.set_enabled(window, True)
    assert _click_option(window).isChecked()
    QTest.mouseClick(button, _LEFT)
    sound.assert_not_called()
    button_sound.install(window)
    QTest.mouseClick(button, _LEFT)
    sound.assert_called_once()


def test_only_real_button_clicks_play(studio):
    window, button, sound = studio
    button_sound.install(window)
    button_sound.set_enabled(window, True)
    button.setCheckable(True)
    button.setChecked(True)
    button.click()
    for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        pos = QPointF(button.rect().center())
        event = QMouseEvent(kind, pos, pos, _LEFT, _LEFT, Qt.KeyboardModifier.NoModifier)
        QCoreApplication.sendEvent(button, event)
    QTest.mouseMove(button)
    QTest.mouseClick(button, Qt.MouseButton.RightButton)
    QTest.mousePress(button, _LEFT)
    QTest.mouseRelease(button, _LEFT, pos=QPoint(-10, -10))
    button.setEnabled(False)
    QTest.mouseClick(button, _LEFT)
    sound.assert_not_called()


def test_dialog_and_toolbar_but_not_floating_overlays(studio):
    window, _, sound = studio
    button_sound.install(window)
    button_sound.set_enabled(window, True)
    dialog = QDialog(window)
    accept = QPushButton("OK", dialog)
    dialog.show()
    QTest.mouseClick(accept, _LEFT)
    dialog.close()
    tool = QToolButton(window)
    tool.show()
    QTest.mouseClick(tool, _LEFT)
    overlay = QWidget(window, Qt.WindowType.Tool)
    outside = QPushButton("Outside", overlay)
    overlay.show()
    QTest.mouseClick(outside, _LEFT)
    assert sound.call_count == 2


def test_menu_bar_and_menu_play_once_per_click(studio):
    window, _, sound = studio
    button_sound.install(window)
    button_sound.set_enabled(window, True)
    bar = window.menuBar()
    menu = QMenu("Menu", bar)
    item = menu.addAction("Item")
    item.setCheckable(True)
    top = bar.addMenu(menu)
    bar.show()
    item.trigger()
    sound.assert_not_called()
    QTest.mouseClick(bar, _LEFT, pos=bar.actionGeometry(top).center())
    sound.assert_called_once()
    QTest.mouseClick(menu, _LEFT, pos=menu.actionGeometry(item).center())
    assert not item.isChecked()
    assert sound.call_count == 2


@pytest.mark.parametrize("reason", ["missing", "busy", "unsupported"])
def test_audio_failure_never_blocks_buttons(studio, reason, monkeypatch):
    window, button, sound = studio
    button.setCheckable(True)
    if reason == "unsupported":
        monkeypatch.setattr(startup_sound, "winsound", None)
    else:
        sound.side_effect = OSError() if reason == "missing" else RuntimeError()
    button_sound.install(window)
    button_sound.set_enabled(window, True)
    QTest.mouseClick(button, _LEFT)
    assert button.isChecked()
    assert sound.call_count == int(reason != "unsupported")
