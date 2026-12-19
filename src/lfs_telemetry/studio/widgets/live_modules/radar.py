"""Top-down proximity radar with side warnings."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
)

from ...i18n import tr
from ...theme import (
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_TEXT,
    PROXIMITY_RED,
    PROXIMITY_WHITE,
    PROXIMITY_YELLOW,
)
from .._format import format_gap_meters
from ..live_data_source import LiveDataSource
from ._base import (
    CAPTION_PT,
    _LiveModuleWindow,
    proximity_color,
)

#: The observed car as drawn in the middle of the radar, metres. LFS cars
#: are 3.1 to 4.7 m long and 1.5 to 2.0 m wide.
OWN_CAR_LENGTH_M = 4.2
OWN_CAR_WIDTH_M = 1.8

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT_BOTTOM = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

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


# Ring of a dot: the car just ahead / just behind in the classification,
# the two the driver is racing. Both get the same white ring (where the
# dot is says which is which); the other cars have none.
_OUTLINE_NONE = 0
_OUTLINE_AHEAD = 1
_OUTLINE_BEHIND = 2

_RadarDot = tuple[float, float, float, int]  # x m, y m, distance m, outline
_RadarView = tuple[tuple[_RadarDot, ...], bool, bool, float | None, float | None]


class RadarWindow(_LiveModuleWindow):
    """Top-down proximity radar (helicorsa visual + D&M detection).

    The observed car is the white shape in the middle, drawn to scale and
    pointing up. Every other car is a dot that turns white, yellow and
    red as it comes inside the three distances of the settings, which
    are drawn as rings of those colours; the distance of the rim is
    written in the corner. A red bar on one side is a car alongside.
    """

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

    def _paint_car(
        self, p: QPainter, at: QPointF, radius: float, colour: QColor, *, raced: bool
    ) -> None:
        """The dot of another car; with a white ring round it when it is the
        car ahead or behind in the classification."""
        p.setBrush(colour)
        p.setPen(QPen(OVERLAY_INK, 1))
        p.drawEllipse(at, radius, radius)
        if raced:
            ring = radius + self._px(2.5)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(OVERLAY_TEXT, max(1.2, self._px(1.5))))
            p.drawEllipse(at, ring, ring)

    def _paint_content(self, p: QPainter, view: _RadarView) -> None:
        dots, warn_left, warn_right, rim_ahead, rim_behind = view
        m = self._px(10.0)
        side = min(self.width(), self.height()) - 2.0 * m
        rect = QRectF((self.width() - side) / 2.0, (self.height() - side) / 2.0, side, side)
        centre = rect.center()
        cx, cy = centre.x(), centre.y()
        inner = self._px(8.0)
        scale_px = (rect.width() / 2.0 - inner) / self._radar_scale_m
        p.setPen(QPen(OVERLAY_LINE, 1))
        p.setBrush(self._inset())
        p.drawEllipse(rect)
        faint = QColor(OVERLAY_LINE)
        faint.setAlphaF(0.6)
        p.setPen(QPen(faint, 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(cx, rect.top() + inner), QPointF(cx, rect.bottom() - inner))
        p.drawLine(QPointF(rect.left() + inner, cy), QPointF(rect.right() - inner, cy))
        # The three distances of the settings, in the colour a car takes inside each.
        for radius_m, ring in (
            (self._white_m, PROXIMITY_WHITE),
            (self._yellow_m, PROXIMITY_YELLOW),
            (self._red_m, PROXIMITY_RED),
        ):
            r = radius_m * scale_px
            if r <= 1 or radius_m > self._radar_scale_m:
                continue
            colour = QColor(ring)
            colour.setAlphaF(0.65)
            p.setPen(QPen(colour, 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(centre, r, r)
        # In the corners the dial leaves free: what it is, and how far the rim is.
        self._draw_text(
            p,
            self._caption_rect(),
            _LEFT,
            tr("Radar").upper(),
            self._caption_font(),
            OVERLAY_CAPTION,
        )
        pad = self._px(8.0)
        self._draw_text(
            p,
            QRectF(pad, pad, self.width() - 2.0 * pad, self.height() - 2.0 * pad),
            _RIGHT_BOTTOM,
            format_gap_meters(self._radar_scale_m),
            self._font(CAPTION_PT - 0.5, QFont.Weight.DemiBold),
            OVERLAY_CAPTION,
        )
        # The observed car: to scale, never smaller than it can be seen.
        car_w = max(self._px(7.0), OWN_CAR_WIDTH_M * scale_px)
        car_l = max(self._px(15.0), OWN_CAR_LENGTH_M * scale_px)
        p.setBrush(OVERLAY_TEXT)
        p.setPen(QPen(OVERLAY_INK, 1))
        p.drawRoundedRect(
            QRectF(cx - car_w / 2.0, cy - car_l / 2.0, car_w, car_l), car_w * 0.35, car_w * 0.35
        )
        # Its windscreen, so that the front is the front.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_INK)
        p.drawRect(QRectF(cx - car_w * 0.3, cy - car_l * 0.22, car_w * 0.6, car_l * 0.14))
        dot = self._px(4.5)
        for x_local, y_local, d, outline_kind in dots:
            self._paint_car(
                p,
                QPointF(cx + x_local * scale_px, cy - y_local * scale_px),
                dot,
                self._proximity(d),
                raced=outline_kind != _OUTLINE_NONE,
            )
        # Nobody in range: the cars ahead and behind in the classification
        # wait on the rim, in the direction they are in.
        for distance, sign in ((rim_ahead, -1.0), (rim_behind, 1.0)):
            if distance is not None:
                py = cy + sign * min(distance, self._radar_scale_m) * scale_px
                self._paint_car(p, QPointF(cx, py), dot, self._proximity(distance), raced=True)
        # A car alongside: a bar on that side of the dial.
        bar_w = self._px(7.0)
        bar_h = side * 0.36
        p.setBrush(OVERLAY_BAD)
        p.setPen(Qt.PenStyle.NoPen)
        if warn_left:
            p.drawRoundedRect(
                QRectF(rect.left() + self._px(3.0), cy - bar_h / 2.0, bar_w, bar_h),
                bar_w / 2.0,
                bar_w / 2.0,
            )
        if warn_right:
            p.drawRoundedRect(
                QRectF(rect.right() - self._px(3.0) - bar_w, cy - bar_h / 2.0, bar_w, bar_h),
                bar_w / 2.0,
                bar_w / 2.0,
            )
