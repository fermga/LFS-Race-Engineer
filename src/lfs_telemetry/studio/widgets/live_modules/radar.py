"""Top-down proximity radar with side warnings."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from functools import lru_cache
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)

from ...i18n import tr
from ...theme import (
    OVERLAY_BAD,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_DRIVER,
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
    display_font,
    proximity_color,
)

#: A car as drawn on the radar, metres: the observed one in the middle and
#: every other one where it is. LFS cars are 3.1 to 4.7 m long and 1.5 to
#: 2.0 m wide, and InSim does not say which car is how big.
CAR_LENGTH_M = 4.2
CAR_WIDTH_M = 1.8
CAR_RADIUS_M = math.hypot(CAR_LENGTH_M, CAR_WIDTH_M) / 2

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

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
#: A car in that lane that is not alongside yet, but within two lengths
#: nose to tail: it is about to be.
CLOSING_LONG_M = 9.0

#: The dial closes in on the nearest car: its range is the one of the
#: settings, a half of it or a third of it, never under :data:`MIN_RANGE_M`.
#: It closes in when the nearest car fits well inside the tighter dial and
#: opens again when that car is about to leave it, so that it does not
#: flip between two ranges with a car at the edge.
ZOOM_FACTORS = (1.0, 0.5, 1.0 / 3.0)
MIN_RANGE_M = 8.0
ZOOM_IN_AT = 0.80
ZOOM_OUT_AT = 0.95

#: What there is on one side of the car.
SIDE_CLEAR = 0
SIDE_CLOSING = 1
SIDE_ALONGSIDE = 2


def side_warnings(cars: Iterable[Mapping[str, Any]]) -> tuple[bool, bool]:
    """``(left, right)``: is there a car alongside on that side?

    Depends only on where the cars are, never on the colour thresholds
    the user picks for the rings.
    """
    left, right = side_states(cars)
    return (left[0] == SIDE_ALONGSIDE, right[0] == SIDE_ALONGSIDE)


def side_states(
    cars: Iterable[Mapping[str, Any]],
) -> tuple[tuple[int, float], tuple[int, float]]:
    """``(left, right)``, each ``(what is there, how far ahead of our centre)``.

    ``SIDE_ALONGSIDE`` for a car overlapping ours on that side (what
    :func:`side_warnings` reports), ``SIDE_CLOSING`` for one in that lane
    within :data:`CLOSING_LONG_M` that does not overlap yet, else
    ``SIDE_CLEAR``. The distance is that of the car that decides (the
    nearest one alongside, else the nearest one closing): metres along
    our car, positive ahead of our centre.
    """
    found = {-1: (SIDE_CLEAR, 0.0), 1: (SIDE_CLEAR, 0.0)}
    for car in cars:
        if not isinstance(car, Mapping) or car.get("view"):
            continue
        try:
            x = float(car.get("x", 0.0))
            y = float(car.get("y", 0.0))
        except (TypeError, ValueError):
            continue
        if not ALONGSIDE_LAT_MIN_M <= abs(x) <= ALONGSIDE_LAT_MAX_M or abs(y) > CLOSING_LONG_M:
            continue
        level = SIDE_ALONGSIDE if abs(y) <= ALONGSIDE_LONG_M else SIDE_CLOSING
        side = -1 if x < 0 else 1
        best_level, best_y = found[side]
        if level > best_level or (level == best_level and abs(y) < abs(best_y)):
            found[side] = (level, y)
    return (found[-1], found[1])


# Outline of a car: the one just ahead / just behind in the classification,
# the two the driver is racing. Both get the same white outline (where the
# car is says which is which); the other cars have a dark one.
_OUTLINE_NONE = 0
_OUTLINE_AHEAD = 1
_OUTLINE_BEHIND = 2

# x m, y m, distance m, outline, heading against ours in degrees (+ to the left)
_RadarCar = tuple[float, float, float, int, float]
_Side = tuple[int, float]
_RadarView = tuple[
    tuple[_RadarCar, ...], bool, bool, float | None, float | None, tuple[_Side, _Side]
]


@lru_cache(maxsize=12)
def _car_paths(size: tuple[float, float], own: bool) -> tuple[QPainterPath, QPainterPath]:
    """Reuse the car silhouette and glass at each zoom, independent of heading and colour."""
    width, length = size
    # The same body shape and dimensions for our car and every rival.
    body = QPainterPath()
    half = width / 2
    tail = length / 2
    body.moveTo(-half, tail * 0.8)
    body.lineTo(-half, -tail * 0.45)
    body.quadTo(-half * 0.92, -tail, -half * 0.56, -tail)
    body.lineTo(half * 0.56, -tail)
    body.quadTo(half * 0.92, -tail, half, -tail * 0.45)
    body.lineTo(half, tail * 0.8)
    body.quadTo(half, tail, half * 0.68, tail)
    body.lineTo(-half * 0.68, tail)
    body.quadTo(-half, tail, -half, tail * 0.8)
    body.closeSubpath()
    details = QPainterPath()
    if own:
        details.moveTo(0, -tail * 0.65)
        details.lineTo(half * 0.73, tail * 0.18)
        details.lineTo(0, -tail * 0.05)
        details.lineTo(-half * 0.73, tail * 0.18)
    else:
        details.moveTo(-half * 0.75, -tail * 0.23)
        details.lineTo(-half * 0.57, -tail * 0.55)
        details.lineTo(half * 0.57, -tail * 0.55)
        details.lineTo(half * 0.75, -tail * 0.23)
    details.closeSubpath()
    if length >= 12:
        details.addRoundedRect(
            QRectF(-half * 0.64, tail * 0.42, width * 0.64, length * 0.09),
            width * 0.06,
            width * 0.06,
        )
    return body, details


class RadarWindow(_LiveModuleWindow):
    """360-degree proximity radar with independent side warnings.

    The observed car is the cyan shape in the middle, drawn to scale and
    pointing up. Every other car is a shape of the same size, where it is
    and turned the way it points; it is white, yellow or red as it comes
    inside the three distances of the settings, which are drawn as rings
    of those colours, and the distance of the rim is written in the
    corner. That distance is the range of the settings while nobody is
    near and a half or a third of it as a car comes close, so that the
    cars that matter are drawn large. A bar on one side of the dial is a
    car in that lane. Its height follows the car. A solid red bar marks
    overlap and a split yellow one marks proximity.
    The two cars being raced (just ahead and just behind in
    the classification) have a white outline; while they are beyond the
    rim an arrow at the top or the bottom says how far.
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
        # Index into ZOOM_FACTORS: how far the dial has closed in.
        self._zoom = 0

    def set_radar_scale(self, meters: float) -> None:
        scale = max(5.0, float(meters))
        if self._radar_scale_m != scale:
            self._radar_scale_m = scale
            self._zoom = 0
            self._ingest(self._snap)
            self._invalidate()

    def _range_at(self, zoom: int) -> float:
        """The distance of the rim at a zoom level, metres."""
        widest = self._radar_scale_m
        return max(min(MIN_RANGE_M, widest), widest * ZOOM_FACTORS[zoom])

    def range_m(self) -> float:
        """The distance of the rim as drawn now, metres."""
        return self._range_at(self._zoom)

    def _ingest(self, snap: dict[str, Any]) -> None:
        """Close the dial in on the nearest car, or open it again."""
        rows = snap.get("cars")
        nearest = float("inf")
        for car in rows if isinstance(rows, list) else []:
            if not isinstance(car, dict) or car.get("view"):
                continue
            try:
                d = float(car.get("d", 0.0))
            except (TypeError, ValueError):
                continue
            if 0.0 < d < nearest:
                nearest = d
        zoom = self._zoom
        last = len(ZOOM_FACTORS) - 1
        while zoom < last and nearest <= ZOOM_IN_AT * self._range_at(zoom + 1):
            zoom += 1
        while zoom > 0 and nearest > ZOOM_OUT_AT * self._range_at(zoom):
            zoom -= 1
        self._zoom = zoom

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
        """(cars in range, alongside left, alongside right, rim ahead, rim behind, sides).

        The two rim distances are the track gaps to the cars ahead and
        behind in the classification, each given while that car is not
        inside the radar range.
        """
        cars_raw = self._snap.get("cars")
        cars = [c for c in (cars_raw if isinstance(cars_raw, list) else []) if isinstance(c, dict)]
        traffic = self._snap.get("traffic") or {}
        ahead_plid = traffic.get("ahead_plid")
        behind_plid = traffic.get("behind_plid")
        # Positions are kept to half a pixel of the window as it is now.
        reach = self.range_m()
        step = self._pixel_step(reach)

        def snap_to_pixel(metres: float) -> float:
            return round(round(metres / step) * step, 3)

        shown: list[_RadarCar] = []
        in_range: set[int] = set()
        for car in cars:
            if car.get("view"):
                continue
            d = float(car.get("d", 0.0))
            if d <= 0 or d > reach:
                continue
            plid = car.get("plid")
            if plid is not None and plid == ahead_plid:
                outline = _OUTLINE_AHEAD
                in_range.add(_OUTLINE_AHEAD)
            elif plid is not None and plid == behind_plid:
                outline = _OUTLINE_BEHIND
                in_range.add(_OUTLINE_BEHIND)
            else:
                outline = _OUTLINE_NONE
            shown.append(
                (
                    snap_to_pixel(float(car.get("x", 0.0))),
                    snap_to_pixel(float(car.get("y", 0.0))),
                    snap_to_pixel(d),
                    outline,
                    # To the nearest 3 degrees: a car that holds its line
                    # does not make the radar repaint.
                    round(float(car.get("h") or 0.0) / 3.0) * 3.0,
                )
            )
        left, right = side_states(cars)
        alongside_left, alongside_right = left[0] == SIDE_ALONGSIDE, right[0] == SIDE_ALONGSIDE
        sides = (
            (left[0], snap_to_pixel(left[1])),
            (right[0], snap_to_pixel(right[1])),
        )
        # A raced car that is beyond the rim: how far, whole metres.
        rim_ahead: float | None = None
        rim_behind: float | None = None
        ahead_d = traffic.get("ahead_gap_m")
        behind_d = traffic.get("behind_gap_m")
        if _OUTLINE_AHEAD not in in_range and ahead_d is not None and ahead_d > 0:
            rim_ahead = float(round(float(ahead_d)))
        if _OUTLINE_BEHIND not in in_range and behind_d is not None and behind_d > 0:
            rim_behind = float(round(float(behind_d)))
        return (
            tuple(shown),
            alongside_left,
            alongside_right,
            rim_ahead,
            rim_behind,
            sides,
        )

    def _proximity(self, distance_m: float) -> QColor:
        return proximity_color(
            distance_m,
            red_m=self._red_m,
            yellow_m=self._yellow_m,
            white_m=self._white_m,
        )

    def _car_size(self, scale_px: float) -> tuple[float, float]:
        """``(width, length)`` of a car on the dial: to scale, never too small to see."""
        return (
            max(self._px(6.0), CAR_WIDTH_M * scale_px),
            max(self._px(13.0), CAR_LENGTH_M * scale_px),
        )

    def _paint_car(
        self,
        p: QPainter,
        at: QPointF,
        size: tuple[float, float],
        heading_deg: float,
        colour: QColor,
        *,
        raced: bool = False,
        own: bool = False,
    ) -> None:
        """A tapered nose, a windscreen and a rear window show the heading."""
        p.save()
        p.translate(at)
        p.rotate(-heading_deg)
        body, details = _car_paths(size, own)
        p.setBrush(colour)
        # A dark separator keeps the outline of a direct rival legible
        # even when the proximity colour of the body itself is white.
        if raced:
            p.setPen(QPen(OVERLAY_TEXT, max(2.0, self._px(3.2))))
            p.drawPath(body)
        p.setPen(QPen(OVERLAY_INK, max(0.9, self._px(1.2))))
        p.drawPath(body)
        p.setPen(Qt.PenStyle.NoPen)
        p.fillPath(details, OVERLAY_INK)
        p.restore()

    def _paint_rim_arrow(
        self, p: QPainter, rect: QRectF, distance_m: float, *, ahead: bool
    ) -> None:
        """Keep gaps in the right corners, clear of the cars and the side lamps."""
        text = format_gap_meters(distance_m)
        font = self._font(CAPTION_PT, QFont.Weight.DemiBold)
        width = min(QFontMetricsF(font).horizontalAdvance(text), self._px(49))
        x = rect.right() - width - self._px(8)
        y = rect.top() + self._px(13) if ahead else rect.bottom() - self._px(14)
        tip = self._px(-4.5 if ahead else 4.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._proximity(distance_m))
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(x, y + tip),
                    QPointF(x - self._px(4), y - tip * 0.6),
                    QPointF(x + self._px(4), y - tip * 0.6),
                ]
            )
        )
        self._draw_text(
            p,
            QRectF(rect.left(), y - self._px(8), rect.width(), self._px(16)),
            _RIGHT,
            text,
            font,
            OVERLAY_TEXT,
        )

    def _paint_dial(self, p: QPainter, rect: QRectF, scale: float) -> None:
        """Quiet distance guides behind the cars and solid orientation ticks."""
        centre = rect.center()
        hairline = max(0.8, self._px(1))
        p.setBrush(self._inset())
        p.setPen(QPen(OVERLAY_LINE, hairline))
        p.drawEllipse(rect)
        p.setPen(QPen(OVERLAY_BORDER, hairline, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(centre.x(), rect.top()), QPointF(centre.x(), rect.bottom()))
        p.drawLine(QPointF(rect.left(), centre.y()), QPointF(rect.right(), centre.y()))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for radius_m, ring in (
            (self._white_m, PROXIMITY_WHITE),
            (self._yellow_m, PROXIMITY_YELLOW),
            (self._red_m, PROXIMITY_RED),
        ):
            radius = radius_m * scale
            if radius <= 1 or radius_m > self.range_m():
                continue
            colour = QColor(ring)
            colour.setAlphaF(0.36)
            p.setPen(QPen(colour, hairline))
            p.drawEllipse(centre, radius, radius)
        p.save()
        p.translate(centre)
        radius = rect.width() / 2
        for n in range(12):
            major = n % 3 == 0
            tick = self._px(6 if major else 3)
            p.setPen(
                QPen(OVERLAY_CAPTION if major else OVERLAY_LINE, hairline * (2 if major else 1))
            )
            p.drawLine(QPointF(0, -radius), QPointF(0, -radius + tick))
            p.rotate(30)
        p.restore()

    def _paint_content(self, p: QPainter, view: _RadarView) -> None:
        cars, _alongside_left, _alongside_right, rim_ahead, rim_behind, sides = view
        centre = QRectF(self.rect()).center()
        cx, cy = centre.x(), centre.y()
        radius = min(self.width(), self.height()) / 2.0 - self._px(20)
        dial = QRectF(cx - radius, cy - radius, 2 * radius, 2 * radius)
        reach_m = self.range_m()
        # Even at a 5 m range a car at the rim needs room for its nose.
        # Reserve a separate strip outside the dial for each side warning.
        usable = radius - self._px(2)
        scale = min(usable / (reach_m + CAR_RADIUS_M), (usable - self._px(7.5)) / reach_m)
        self._paint_dial(p, dial, scale)
        pad = self._px(8)
        frame = QRectF(self.rect()).adjusted(pad, 0, -pad, 0)
        self._draw_caption(p, tr("Radar").upper())
        scale_text = format_gap_meters(reach_m)
        self._draw_text(
            p,
            QRectF(frame.left(), frame.bottom() - self._px(23), self._px(52), self._px(17)),
            _LEFT,
            scale_text,
            display_font(self._font(10), scale_text, self._px(50)),
            OVERLAY_DRIVER,
        )
        if rim_ahead is not None:
            self._paint_rim_arrow(p, frame, rim_ahead, ahead=True)
        if rim_behind is not None:
            self._paint_rim_arrow(p, frame, rim_behind, ahead=False)

        size = self._car_size(scale)
        for x_local, y_local, distance, outline, heading in cars:
            self._paint_car(
                p,
                QPointF(cx + x_local * scale, cy - y_local * scale),
                size,
                heading,
                self._proximity(distance),
                raced=outline != _OUTLINE_NONE,
            )
        self._paint_car(p, centre, size, 0, OVERLAY_DRIVER, own=True)

        bar_w = self._px(11)
        bar_h = max(radius * 0.58, size[1] * 1.35)
        travel = radius - bar_h / 2
        for (level, y_local), left_side in zip(sides, (True, False), strict=True):
            if level == SIDE_CLEAR:
                continue
            alongside = level == SIDE_ALONGSIDE
            p.setBrush(OVERLAY_BAD if alongside else PROXIMITY_YELLOW)
            p.setPen(QPen(OVERLAY_INK, max(1.0, self._px(1))))
            centre_y = cy - max(-travel, min(travel, y_local * scale))
            x = self._px(5) if left_side else self.width() - self._px(5) - bar_w
            # A solid bar marks overlap. Keep the approaching car's lamp
            # split so the two states also read in peripheral vision.
            if alongside:
                p.drawRoundedRect(
                    QRectF(x, centre_y - bar_h / 2, bar_w, bar_h), bar_w / 2, bar_w / 2
                )
            else:
                gap = self._px(4)
                for top in (centre_y - bar_h / 2, centre_y + gap):
                    p.drawRoundedRect(QRectF(x, top, bar_w, bar_h / 2 - gap), bar_w / 2, bar_w / 2)
