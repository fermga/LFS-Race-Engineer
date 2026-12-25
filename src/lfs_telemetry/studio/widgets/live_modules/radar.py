"""Top-down proximity radar with side warnings."""

from __future__ import annotations

from collections.abc import Mapping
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

from ....telemetry.radar import (
    ALONGSIDE_LAT_MAX_M,
    ALONGSIDE_LAT_MIN_M,
    ALONGSIDE_LONG_M,
    CAR_LENGTH_M,
    CAR_RADIUS_M,
    CAR_WIDTH_M,
    CLOSING_LONG_M,
    MIN_RANGE_M,
    OUTLINE_AHEAD,
    OUTLINE_BEHIND,
    OUTLINE_NONE,
    SIDE_ALONGSIDE,
    SIDE_CLEAR,
    SIDE_CLOSING,
    ZOOM_FACTORS,
    ZOOM_IN_AT,
    ZOOM_OUT_AT,
    RadarModel,
    quantize_view,
    side_states,
    side_warnings,
)
from ....telemetry.radar import RadarView as _RadarView
from ...i18n import tr, upper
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

# Preserve the overlay's public geometry and side-warning helpers.
__all__ = [
    "ALONGSIDE_LAT_MAX_M",
    "ALONGSIDE_LAT_MIN_M",
    "ALONGSIDE_LONG_M",
    "CAR_LENGTH_M",
    "CAR_RADIUS_M",
    "CAR_WIDTH_M",
    "CLOSING_LONG_M",
    "MIN_RANGE_M",
    "SIDE_ALONGSIDE",
    "SIDE_CLEAR",
    "SIDE_CLOSING",
    "ZOOM_FACTORS",
    "ZOOM_IN_AT",
    "ZOOM_OUT_AT",
    "RadarWindow",
    "side_states",
    "side_warnings",
]

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

_OUTLINE_NONE = OUTLINE_NONE
_OUTLINE_AHEAD = OUTLINE_AHEAD
_OUTLINE_BEHIND = OUTLINE_BEHIND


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
        self._model = RadarModel()
        self._reach_m, self._raw_view = self._model.update(self._snap, self._radar_scale_m)

    def set_radar_scale(self, meters: float) -> None:
        scale = max(5.0, float(meters))
        if self._radar_scale_m != scale:
            self._radar_scale_m = scale
            self._ingest(self._snap)
            self._invalidate()

    def range_m(self) -> float:
        """The distance of the rim as drawn now, metres."""
        return self._reach_m

    def _ingest(self, snap: dict[str, Any]) -> None:
        self._reach_m, self._raw_view = self._model.update(snap, self._radar_scale_m)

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
        # Keep the overlay's standard no-data handling for a corrupt snapshot.
        traffic = self._snap.get("traffic")
        if traffic and not isinstance(traffic, Mapping):
            raise TypeError("Expected a traffic mapping")
        # A resize can change the pixel grid without a new telemetry frame.
        return quantize_view(self._raw_view, self._pixel_step(self._reach_m))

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
        self._draw_caption(p, upper(tr("Radar")))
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
