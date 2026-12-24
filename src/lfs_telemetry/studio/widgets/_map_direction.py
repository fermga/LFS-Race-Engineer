"""Screen-space race direction shared by the Analysis and overlay maps."""

from __future__ import annotations

from PySide6.QtCore import QLineF, QPointF, QRectF
from PySide6.QtGui import QPainterPath


def direction_arrow(finish: QLineF, area: QRectF, unit: float = 1.0) -> QPainterPath:
    """Draw beside the stripe, oriented from the driver's left edge to right.

    Screen Y increases downwards. Rotating the cross-road vector a quarter
    turn towards screen north gives the direction of travel, also in reverse.
    Prefer the outside of the track and swap sides if the arrow would clip.
    """
    path = QPainterPath()
    if finish.isNull() or area.isEmpty():
        return path
    across = (finish.p2() - finish.p1()) / finish.length()
    forward = QPointF(across.y(), -across.x())
    size = max(6.0, 9.0 * unit)
    outer = 1 if QPointF.dotProduct(finish.center() - area.center(), across) >= 0 else -1
    for sign in (outer, -outer):
        middle = finish.center() + across * (sign * (finish.length() / 2 + size))
        tip = middle + forward * size
        shoulders = tip - forward * (size * 0.6)
        wing = across * (size * 0.5)
        path.moveTo(middle - forward * size)
        path.lineTo(tip)
        path.moveTo(shoulders - wing)
        path.lineTo(tip)
        path.lineTo(shoulders + wing)
        if area.contains(path.boundingRect().adjusted(-2, -2, 2, 2)):
            break
        path.clear()
    return path
