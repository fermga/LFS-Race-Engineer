"""How the pace goes: the last laps, beside those of the two cars it races."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter

from ....telemetry.lap_pace import PaceCar, PaceView, lap_pace
from ....telemetry.map_markers import map_roles
from ...theme import MAP_ARROW_COLORS, OVERLAY_TEXT
from .._format import format_lap_tenths, format_position
from ..live_data_source import LiveDataSource
from ._base import DEFAULT_OPACITY, LEFT, NOTE_PT, RIGHT, fit_width
from ._trend import FOOT, ROW, _TrendWindow

# In pixels of the design, the column with what each car did last. The place
# goes beside the time, or over it in a window that is high enough.
_PLACE, _TIME = 27.0, 50.0
_HIGH = 3 * 2 * ROW + 24.0


class PaceContent(NamedTuple):
    """The picture, and the key of the colour each of its cars has on the maps."""

    pace: PaceView
    roles: tuple[str, ...]


def build_pace_content(snap: Mapping[str, Any]) -> PaceContent:
    """What :func:`~lfs_telemetry.telemetry.lap_pace.lap_pace` makes of *snap*."""
    standings = snap.get("standings")
    rows = [row for row in standings if isinstance(row, Mapping)] if standings else []
    pace = lap_pace(rows, snap.get("session_mode"))
    roles = map_roles(snap)

    def role(car: PaceCar) -> str:
        plid = rows[car.row].get("plid")
        return "own" if car.own else "unknown" if plid is None else roles.get(plid, "unknown")

    return PaceContent(pace, tuple(map(role, pace.cars)))


def _seconds(seconds: int) -> str:
    minutes, rest = divmod(seconds, 60)
    return f"{minutes}:{rest:02d}" if minutes else str(rest)


class PaceWindow(_TrendWindow):
    """The last ten whole laps of the observed car: a lap is higher the faster it was.

    In a race it also has those of the cars one place up and one place down,
    each in the colour it has on the maps. Observer draws the same picture for
    the engineer.
    """

    MODULE_ID = "pace"

    def __init__(self, source: LiveDataSource, *, opacity: float = DEFAULT_OPACITY) -> None:
        super().__init__(source, title="LFS Live - pace", opacity=opacity)

    def _build_view(self) -> PaceContent:
        return build_pace_content(self._snap)

    def _paint_content(self, p: QPainter, view: PaceContent) -> None:
        pace = view.pace
        self._paint_trend(p, pace.trend_s)
        if not pace.cars:
            self._paint_empty(p)
            return
        room = self._room()
        width = self._px(_TIME if room.height() >= self._px(_HIGH) else _PLACE + _TIME)
        plot = self._plot(width)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_marks(
            p, plot, ((s.down, _seconds(s.seconds), s.far, s.under) for s in pace.seconds)
        )
        # The observed car goes over the others.
        cars = zip(pace.cars, view.roles, strict=True)
        for car, role in sorted(cars, key=lambda pair: pair[0].own):
            colour, thick = MAP_ARROW_COLORS[role], 3.2 if car.own else 2.0
            self._paint_line(p, plot, car.lines, colour, thick, dots=car.own, rim=self._rim())
        if pace.best is not None:
            self._paint_dot(p, plot, pace.best, OVERLAY_TEXT, 9.0)
        self._paint_laps(p, plot, pace.laps)
        self._paint_cars(p, room.adjusted(room.width() - width, 0.0, 0.0, 0.0), view)

    def _paint_cars(self, p: QPainter, column: QRectF, view: PaceContent) -> None:
        """The place of each car and its last lap, in the order in which their lines end."""
        row = self._px(ROW)
        over = column.height() >= self._px(_HIGH)
        height = 2.0 * row if over else row
        # Beside the lines, not beside the numbers of the laps.
        room = column.adjusted(0.0, 0.0, 0.0, -self._px(FOOT))
        count = len(view.pace.cars)
        step = height + min(self._px(12.0), (room.height() - count * height) / count)
        y = room.center().y() - (count * step - step + height) / 2.0
        for car, role in zip(view.pace.cars, view.roles, strict=True):
            place = QRectF(column.left(), y, column.width(), row)
            time = place.translated(0.0, row) if over else place.adjusted(self._px(_PLACE), 0, 0, 0)
            name = format_position(car.place, fallback="")
            font = self._font(NOTE_PT)
            self._draw_text(p, place, RIGHT if over else LEFT, name, font, MAP_ARROW_COLORS[role])
            last = format_lap_tenths(car.last_ms)
            font = fit_width(self._font(NOTE_PT + 2.0), last, time.width())
            self._draw_text(p, time, RIGHT, last, font, OVERLAY_TEXT)
            y += step
