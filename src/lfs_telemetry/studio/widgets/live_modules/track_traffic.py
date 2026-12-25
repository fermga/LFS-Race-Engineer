"""On-track neighbours ordered by distance along the circuit."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter

from ....telemetry.track.proximity import cached_proximity
from ...i18n import tr, upper
from ...theme import OVERLAY_CAPTION, OVERLAY_DRIVER, OVERLAY_TEXT
from .._driver_name import NameRuns, draw_name, name_runs
from .._format import format_position
from ..live_data_source import LiveDataSource, snapshot_observed_row
from ._base import NOTE_PT, PAD, _LiveModuleWindow, display_font

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_PER_SIDE = 3
_ROW_HEIGHT = 21
_HEADER = 25
_FOOTER = 8


@dataclass(frozen=True)
class TrafficRow:
    name: str
    place: str
    metres: int  # positive ahead, negative behind, zero at the same point
    name_runs: NameRuns = ()


@dataclass(frozen=True)
class TrafficView:
    own: TrafficRow | None = None
    ahead: tuple[TrafficRow, ...] = ()
    behind: tuple[TrafficRow, ...] = ()
    message: str = ""


def build_traffic_view(snap: Mapping[str, Any]) -> TrafficView:
    """Rank by shortest along-track separation, regardless of lap count or place."""
    if snap.get("insim_connected") is False or snap.get("capture_ended"):
        return TrafficView(message=tr("Waiting for InSim"))
    own = snapshot_observed_row(snap)
    if own is None:
        return TrafficView(message=tr("Waiting for InSim"))
    if own.get("in_pit"):
        return TrafficView(message=tr("IN THE PITS"))
    track = snap.get("track")
    route = cached_proximity(track) if isinstance(track, str) and track else None
    if route is None:
        return TrafficView(message=tr("Track reference unavailable"))
    origin = route.position(own.get("node"), own.get("x"), own.get("y"))
    if origin is None:
        return TrafficView(message=tr("Track position unavailable"))

    race = snap.get("session_mode") == "race"
    candidates: list[tuple[float, int, float, Mapping[str, Any]]] = []
    missing = False
    own_approx = own.get("x") is None or own.get("y") is None
    for car in snap.get("standings") or ():
        if not isinstance(car, Mapping):
            missing = True
            continue
        if car.get("view") or car.get("in_pit"):
            continue
        position = route.position(car.get("node"), car.get("x"), car.get("y"))
        if position is None:
            missing = True
            continue
        if own_approx or car.get("x") is None or car.get("y") is None:
            missing = True
            # A node alone cannot resolve the order within that node.
            if car.get("node") == own.get("node"):
                continue
        gap = route.offset(origin, position)
        # Compare actual distances before rounding. A stable tie-break avoids
        # swapping two cars at the same point when their race order changes.
        plid = car.get("plid")
        candidates.append((abs(gap), plid if isinstance(plid, int) else 0, gap, car))
    candidates.sort(key=lambda item: (item[0], item[1]))

    def row_for(car: Mapping[str, Any], gap: float) -> TrafficRow:
        return TrafficRow(
            name=str(car.get("name") or "?"),
            place=format_position(car.get("pos"), fallback="") if race else "",
            metres=round(gap),
            name_runs=name_runs(car),
        )

    ahead: list[TrafficRow] = []
    behind: list[TrafficRow] = []
    # Put cars exactly alongside on the less crowded side first.
    # Keep the available places on the busy side for cars on that side.
    ahead_count = min(_PER_SIDE, sum(gap > 0 for _, _, gap, _ in candidates))
    behind_count = min(_PER_SIDE, sum(gap < 0 for _, _, gap, _ in candidates))
    for _, _, gap, car in candidates:
        side = ahead if gap > 0 else behind
        if gap == 0:
            side = ahead if ahead_count + len(ahead) <= behind_count + len(behind) else behind
            if len(side) == _PER_SIDE:
                side = behind if side is ahead else ahead
        if len(side) < _PER_SIDE:
            side.append(row_for(car, gap))
        if len(ahead) == len(behind) == _PER_SIDE:
            break
    if not candidates:
        return TrafficView(
            own=row_for(own, 0),
            message=tr("Track position unavailable") if missing else tr("No other cars on track"),
        )
    return TrafficView(
        own=row_for(own, 0),
        ahead=tuple(ahead),
        behind=tuple(behind),
        message=tr("Partial data") if missing else "",
    )


class TrackTrafficWindow(_LiveModuleWindow):
    """The nearest cars on each side of the observed car, in track order."""

    MODULE_ID = "track_traffic"

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        height = _HEADER + _ROW_HEIGHT * (2 * _PER_SIDE + 1) + _FOOTER
        super().__init__(
            source, size=(250, height), title="LFS Live - track traffic", opacity=opacity
        )

    def _build_view(self) -> TrafficView:
        return build_traffic_view(self._snap)

    def _paint_content(self, p: QPainter, view: TrafficView) -> None:
        px = self._px
        pad = px(PAD)
        has_rivals = bool(view.ahead or view.behind)
        note = view.message if has_rivals else ""
        self._draw_caption(p, upper(tr("Track traffic")), note)
        area = QRectF(
            pad, px(_HEADER), self.width() - 2 * pad, self.height() - px(_HEADER + _FOOTER)
        )
        font = self._font(NOTE_PT, QFont.Weight.DemiBold)
        metrics = QFontMetricsF(font)
        if not view.own:
            if not self.is_stale:
                self._draw_text(p, area, _CENTRE, view.message, font, OVERLAY_CAPTION)
            return
        height = area.height() / (2 * _PER_SIDE + 1)
        if not has_rivals:
            empty = QRectF(area.left(), area.top(), area.width(), _PER_SIDE * height)
            self._draw_text(p, empty, _CENTRE, view.message, font, OVERLAY_CAPTION)
        # Keep the observed car stationary. The closest car in each direction
        # is always one row away, even if a more distant car leaves the track.
        rows = [(-i, row) for i, row in enumerate(view.ahead, 1)]
        rows.append((0, view.own))
        rows.extend((i, row) for i, row in enumerate(view.behind, 1))
        for index, row in rows:
            y = area.top() + (_PER_SIDE + index) * height
            if index == 0:
                band = QColor(OVERLAY_DRIVER)
                band.setAlpha(40)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(band)
                p.drawRoundedRect(QRectF(pad / 2, y, self.width() - pad, height), px(4), px(4))
                p.setBrush(OVERLAY_DRIVER)
                p.drawRoundedRect(QRectF(pad / 2, y, px(3), height), px(1), px(1))
            colour = OVERLAY_DRIVER if index == 0 else OVERLAY_TEXT
            muted = OVERLAY_DRIVER if index == 0 else OVERLAY_CAPTION
            if index != 0:
                distance = str(abs(row.metres))
                box = QRectF(pad, y, px(45), height)
                self._draw_text(
                    p,
                    box,
                    _RIGHT,
                    distance,
                    display_font(self._font(12), distance, box.width()),
                    colour,
                )
                self._draw_text(
                    p,
                    QRectF(box.right() + px(3), y, px(15), height),
                    _LEFT,
                    "m",
                    self._caption_font(),
                    OVERLAY_CAPTION,
                )
            name_left = pad + px(71)
            name_right = area.right()
            if row.place:
                place = QRectF(area.right() - px(34), y, px(34), height)
                self._draw_text(p, place, _RIGHT, row.place, font, muted)
                name_right = place.left() - px(3)
            name = QRectF(name_left, y, name_right - name_left, height)
            text = metrics.elidedText(row.name, Qt.TextElideMode.ElideRight, name.width())
            if row.name_runs:
                draw_name(p, name, text, row.name_runs, font, colour, edged=self._edged())
            else:
                self._draw_text(p, name, _LEFT, text, font, colour)
