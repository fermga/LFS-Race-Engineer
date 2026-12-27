"""Every car round the lap, on a circle: who is where on the road."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, NamedTuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPen

from ....signs import CIRCLE
from ....telemetry.map_markers import map_roles
from ....telemetry.race_circle import race_circle
from ....telemetry.track_traffic import NO_POSITION, NO_TRACK, WAITING
from ...i18n import tr, tr_noop
from ...theme import (
    MAP_ARROW_COLORS,
    OVERLAY_CAPTION,
    OVERLAY_LINE,
    OVERLAY_ROAD,
    OVERLAY_TEXT,
)
from ._base import NOTE_PT
from ._round import _GlassWindow
from ._symbols import paint_car

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_WRAP = int(Qt.TextFlag.TextWordWrap)

_NOTES = {
    WAITING: tr_noop("Waiting for InSim"),
    NO_TRACK: tr_noop("Track reference unavailable"),
    NO_POSITION: tr_noop("Track position unavailable"),
}


class CircleCar(NamedTuple):
    """A car as it is drawn: where on the circle, and in which colour of the maps."""

    #: Thousandths of the lap since the line.
    at: int
    own: bool
    pit: bool
    role: str


class CircleContent(NamedTuple):
    """The picture: the cars in the order they are painted, the observed one last."""

    cars: tuple[CircleCar, ...] = ()
    splits: tuple[float, ...] = ()
    note: str = ""


def build_circle_content(snap: Mapping[str, Any]) -> CircleContent:
    """What :func:`~lfs_telemetry.telemetry.race_circle.race_circle` makes of *snap*."""
    standings = snap.get("standings")
    rows = standings if isinstance(standings, list) else []
    circle = race_circle(snap, rows)
    roles = map_roles(snap)

    def role(row: Mapping[str, Any], own: bool) -> str:
        plid = row.get("plid")
        return "own" if own else "unknown" if plid is None else roles.get(plid, "unknown")

    cars = [
        # A thousandth of the lap is a third of a pixel of the design.
        CircleCar(round(car.share * 1000) % 1000, car.own, car.pit, role(rows[car.row], car.own))
        for car in circle.cars
    ]
    # The cars in the pits under those on the road, and the observed one over them all.
    cars.sort(key=lambda car: (car.own, not car.pit))
    note = circle.note if circle.note in _NOTES else ""
    return CircleContent(tuple(cars), circle.splits, note)


def _spot(share: float, radius: float) -> QPointF:
    """Where a share of the lap is on a circle of *radius*: clockwise from the top."""
    angle = 2.0 * math.pi * share
    return QPointF(radius * math.sin(angle), -radius * math.cos(angle))


class RaceCircleWindow(_GlassWindow):
    """The lap as a circle, with every car where it is on the road.

    The finish line is at the top and the cars go round clockwise, each the
    arrow it is on the maps, in the same colour. A car in the pit lane is
    inside the circle. The marks across the road are the ends of the sectors,
    and those round the glass split the lap in twelve, as a clock. Who knows
    what a stop costs reads in it among which cars a car would come back
    out: the picture works none of that out.
    """

    MODULE_ID = "race_circle"
    TITLE = "LFS Live - race circle"

    #: The ends of the sectors, which are part of the face: it is drawn again when they change.
    _splits: tuple[float, ...] = ()

    def _build_view(self) -> CircleContent:
        view = build_circle_content(self._snap)
        self._splits = view.splits
        return view

    def _look(self) -> tuple[Any, ...]:
        return (self._splits,)

    def _paint_face(self, p: QPainter) -> None:
        """The glass, the road round it and its marks: the cars pass over all of them."""
        for paint in (super()._paint_face, self._paint_road, self._paint_rim):
            p.save()
            paint(p)
            p.restore()

    def _paint_road(self, p: QPainter) -> None:
        self._to_design(p)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(Qt.BrushStyle.NoBrush)
        # The lap in twelve parts round the edge, as the other glasses have them.
        p.save()
        for n in range(CIRCLE.parts):
            major = n % (CIRCLE.parts // 4) == 0
            p.setPen(QPen(OVERLAY_CAPTION if major else OVERLAY_LINE, 2.0 if major else 1.0))
            p.drawLine(
                QPointF(0.0, -self.GLASS), QPointF(0.0, (6.0 if major else 3.0) - self.GLASS)
            )
            p.rotate(360.0 / CIRCLE.parts)
        p.restore()
        p.setPen(QPen(OVERLAY_ROAD, CIRCLE.road_width))
        p.drawEllipse(QPointF(), CIRCLE.road, CIRCLE.road)
        half = CIRCLE.road_width / 2.0 + 2.0
        for share in self._splits:
            p.setPen(QPen(OVERLAY_CAPTION, 1.6))
            p.drawLine(_spot(share, CIRCLE.road - half), _spot(share, CIRCLE.road + half))
        # The finish line, wider than the road it crosses.
        pen = QPen(OVERLAY_TEXT, 2.6)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        p.setPen(pen)
        p.drawLine(_spot(0.0, CIRCLE.road - half - 2.0), _spot(0.0, CIRCLE.road + half + 2.0))

    def _paint_content(self, p: QPainter, view: CircleContent) -> None:
        self._paint_ground(p)
        if view.note:
            if not self.is_stale:
                middle = self._middle()
                reach = self._px(CIRCLE.pit - 6.0)
                room = QRectF(middle.x() - reach, middle.y() - reach, 2.0 * reach, 2.0 * reach)
                font = self._font(NOTE_PT - 1.0)
                self._draw_text(
                    p, room, _CENTRE | _WRAP, tr(_NOTES[view.note]), font, OVERLAY_CAPTION
                )
            return
        p.save()
        self._to_design(p)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for car in view.cars:
            share = car.at / 1000.0
            radius = CIRCLE.car_own if car.own else CIRCLE.car_pit if car.pit else CIRCLE.car
            at = _spot(share, CIRCLE.pit if car.pit else CIRCLE.road)
            # Its nose points the way it goes round: a quarter of a turn on from its place.
            paint_car(p, at, radius, 360.0 * share + 90.0, MAP_ARROW_COLORS[car.role], edge=1.5)
        p.restore()
