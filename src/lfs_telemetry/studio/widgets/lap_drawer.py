"""A single lap browser shared by a compact dock and an in-window flyout."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QAction, QCursor, QKeyEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings, settings_bool
from .. import theme
from ..i18n import tr
from .captures_dock import CapturesDock

_PINNED = "window/pin_lap_list"
#: The list waits this long after the pointer leaves it. A shorter wait closed
#: it on the way from the button to the list, or on a slip past its edge.
_CLOSE_MS = 900
#: While the pointer stays this near the list or its button, the list stays open.
_REACH_PX = 56


def _pointer() -> QPoint:
    """Where the pointer is on the screen."""
    return QCursor.pos()


class LapDrawer(QFrame):
    """Keep the original table, selection model and indexer alive in both modes."""

    def __init__(self, window: QMainWindow, dock: QDockWidget, browser: CapturesDock) -> None:
        super().__init__(window)
        self.hide()
        self._main = window
        self._dock = dock
        self._browser = browser
        self._pinned = False
        self._keyboard = False
        self.setObjectName("lapDrawer")
        theme.set_style(
            self, "#lapDrawer { background: @panel; border: 1px solid @line; border-radius: 6px; }"
        )
        self._floating = QVBoxLayout(self)
        self._floating.setContentsMargins(5, 5, 5, 5)
        body = QWidget(dock)
        self._fixed = QVBoxLayout(body)
        self._fixed.setContentsMargins(0, 0, 0, 0)
        dock.setWidget(body)
        self.handle = QPushButton(window)
        self.handle.setObjectName("chooseLaps")
        self.handle.setAccessibleName(tr("Choose laps"))
        theme.set_style(
            self.handle,
            """
            QPushButton { color: @hit; background: @active; border: 1px solid @accent;
                          border-radius: 5px; font-weight: 600; padding: 8px 11px; }
            QPushButton:hover { background: @strip; color: @ink; }
            QPushButton:focus { border-color: @accent; }
        """,
        )
        self.handle.clicked.connect(self._click)
        header = QHBoxLayout()
        header.setContentsMargins(6, 2, 6, 0)
        title = QLabel(tr("Captures"), self)
        theme.set_style(title, "font-weight: 600; color: @hit; font-size: 10pt;")
        header.addWidget(title, 1)
        self._pin = QPushButton(tr("Pin"), self)
        self._pin.setToolTip(tr("Keep the list on the left"))
        self._pin.clicked.connect(lambda: self.set_pinned(True))
        header.addWidget(self._pin)
        close = QPushButton("×", self)
        close.setToolTip(tr("Close the lap list (Esc)"))
        close.setAccessibleName(close.toolTip())
        close.clicked.connect(self.dismiss)
        header.addWidget(close)
        self._floating.addLayout(header)
        for button in (self.handle, self._pin, close):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_action = QAction(tr("Choose laps"), window)
        self.open_action.setShortcut(QKeySequence("Ctrl+L"))
        self.open_action.triggered.connect(self.open_search)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(_CLOSE_MS)
        self._hide_timer.timeout.connect(self._leave_if_idle)
        dock.installEventFilter(self)
        dock.toggleViewAction().triggered.connect(self.set_pinned)
        browser.selection_count_changed.connect(self._show_count)
        self._apply_mode(False)

    def restore(self) -> None:
        """Read the preference after Qt restores the saved position of the dock."""
        self._apply_mode(settings_bool(settings().value(_PINNED), False))

    def is_pinned(self) -> bool:
        return self._pinned

    def set_pinned(self, pinned: bool) -> None:
        if self.is_pinned() == pinned:
            return
        self._apply_mode(pinned)
        settings().setValue(_PINNED, pinned)
        if pinned and not self._dock.isFloating():
            self._main.resizeDocks([self._dock], [362], Qt.Orientation.Horizontal)

    def _apply_mode(self, pinned: bool) -> None:
        self.dismiss()
        self._pinned = pinned
        self.handle.setToolTip(
            tr("Find a lap (Ctrl+L)") if pinned else tr("Click to choose laps (Ctrl+L)")
        )
        self._show_count(len(self._browser.selected_paths()))
        if pinned:
            self._fixed.addWidget(self._browser)
            self._dock.show()
        else:
            self._dock.hide()
            self._floating.addWidget(self._browser)
        self._browser.show()

    def _show_count(self, count: int) -> None:
        suffix = "" if self._pinned else "  ▾"
        # A changing count must never move the capture button under the pointer.
        metrics = self.handle.fontMetrics()
        self.handle.setFixedWidth(
            max(
                metrics.horizontalAdvance(tr("Choose laps") + "  ▾"),
                metrics.horizontalAdvance(f"{tr('Laps')}  ·  999  ▾"),
            )
            + 28
        )
        self.handle.setText(
            f"{tr('Laps')}  ·  {count}{suffix}" if count else tr("Choose laps") + suffix
        )

    def _click(self) -> None:
        if self._pinned:
            self.open_search()
        elif self.isVisible():
            self.dismiss()
        else:
            self.reveal()

    def open_search(self) -> None:
        if self._pinned:
            self._dock.raise_()
        self.reveal()
        self._keyboard = not self._pinned
        self._browser.focus_search()

    def reveal(self) -> None:
        self._hide_timer.stop()
        if self._pinned or not self.handle.isVisible() or QApplication.activeModalWidget():
            return
        if QApplication.activePopupWidget() is not None:
            return
        self._place()
        if not self.isVisible():
            self.show()
            app = QApplication.instance()
            if app is not None:
                app.installEventFilter(self)
        self.raise_()

    def dismiss(self) -> None:
        self._hide_timer.stop()
        self._keyboard = False
        if not self.isHidden():
            app = QApplication.instance()
            if app is not None:
                app.removeEventFilter(self)
            self.hide()

    def _place(self) -> None:
        anchor = self.handle.mapTo(self._main, QPoint(0, self.handle.height()))
        centre = self._main.centralWidget()
        top = max(anchor.y() + 3, centre.y() if centre else 0)
        width = min(548, self._main.width() - 8)
        height = min(self._browser.drawer_height() + 32, self._main.height() - top - 28)
        self.setGeometry(4, top, width, height)

    def _within_reach(self) -> bool:
        """Is the pointer near the list, its button or the gap between them?"""
        pos = self._main.mapFromGlobal(_pointer())
        handle = QRect(self.handle.mapTo(self._main, QPoint(0, 0)), self.handle.size())
        near = self.geometry().united(handle)
        return near.adjusted(-_REACH_PX, -_REACH_PX, _REACH_PX, _REACH_PX).contains(pos)

    def _leave_if_idle(self) -> None:
        if not self.isVisible() or self._keyboard or self.underMouse() or self.handle.underMouse():
            return
        if (
            QApplication.activePopupWidget()
            or QApplication.activeModalWidget()
            or QWidget.mouseGrabber()
            or self._within_reach()
        ):
            # Not yet: look again after another wait.
            self._hide_timer.start()
        elif not self._browser.search_in_progress():
            self.dismiss()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if watched is self._dock and kind == QEvent.Type.Close and self._pinned:
            self.set_pinned(False)
        if (
            kind
            not in (
                QEvent.Type.Enter,
                QEvent.Type.Leave,
                QEvent.Type.Resize,
                QEvent.Type.KeyPress,
                QEvent.Type.MouseButtonPress,
            )
            or not self.isVisible()
        ):
            return False
        if watched is self._main and kind == QEvent.Type.Resize:
            self._place()
        elif watched is self or watched is self.handle:
            if kind == QEvent.Type.Enter:
                self._hide_timer.stop()
            elif kind == QEvent.Type.Leave:
                if watched is self:
                    self._keyboard = False
                self._hide_timer.start()
        if kind not in (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress):
            return False
        if QApplication.activePopupWidget() or QApplication.activeModalWidget():
            return False
        if isinstance(event, QKeyEvent) and event.key() == Qt.Key.Key_Escape:
            self.dismiss()
            self.handle.setFocus()
            return True
        if kind == QEvent.Type.MouseButtonPress and isinstance(watched, QWidget):
            if watched is self or self.isAncestorOf(watched):
                self._keyboard = False
            elif watched is not self.handle:
                self.dismiss()
        return False
