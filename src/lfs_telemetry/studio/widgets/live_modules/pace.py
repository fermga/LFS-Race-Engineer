"""How the pace goes: the last laps, beside those of the two cars it races."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from ....telemetry.lap_pace import PaceCar, PaceView, lap_pace
from ....telemetry.map_markers import map_roles
from ...i18n import tr
from ...theme import (
    MAP_ARROW_COLORS,
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_TEXT,
)
from .._format import EMDASH, format_lap_tenths, format_position, format_trend
from ..live_data_source import LiveDataSource
from ._base import NOTE_PT, PAD, _LiveModuleWindow, fit_width, text_width

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_WRAP = int(Qt.TextFlag.TextWordWrap)

# In pixels of the design: the row at the top, the one of the numbers of the
# laps at the foot, and a row of the column with what each car did last. The
# place goes beside the time, or over it in a window that is high enough.
_HEAD, _FOOT = 26.0, 19.0
_ROW = 15.0
_PLACE, _TIME = 27.0, 50.0
_HIGH = 3 * 2 * _ROW + 24.0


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


class PaceWindow(_LiveModuleWindow):
    """The last ten whole laps of the observed car: a lap is higher the faster it was.

    In a race it also has those of the cars one place up and one place down,
    each in the colour it has on the maps. Observer draws the same picture for
    the engineer.
    """

    MODULE_ID = "pace"

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        super().__init__(source, size=(260, 130), title="LFS Live - pace", opacity=opacity)

    def _build_view(self) -> PaceContent:
        return build_pace_content(self._snap)

    def _paint_content(self, p: QPainter, view: PaceContent) -> None:
        px = self._px
        pad = px(PAD)
        head = QRectF(pad, px(5.0), self.width() - 2.0 * pad, px(18.0))
        self._paint_trend(p, head, view.pace.trend_s)
        room = QRectF(pad, px(_HEAD), self.width() - 2.0 * pad, self.height() - px(_HEAD + 5.0))
        if not view.pace.cars:
            if not self.is_stale:
                text, font = tr("No whole laps yet"), self._font(NOTE_PT)
                self._draw_text(p, room, _CENTRE | _WRAP, text, font, OVERLAY_CAPTION)
            return
        column = px(_TIME if room.height() >= px(_HIGH) else _PLACE + _TIME)
        plot = room.adjusted(px(4.0), px(6.0), -column - px(9.0), -px(_FOOT))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_seconds(p, plot, view.pace)
        self._paint_lines(p, plot, view)
        self._paint_laps(p, plot, view.pace)
        self._paint_cars(p, room.adjusted(room.width() - column, 0.0, 0.0, 0.0), view)

    def _paint_trend(self, p: QPainter, row: QRectF, trend: float | None) -> None:
        text, colour = EMDASH, OVERLAY_ABSENT
        if trend is not None:
            text = tr("{change}/lap").format(change=f"{format_trend(trend)} s")
            colour = OVERLAY_GOOD if trend < 0.0 else OVERLAY_BAD if trend > 0.0 else OVERLAY_TEXT
        font = self._font(NOTE_PT + 2.0)
        self._draw_text(p, row, _RIGHT, text, font, colour)
        left = row.adjusted(0.0, 0.0, -text_width(font, text) - self._px(8.0), 0.0)
        name = tr("Trend")
        self._draw_text(
            p,
            left,
            _LEFT,
            name,
            fit_width(self._font(NOTE_PT), name, left.width()),
            OVERLAY_CAPTION,
        )

    def _paint_seconds(self, p: QPainter, plot: QRectF, pace: PaceView) -> None:
        """Some whole seconds, to tell how much a difference is."""
        font = self._font(NOTE_PT - 1.5)
        height = self._px(13.0)
        for down, seconds, far, under in pace.seconds:
            y = plot.top() + down * plot.height()
            p.setPen(QPen(OVERLAY_BORDER, max(1.0, self._px(1.0))))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            minutes, rest = divmod(seconds, 60)
            self._draw_text(
                p,
                QRectF(plot.left(), y if under else y - height, plot.width(), height),
                _RIGHT if far else _LEFT,
                f"{minutes}:{rest:02d}" if minutes else str(rest),
                font,
                OVERLAY_ABSENT,
            )

    def _paint_lines(self, p: QPainter, plot: QRectF, view: PaceContent) -> None:
        """A line for each car. The observed one goes over the others, with a dot at each lap."""
        px = self._px

        def at(point: tuple[float, float]) -> QPointF:
            across, down = point
            return QPointF(plot.left() + across * plot.width(), plot.top() + down * plot.height())

        def pen(colour: QColor, width: float) -> QPen:
            line = QPen(colour, px(width))
            line.setCapStyle(Qt.PenCapStyle.RoundCap)
            line.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            return line

        p.setBrush(Qt.BrushStyle.NoBrush)
        edge = 2.4 if self._edged() else 0.0
        for car, role in sorted(
            zip(view.pace.cars, view.roles, strict=True), key=lambda pair: pair[0].own
        ):
            colour, width = MAP_ARROW_COLORS[role], 3.2 if car.own else 2.0
            path = QPainterPath()
            for line in car.lines:
                path.moveTo(at(line[0]))
                for point in line[1:]:
                    path.lineTo(at(point))
            if edge:
                p.strokePath(path, pen(OVERLAY_INK, width + edge))
            p.strokePath(path, pen(colour, width))
            # A lap by itself has no line to be seen by.
            points = [point for line in car.lines if car.own or len(line) == 1 for point in line]
            if edge:
                p.setPen(pen(OVERLAY_INK, 2.0 * width + edge))
                p.drawPoints([at(point) for point in points])
                p.strokePath(path, pen(colour, width))
            p.setPen(pen(colour, 2.0 * width))
            p.drawPoints([at(point) for point in points])
        if view.pace.best is not None:
            if edge:
                p.setPen(pen(OVERLAY_INK, 9.0 + edge))
                p.drawPoint(at(view.pace.best))
            p.setPen(pen(OVERLAY_TEXT, 9.0))
            p.drawPoint(at(view.pace.best))

    def _paint_laps(self, p: QPainter, plot: QRectF, pace: PaceView) -> None:
        font, width = self._font(NOTE_PT - 1.0), self._px(30.0)
        for across, text in pace.laps:
            x = plot.left() + across * plot.width()
            box = QRectF(x - width / 2.0, plot.bottom() + self._px(5.0), width, self._px(13.0))
            self._draw_text(p, box, _CENTRE, text, font, OVERLAY_ABSENT)

    def _paint_cars(self, p: QPainter, column: QRectF, view: PaceContent) -> None:
        """The place of each car and its last lap, in the order in which their lines end."""
        row = self._px(_ROW)
        over = column.height() >= self._px(_HIGH)
        height = 2.0 * row if over else row
        # Beside the lines, not beside the numbers of the laps.
        room = column.adjusted(0.0, 0.0, 0.0, -self._px(_FOOT))
        count = len(view.pace.cars)
        step = height + min(self._px(12.0), (room.height() - count * height) / count)
        y = room.center().y() - (count * step - step + height) / 2.0
        for car, role in zip(view.pace.cars, view.roles, strict=True):
            place = QRectF(column.left(), y, column.width(), row)
            time = place.translated(0.0, row) if over else place.adjusted(self._px(_PLACE), 0, 0, 0)
            name = format_position(car.place, fallback="")
            font = self._font(NOTE_PT)
            self._draw_text(p, place, _RIGHT if over else _LEFT, name, font, MAP_ARROW_COLORS[role])
            last = format_lap_tenths(car.last_ms)
            font = fit_width(self._font(NOTE_PT + 2.0), last, time.width())
            self._draw_text(p, time, _RIGHT, last, font, OVERLAY_TEXT)
            y += step
