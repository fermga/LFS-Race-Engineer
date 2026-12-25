"""Layer examples drawn by the same painters as the desktop overlay."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..i18n import tr
from ..theme import MAP_ARROW_COLORS, OVERLAY_INK, OVERLAY_TEXT
from .live_modules.track_map import map_marker
from .live_modules.tyre_risk import grip_scale, paint_tyre


class LayerPreview(QWidget):
    """Keep the original proportions and show the effect of background opacity."""

    def __init__(self) -> None:
        super().__init__()
        self._image = QImage()
        self.setMinimumHeight(190)
        self.setAccessibleName(tr("Preview with sample data"))

    def set_image(self, image: QImage) -> None:
        self._image = image
        self.setMinimumHeight(max(184, round(image.deviceIndependentSize().height()) + 26))
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        try:
            p.fillRect(self.rect(), QColor("#24303c"))
            p.setPen(QPen(QColor("#303f4e"), 1))
            for x in range(-self.height(), self.width(), 28):
                p.drawLine(x, self.height(), x + self.height(), 0)
            if self._image.isNull():
                return
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            size = self._image.deviceIndependentSize()
            scale = min(1.0, max(1, self.width() - 12) / size.width())
            area = QRectF(0, 0, size.width() * scale, size.height() * scale)
            area.moveCenter(QRectF(self.rect()).center())
            p.drawImage(area, self._image)
        finally:
            p.end()


def map_legend() -> QWidget:
    """Keep the car colours and pit badge in Studio, off the driving view."""
    legend = QWidget()
    grid = QGridLayout(legend)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setHorizontalSpacing(4)
    # The last row is the podium of a race, which also replaces "Your car".
    pairs = (
        (("own", tr("Your car")), ("pit", tr("Pits")), ("gold", tr("First place"))),
        (("ahead", tr("Ahead")), ("behind", tr("Behind")), ("silver", tr("Second place"))),
        (
            ("lap_ahead", tr("Has lapped you")),
            ("lap_behind", tr("You have lapped")),
            ("bronze", tr("Third place")),
        ),
    )
    for column, pair in enumerate(pairs):
        grid.setColumnStretch(column * 3, 1)
        for row, (key, label) in enumerate(pair):
            icon = QLabel()
            tile = QPixmap(40, 40)
            tile.setDevicePixelRatio(2)
            tile.fill(Qt.GlobalColor.transparent)
            painter = QPainter(tile)
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                if key == "pit":
                    rect = QRectF(3, 3, 14, 14)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(OVERLAY_TEXT)
                    painter.drawRoundedRect(rect, 3, 3)
                    painter.setPen(OVERLAY_INK)
                    painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), "P")
                else:
                    painter.translate(10, 10)
                    painter.scale(9, 9)
                    painter.fillPath(map_marker(True), MAP_ARROW_COLORS[key])
            finally:
                painter.end()
            icon.setPixmap(tile)
            grid.addWidget(icon, row, column * 3 + 1)
            grid.addWidget(QLabel(label), row, column * 3 + 2)
    grid.setColumnStretch(len(pairs) * 3, 1)
    return legend


def _tyre(pct: int | None, *signs: int) -> QLabel:
    """A small tyre of the grip layer, drawn by the same painter."""
    tile = QPixmap(60, 88)
    tile.setDevicePixelRatio(2)
    tile.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tile)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        paint_tyre(painter, QRectF(4, 4, 22, 36), pct, signs)
    finally:
        painter.end()
    icon = QLabel()
    icon.setPixmap(tile)
    return icon


def grip_legend() -> QWidget:
    """The levels of a tyre and the three signs, drawn as on the layer."""
    legend = QWidget()
    layout = QVBoxLayout(legend)
    layout.setContentsMargins(0, 0, 0, 0)
    levels, signs, absent = QHBoxLayout(), QHBoxLayout(), QHBoxLayout()
    names = (tr("Green"), tr("Yellow"), tr("Orange"), tr("Red"), tr("Unloaded tyre or no reading"))
    for (text, pct, color), name in zip(grip_scale(), names, strict=True):
        row = absent if pct is None else levels
        row.addStretch()
        row.addWidget(_tyre(pct))
        value = QLabel(name if pct is None else text)
        if pct is not None:
            value.setStyleSheet(f"color: {color.name()}; font-weight: 600;")
            value.setAccessibleName(f"{name} · {text}")
            value.setToolTip(name)
        row.addWidget(value)
    for index, label in enumerate((tr("Lock-up"), tr("Wheelspin"), tr("Lateral slide"))):
        signs.addStretch()
        signs.addWidget(_tyre(0, index))
        signs.addWidget(QLabel(label))
    for row in (levels, signs, absent):
        row.setSpacing(4)
        row.addStretch()
        layout.addLayout(row)
    return legend
