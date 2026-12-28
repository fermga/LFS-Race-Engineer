"""Top-down proximity radar, with a lamp on each side."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from ....signs import (
    CAR_RADIUS,
    DIAL_GLASS,
    RADAR_REACH,
    RADAR_RED_M,
    RADAR_SCALE_M,
    RADAR_WHITE_M,
    RADAR_YELLOW_M,
)
from ....telemetry.map_markers import map_roles
from ....telemetry.radar import (
    MIN_RANGE_M,
    ZOOM_FACTORS,
    ZOOM_IN_AT,
    ZOOM_OUT_AT,
    RadarModel,
    RimGap,
    quantize_view,
)
from ....telemetry.radar import RadarView as _RadarView
from ...theme import (
    MAP_ARROW_COLORS,
    OVERLAY_DRIVER,
    OVERLAY_LINE,
    OVERLAY_TEXT,
    PROXIMITY_RED,
    PROXIMITY_WHITE,
    PROXIMITY_YELLOW,
)
from .._format import format_gap_meters
from ..live_data_source import LiveDataSource
from ._base import DEFAULT_OPACITY, LEFT, text_width
from ._round import _SidesWindow
from ._symbols import paint_car

# Preserve the overlay's public geometry.
__all__ = [
    "MIN_RANGE_M",
    "ZOOM_FACTORS",
    "ZOOM_IN_AT",
    "ZOOM_OUT_AT",
    "RadarWindow",
]


class RadarWindow(_SidesWindow):
    """360-degree proximity radar, in the instrument of the theoretical line.

    Every car is the arrow it is on the maps, in the same colour, where it is
    and turned the way it points. The observed one is in the middle and points
    up. The lamp of a side is lit while a car on that side is inside the red
    ring, which is measured to its body.

    The three rings are the distances of the settings, and the one of the
    edge is written on the glass. That distance is the range of the settings
    while nobody is near and a half or a third of it as a car comes close, so
    that the cars that matter are far apart. While one of the two cars being
    raced (just ahead and just behind in the classification) is beyond the
    edge, a tip over or under the glass says how far.
    """

    MODULE_ID = "radar"
    TITLE = "LFS Live - radar"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        radar_scale_m: float = RADAR_SCALE_M,
        red_m: float = RADAR_RED_M,
        yellow_m: float = RADAR_YELLOW_M,
        white_m: float = RADAR_WHITE_M,
        opacity: float = DEFAULT_OPACITY,
    ) -> None:
        super().__init__(source, opacity=opacity)
        self._radar_scale_m = float(radar_scale_m)
        self._red_m = float(red_m)
        self._yellow_m = float(yellow_m)
        self._white_m = float(white_m)
        self._model = RadarModel()
        self._reach_m = self._radar_scale_m

    def set_radar_scale(self, meters: float) -> None:
        scale = max(5.0, float(meters))
        if self._radar_scale_m != scale:
            self._radar_scale_m = scale
            self._invalidate()

    def range_m(self) -> float:
        """The distance of the edge as drawn now, metres."""
        return self._reach_m

    def _ingest(self, snap: dict[str, Any]) -> None:
        self._model.read(snap, map_roles(snap))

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
        self._reach_m, view = self._model.view(
            self._radar_scale_m, self._red_m, after_s=self._cars_age_s()
        )
        return quantize_view(view, self._pixel_step(self._reach_m))

    def _moving(self) -> bool:
        return self._model.moving

    # ----- Painting -------------------------------------------------------

    def _look(self) -> tuple[Any, ...]:
        return self._reach_m, self._red_m, self._yellow_m, self._white_m

    def _scale(self) -> float:
        """Pixels of the design for one metre."""
        return RADAR_REACH / self._reach_m

    def _paint_face(self, p: QPainter) -> None:
        """The glass with its marks and its edge: the cars pass over all of them."""
        for paint in (super()._paint_face, self._paint_guides, self._paint_rim):
            p.save()
            paint(p)
            p.restore()

    def _paint_guides(self, p: QPainter) -> None:
        """Quiet distance guides behind the cars and solid orientation ticks."""
        # The range is beside the line across, where a car is seldom seen.
        middle = QRectF(self.rect()).center()
        self._draw_text(
            p,
            QRectF(
                middle.x() - self._px(76), middle.y() - self._px(15), self._px(40), self._px(13)
            ),
            LEFT,
            format_gap_meters(self._reach_m),
            self._caption_font(),
            OVERLAY_DRIVER,
        )
        self._to_design(p)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(OVERLAY_LINE, 1.0))
        p.drawEllipse(QPointF(), DIAL_GLASS, DIAL_GLASS)
        for radius_m, ring in (
            (self._white_m, PROXIMITY_WHITE),
            (self._yellow_m, PROXIMITY_YELLOW),
            (self._red_m, PROXIMITY_RED),
        ):
            radius = radius_m * self._scale()
            if radius <= 1 or radius_m > self._reach_m:
                continue
            colour = QColor(ring)
            colour.setAlphaF(0.36)
            p.setPen(QPen(colour, 1.0))
            p.drawEllipse(QPointF(), radius, radius)
        self._paint_cross(p)

    def _paint_gap(self, p: QPainter, gap: RimGap, *, ahead: bool) -> None:
        """How far a raced car beyond the edge is, between the ends of the lamps."""
        middle = QRectF(self.rect()).center()
        text = format_gap_meters(gap[0])
        font = self._caption_font()
        width = text_width(font, text)
        arrow, space = self._px(8.0), self._px(3.0)
        x = middle.x() - (arrow + space + width) / 2.0
        y = middle.y() + self._px(-87.0 if ahead else 87.0)
        tip = self._px(-4.0 if ahead else 4.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(MAP_ARROW_COLORS[gap[1] or "unknown"])
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(x + arrow / 2.0, y + tip),
                    QPointF(x, y - tip * 0.7),
                    QPointF(x + arrow, y - tip * 0.7),
                ]
            )
        )
        room = QRectF(x + arrow + space, y - self._px(7.0), width, self._px(14.0))
        self._draw_text(p, room, LEFT, text, font, OVERLAY_TEXT)

    def _paint_content(self, p: QPainter, view: _RadarView) -> None:
        cars, beyond_ahead, beyond_behind, lamps = view
        self._paint_ground(p)
        p.save()
        self._to_design(p)
        scale = self._scale()
        for x, y, heading, role in (*cars, (0.0, 0.0, 0.0, "own")):
            at = QPointF(x * scale, -y * scale)
            colour = MAP_ARROW_COLORS[role or "unknown"]
            paint_car(p, at, CAR_RADIUS, -heading, colour, edge=1.5)
        p.restore()
        for on_right, lit in enumerate(lamps):
            if lit:
                self._light(p, PROXIMITY_RED, on_right=bool(on_right))
        if beyond_ahead is not None:
            self._paint_gap(p, beyond_ahead, ahead=True)
        if beyond_behind is not None:
            self._paint_gap(p, beyond_behind, ahead=False)
