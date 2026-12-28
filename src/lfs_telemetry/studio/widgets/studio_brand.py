"""Compact Studio identity next to the menus, independent of the team image."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMenuBar, QWidget

from ...app_paths import data_dir
from ...user_dirs import APP_NAME
from .. import theme
from ._type import display_family

if TYPE_CHECKING:
    from ..main_window import MainWindow


class _Wordmark(QWidget):
    """Leave every menu available when the window or the language changes."""

    def __init__(self, bar: QMenuBar, icon: QIcon) -> None:
        super().__init__(bar)
        self._bar = bar
        self.setAccessibleName(APP_NAME)
        self.setFont(QFont(display_family(), 13, QFont.Weight.DemiBold))
        self._icon: QPixmap = icon.pixmap(72, 72)
        bar.installEventFilter(self)
        self.setFixedHeight(36)
        self._fit()
        theme.on_skin_change(self.update_skin)

    def sizeHint(self) -> QSize:
        return self.size()

    def update_skin(self) -> None:
        self._fit()
        self.update()

    def eventFilter(self, source: QObject, event: QEvent) -> bool:
        if source is self._bar and event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Show,
            QEvent.Type.ActionAdded,
            QEvent.Type.FontChange,
        ):
            self._fit()
        return False

    def _fit(self) -> None:
        bar = self._bar
        width = 60 + self.fontMetrics().horizontalAdvance(APP_NAME)
        menus = sum(bar.fontMetrics().horizontalAdvance(a.text()) + 26 for a in bar.actions())
        # Leave space for the optional right corner and Qt's overflow arrow.
        target = width if bar.width() >= width + menus + 175 else 48
        if target != self.width():
            self.setFixedWidth(target)
            self.updateGeometry()

    def paintEvent(self, event: QPaintEvent) -> None:
        s = theme.current_skin()
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            color = s.menu_ink
            if s.key == "voltage":
                painter.fillRect(self.rect(), QColor(s.trim))
                color = s.hit
            painter.drawPixmap(9, 3, 30, 30, self._icon)
            if self.width() > 48:
                painter.setPen(QColor(color))
                painter.drawText(
                    QRectF(47, 1, self.width() - 47, 34), Qt.AlignmentFlag.AlignVCenter, APP_NAME
                )


def install_brand(bar: QMenuBar) -> None:
    icon = QIcon(str(data_dir() / "branding" / "race-engineer.png"))
    QApplication.setWindowIcon(icon)
    bar.setCornerWidget(_Wordmark(bar, icon), Qt.Corner.TopLeftCorner)


class _TrackBadge(QWidget):
    """Show the study lap's circuit in the analysis workspace."""

    def __init__(self, window: MainWindow) -> None:
        super().__init__(window.menuBar())
        self._bar = window.menuBar()
        self._center = window._center
        self._summary = self._center.pages["summary"]
        self._dot = QWidget(self)
        self._dot.setFixedSize(8, 8)
        self._name = QLabel(self)
        self._name.setTextFormat(Qt.TextFormat.PlainText)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 0, 0)
        layout.setSpacing(7)
        layout.addWidget(self._dot)
        layout.addWidget(self._name)
        self._bar.installEventFilter(self)
        self._center.lap_set.changed.connect(self._sync)
        self._summary.study_changed.connect(self._sync)
        self._center.currentChanged.connect(self._sync)
        theme.on_skin_change(self._apply_skin)
        self._apply_skin()
        self._sync()

    def eventFilter(self, source: QObject, event: QEvent) -> bool:
        if source is self._bar and event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self._fit()
        return False

    def _fit(self) -> None:
        self.setVisible(bool(self._name.text()) and self._bar.width() >= 1050)

    def _sync(self) -> None:
        lap = self._summary.study_lap()
        if lap is None:
            # A page that is out of sight keeps no laps. The badge is about
            # what is loaded, whichever tab is open: the lap Summary would
            # study, the first compared one.
            laps = self._center.lap_set.laps()
            lap = (laps[1] if len(laps) > 1 else laps[0]) if laps else None
        center = self._center
        live = center.currentWidget() in (center.live, center.observer, center.crew_chief)
        code = (lap.track or "") if lap is not None and not live else ""
        self._name.setText(
            self._name.fontMetrics().elidedText(code, Qt.TextElideMode.ElideRight, 130)
        )
        self._fit()

    def _apply_skin(self) -> None:
        s = theme.current_skin()
        color = (
            s.accent
            if s.key in {"classic", "graphite", "blueprint"} or (s.key, False) not in theme.SKINS
            else theme.SKINS[s.key, False].accent
        )
        self._dot.setStyleSheet(f"background:{color};border-radius:4px;")
        self._name.setStyleSheet(f"color:{s.menu_ink};font-weight:600;background:transparent;")


def track_badge(window: MainWindow) -> QWidget:
    return _TrackBadge(window)
