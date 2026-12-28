"""Lightweight live map. Keep the track still and rotate only the cars.

The whole circuit is the view by default. The layer itself can bring the
map closer: the magnifier in its corner switches the zoom controls on, so
that a stray click or turn of the wheel over the game changes nothing
until it is pressed. A closer view follows the observed car and stays north
up. It is kept as the metres of road it shows, so it means the same on
every circuit and at every size of the layer.

Between two snapshots every car goes on at its speed. Up close the road
flows under the observed one: it is a picture larger than the map, which is
moved and only now and then drawn again.

The theoretical line of the Analysis map can be drawn on the road. It is
off until the user asks for it in the settings of the layer.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QTransform,
)

from ....lfs_paths import settings_bool, settings_float
from ....telemetry.map_markers import (
    SplitLine,
    map_role,
    map_splits,
    race_position,
)
from ....telemetry.map_style import MAP_SECTOR_COLORS
from ....telemetry.observer_feed import track_outline
from ....telemetry.track.loader import cached_theoretical_line
from ....telemetry.track.table_cache import per_table
from ...i18n import tr, upper
from ...theme import (
    MAP_ARROW_COLORS,
    MAP_FINISH_COLOR,
    OVERLAY_CAPTION,
    OVERLAY_DRIVER,
    OVERLAY_GUIDE,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_TEXT,
)
from .._map_direction import direction_arrow
from .._map_road import pit_lane_path, pit_lane_pen, road_path, with_pit_bounds
from ..live_data_source import LiveDataSource, snapshot_observed_row
from ._pose import Pose, fine_pose, number, row_pose
from ._symbols import paint_car
from ._zoom import ZOOM_STEP, _ZoomWindow

_CENTER = int(Qt.AlignmentFlag.AlignCenter)
_SIZE = (244, 228)
_RADIUS = 5.8
#: The closest view, in metres across the shorter side of the map. An
#: arrow is then about as long as the car it stands for.
_MIN_SPAN_M = 60.0
#: On the whole circuit a car takes seconds to cross its own arrow: a picture
#: this often, in seconds, moves as evenly as every one the screen can show.
_WHOLE_S = 0.03
#: OutSim and InSim never have the observed car this far apart, in metres,
#: unless they speak of two different ones.
_ONE_CAR_M = 5.0


@dataclass(frozen=True, slots=True)
class _Placed:
    """A car of the snapshot on the road, in metres."""

    pose: Pose
    turned: bool  #: Is its heading known?
    position: int | None
    arrow: str
    pit: bool

    @property
    def priority(self) -> int:
        if self.arrow == "own":
            return 3
        if self.pit:
            return 2
        return 0 if self.arrow == "lap_behind" else 1


@dataclass(frozen=True, slots=True)
class _Car:
    """A car on the map, in pixels."""

    x: float
    y: float
    heading: int | None
    position: int | None
    arrow: str
    pit: bool

    @property
    def own(self) -> bool:
        return self.arrow == "own"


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


@per_table(12)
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


@per_table(12)
def _theoretical_line(code: str) -> QPainterPath | None:
    """The line of the other maps, in the coordinates of the road, or ``None``.

    The smoothest one inside the road, for no car and no driver in particular.
    Only a closed circuit has one worth drawing: an open area has no line to
    follow.
    """
    line = cached_theoretical_line(code)
    if line is None:
        return None
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(x, y) for x, y in line.tolist()]))
    return path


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


def _on_the_road(snap: Mapping[str, Any]) -> tuple[_Placed, ...]:
    """The cars whose place is known, the most important first."""
    mode = snap.get("session_mode")
    place = race_position(snapshot_observed_row(snap), mode)
    standings = snap.get("standings")
    cars = []
    for row in standings if isinstance(standings, list) else ():
        if not isinstance(row, Mapping):
            continue
        # A car on the pit lane can be off the main path, but a delayed
        # car has neither a valid node nor a fresh heading.
        pit = bool(row.get("in_pit"))
        turned = number(row.get("heading_rad")) is not None
        if row.get("node", 0) is None and not (pit and turned):
            continue
        pose = row_pose(row if turned else {**row, "heading_rad": 0.0})
        if pose is None:
            continue
        pos = race_position(row, mode)
        cars.append(_Placed(pose, turned, pos, map_role(row, place, pos), pit))
    # A packed grid must never hide the observed driver.
    return tuple(sorted(cars, key=lambda car: car.priority, reverse=True))


def _on_the_map(
    car: _Placed, after_s: float, aside: tuple[float, float], projection: QTransform, area: QRectF
) -> _Car | None:
    """That car *after_s* seconds later and moved *aside*, or ``None`` if it is off the map."""
    pose = car.pose.after(after_s) if after_s else car.pose
    x = (pose.x + aside[0]) * projection.m11() + projection.dx()
    y = (pose.y + aside[1]) * projection.m22() + projection.dy()
    if not area.contains(x, y):
        return None
    # LFS is counter-clockwise from north. Qt turns clockwise in screen space.
    heading = round(-math.degrees(pose.heading)) % 360 if car.turned else None
    return _Car(round(x * 2) / 2, round(y * 2) / 2, heading, car.position, car.arrow, car.pit)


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


class TrackMapWindow(_ZoomWindow):
    """Fixed course, heading arrows and pit lane badges."""

    MODULE_ID = "track_map"

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        self._road_key: tuple[Any, ...] | None = None
        self._road = QImage()
        self._timing_areas: tuple[QRectF, ...] = ()
        # What is in the middle of the road up close, as it was last drawn.
        self._road_at = (0.0, 0.0)
        # Metres of road a closer view shows, or ``None`` for the whole circuit.
        self._span: float | None = None
        # Where the observed car was last seen, and on which circuit.
        self._centre: tuple[str, float, float] | None = None
        # The cars of the last snapshot, and when the last picture was made.
        self._placed: tuple[_Placed, ...] = ()
        self._made_at = -math.inf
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

    def _has_zoom(self) -> bool:
        code = self._code()
        return bool(code) and _circuit(code) is not None

    def _zoom_area(self) -> QRectF:
        return self._area()

    def zoom(self, steps: float) -> None:
        """Bring the map closer by *steps* notches, or back when negative."""
        code = self._code()
        circuit = _circuit(code) if code else None
        if circuit is None or not steps:
            return
        fit = self._fit_span(circuit)
        span = min(fit, self._span or fit) / ZOOM_STEP ** max(-20.0, min(20.0, steps))
        self._set_span(None if span >= fit * (1 - 1e-6) else max(_MIN_SPAN_M, span))

    def fit_circuit(self) -> None:
        """Back to the whole circuit."""
        self._set_span(None)

    def _reset_zoom(self) -> None:
        self.fit_circuit()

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
        if name == "fit":
            return self._span is not None
        code = self._code()
        circuit = _circuit(code) if code else None
        if circuit is None:
            return False
        fit = self._fit_span(circuit)
        span = min(fit, self._span or fit)
        return span > _MIN_SPAN_M * (1 + 1e-6) if name == "in" else span < fit * (1 - 1e-6)

    # ----- View ----------------------------------------------------------

    def _ingest(self, snap: dict[str, Any]) -> None:
        self._placed = _on_the_road(snap)

    def _find_centre(self, code: str, after_s: float) -> tuple[float, float]:
        """Remember where the observed car is now: a closer view follows it.

        OutSim tells it better than InSim, but only of that car. Return how far
        apart they have it, so that the others are moved as much: the places of
        all the cars in one packet of InSim go together.
        """
        own = next((car.pose for car in self._placed if car.arrow == "own"), None)
        if own is None:
            return 0.0, 0.0
        here = own.after(after_s) if after_s else own
        self._centre = code, here.x, here.y
        fine = fine_pose(self._live("view_pose")) if self._in_step else None
        if fine is None:
            return 0.0, 0.0
        better = fine.after(self._source.pose_age_s)
        aside = better.x - here.x, better.y - here.y
        if math.hypot(*aside) > _ONE_CAR_M:
            return 0.0, 0.0
        self._centre = code, better.x, better.y
        return aside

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
        after_s = self._cars_age_s()
        aside = self._find_centre(code, after_s)
        frame = self._frame(code, circuit)
        projection = self._map_projection(circuit, frame)
        shown = (_on_the_map(car, after_s, aside, projection, area) for car in self._placed)
        cars = tuple(car for car in shown if car is not None)
        splits = map_splits(code, snap.get("split_nodes"))
        message = "" if cars else tr("Track position unavailable")
        return _MapView(code, cars, message, splits, frame)

    def _moving(self) -> bool:
        return any(car.pose.moves for car in self._placed)

    def _in_motion(self, view: _MapView) -> _MapView:
        if view.frame is None:
            return view
        # Nobody sees the road move by less than a quarter of a pixel.
        span, *place = view.frame
        step = span / min(self._area().width(), self._area().height()) / 4.0
        x, y = (round(metres / step) * step for metres in place)
        return replace(view, frame=(span, x, y))

    def _next_picture(self) -> None:
        shown = self._shown_state[1] if self._shown_state is not None else None
        whole = isinstance(shown, _MapView) and shown.frame is None
        now = self._source.moment
        if whole and 0.0 <= now - self._made_at < _WHOLE_S:
            return
        self._made_at = now
        super()._next_picture()

    def _background(
        self,
        code: str,
        splits: tuple[SplitLine, ...],
        frame: tuple[float, float, float] | None = None,
    ) -> QImage:
        """The road, drawn again only when the layout, the timing lines, the view or the
        display geometry changes. Up close it goes past the map on every side,
        and is drawn again when the middle of the map has left what is there."""
        dpr = self.devicePixelRatioF()
        room = self._road_room(frame)
        span = frame[0] if frame else None
        key = code, splits, self.width(), self.height(), dpr, span, self._guide
        moved = self._scrolled(frame)
        spare = self._area().left() - room.left()
        if key != self._road_key or max(abs(moved.x()), abs(moved.y())) > spare:
            circuit = _circuit(code)
            assert circuit is not None
            image = QImage(
                round(room.width() * dpr),
                round(room.height() * dpr),
                QImage.Format.Format_ARGB32_Premultiplied,
            )
            image.setDevicePixelRatio(dpr)
            image.fill(0)
            painter = QPainter(image)
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.translate(-room.topLeft())
                self._timing_areas = _draw_road(
                    painter,
                    circuit,
                    self._map_projection(circuit, frame),
                    self._unit(),
                    splits,
                    room if frame else self._area(),
                    _theoretical_line(code) if self._guide else None,
                )
            finally:
                painter.end()
            self._road, self._road_key = image, key
            if frame:
                self._road_at = frame[1:]
        return self._road

    def _road_room(self, frame: tuple[float, float, float] | None) -> QRectF:
        """What the picture of the road covers: the window, or up close more than the map."""
        if frame is None:
            return QRectF(self.rect())
        area, dpr = self._area(), self.devicePixelRatioF()
        spare = 0.4 * min(area.width(), area.height())
        room = area.adjusted(-spare, -spare, spare, spare)
        # On whole pixels of the screen: a road that stands still is sharp.
        x, y = (math.floor(place * dpr) / dpr for place in (room.left(), room.top()))
        return QRectF(QPointF(x, y), room.bottomRight())

    def _scrolled(self, frame: tuple[float, float, float] | None) -> QPointF:
        """How far the road goes, in pixels, from where it was drawn."""
        if frame is None:
            return QPointF()
        span, x, y = frame
        scale = min(self._area().width(), self._area().height()) / span
        return QPointF((self._road_at[0] - x) * scale, (y - self._road_at[1]) * scale)

    def _paint_road(self, p: QPainter, view: _MapView) -> tuple[QRectF, ...]:
        """Return where its timing lines are."""
        road = self._background(view.track, view.splits, view.frame)
        if view.frame is None:
            p.drawImage(0, 0, road)
            return self._timing_areas
        moved = self._scrolled(view.frame)
        p.save()
        # Up close the road runs past the map: keep it off the caption.
        p.setClipRect(self._area())
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(self._road_room(view.frame).topLeft() + moved, road)
        p.restore()
        return tuple(place.translated(moved) for place in self._timing_areas)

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
        timing = self._paint_road(p, view)
        unit = self._unit()
        for car in reversed(view.cars):
            paint_car(
                p,
                QPointF(car.x, car.y),
                _RADIUS * unit,
                car.heading,
                MAP_ARROW_COLORS[car.arrow],
                edge=max(0.75, 1.5 * unit),
            )
        if any(car.pit for car in view.cars):
            font = self._font(9.5)
            p.setFont(font)
            badges = _pit_badges(view.cars, area, unit, QFontMetricsF(font), timing)
            for _, box in badges:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(OVERLAY_TEXT)
                p.drawRoundedRect(box, 3 * unit, 3 * unit)
                p.setPen(OVERLAY_INK)
                p.drawText(box, _CENTER, "P")
        self._paint_controls(p)
