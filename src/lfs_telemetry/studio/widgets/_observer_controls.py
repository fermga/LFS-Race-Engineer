"""Readable, keyboard-accessible choices for Studio's Observer setup."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QLabel,
    QRadioButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import theme

_INSET = 8
_INDICATOR = 18
_TEXT_LEFT = _INSET + _INDICATOR + 9
_FLAGS = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


class ObserverCheckBox(QCheckBox):
    """A real checkbox with a wrapping label and a full row hit target."""

    def __init__(self, text: str = "", parent: QWidget | None = None, *, primary: bool = False):
        super().__init__(text, parent)
        self._primary = primary
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.setMinimumHeight(36 if primary else 32)
        font = self.font()
        font.setWeight(font.Weight.DemiBold)
        self.setFont(font)
        theme.on_skin_change(self._redraw)

    def _redraw(self) -> None:
        self.updateGeometry()
        self.update()

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def heightForWidth(self, width: int) -> int:
        rect = QRect(0, 0, max(1, width - _TEXT_LEFT - _INSET), 4096)
        height = self.fontMetrics().boundingRect(rect, int(_FLAGS), self.text()).height()
        return max(self.minimumHeight(), height + 12)

    def sizeHint(self) -> QSize:
        width = self.fontMetrics().horizontalAdvance(self.text()) + _TEXT_LEFT + _INSET + 3
        return QSize(width, self.heightForWidth(width))

    def minimumSizeHint(self) -> QSize:
        return QSize(min(128, self.sizeHint().width()), self.minimumHeight())

    def paintEvent(self, event: QPaintEvent) -> None:
        s = theme.current_skin()
        enabled, selected = self.isEnabled(), self.isChecked()
        hover = enabled and (self.underMouse() or self.isDown())
        focus = self.hasFocus() and enabled
        strong = self._primary and enabled
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            edge = s.accent if hover or strong or focus else s.line
            fill = s.active if strong else s.strip if selected or hover else s.panel
            painter.setBrush(QColor(fill))
            painter.setPen(QPen(QColor(s.ink if focus else edge), 2 if focus else 1))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 5, 5)
            y = (self.height() - _INDICATOR) // 2
            box = QRectF(_INSET, y, _INDICATOR, _INDICATOR)
            stroke = s.hit if strong else s.accent if enabled and selected else s.soft
            pen = QPen(QColor(stroke), 1.8)
            if not enabled and not selected:
                pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(QColor(stroke if selected else s.paper if not strong else fill))
            painter.drawRoundedRect(box, 3, 3)
            if selected:
                tick = s.active if strong else s.panel
                painter.setPen(
                    QPen(QColor(tick), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                )
                painter.drawLine(QPointF(_INSET + 4, y + 9), QPointF(_INSET + 8, y + 13))
                painter.drawLine(QPointF(_INSET + 8, y + 13), QPointF(_INSET + 15, y + 5))
            painter.setPen(QColor(s.hit if strong else s.ink if enabled else s.soft))
            painter.drawText(
                self.rect().adjusted(_TEXT_LEFT, 0, -_INSET, 0), int(_FLAGS), self.text()
            )


class _ModeRadio(QRadioButton):
    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)


class ModeCard(QFrame):
    """Keep radio group navigation while making the entire card clickable."""

    def __init__(self, title: str, description: str):
        super().__init__()
        self.setObjectName("observerMode")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        column = QVBoxLayout(self)
        column.setContentsMargins(12, 9, 12, 10)
        column.setSpacing(4)
        radio = self.radio = _ModeRadio(title)
        radio.setAccessibleDescription(description)
        column.addWidget(radio)
        self.detail = QLabel(description)
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.detail.setWordWrap(True)
        self.detail.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        column.addWidget(self.detail)
        self.requirement = QLabel()
        self.requirement.setTextFormat(Qt.TextFormat.PlainText)
        self.requirement.setWordWrap(True)
        self.requirement.hide()
        self.requirement.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        column.addWidget(self.requirement)
        column.addStretch()
        self._pressed = False
        radio.installEventFilter(self)
        radio.toggled.connect(self._sync)
        theme.on_skin_change(self._sync)
        self._sync()

    def set_requirement(self, text: str) -> None:
        if self.requirement.text() == text:
            return
        self.requirement.setText(text)
        self.requirement.setVisible(bool(text))
        self.radio.setAccessibleDescription(" ".join(filter(None, (self.detail.text(), text))))

    def eventFilter(self, source, event: QEvent) -> bool:
        if source is self.radio and event.type() == QEvent.Type.EnabledChange:
            self._sync()
        return False

    def _sync(self) -> None:
        s = theme.current_skin()
        selected, enabled = self.radio.isChecked(), self.radio.isEnabled()
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        border = s.accent if selected else s.line
        fill = s.strip if selected else s.panel
        ink = s.accent if selected else s.ink if enabled else s.soft
        self.setStyleSheet(
            f"QFrame#observerMode {{background:{fill};border:2px solid {border};border-radius:7px;}}"
            f"QFrame#observerMode:hover {{border-color:{s.accent if enabled else border};}}"
            f"QRadioButton {{font-size:15px;font-weight:600;spacing:9px;color:{ink};padding:2px;}}"
            f"QRadioButton:focus {{background:{s.panel};text-decoration:underline;}}"
            f"QRadioButton::indicator {{width:16px;height:16px;border:2px solid {s.soft};"
            f"border-radius:10px;background:{s.paper};}}"
            f"QRadioButton::indicator:checked {{background:{s.accent};border:3px solid {s.paper};"
            "width:14px;height:14px;}"
        )
        self.detail.setStyleSheet(f"color:{s.soft};")
        self.requirement.setStyleSheet(f"color:{s.warn};font-weight:600;")

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.radio.isEnabled():
            self._pressed = True
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._pressed:
            self._pressed = False
            if self.radio.isEnabled() and self.rect().contains(event.position().toPoint()):
                self.radio.setFocus(Qt.FocusReason.MouseFocusReason)
                self.radio.click()
            event.accept()
        else:
            super().mouseReleaseEvent(event)
