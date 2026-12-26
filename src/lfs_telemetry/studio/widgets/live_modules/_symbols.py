"""The shapes of :mod:`lfs_telemetry.signs` as Qt paths."""

from __future__ import annotations

import re
from functools import cache, lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainterPath, QPainterPathStroker, QTransform

from ....signs import SIGNS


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
