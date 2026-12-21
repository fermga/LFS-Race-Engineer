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

#: A car as drawn on the radar, metres: the observed one in the middle and
#: every other one where it is. LFS cars are 3.1 to 4.7 m long and 1.5 to
#: 2.0 m wide, and InSim does not say which car is how big.
CAR_LENGTH_M = 4.2
CAR_WIDTH_M = 1.8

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


class RadarWindow(_LiveModuleWindow):
    """Top-down proximity radar (helicorsa visual + D&M detection).

    The observed car is the white shape in the middle, drawn to scale and
    pointing up. Every other car is a shape of the same size, where it is
    and turned the way it points; it is white, yellow or red as it comes
    inside the three distances of the settings, which are drawn as rings
    of those colours, and the distance of the rim is written in the
    corner. That distance is the range of the settings while nobody is
    near and a half or a third of it as a car comes close, so that the
    cars that matter are drawn large. A bar on one side of the dial is a
    car in that lane, level
    with where it is along ours: red while it overlaps, yellow while it
    is about to. The two cars being raced (just ahead and just behind in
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
        self._radar_scale_m = max(5.0, float(meters))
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
        alongside_left, alongside_right = side_warnings(cars)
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
        raced: bool,
    ) -> None:
        """Another car: a shape of its size, turned the way it points.

        With a white outline when it is the car ahead or behind in the
        classification.
        """
        width, length = size
        p.save()
        p.translate(at)
        p.rotate(-heading_deg)  # + is to the left; the painter turns clockwise
        body = QRectF(-width / 2.0, -length / 2.0, width, length)
        p.setBrush(colour)
        if raced:
            p.setPen(QPen(OVERLAY_TEXT, max(1.5, self._px(1.6))))
        else:
            p.setPen(QPen(OVERLAY_INK, 1))
        p.drawRoundedRect(body, width * 0.3, width * 0.3)
        # Its windscreen, so that its front is its front.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_INK)
        p.drawRect(QRectF(-width * 0.3, -length * 0.22, width * 0.6, length * 0.14))
        p.restore()

    def _paint_rim_arrow(
        self, p: QPainter, rect: QRectF, distance_m: float, *, ahead: bool
    ) -> None:
        """A raced car beyond the rim: an arrow that way and how far it is."""
        cx = rect.center().x()
        tip = self._px(5.0)
        y = rect.top() + self._px(12.0) if ahead else rect.bottom() - self._px(12.0)
        direction = -1.0 if ahead else 1.0
        colour = self._proximity(distance_m)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(colour)
        p.drawPolygon(
            [
                QPointF(cx - self._px(16.0), y + direction * tip),
                QPointF(cx - self._px(16.0) - tip, y - direction * tip * 0.6),
                QPointF(cx - self._px(16.0) + tip, y - direction * tip * 0.6),
            ]
        )
        self._draw_text(
            p,
            QRectF(cx - self._px(8.0), y - self._px(8.0), rect.width() / 2.0, self._px(16.0)),
            _LEFT,
            format_gap_meters(distance_m),
            self._font(CAPTION_PT, QFont.Weight.Bold),
            OVERLAY_TEXT,
        )

    def _paint_content(self, p: QPainter, view: _RadarView) -> None:
        cars, _alongside_left, _alongside_right, rim_ahead, rim_behind, sides = view
        m = self._px(10.0)
        side = min(self.width(), self.height()) - 2.0 * m
        rect = QRectF((self.width() - side) / 2.0, (self.height() - side) / 2.0, side, side)
        centre = rect.center()
        cx, cy = centre.x(), centre.y()
        inner = self._px(8.0)
        reach_m = self.range_m()
        scale_px = (rect.width() / 2.0 - inner) / reach_m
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
            if r <= 1 or radius_m > reach_m:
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
            format_gap_meters(reach_m),
            self._font(CAPTION_PT - 0.5, QFont.Weight.DemiBold),
            OVERLAY_CAPTION,
        )
        # The observed car: to scale, never smaller than it can be seen.
        size = self._car_size(scale_px)
        car_w, car_l = size
        p.setBrush(OVERLAY_TEXT)
        p.setPen(QPen(OVERLAY_INK, 1))
        p.drawRoundedRect(
            QRectF(cx - car_w / 2.0, cy - car_l / 2.0, car_w, car_l), car_w * 0.3, car_w * 0.3
        )
        # Its windscreen, so that the front is the front.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_INK)
        p.drawRect(QRectF(cx - car_w * 0.3, cy - car_l * 0.22, car_w * 0.6, car_l * 0.14))
        # The others: the same shape, where each is and turned as it points.
        for x_local, y_local, d, outline_kind, heading_deg in cars:
            self._paint_car(
                p,
                QPointF(cx + x_local * scale_px, cy - y_local * scale_px),
                size,
                heading_deg,
                self._proximity(d),
                raced=outline_kind != _OUTLINE_NONE,
            )
        # The cars being raced, while they are beyond the rim.
        if rim_ahead is not None:
            self._paint_rim_arrow(p, rect, rim_ahead, ahead=True)
        if rim_behind is not None:
            self._paint_rim_arrow(p, rect, rim_behind, ahead=False)
        # A car in the lane beside ours: a bar on that side of the dial,
        # level with where the car is along ours. Red while it overlaps,
        # yellow while it is about to.
        bar_w = self._px(8.0)
        bar_h = max(side * 0.26, car_l * 1.6)
        travel = side / 2.0 - inner - bar_h / 2.0
        for (level, y_local), left_side in zip(sides, (True, False), strict=True):
            if level == SIDE_CLEAR:
                continue
            p.setBrush(OVERLAY_BAD if level == SIDE_ALONGSIDE else PROXIMITY_YELLOW)
            p.setPen(QPen(OVERLAY_INK, 1))
            centre_y = cy - max(-travel, min(travel, y_local * scale_px))
            x = rect.left() + self._px(2.0) if left_side else rect.right() - self._px(2.0) - bar_w
            p.drawRoundedRect(
                QRectF(x, centre_y - bar_h / 2.0, bar_w, bar_h), bar_w / 2.0, bar_w / 2.0
            )
