"""What several layers draw alike.

They are the shapes of :mod:`lfs_telemetry.signs` as Qt paths, and the car.
"""

from __future__ import annotations

import re
from functools import cache, lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QTransform,
)

from ....signs import CAR_ARROW, CAR_SQUARE, SIGNS
from ...theme import OVERLAY_INK
from ._stamp import stamp


@lru_cache(maxsize=64)
def svg_path(data: str) -> QPainterPath:
    """Path data as a path. It is shared by all who ask for it: draw it, do not change it."""
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    for command, numbers in re.findall(r"([MLQCZ])([^MLQCZ]*)", data):
        values = map(float, numbers.split())
        points = [QPointF(x, y) for x, y in zip(values, values, strict=True)]
        if command == "M":
            path.moveTo(*points)
        elif command == "L":
            path.lineTo(*points)
        elif command == "Q":
            path.quadTo(*points)
        elif command == "C":
            path.cubicTo(*points)
        else:
            path.closeSubpath()
    return path


@cache
def _ink(name: str) -> QPainterPath:
    """All that a sign paints, its lines included."""
    sign = SIGNS[name]
    ink = svg_path(sign.solid)
    if sign.lines:
        line = QPainterPathStroker()
        line.setWidth(sign.line)
        line.setCapStyle(Qt.PenCapStyle.RoundCap)
        line.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        ink = ink.united(line.createStroke(svg_path(sign.lines)))
    return ink


def _placed(name: str, path: QPainterPath, box: QRectF) -> QPainterPath:
    """A *path* of a sign, with the sign as large as fits in the middle of *box*."""
    room = QRectF(*SIGNS[name].box)
    k = min(box.width() / room.width(), box.height() / room.height())
    at = box.center() - room.center() * k
    return QTransform.fromTranslate(at.x(), at.y()).scale(k, k).map(path)


def sign_path(name: str, box: QRectF) -> QPainterPath:
    """One of the signs, to be filled with a colour."""
    return _placed(name, _ink(name), box)


def sign_back(name: str, box: QRectF) -> QPainterPath:
    """What is behind that sign: the cloth of a flag."""
    return _placed(name, svg_path(SIGNS[name].back), box)


def paint_sign(p: QPainter, name: str, box: QRectF, colour: QColor, *, edge: float = 0.0) -> None:
    """One of the signs, with a dark edge if it is given a width."""
    room = QRectF(QPointF(), box.size())

    def paint(p: QPainter) -> None:
        sign = sign_path(name, room)
        if edge:
            p.strokePath(sign, QPen(OVERLAY_INK, edge))
        p.fillPath(sign, colour)

    key = ("sign", name, box.width(), box.height(), colour.rgba(), edge)
    stamp(p, box.topLeft(), key, lambda: room.adjusted(-edge, -edge, edge, edge), paint)


@lru_cache(maxsize=32)
def _car_paths(radius: float, edge: float, turned: bool) -> tuple[QPainterPath, QPainterPath]:
    """A car with its dark edge, *edge* wide, and without it."""
    shape = QTransform.fromScale(radius, radius).map(svg_path(CAR_ARROW if turned else CAR_SQUARE))
    line = QPainterPathStroker()
    line.setWidth(2.0 * edge)
    line.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return shape.united(line.createStroke(shape)), shape


def paint_car(
    p: QPainter,
    at: QPointF,
    radius: float,
    heading_deg: float | None,
    colour: QColor,
    *,
    edge: float,
) -> None:
    """A car, alike on every map and instrument: an arrow in its colour of the maps.

    It points where the nose of the car does, in degrees clockwise from the
    top. Without a heading it is a square.
    """
    edged, shape = _car_paths(radius, edge, heading_deg is not None)
    p.save()
    p.translate(at)
    p.rotate(heading_deg or 0.0)
    p.fillPath(edged, OVERLAY_INK)
    p.fillPath(shape, colour)
    p.restore()
