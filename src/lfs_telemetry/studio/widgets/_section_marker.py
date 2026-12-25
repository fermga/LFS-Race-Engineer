"""Small decorative rules for the Studio analysis headings."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPolygonF, QTransform
from PySide6.QtWidgets import QWidget

from .. import theme


class SectionMarker(QWidget):
    def __init__(self, number: int, parent: QWidget) -> None:
        super().__init__(parent)
        self._number = number
        self.setFixedHeight(15)
        self._apply_skin()
        theme.on_skin_change(self._apply_skin)

    def _apply_skin(self) -> None:
        key = theme.current_skin().key
        self.setVisible(key not in {"classic", "graphite"})
        widths = {"blueprint": 26, "engineer": 17, "aurora": 7, "lfs": 23}
        self.setFixedWidth(widths.get(key, 5))
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        skin = theme.current_skin()
        with QPainter(self) as painter:
            if skin.key == "blueprint":
                painter.setPen(QColor(skin.accent))
                painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"{self._number:02}")
            elif skin.key == "engineer":
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(Qt.PenStyle.NoPen)
                for i, color in enumerate((skin.accent, skin.trim, skin.ink)):
                    x = i * 4.5
                    painter.setBrush(QColor(color))
                    painter.drawPolygon(
                        QPolygonF(
                            [
                                QPointF(x, 15),
                                QPointF(x + 3, 15),
                                QPointF(x + 8, 0),
                                QPointF(x + 5, 0),
                            ]
                        )
                    )
            elif skin.key == "lfs":  # A chequered flag, leaning forward.
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(skin.ink))
                painter.setTransform(QTransform(1, 0, -0.5, 1, 7.5, 0))
                for row, columns in enumerate(((0, 2), (1, 3), (0, 2))):
                    for column in columns:
                        painter.drawRect(QRectF(column * 3.75, row * 5, 3.75, 5))
            else:
                painter.fillRect(self.rect(), QColor(skin.trim))
                if skin.key == "cesav":
                    painter.fillRect(0, 10, self.width(), 5, QColor("#ffb719"))
                if skin.key in {"neon", "aurora"}:
                    painter.fillRect(0, 0, 3, self.height(), QColor(skin.accent))
