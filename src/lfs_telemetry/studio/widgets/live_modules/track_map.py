"""Lightweight live map. Keep the track still and rotate only the cars."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QTransform,
)

from ....telemetry.map_markers import map_arrow, race_position
from ....telemetry.observer_feed import track_outline
from ...i18n import tr
from ...theme import (
    MAP_ARROW_COLORS,
    OVERLAY_CAPTION,
    OVERLAY_DRIVER,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_TEXT,
)
from ..live_data_source import LiveDataSource, snapshot_observed_row
from ._base import _LiveModuleWindow

_CENTER = int(Qt.AlignmentFlag.AlignCenter)
_SIZE = (244, 228)
_RADIUS = 5.8


@dataclass(frozen=True, slots=True)
class _Car:
    x: float
    y: float
    heading: int | None
    position: int | None
    arrow: str
    pit: bool

    @property
    def own(self) -> bool:
        return self.arrow == "own"

    @property
    def priority(self) -> int:
        if self.own:
            return 3
        if self.pit:
            return 2
        return 0 if self.arrow == "lap_behind" else 1


@dataclass(frozen=True, slots=True)
class _MapView:
    track: str = ""
    cars: tuple[_Car, ...] = ()
    message: str = ""


@dataclass(frozen=True, slots=True)
class _Circuit:
    path: QPainterPath
    bounds: QRectF
    start: QPointF
    normal: QPointF


@lru_cache(maxsize=12)
def _circuit(code: str) -> _Circuit | None:
    """Reuse the Observer's world coordinates and finish line, including reversed layouts."""
    outline = track_outline(code)
    if not outline:
        return None
    points = outline["xy"]
    start = QPointF(*points[0])
    path = QPainterPath(start)
    for x, y in points[1:]:
        path.lineTo(x, y)
    if outline["closed"]:
        path.closeSubpath()
    dx, dy = points[1][0] - start.x(), points[1][1] - start.y()
    normal = QPointF(-dy, dx) / max(0.001, math.hypot(dx, dy))
    x0, y0, x1, y1 = outline["bounds"]
    return _Circuit(path, QRectF(x0, y0, x1 - x0, y1 - y0), start, normal)


def _projection(circuit: _Circuit, area: QRectF, inset: float) -> QTransform:
    """One uniform, north-up scale for the road, arrows and pit lane."""
    bounds = circuit.bounds
    scale = min(
        (area.width() - 2 * inset) / bounds.width(),
        (area.height() - 2 * inset) / bounds.height(),
    )
    transform = QTransform()
    transform.translate(area.center().x(), area.center().y())
    transform.scale(scale, -scale)
    transform.translate(-bounds.center().x(), -bounds.center().y())
    return transform


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _cars(snap: Mapping[str, Any], projection: QTransform, area: QRectF) -> tuple[_Car, ...]:
    own = snapshot_observed_row(snap)
    mode = snap.get("session_mode")
    place = race_position(own, mode)
    standings = snap.get("standings")
    if not isinstance(standings, list):
        return ()
    cars = []
    for row in standings:
        if not isinstance(row, Mapping):
            continue
        # A car on the pit lane can be off the main path, but a delayed
        # car has neither a valid node nor a fresh heading.
        pit = bool(row.get("in_pit"))
        angle = _number(row.get("heading_rad"))
        if row.get("node", 0) is None and not (pit and angle is not None):
            continue
        x, y = _number(row.get("x")), _number(row.get("y"))
        if x is None or y is None:
            continue
        point = projection.map(QPointF(x, y))
        if not area.contains(point):
            continue
        # LFS is counter-clockwise from north. Qt turns clockwise in screen space.
        heading = None if angle is None else round(-math.degrees(angle) / 2) * 2 % 360
        pos = race_position(row, mode)
        cars.append(
            _Car(
                round(point.x() * 2) / 2,
                round(point.y() * 2) / 2,
                heading,
                pos,
                map_arrow(row, place, pos),
                pit,
            )
        )
    # A packed grid must never hide the observed driver.
    return tuple(sorted(cars, key=lambda car: car.priority, reverse=True))


def _pit_badges(
    cars: tuple[_Car, ...], bounds: QRectF, unit: float, metrics: QFontMetricsF
) -> list[tuple[_Car, QRectF]]:
    """Reserve the arrows before placing any pit badges."""
    r = _RADIUS * unit
    reserved = [QRectF(car.x - r, car.y - r, 2 * r, 2 * r) for car in cars]
    labels: list[tuple[_Car, QRectF]] = []
    w = max(metrics.horizontalAdvance("P") + 4 * unit, 12 * unit)
    h = metrics.height()
    for car in cars:
        if not car.pit:
            continue
        side = 1 if car.x > bounds.center().x() else -1
        for dx, dy in (
            (side, 0),
            (-side, 0),
            (0, -1),
            (0, 1),
            (side, -1),
            (side, 1),
            (-side, -1),
            (-side, 1),
        ):
            x = car.x + dx * (r + 1 + w / 2)
            y = car.y + dy * (r + 1 + h / 2)
            box = QRectF(x - w / 2, y - h / 2, w, h)
            if bounds.contains(box) and not any(box.intersects(b) for b in reserved):
                reserved.append(box)
                labels.append((car, box))
                break
    return labels


@lru_cache(maxsize=2)
def map_marker(oriented: bool) -> QPainterPath:
    """Same notched arrow as the Observer. A square carries no heading."""
    path = QPainterPath()
    if oriented:
        path.moveTo(0, -1)
        path.lineTo(0.72, 0.8)
        path.lineTo(0, 0.48)
        path.lineTo(-0.72, 0.8)
        path.closeSubpath()
    else:
        path.addRoundedRect(QRectF(-0.58, -0.58, 1.16, 1.16), 0.15, 0.15)
    return path


def _draw_car(p: QPainter, car: _Car, unit: float) -> None:
    radius = _RADIUS * unit
    transform = QTransform()
    transform.translate(car.x, car.y)
    transform.rotate(car.heading or 0)
    transform.scale(radius, radius)
    path = transform.map(map_marker(car.heading is not None))
    fill = MAP_ARROW_COLORS[car.arrow]
    pen = QPen(OVERLAY_INK, max(1.5, 3 * unit))
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.strokePath(path, pen)
    p.fillPath(path, fill)


def _draw_road(p: QPainter, circuit: _Circuit, projection: QTransform, unit: float) -> None:
    path = projection.map(circuit.path)
    # A dark edge keeps the road visible with a transparent panel over a bright sky.
    for colour, width in ((OVERLAY_INK, 6), (OVERLAY_LINE, 3.8)):
        pen = QPen(colour, unit * width)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.strokePath(path, pen)
    # A short perpendicular stripe at the timing line, including on reversed tracks.
    center = projection.map(circuit.start)
    across = QPointF(circuit.normal.x(), -circuit.normal.y()) * (5 * unit)
    p.setPen(QPen(OVERLAY_INK, 4 * unit))
    p.drawLine(center - across, center + across)
    p.setPen(QPen(OVERLAY_TEXT, 2 * unit))
    p.drawLine(center - across, center + across)


class TrackMapWindow(_LiveModuleWindow):
    """Fixed course, heading arrows and pit lane badges."""

    MODULE_ID = "track_map"

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        self._road_key: tuple[Any, ...] | None = None
        self._road = QImage()
        super().__init__(source, size=_SIZE, title="LFS Live - track map", opacity=opacity)

    def _area(self) -> QRectF:
        return QRectF(self.rect()).adjusted(self._px(5), self._px(23), -self._px(5), -self._px(6))

    def _build_view(self) -> _MapView:
        snap = self._snap
        if not snap or snap.get("capture_ended") or snap.get("insim_connected") is False:
            return _MapView(message=tr("Waiting for InSim"))
        track = snap.get("track")
        code = track.strip().upper() if isinstance(track, str) else ""
        if not code:
            return _MapView(message=tr("Waiting for InSim"))
        circuit = _circuit(code) if code.isascii() and code.isalnum() else None
        if not circuit:
            return _MapView(message=tr("Track reference unavailable"))
        area = self._area()
        projection = _projection(circuit, area, self._px(13))
        cars = _cars(snap, projection, area)
        return _MapView(code, cars, "" if cars else tr("Track position unavailable"))

    def _background(self, code: str) -> QImage:
        """Rasterise the static road only on a track, size or display scale change."""
        dpr = self.devicePixelRatioF()
        key = code, self.width(), self.height(), dpr
        if key != self._road_key:
            circuit = _circuit(code)
            assert circuit is not None
            image = QImage(
                round(self.width() * dpr),
                round(self.height() * dpr),
                QImage.Format.Format_ARGB32_Premultiplied,
            )
            image.setDevicePixelRatio(dpr)
            image.fill(0)
            painter = QPainter(image)
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                projection = _projection(circuit, self._area(), self._px(13))
                _draw_road(painter, circuit, projection, self._unit())
            finally:
                painter.end()
            self._road, self._road_key = image, key
        return self._road

    def _paint_content(self, p: QPainter, view: _MapView) -> None:
        self._draw_caption(p, tr("Track map").upper(), view.track, OVERLAY_DRIVER)
        area = self._area()
        if view.message:
            if not self.is_stale:
                self._draw_text(
                    p,
                    area,
                    _CENTER | int(Qt.TextFlag.TextWordWrap),
                    view.message,
                    self._caption_font(),
                    OVERLAY_CAPTION,
                )
            return
        p.drawImage(0, 0, self._background(view.track))
        unit = self._unit()
        for car in reversed(view.cars):
            _draw_car(p, car, unit)
        if not any(car.pit for car in view.cars):
            return
        font = self._font(9.5, QFont.Weight.Bold)
        p.setFont(font)
        for _, box in _pit_badges(view.cars, area, unit, QFontMetricsF(font)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(OVERLAY_TEXT)
            p.drawRoundedRect(box, 3 * unit, 3 * unit)
            p.setPen(OVERLAY_INK)
            p.drawText(box, _CENTER, "P")
