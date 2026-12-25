"""Small signs that take the place of a caption: a fuel pump and the flag at the finish."""

from __future__ import annotations

from functools import cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainterPath, QPainterPathStroker, QTransform

# Both are drawn in a box of this size, and placed in the one asked for.
_WIDTH, _HEIGHT = 20.0, 22.0


def _placed(sign: QPainterPath, box: QRectF) -> QPainterPath:
    """*sign*, as large as fits in the middle of *box*."""
    k = min(box.width() / _WIDTH, box.height() / _HEIGHT)
    corner = box.center() - QPointF(_WIDTH * k / 2.0, _HEIGHT * k / 2.0)
    return QTransform.fromTranslate(corner.x(), corner.y()).scale(k, k).map(sign)


@cache
def _pump() -> QPainterPath:
    body = QPainterPath()
    body.addRoundedRect(QRectF(1.8, 0.8, 11.0, 18.6), 1.7, 1.7)
    foot = QPainterPath()
    foot.addRoundedRect(QRectF(0.3, 18.6, 14.0, 2.7), 0.6, 0.6)
    window = QPainterPath()
    window.addRoundedRect(QRectF(3.9, 3.0, 6.8, 5.6), 0.5, 0.5)
    hose = QPainterPath(QPointF(12.6, 10.6))
    hose.quadTo(QPointF(15.2, 10.6), QPointF(15.2, 13.0))
    hose.lineTo(15.2, 15.6)
    hose.cubicTo(QPointF(15.2, 18.0), QPointF(18.8, 18.0), QPointF(18.8, 15.6))
    hose.lineTo(18.8, 7.0)
    hose.lineTo(15.0, 2.6)
    line = QPainterPathStroker()
    line.setWidth(1.6)
    line.setCapStyle(Qt.PenCapStyle.RoundCap)
    line.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return body.united(foot).united(line.createStroke(hose)).subtracted(window)


@cache
def _flag() -> tuple[QPainterPath, QPainterPath]:
    """The pole with the light squares, and the cloth behind them."""
    columns, rows, side = 4, 3, 4.2
    light = QPainterPath()
    light.addRoundedRect(QRectF(0.6, 0.6, 1.9, 20.8), 0.9, 0.9)
    for column in range(columns):
        for row in range(column % 2, rows, 2):
            light.addRect(QRectF(2.5 + column * side, 1.4 + row * side, side, side))
    cloth = QPainterPath()
    cloth.addRect(QRectF(2.5, 1.4, columns * side, rows * side))
    return light, cloth


def fuel_pump(box: QRectF) -> QPainterPath:
    """A fuel pump with its hose, as on the dashboard of a car."""
    return _placed(_pump(), box)


def finish_flag(box: QRectF) -> tuple[QPainterPath, QPainterPath]:
    """The chequered flag: (pole and light squares, the whole cloth)."""
    light, cloth = _flag()
    return _placed(light, box), _placed(cloth, box)
