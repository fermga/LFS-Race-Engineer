"""Short, non-modal Studio opening animation."""

from __future__ import annotations

from math import cos, pi

from PySide6.QtCore import QRectF, Qt, QVariantAnimation
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QWidget

from ..user_dirs import APP_NAME
from . import startup_sound
from .widgets._type import display_family

_STRIPES = ("#51b8ff", "#84d9ff", "#dcf4ff")


class StartupSplash(QWidget):
    """Keep the brand visible during setup, then sweep light across the three stripes."""

    def __init__(self) -> None:
        # Windows raises the main window over a splash it does not own as soon
        # as that window activates. Stay on top for the two seconds of the run.
        super().__init__(
            None,
            Qt.WindowType.SplashScreen
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setFixedSize(500, 164)
        self.move(self.screen().availableGeometry().center() - self.rect().center())

        font = QFont(display_family())
        font.setPixelSize(36)
        font.setWeight(QFont.Weight.DemiBold)
        self._title = QPainterPath()
        self._title.addText(0, 0, font, APP_NAME)
        self._playing = False
        self._animation = QVariantAnimation(self)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setDuration(1960)
        self._animation.valueChanged.connect(self.update)
        self._animation.finished.connect(self.close)

    def reveal(self, window: QWidget) -> None:
        """Animate over the ready window without delaying startup or taking focus."""
        if self.isVisible():
            self.windowHandle().setTransientParent(window.windowHandle())
            if self.screen() != window.screen():
                self.move(window.screen().availableGeometry().center() - self.rect().center())
            self.raise_()
            self._animation.start()
            self._playing = startup_sound.play()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self._animation.stop()
        if self._playing:
            startup_sound.stop()
        self.close()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = float(self._animation.currentValue())
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setOpacity(min(1.0, (1.0 - t) * 5))
            panel = QPainterPath()
            panel.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 18, 18)
            background = QLinearGradient(0, 0, self.width(), self.height())
            background.setColorAt(0, QColor("#102a42"))
            background.setColorAt(1, QColor("#091523"))
            painter.fillPath(panel, background)
            painter.setClipPath(panel)
            painter.save()
            painter.shear(-0.325, 0)
            for i in range(3):
                painter.fillRect(
                    QRectF(423 + 38 * i, 0, 27, self.height()), QColor(148, 212, 255, 9)
                )
            painter.restore()
            painter.strokePath(panel, QPen(QColor("#39607e"), 2))

            bounds = self._title.boundingRect()
            scale = min(1.0, 322 / max(1.0, bounds.width()))
            painter.translate((self.width() - 106 - bounds.width() * scale) / 2, 80)
            painter.save()
            painter.translate(106, 0)
            painter.scale(scale, scale)
            painter.translate(-bounds.left(), -bounds.center().y())
            painter.fillPath(self._title, QColor("#f0f8ff"))
            painter.restore()

            painter.translate(10, 0)
            painter.shear(-0.325, 0)
            for i, color in enumerate(_STRIPES):
                phase = (t - 0.13 * i) / 0.30
                pulse = 0.5 - 0.5 * cos(2 * pi * phase) if 0 < phase < 1 else 0.0
                stripe = QRectF(23 * i, -30 - 5 * pulse, 16, 60 + 5 * pulse)
                painter.fillRect(stripe, QColor(color))
                painter.fillRect(stripe, QColor(255, 255, 255, round(185 * pulse)))
