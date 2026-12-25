"""Aim each mirrored layer independently of the desktop window."""

from __future__ import annotations

import math
from dataclasses import replace

from PySide6.QtCore import QPointF, QRectF, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .. import theme
from ..i18n import tr
from ..vr.placement import (
    DISTANCE_RANGE,
    HORIZONTAL_RANGE,
    VERTICAL_RANGE,
    WIDTH_RANGE,
    Placement,
    load_placement,
    save_placement,
)


class _DirectionPad(QWidget):
    """Angular diagram. The marker illustrates the panel's apparent width."""

    aimed = Signal(int, int)

    def __init__(self, value: Placement) -> None:
        super().__init__()
        self.value = value
        self.setFixedHeight(124)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def _area(self) -> QRectF:
        return QRectF(self.rect()).adjusted(13, 12, -13, -12)

    def paintEvent(self, event: QPaintEvent) -> None:
        area = self._area()
        centre = area.center()
        sx = area.width() / (2 * HORIZONTAL_RANGE[1])
        sy = area.height() / (2 * VERTICAL_RANGE[1])
        value = self.value
        marker = centre + QPointF(sx * value.horizontal_deg, -sy * value.vertical_deg)
        angle = 2 * math.degrees(math.atan2(value.width_m / 2, value.distance_m))
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(QColor("#101923"))
            painter.setPen(QColor("#34485b"))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 6, 6)
            for i in range(-2, 3):
                painter.setPen(QColor("#55728c" if i == 0 else "#233443"))
                x = centre.x() + i * 30 * sx
                y = centre.y() + i * 25 * sy
                painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
                painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            painter.setPen(QPen(QColor("#86a4be"), 1.5))
            painter.drawEllipse(centre, 4, 4)
            box = QRectF(0, 0, max(20, sx * angle), 17)
            box.moveCenter(marker)
            painter.setBrush(QColor("#214f70"))
            painter.setPen(QPen(QColor("#66c5ff"), 1.5))
            painter.drawRoundedRect(box, 4, 4)
            painter.setBrush(QColor("#e4f6ff"))
            painter.drawEllipse(marker, 3, 3)

    def _aim(self, pos: QPointF) -> None:
        area = self._area()
        offset = pos - area.center()
        x = max(-1.0, min(1.0, 2 * offset.x() / area.width()))
        y = max(-1.0, min(1.0, -2 * offset.y() / area.height()))
        self.aimed.emit(round(x * HORIZONTAL_RANGE[1]), round(y * VERTICAL_RANGE[1]))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._aim(event.position())

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._aim(event.position())


class VrPlacementPanel(QWidget):
    """Persist relative panel geometry, never a room origin from a past session."""

    pose_changed = Signal(str)
    anchor_requested = Signal()

    def __init__(self, layers: list[tuple[str, str]], parent: QWidget) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._remaining = 0
        self.anchor = QPushButton()
        self.anchor.clicked.connect(self._toggle_anchor)
        self.status = QLabel()
        self.status.setWordWrap(True)
        theme.set_style(self.status, "color: @soft;")
        self._message = ""
        self.set_mirroring(False)
        reference = QHBoxLayout()
        reference.addWidget(self.anchor)
        reference.addWidget(self.status, 1)
        layout.addLayout(reference)

        self.layer = QComboBox()
        self.layer.setAccessibleName(tr("VR layer"))
        for mid, label in layers:
            self.layer.addItem(label, mid)
        self.reset = QPushButton(tr("Reset layer"))
        self.reset.clicked.connect(self._reset)
        layout.addWidget(self.layer)
        self.pad = _DirectionPad(load_placement(self.layer.currentData()))
        self.pad.aimed.connect(self._aim)
        layout.addWidget(self.pad)
        hint = QLabel(
            tr(
                "Drag the marker to position the layer. Distance runs from the eyes to the panel centre. "
                "Only visible layers appear in the headset. Alerts appear when triggered."
            )
        )
        hint.setWordWrap(True)
        theme.set_style(hint, "color: @soft;")
        layout.addWidget(hint)
        self.fields: dict[str, QSpinBox] = {}
        self._sliders: dict[str, QSlider] = {}
        grid = QGridLayout()
        for row, (field, text, bounds) in enumerate(
            (
                ("distance_m", tr("Distance"), DISTANCE_RANGE),
                ("horizontal_deg", tr("Horizontal"), HORIZONTAL_RANGE),
                ("vertical_deg", tr("Vertical"), VERTICAL_RANGE),
                ("width_m", tr("Width"), WIDTH_RANGE),
            )
        ):
            slider = QSlider(Qt.Orientation.Horizontal)
            spin = QSpinBox()
            spin.setKeyboardTracking(False)
            spin.setSuffix(" cm" if field.endswith("_m") else "°")
            scale = self._scale(field)
            for widget in (slider, spin):
                widget.setRange(round(bounds[0] * scale), round(bounds[1] * scale))
                widget.setAccessibleName(text)
            slider.valueChanged.connect(spin.setValue)
            spin.valueChanged.connect(lambda value, key=field: self._edit(key, value))
            self.fields[field] = spin
            self._sliders[field] = slider
            grid.addWidget(QLabel(text), row, 0)
            grid.addWidget(slider, row, 1)
            grid.addWidget(spin, row, 2)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        layout.addWidget(self.reset, 0, Qt.AlignmentFlag.AlignRight)
        self.layer.currentIndexChanged.connect(self._load)
        self._load()

    @staticmethod
    def _scale(field: str) -> int:
        return 100 if field.endswith("_m") else 1

    def select_layer(self, mid: str) -> None:
        self.layer.setCurrentIndex(self.layer.findData(mid))

    def _load(self) -> None:
        self._display(load_placement(self.layer.currentData()))

    def _display(self, placement: Placement) -> None:
        self.pad.value = placement
        self.pad.update()
        for name, spin in self.fields.items():
            value = round(getattr(placement, name) * self._scale(name))
            slider = self._sliders[name]
            with QSignalBlocker(spin), QSignalBlocker(slider):
                spin.setValue(value)
                slider.setValue(value)

    def _edit(self, field: str, value: int) -> None:
        # Preserve sub-degree precision on the other axes of the default layout.
        self._save(replace(self.pad.value, **{field: value / self._scale(field)}))

    def _aim(self, horizontal: int, vertical: int) -> None:
        self._save(replace(self.pad.value, horizontal_deg=horizontal, vertical_deg=vertical))

    def _reset(self) -> None:
        self._save(None)

    def _save(self, placement: Placement | None) -> None:
        mid = self.layer.currentData()
        save_placement(mid, placement)
        self._display(placement or load_placement(mid))
        self.pose_changed.emit(mid)

    def set_mirroring(self, active: bool) -> None:
        self.anchor.setEnabled(active)
        self._message = (
            tr("Look straight ahead to fix all layers to your driving position.")
            if active
            else tr("Enable mirroring to set the seat position.")
        )
        self._cancel()

    def _toggle_anchor(self) -> None:
        if self._timer.isActive():
            self._cancel()
            return
        self.status.setText(tr("Sit in your driving position and look straight ahead."))
        self._remaining = 3
        self.anchor.setText(tr("Cancel · {n} s").format(n=self._remaining))
        self._timer.start()

    def _tick(self) -> None:
        if not self._timer.isActive():
            return
        self._remaining -= 1
        if self._remaining:
            self.anchor.setText(tr("Cancel · {n} s").format(n=self._remaining))
            return
        self._cancel()
        self.anchor_requested.emit()

    def _cancel(self) -> None:
        self._timer.stop()
        self.anchor.setText(tr("Anchor here (3 s)"))
        self.status.setText(self._message)

    def anchor_result(self, ok: bool) -> None:
        self._message = (
            tr("Seat fixed until mirroring is turned off.")
            if ok
            else tr("Headset tracking unavailable. Previous position kept.")
        )
        self.status.setText(self._message)
