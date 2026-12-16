"""Top-down proximity radar with side warnings."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPen,
    QPolygonF,
)

from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
    proximity_color,
)

# ---------------------------------------------------------------------------
# Side warning geometry (physical values, independent of the colour rings)
# ---------------------------------------------------------------------------
#
# The snapshot gives every other car as the offset of its centre from the
# centre of the observed car, in the observed car's frame (x to the right,
# y forward, metres). LFS cars are 3.1 to 4.7 m long and 1.5 to 2.0 m wide.

#: Two cars overlap nose to tail while their centres are closer than about
#: one car length along the track: only then is there a car *alongside*.
ALONGSIDE_LONG_M = 4.5
#: Sideways, a car alongside sits between half a car width (closer than
#: that it is the car in front or behind, in the same line) and one lane
#: away (beyond that there is room for another car between the two).
ALONGSIDE_LAT_MIN_M = 1.0
ALONGSIDE_LAT_MAX_M = 4.5


def side_warnings(cars: Iterable[Mapping[str, Any]]) -> tuple[bool, bool]:
    """``(left, right)``: is there a car alongside on that side?

    Depends only on where the cars are, never on the colour thresholds
    the user picks for the rings.
    """
    left = right = False
    for car in cars:
        if not isinstance(car, Mapping) or car.get("view"):
            continue
        try:
            x = float(car.get("x", 0.0))
            y = float(car.get("y", 0.0))
        except (TypeError, ValueError):
            continue
        if abs(y) > ALONGSIDE_LONG_M:
            continue
        if not ALONGSIDE_LAT_MIN_M <= abs(x) <= ALONGSIDE_LAT_MAX_M:
            continue
        if x < 0:
            left = True
        else:
            right = True
    return (left, right)


# Outline of a dot: the car just ahead / just behind in the classification.
_OUTLINE_NONE = 0
_OUTLINE_AHEAD = 1
_OUTLINE_BEHIND = 2

_RadarDot = tuple[float, float, float, int]  # x m, y m, distance m, outline
_RadarView = tuple[tuple[_RadarDot, ...], bool, bool, float | None, float | None]


class RadarWindow(_LiveModuleWindow):
    """Top-down proximity radar (helicorsa visual + D&M detection)."""

    MODULE_ID = "radar"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        radar_scale_m: float = 30.0,
        red_m: float = 2.0,
        yellow_m: float = 5.0,
        white_m: float = 12.0,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(220, 220),
            title="LFS Live - radar",
            opacity=opacity,
        )
        self._radar_scale_m = float(radar_scale_m)
        self._red_m = float(red_m)
        self._yellow_m = float(yellow_m)
        self._white_m = float(white_m)

    def set_radar_scale(self, meters: float) -> None:
        self._radar_scale_m = max(5.0, float(meters))
        self._invalidate()

    def set_thresholds(
        self,
        *,
        red_m: float,
        yellow_m: float,
        white_m: float,
    ) -> None:
        self._red_m = float(red_m)
        self._yellow_m = float(yellow_m)
        self._white_m = float(white_m)
        self._invalidate()

    def _build_view(self) -> _RadarView:
        """(dots in range, warn left, warn right, rim ahead, rim behind).

        The two rim distances are the track gaps to the cars ahead and
        behind in the classification; they are only shown while no car
        is inside the radar range.
        """
        cars_raw = self._snap.get("cars")
        cars = [c for c in (cars_raw if isinstance(cars_raw, list) else []) if isinstance(c, dict)]
        traffic = self._snap.get("traffic") or {}
        ahead_plid = traffic.get("ahead_plid")
        behind_plid = traffic.get("behind_plid")
        # Positions are kept to half a pixel of the window as it is now.
        step = self._pixel_step(self._radar_scale_m)

        def snap_to_pixel(metres: float) -> float:
            return round(round(metres / step) * step, 3)

        dots: list[_RadarDot] = []
        for car in cars:
            if car.get("view"):
                continue
            d = float(car.get("d", 0.0))
            if d <= 0 or d > self._radar_scale_m:
                continue
            plid = car.get("plid")
            if plid is not None and plid == ahead_plid:
                outline = _OUTLINE_AHEAD
            elif plid is not None and plid == behind_plid:
                outline = _OUTLINE_BEHIND
            else:
                outline = _OUTLINE_NONE
            dots.append(
                (
                    snap_to_pixel(float(car.get("x", 0.0))),
                    snap_to_pixel(float(car.get("y", 0.0))),
                    snap_to_pixel(d),
                    outline,
                )
            )
        warn_left, warn_right = side_warnings(cars)
        rim_ahead: float | None = None
        rim_behind: float | None = None
        if not dots:
            ahead_d = traffic.get("ahead_gap_m")
            behind_d = traffic.get("behind_gap_m")
            if ahead_d is not None and ahead_d > 0:
                rim_ahead = snap_to_pixel(float(ahead_d))
            if behind_d is not None and behind_d > 0:
                rim_behind = snap_to_pixel(float(behind_d))
        return (tuple(dots), warn_left, warn_right, rim_ahead, rim_behind)

    def _proximity(self, distance_m: float) -> QColor:
        return proximity_color(
            distance_m,
            red_m=self._red_m,
            yellow_m=self._yellow_m,
            white_m=self._white_m,
        )

    def _paint_content(self, p: QPainter, view: _RadarView) -> None:
        dots, warn_left, warn_right, rim_ahead, rim_behind = view
        m = 10
        side = min(self.width(), self.height()) - 2 * m
        rect = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        cx, cy = rect.center().x(), rect.center().y()
        scale_px = (rect.width() / 2.0 - 8.0) / self._radar_scale_m
        p.setPen(QPen(QColor(80, 80, 90), 1))
        p.setBrush(QColor(28, 28, 34, 220))
        p.drawEllipse(rect)
        p.setPen(QPen(QColor(70, 70, 80), 1, Qt.PenStyle.DashLine))
        p.drawLine(int(cx), int(rect.top() + 8), int(cx), int(rect.bottom() - 8))
        p.drawLine(int(rect.left() + 8), int(cy), int(rect.right() - 8), int(cy))
        for radius_m, col in (
            (self._red_m, QColor(255, 60, 60, 180)),
            (self._yellow_m, QColor(255, 220, 60, 160)),
            (self._white_m, QColor(220, 220, 220, 140)),
        ):
            r = radius_m * scale_px
            if r <= 1:
                continue
            p.setPen(QPen(col, 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(rect.center(), r, r)
        p.setBrush(QColor(120, 200, 255))
        p.setPen(QPen(QColor(40, 40, 50), 1))
        size = 7
        triangle = QPolygonF(
            [
                QPointF(cx, cy - size),
                QPointF(cx - size * 0.7, cy + size * 0.7),
                QPointF(cx + size * 0.7, cy + size * 0.7),
            ]
        )
        p.drawPolygon(triangle)
        for x_local, y_local, d, outline_kind in dots:
            px = cx + x_local * scale_px
            py = cy - y_local * scale_px
            outline = QColor(0, 0, 0, 200)
            radius = 4.0
            if outline_kind == _OUTLINE_AHEAD:
                outline = QColor(80, 200, 255)
                radius = 5.0
            elif outline_kind == _OUTLINE_BEHIND:
                outline = QColor(255, 180, 80)
                radius = 5.0
            p.setBrush(self._proximity(d))
            p.setPen(QPen(outline, 1.5))
            p.drawEllipse(QRectF(px - radius, py - radius, radius * 2, radius * 2))
        if rim_ahead is not None:
            py = cy - min(rim_ahead, self._radar_scale_m) * scale_px
            p.setBrush(self._proximity(rim_ahead))
            p.setPen(QPen(QColor(80, 200, 255), 1.5))
            p.drawEllipse(QRectF(cx - 4, py - 4, 8, 8))
        if rim_behind is not None:
            py = cy + min(rim_behind, self._radar_scale_m) * scale_px
            p.setBrush(self._proximity(rim_behind))
            p.setPen(QPen(QColor(255, 180, 80), 1.5))
            p.drawEllipse(QRectF(cx - 4, py - 4, 8, 8))
        if warn_left:
            p.setBrush(QColor(255, 80, 80))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(rect.left() + 2, rect.center().y() - 18, 6, 36))
        if warn_right:
            p.setBrush(QColor(255, 80, 80))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(rect.right() - 8, rect.center().y() - 18, 6, 36))
