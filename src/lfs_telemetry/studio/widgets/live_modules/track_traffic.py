"""On-track neighbours ordered by distance along the circuit."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QLinearGradient, QPainter

from ....signs import CAR_RADIUS
from ....telemetry.map_markers import map_roles
from ....telemetry.track_traffic import (
    ALONE,
    IN_PITS,
    NO_POSITION,
    NO_TRACK,
    PARTIAL,
    PER_SIDE,
    WAITING,
    track_traffic,
)
from ...i18n import tr, tr_noop
from ...theme import (
    MAP_ARROW_COLORS,
    OVERLAY_CAPTION,
    OVERLAY_DRIVER,
    OVERLAY_ROAD,
    OVERLAY_ROAD_EDGE,
    OVERLAY_TEXT,
)
from .._driver_name import NameRuns, draw_name, name_runs
from .._format import format_position
from ..live_data_source import LiveDataSource
from ._base import NOTE_PT, PAD, _LiveModuleWindow, fit_width
from ._symbols import paint_car

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_WRAP = int(Qt.TextFlag.TextWordWrap)

# In pixels of the design: over the first row and under the last one, where
# the road is, and where the names begin.
_MARGIN = 11.0
_ROAD_LEFT, _ROAD_WIDTH = 60.0, 30.0
_NAMES_LEFT = 99.0
#: How narrow a long name gets before it is cut, per cent.
_NARROWEST = 80

_NOTES = {
    WAITING: tr_noop("Waiting for InSim"),
    IN_PITS: tr_noop("IN THE PITS"),
    NO_TRACK: tr_noop("Track reference unavailable"),
    NO_POSITION: tr_noop("Track position unavailable"),
    ALONE: tr_noop("No other cars on track"),
    PARTIAL: tr_noop("Partial data"),
}


@dataclass(frozen=True)
class TrafficRow:
    name: str
    place: str
    metres: int  # positive ahead, negative behind, zero at the same point
    role: str = "unknown"  # its colour on the maps
    name_runs: NameRuns = ()


@dataclass(frozen=True)
class TrafficView:
    own: TrafficRow | None = None
    ahead: tuple[TrafficRow, ...] = ()
    behind: tuple[TrafficRow, ...] = ()
    message: str = ""


def build_traffic_view(snap: Mapping[str, Any]) -> TrafficView:
    """The neighbours :func:`track_traffic` finds, with their names and places."""
    found = track_traffic(snap)
    race = snap.get("session_mode") == "race"
    roles = map_roles(snap)

    def row_for(car: Mapping[str, Any], metres: int = 0) -> TrafficRow:
        plid = car.get("plid")
        return TrafficRow(
            name=str(car.get("name") or "?"),
            place=format_position(car.get("pos"), fallback="") if race else "",
            metres=metres,
            role="own" if car.get("view") else roles.get(plid, "unknown") if plid else "unknown",
            name_runs=name_runs(car),
        )

    return TrafficView(
        own=row_for(found.own) if found.own is not None else None,
        ahead=tuple(row_for(*near) for near in found.ahead),
        behind=tuple(row_for(*near) for near in found.behind),
        message=tr(_NOTES[found.note]) if found.note else "",
    )


class TrackTrafficWindow(_LiveModuleWindow):
    """The nearest cars on each side of the observed car, on a stretch of road.

    The road runs between their distances and their names, and each car has on
    it the colour it has on the maps. It is no scale drawing: from one car to
    the next there is always one row.
    """

    MODULE_ID = "track_traffic"

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        super().__init__(source, size=(250, 180), title="LFS Live - track traffic", opacity=opacity)

    def _build_view(self) -> TrafficView:
        return build_traffic_view(self._snap)

    def _paint_road(self, p: QPainter) -> None:
        """It goes on above and below, where it fades."""
        px = self._px
        top, bottom, edge = px(3.0), self.height() - px(3.0), px(1.6)
        left, width = px(_ROAD_LEFT), px(_ROAD_WIDTH)
        for x, across, colour in (
            (left, width, OVERLAY_ROAD),
            (left - edge / 2.0, edge, OVERLAY_ROAD_EDGE),
            (left + width - edge / 2.0, edge, OVERLAY_ROAD_EDGE),
        ):
            fade = QLinearGradient(0.0, top, 0.0, bottom)
            for at, light in ((0.0, 0.0), (0.12, 1.0), (0.88, 1.0), (1.0, 0.0)):
                tone = QColor(colour)
                tone.setAlphaF(light)
                fade.setColorAt(at, tone)
            p.fillRect(QRectF(x, top, across, bottom - top), fade)

    def _paint_content(self, p: QPainter, view: TrafficView) -> None:
        px = self._px
        left, right = px(_NAMES_LEFT), self.width() - px(PAD)
        if view.own is None:
            if not self.is_stale:
                room = QRectF(px(PAD), 0.0, right - px(PAD), self.height())
                self._draw_text(
                    p, room, _CENTRE | _WRAP, view.message, self._font(NOTE_PT), OVERLAY_CAPTION
                )
            return
        self._paint_road(p)
        margin = px(_MARGIN)
        step = (self.height() - 2.0 * margin) / (2 * PER_SIDE + 1)
        if not (view.ahead or view.behind):
            room = QRectF(left, margin, right - left, PER_SIDE * step)
            self._draw_text(
                p, room, _LEFT | _WRAP, view.message, self._font(NOTE_PT), OVERLAY_CAPTION
            )
        elif view.message:
            foot = QRectF(left, self.height() - px(14.0), right - left, px(12.0))
            self._draw_text(p, foot, _RIGHT, view.message, self._caption_font(), OVERLAY_CAPTION)
        # Keep the observed car stationary. The closest car in each direction
        # is always one row away, even if a more distant car leaves the track.
        rows = [(-i, row) for i, row in enumerate(view.ahead, 1)]
        rows.append((0, view.own))
        rows.extend((i, row) for i, row in enumerate(view.behind, 1))
        for index, row in rows:
            self._paint_row(p, row, margin + (PER_SIDE + index) * step, step, own=index == 0)

    def _paint_row(
        self, p: QPainter, row: TrafficRow, top: float, height: float, *, own: bool
    ) -> None:
        px = self._px
        colour = OVERLAY_DRIVER if own else OVERLAY_TEXT
        paint_car(
            p,
            # The arrow reaches farther up than down.
            QPointF(px(_ROAD_LEFT + _ROAD_WIDTH / 2.0), top + height / 2.0 + px(0.1 * CAR_RADIUS)),
            px(CAR_RADIUS),
            0.0,
            MAP_ARROW_COLORS[row.role],
            edge=px(1.5),
        )
        if not own:
            distance = str(abs(row.metres))
            box = QRectF(px(3.0), top, px(37.0), height)
            font = fit_width(self._font(13.0), distance, box.width())
            self._draw_text(p, box, _RIGHT, distance, font, colour)
            unit = QRectF(box.right() + px(3.0), top, px(14.0), height)
            self._draw_text(p, unit, _LEFT, "m", self._caption_font(), OVERLAY_CAPTION)
        left, right = px(_NAMES_LEFT), self.width() - px(PAD)
        if row.place:
            place = QRectF(right - px(34.0), top, px(34.0), height)
            muted = OVERLAY_DRIVER if own else OVERLAY_CAPTION
            self._draw_text(p, place, _RIGHT, row.place, self._font(NOTE_PT), muted)
            right = place.left() - px(3.0)
        name = QRectF(left, top, right - left, height)
        # A long name is narrowed a little before it is cut.
        font = fit_width(self._font(NOTE_PT + 1.0), row.name, name.width())
        if 0 < font.stretch() < _NARROWEST:
            font.setStretch(_NARROWEST)
        elide = Qt.TextElideMode.ElideRight
        text = QFontMetricsF(font).elidedText(row.name, elide, name.width())
        if row.name_runs:
            draw_name(p, name, text, row.name_runs, font, colour, edged=self._edged())
        else:
            self._draw_text(p, name, _LEFT, text, font, colour)
