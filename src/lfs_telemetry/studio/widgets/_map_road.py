"""Road surface shared by the Analysis and live overlay maps."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from PySide6.QtCore import QLineF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF

from ...telemetry.map_style import MAP_PIT_WIDTH_M, MAP_RGBA


def pit_lane_path(lanes: Iterable[Iterable[Sequence[float]]]) -> QPainterPath:
    """Keep the PTH pit paths open and independent of each other and the lap."""
    path = QPainterPath()
    for lane in lanes:
        for i, (x, y) in enumerate(lane):
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
    return path


def pit_lane_pen(px_per_m: float = 1.0, *, guide: bool = False) -> QPen:
    """Keep the centre visible at full circuit scale, the width in world metres."""
    color = QColor(*MAP_RGBA["pitGuide" if guide else "pitLane"])
    pen = QPen(color, 2.0 if guide else MAP_PIT_WIDTH_M * px_per_m)
    pen.setCosmetic(guide)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def with_pit_bounds(bounds: QRectF, pits: QPainterPath) -> QRectF:
    """Fit the full width of a pit path, including its round end caps."""
    if pits.isEmpty():
        return bounds
    r = MAP_PIT_WIDTH_M / 2
    return bounds.united(pits.boundingRect().adjusted(-r, -r, r, r))


def road_path(sections: Sequence[QLineF], *, closed: bool) -> QPainterPath:
    """Keep the infield empty and both levels of a crossing paved.

    Walk the left edge forward and the right edge backward, matching the
    Observer canvas. Overlapping strips then add under the nonzero rule.
    """
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    left = [line.p1() for line in sections]
    right = [line.p2() for line in reversed(sections)]
    if closed:
        path.addPolygon(QPolygonF(left))
        path.closeSubpath()
        path.addPolygon(QPolygonF(right))
    else:
        path.addPolygon(QPolygonF(left + right))
    path.closeSubpath()
    return path
