"""Lightweight live map. Keep the track still and rotate only the cars.

The whole circuit is the view by default. The layer itself can bring the
map closer: the magnifier in its corner switches the zoom controls on, so
that a stray click or turn of the wheel over the game changes nothing
until it is pressed. A closer view follows the observed car and stays north
up. It is kept as the metres of road it shows, so it means the same on
every circuit and at every size of the layer.

The theoretical line of the Analysis map can be drawn on the road. It is
off until the user asks for it in the settings of the layer.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from PySide6.QtCore import QEvent, QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QHelpEvent,
    QImage,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import QToolTip

from ....lfs_paths import settings_bool, settings_float
from ....telemetry.map_markers import (
    SplitLine,
    map_arrow,
    map_podium,
    map_splits,
    race_position,
)
from ....telemetry.map_style import MAP_SECTOR_COLORS
from ....telemetry.observer_feed import track_outline
from ....telemetry.track.loader import find_racing_line_csv
from ...i18n import tr, upper
from ...theme import (
    MAP_ARROW_COLORS,
    MAP_FINISH_COLOR,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_CARD,
    OVERLAY_DRIVER,
    OVERLAY_GUIDE,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_TEXT,
)
from .._map_direction import direction_arrow
from .._map_road import pit_lane_path, pit_lane_pen, road_path, with_pit_bounds
from ..live_data_source import LiveDataSource, snapshot_observed_row
from ..racing_line_loader import load_theoretical_line
from ._base import _LiveModuleWindow

_CENTER = int(Qt.AlignmentFlag.AlignCenter)
_SIZE = (244, 228)
_RADIUS = 5.8
#: One wheel notch or button press, as on the Analysis map.
_ZOOM_STEP = 1.25
#: The closest view, in metres across the shorter side of the map. An
#: arrow is then about as long as the car it stands for.
_MIN_SPAN_M = 60.0
#: Zoom controls, from the lower left corner. The first one switches the rest on.
_CONTROLS = ("adjust", "out", "in", "fit")


@dataclass(frozen=True, slots=True)
class _Car:
    x: float
    y: float
    heading: int | None
    position: int | None
    arrow: str
    pit: bool
    # On the podium of a race the observed car wears the colour of its place.
    own: bool = False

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
    splits: tuple[SplitLine, ...] = ()
    #: Metres across the shorter side of a closer view and the point in its
    #: middle, or ``None`` while the whole circuit is on show.
    frame: tuple[float, float, float] | None = None


@dataclass(frozen=True, slots=True)
class _Circuit:
    path: QPainterPath
    pit_lanes: QPainterPath
    bounds: QRectF
    start: SplitLine | None
    mean_width: float
    sections: dict[tuple[float, float], QLineF]
    closed: bool = False


def _finish(points: list[list[float]], index: int | None) -> SplitLine | None:
    """Closed paths begin at the line. An open road may end later or have no timing."""
    if index is None or not 0 <= index < len(points):
        return None
    x, y = points[index]
    before = points[max(0, index - 1)]
    after = points[min(len(points) - 1, index + 1)]
    dx, dy = after[0] - before[0], after[1] - before[1]
    length = max(0.001, math.hypot(dx, dy))
    return SplitLine(x, y, -dy / length, dx / length)


@lru_cache(maxsize=12)
def _circuit(code: str) -> _Circuit | None:
    """Reuse the Observer's world coordinates and finish line, including reversed layouts."""
    outline = track_outline(code)
    if not outline:
        return None
    points = outline["xy"]
    start = _finish(points, outline.get("finish_index", 0))
    sections = {}
    if edges := outline.get("edges"):
        lines = [QLineF(*edge) for edge in edges]
        path = road_path(lines, closed=outline["closed"])
        sections = {(x, y): line for (x, y), line in zip(points, lines, strict=True)}
    else:
        # Older tables have only the reference path.
        path = QPainterPath(QPointF(*points[0]))
        for x, y in points[1:]:
            path.lineTo(x, y)
        if outline["closed"]:
            path.closeSubpath()
    x0, y0, x1, y1 = outline["bounds"]
    pits = pit_lane_path(outline.get("pit_paths", ()))
    bounds = with_pit_bounds(QRectF(x0, y0, x1 - x0, y1 - y0), pits)
    return _Circuit(path, pits, bounds, start, outline["width"], sections, bool(outline["closed"]))


@lru_cache(maxsize=12)
def _theoretical_line(code: str) -> QPainterPath | None:
    """The line of the Analysis map, in the coordinates of the road, or ``None``.

    A geometric estimate from the corridor and the curvature of the circuit,
    for no car and no driver in particular. Only a closed road with edges has
    one worth drawing: an open area has no line to follow.
    """
    circuit = _circuit(code)
    table = find_racing_line_csv(code)
    if circuit is None or table is None or not circuit.closed or not circuit.sections:
        return None
    points = load_theoretical_line(table).points
    if len(points) < 3:
        return None
    line = QPainterPath(QPointF(*points[0]))
    for x, y in points[1:]:
        line.lineTo(x, y)
    return line


def _gate(
    circuit: _Circuit, line: SplitLine, projection: QTransform, minimum: float
) -> tuple[QPointF, QPointF, float]:
    """Use the local road centre and width, preserving the outward normal."""
    middle = QPointF(line.x, line.y)
    normal = QPointF(line.nx, line.ny)
    # Observer keys each timing line by the same centimetre-rounded PTH point.
    section = circuit.sections.get((round(line.x, 2), round(line.y, 2)))
    if section is not None and not section.isNull():
        middle = section.center()
        across = (section.p1() - section.p2()) / section.length()
        normal = -across if QPointF.dotProduct(normal, across) < 0 else across
        minimum = max(minimum, section.length() * projection.m11() / 2)
    return projection.map(middle), QPointF(normal.x(), -normal.y()), minimum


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


def _follow(area: QRectF, frame: tuple[float, float, float]) -> QTransform:
    """North up like the whole map, with the followed point in the middle."""
    span, x, y = frame
    scale = min(area.width(), area.height()) / span
    transform = QTransform()
    transform.translate(area.center().x(), area.center().y())
    transform.scale(scale, -scale)
    transform.translate(-x, -y)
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
                # The podium of a race keeps its colours whatever the gap.
                map_podium(pos) or map_arrow(row, place, pos),
                pit,
                bool(row.get("view")),
            )
        )
    # A packed grid must never hide the observed driver.
    return tuple(sorted(cars, key=lambda car: car.priority, reverse=True))


def _pit_badges(
    cars: tuple[_Car, ...],
    bounds: QRectF,
    unit: float,
    metrics: QFontMetricsF,
    timing: tuple[QRectF, ...] = (),
) -> list[tuple[_Car, QRectF]]:
    """Reserve car markers, timing lines and direction before placing pit badges."""
    r = _RADIUS * unit
    reserved = list(timing)
    reserved.extend(QRectF(car.x - r, car.y - r, 2 * r, 2 * r) for car in cars)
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


def _draw_road(
    p: QPainter,
    circuit: _Circuit,
    projection: QTransform,
    unit: float,
    splits: tuple[SplitLine, ...],
    area: QRectF,
    guide: QPainterPath | None = None,
) -> tuple[QRectF, ...]:
    """Paint the static map and cache its timing marks' footprints for pit badges."""
    if not circuit.pit_lanes.isEmpty():
        pit_path = projection.map(circuit.pit_lanes)
        p.strokePath(pit_path, pit_lane_pen(projection.m11()))
        p.strokePath(pit_path, pit_lane_pen(guide=True))
    path = projection.map(circuit.path)
    # A dark edge keeps the road visible with a transparent panel over a bright sky.
    if circuit.sections:
        # A long circuit can be thinner than one pixel in a small panel.
        # Reinforce its edges without changing the surface or the scale.
        rim = max(0.0, 2.4 * unit - circuit.mean_width * projection.m11())
        strokes = ((OVERLAY_INK, 2.2 * unit + rim), (OVERLAY_LINE.darker(110), rim))
    else:
        strokes = ((OVERLAY_INK, 6 * unit), (OVERLAY_LINE, 3.8 * unit))
    for colour, width in strokes:
        if width > 0:
            pen = QPen(colour, width)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.strokePath(path, pen)
    if circuit.sections:
        p.fillPath(path, OVERLAY_LINE)
    if guide is not None:
        # Under the timing marks and the arrows. The line takes under half the
        # road, so the surface stays in view while the whole circuit is on show,
        # and gets a dark rim once the road is wide enough to hold one.
        road = circuit.mean_width * projection.m11()
        width = min(1.3 * unit, max(0.9, road * 0.4))
        layers = [(OVERLAY_GUIDE, width)]
        if road >= 4 * width:
            layers.insert(0, (OVERLAY_INK, width + 1.4 * unit))
        drawn = projection.map(guide)
        for colour, stroke in layers:
            pen = QPen(colour, stroke)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.strokePath(drawn, pen)
    # Keep both ends visible past a car crossing the line, even at minimum
    # size. All timing marks stay in the road cache beneath the moving arrows.
    thickness = max(2.0, 2.4 * unit)
    colours = (MAP_FINISH_COLOR, *MAP_SECTOR_COLORS)
    timing = []
    for line, stripe in zip((circuit.start, *splits), colours, strict=False):
        if line is None:
            continue
        middle, normal, span = _gate(circuit, line, projection, 10 * unit)
        end = normal * span
        p.setPen(QPen(OVERLAY_INK, thickness + 2 * unit))
        p.drawLine(middle - end, middle + end)
        p.setPen(QPen(QColor(stripe), thickness))
        p.drawLine(middle - end, middle + end)
        pad = thickness / 2 + unit
        bounds = QRectF(middle - end, middle + end).normalized()
        timing.append(bounds.adjusted(-pad, -pad, pad, pad))
        if line is circuit.start:
            # At the finish the normal points to the driver's left. Keep this
            # order in screen space, including on the reversed layouts.
            arrow = direction_arrow(QLineF(middle + end, middle - end), area, unit)
            for ink, width in (
                (OVERLAY_INK, max(3.0, 4 * unit)),
                (QColor(stripe), max(1.5, 2 * unit)),
            ):
                pen = QPen(ink, width)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                p.strokePath(arrow, pen)
            if not arrow.isEmpty():
                pad = max(1.5, 2 * unit)
                timing.append(arrow.boundingRect().adjusted(-pad, -pad, pad, pad))
    return tuple(timing)


class TrackMapWindow(_LiveModuleWindow):
    """Fixed course, heading arrows and pit lane badges."""

    MODULE_ID = "track_map"

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        self._road_key: tuple[Any, ...] | None = None
        self._road = QImage()
        self._timing_areas: tuple[QRectF, ...] = ()
        # Metres of road a closer view shows, or ``None`` for the whole circuit.
        self._span: float | None = None
        # Where the observed car was last seen, and on which circuit.
        self._centre: tuple[str, float, float] | None = None
        # The zoom answers the mouse only while the user has switched it on.
        self._adjusting = False
        self._pressed_control = ""
        # The theoretical line on the road, when the user has asked for it.
        self._guide = False
        super().__init__(source, size=_SIZE, title="LFS Live - track map", opacity=opacity)
        if not self._example:
            stored = settings_float(self._settings().value(self._settings_key("span_m")), 0.0)
            if math.isfinite(stored) and stored > 0:
                self._span = max(_MIN_SPAN_M, stored)
            self._guide = settings_bool(
                self._settings().value(self._settings_key("theoretical_line")), False
            )

    def _area(self) -> QRectF:
        return QRectF(self.rect()).adjusted(self._px(5), self._px(23), -self._px(5), -self._px(6))

    def set_theoretical_line(self, on: bool) -> None:
        """Draw the theoretical line of the circuit on the road, or leave it out."""
        if bool(on) != self._guide:
            self._guide = bool(on)
            self._invalidate()

    # ----- Zoom ----------------------------------------------------------

    def _code(self) -> str:
        track = self._snap.get("track") if self._snap else None
        code = track.strip().upper() if isinstance(track, str) else ""
        return code if code.isascii() and code.isalnum() else ""

    def _fit_span(self, circuit: _Circuit) -> float:
        """Metres across the shorter side of the map while the whole circuit fits."""
        area = self._area()
        scale = _projection(circuit, area, self._px(13)).m11()
        return min(area.width(), area.height()) / max(scale, 1e-9)

    def _frame(self, code: str, circuit: _Circuit) -> tuple[float, float, float] | None:
        """The closer view to draw, or ``None`` for the whole circuit.

        Without a position of the observed car there is nothing to follow,
        and a short circuit on a large layer already shows less road.
        """
        if self._span is None or self._centre is None or self._centre[0] != code:
            return None
        if self._span >= self._fit_span(circuit) * (1 - 1e-6):
            return None
        return self._span, self._centre[1], self._centre[2]

    def _map_projection(
        self, circuit: _Circuit, frame: tuple[float, float, float] | None
    ) -> QTransform:
        area = self._area()
        return _follow(area, frame) if frame else _projection(circuit, area, self._px(13))

    def set_adjusting(self, on: bool) -> None:
        """Let the wheel and the buttons of the layer change the zoom, or not."""
        on = bool(on) and not self._locked and not self._example
        if on != self._adjusting:
            self._adjusting = on
            self.update()

    def zoom(self, steps: float) -> None:
        """Bring the map closer by *steps* notches, or back when negative."""
        code = self._code()
        circuit = _circuit(code) if code else None
        if circuit is None or not steps:
            return
        fit = self._fit_span(circuit)
        span = min(fit, self._span or fit) / _ZOOM_STEP ** max(-20.0, min(20.0, steps))
        self._set_span(None if span >= fit * (1 - 1e-6) else max(_MIN_SPAN_M, span))

    def fit_circuit(self) -> None:
        """Back to the whole circuit."""
        self._set_span(None)

    def _set_span(self, span: float | None) -> None:
        if span == self._span:
            return
        self._span = span
        if not self._example:
            key = self._settings_key("span_m")
            if span is None:
                self._settings().remove(key)
            else:
                self._settings().setValue(key, span)
        self._invalidate()

    def _can_zoom(self, name: str) -> bool:
        """Is there anything left for a zoom control to do?"""
        code = self._code()
        circuit = _circuit(code) if code else None
        if circuit is None:
            return False
        fit = self._fit_span(circuit)
        span = min(fit, self._span or fit)
        return span > _MIN_SPAN_M * (1 + 1e-6) if name == "in" else span < fit * (1 - 1e-6)

    # ----- Controls on the layer --------------------------------------------

    def _controls(self) -> dict[str, QRectF]:
        """The buttons on show, each with its place on the layer.

        Only the magnifier is there until it is pressed. The others then stay
        in view, to show that the zoom still answers. A locked layer has none:
        it does not see the mouse.
        """
        if self._locked or self._example or self._exporting:
            return {}
        code = self._code()
        if not code or _circuit(code) is None:
            return {}  # no circuit, nothing to bring closer
        side = max(17.0, self._px(18.0))
        gap = max(3.0, self._px(3.0))
        left = self._px(8.0)
        top = self.height() - self._px(9.0) - side
        names = _CONTROLS if self._adjusting else _CONTROLS[:1]
        return {
            name: QRectF(left + index * (side + gap), top, side, side)
            for index, name in enumerate(names)
        }

    def _control_at(self, pos: QPointF) -> str:
        for name, box in self._controls().items():
            if box.contains(pos):
                return name
        return ""

    def _control_tip(self, name: str) -> str:
        return {
            "adjust": tr("Change the map zoom"),
            "out": tr("Zoom out"),
            "in": tr("Zoom in"),
            "fit": tr("Full map"),
        }[name]

    def _activate(self, name: str) -> None:
        if name == "adjust":
            self.set_adjusting(not self._adjusting)
        elif name == "fit":
            self.fit_circuit()
        elif self._can_zoom(name):
            self.zoom(1 if name == "in" else -1)

    def set_locked(self, locked: bool) -> None:
        if locked:
            self._adjusting = False
            self._pressed_control = ""
        super().set_locked(locked)

    def hideEvent(self, event) -> None:
        if not self._reflagging:
            # Never left switched on where it cannot be seen.
            self._adjusting = False
        super().hideEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed_control = self._control_at(event.position())
            if self._pressed_control:
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._pressed_control:
            event.accept()  # a press on a button never drags the layer
        elif (
            self._drag_offset is None and not self._resizing and self._control_at(event.position())
        ):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        name, self._pressed_control = self._pressed_control, ""
        if not name:
            super().mouseReleaseEvent(event)
            return
        if self._control_at(event.position()) == name:
            self._activate(name)
        event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self._adjusting
            and not self._control_at(pos)
            and self._area().contains(pos)
        ):
            # As on the Analysis and Observer maps.
            self.fit_circuit()
            event.accept()
            return
        # Qt hands it on as a press: the second click of a quick pair on a
        # button counts like the first, and elsewhere it can start a drag.
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if not self._adjusting or self._locked or not delta:
            event.ignore()
            return
        self.zoom(delta / 120.0)
        event.accept()

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            name = self._control_at(QPointF(event.pos()))
            if name:
                QToolTip.showText(event.globalPos(), self._control_tip(name), self)
            else:
                QToolTip.hideText()
                event.ignore()
            return True
        return super().event(event)

    def _paint_controls(self, p: QPainter) -> None:
        controls = self._controls()
        if not controls:
            return
        unit = max(1.0, self._unit())
        for name, box in controls.items():
            armed = name == "adjust" and self._adjusting
            if name == "adjust":
                enabled = True
            elif name == "fit":
                enabled = self._span is not None
            else:
                enabled = self._can_zoom(name)
            back = QColor(OVERLAY_DRIVER if armed else OVERLAY_CARD)
            back.setAlpha(245)
            p.setPen(QPen(OVERLAY_BORDER, 1))
            p.setBrush(back)
            p.drawRoundedRect(box, 4 * unit, 4 * unit)
            ink = QColor(OVERLAY_INK if armed else OVERLAY_TEXT)
            if not enabled:
                ink.setAlphaF(0.32)
            pen = QPen(ink, max(1.6, 1.7 * unit))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            centre, reach = box.center(), box.width() * 0.26
            if name == "adjust":
                # A magnifier: the glass up and to the left, the handle down to the right.
                glass = QPointF(centre.x() - reach * 0.3, centre.y() - reach * 0.3)
                p.drawEllipse(glass, reach * 0.85, reach * 0.85)
                grip = QPointF(reach * 0.62, reach * 0.62)
                p.drawLine(glass + grip, glass + grip * 2.15)
            elif name == "fit":
                # The four corners of a frame around everything.
                for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    corner = QPointF(centre.x() + dx * reach, centre.y() + dy * reach)
                    p.drawLine(corner, QPointF(corner.x() - dx * reach * 0.7, corner.y()))
                    p.drawLine(corner, QPointF(corner.x(), corner.y() - dy * reach * 0.7))
            else:
                p.drawLine(
                    QPointF(centre.x() - reach, centre.y()), QPointF(centre.x() + reach, centre.y())
                )
                if name == "in":
                    p.drawLine(
                        QPointF(centre.x(), centre.y() - reach),
                        QPointF(centre.x(), centre.y() + reach),
                    )

    # ----- View ----------------------------------------------------------

    def _ingest(self, snap: dict[str, Any]) -> None:
        """Remember where the observed car is: a closer view follows it."""
        own = snapshot_observed_row(snap)
        code = self._code()
        if not own or not code:
            return
        # The same test as for an arrow: a delayed car has no fresh position.
        fresh = own.get("node", 0) is not None or (
            own.get("in_pit") and _number(own.get("heading_rad")) is not None
        )
        x, y = _number(own.get("x")), _number(own.get("y"))
        if fresh and x is not None and y is not None:
            self._centre = code, round(x, 2), round(y, 2)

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
        frame = self._frame(code, circuit)
        cars = _cars(snap, self._map_projection(circuit, frame), area)
        splits = map_splits(code, snap.get("split_nodes"))
        message = "" if cars else tr("Track position unavailable")
        return _MapView(code, cars, message, splits, frame)

    def _background(
        self,
        code: str,
        splits: tuple[SplitLine, ...],
        frame: tuple[float, float, float] | None = None,
    ) -> QImage:
        """Rebuild only when the layout, timing lines, view or display geometry changes."""
        dpr = self.devicePixelRatioF()
        key = code, splits, self.width(), self.height(), dpr, frame, self._guide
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
                area = self._area()
                if frame:
                    # Up close the road runs past the map: keep it off the caption.
                    painter.setClipRect(area)
                self._timing_areas = _draw_road(
                    painter,
                    circuit,
                    self._map_projection(circuit, frame),
                    self._unit(),
                    splits,
                    area,
                    _theoretical_line(code) if self._guide else None,
                )
            finally:
                painter.end()
            self._road, self._road_key = image, key
        return self._road

    def _paint_content(self, p: QPainter, view: _MapView) -> None:
        # A known circuit still has timing lines while waiting for positions.
        caption = view.message if view.track and view.message else upper(tr("Track map"))
        # A closer view says how much road it shows.
        note = f"{view.track} · {round(view.frame[0])} m" if view.frame else view.track
        self._draw_caption(p, caption, note, OVERLAY_DRIVER)
        area = self._area()
        if not view.track:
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
        p.drawImage(0, 0, self._background(view.track, view.splits, view.frame))
        unit = self._unit()
        for car in reversed(view.cars):
            _draw_car(p, car, unit)
        if any(car.pit for car in view.cars):
            font = self._font(9.5, QFont.Weight.Bold)
            p.setFont(font)
            badges = _pit_badges(view.cars, area, unit, QFontMetricsF(font), self._timing_areas)
            for _, box in badges:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(OVERLAY_TEXT)
                p.drawRoundedRect(box, 3 * unit, 3 * unit)
                p.setPen(OVERLAY_INK)
                p.drawText(box, _CENTER, "P")
        self._paint_controls(p)
