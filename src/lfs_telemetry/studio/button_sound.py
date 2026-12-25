"""Opt-in feedback for mouse clicks in the Studio window and its dialogs."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QDialog,
    QMainWindow,
    QMenu,
    QMenuBar,
    QPushButton,
    QToolButton,
    QWidget,
)

from ..lfs_paths import settings, settings_bool
from . import startup_sound

_KEY = "studio/button_clicks"


def enabled() -> bool:
    return settings_bool(settings().value(_KEY), False)


def set_enabled(window: QWidget, checked: bool) -> None:
    settings().setValue(_KEY, checked)
    listener = window.findChild(_ButtonClicks)
    if listener is not None:
        listener.listen(checked)


def install(window: QMainWindow) -> None:
    """Only the normal Studio launcher opts its window into click feedback."""
    if startup_sound.winsound is None or not isinstance(window, QMainWindow):
        return
    if window.findChild(_ButtonClicks) is None:
        _ButtonClicks(window).listen(enabled())


class _ButtonClicks(QObject):
    def listen(self, checked: bool) -> None:
        app = QApplication.instance()
        if app is None:
            return
        if checked:
            app.installEventFilter(self)
        else:
            app.removeEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            isinstance(event, QMouseEvent)
            and event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease)
            and event.spontaneous()
            and event.button() == Qt.MouseButton.LeftButton
            and isinstance(watched, (QAbstractButton, QMenuBar, QMenu))
            and watched.isEnabled()
            and watched.isVisible()
            and self._owns(watched)
            and _activates(watched, event)
        ):
            startup_sound.play_clip("click.wav")
        return False

    def _owns(self, widget: QWidget) -> bool:
        # A floating overlay is a separate window, even if Studio owns it.
        window = widget.window()
        while isinstance(window, (QMenu, QDialog)):
            owner = window.parentWidget()
            if owner is None:
                return False
            window = owner.window()
        return window is self.parent()


def _activates(widget: QAbstractButton | QMenuBar | QMenu, event: QMouseEvent) -> bool:
    press = event.type() == QEvent.Type.MouseButtonPress
    pos = event.position().toPoint()
    if isinstance(widget, QAbstractButton):
        # Popup buttons open their menu on press and can lose the release.
        if isinstance(widget, (QPushButton, QToolButton)) and widget.menu() is not None:
            return press and widget.rect().contains(pos)
        return not press and widget.isDown() and widget.rect().contains(pos)
    action = widget.actionAt(pos)
    if action is None or action.isSeparator() or not action.isEnabled():
        return False
    return press == (isinstance(widget, QMenuBar) or action.menu() is not None)
