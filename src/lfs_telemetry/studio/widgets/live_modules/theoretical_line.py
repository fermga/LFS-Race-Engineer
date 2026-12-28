"""The theoretical line under the car, as an instrument of the dashboard.

The car stays where it is and the road comes towards it and turns, seen from
above and a little from behind, with the line painted on it. The finish, the
ends of the sectors and the way through the pits are those of the maps. When
the line no longer passes under the car, the ring lights up on the side where
it is. Below, how much of this lap was driven on it and, smaller, of the last
one.

From its last reading the car is taken on to the moment of each picture, at its
speed and in its turn, so that the road flows.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Any, NamedTuple

import numpy as np
from pyqtgraph.functions import arrayToQPolygonF
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPen,
    QPolygonF,
    QRadialGradient,
    QTransform,
)

from ....lfs_paths import settings_float
from ....signs import CAR_RADIUS, DIAL_GLASS, ROAD_DIAL, SIDE_LAMP_DEG
from ....telemetry.line_share import UNDER_M, LineFollower
from ....telemetry.map_markers import map_split_rows
from ....telemetry.map_pits import map_pit_paths
from ....telemetry.map_style import MAP_PIT_WIDTH_M
from ....telemetry.track.loader import cached_theoretical_line, cached_track_geometry
from ....telemetry.track.table_cache import per_table
from ...i18n import tr
from ...theme import (
    MAP_ARROW_COLORS,
    MAP_FINISH_COLOR,
    MAP_SECTOR_COLOR,
    OVERLAY_ABSENT,
    OVERLAY_CAPTION,
    OVERLAY_DRIVER,
    OVERLAY_GUIDE,
    OVERLAY_INK,
    OVERLAY_PIT_LANE,
    OVERLAY_ROAD,
    OVERLAY_ROAD_EDGE,
    OVERLAY_TEXT,
)
from .._format import NO_VALUE
from ..live_data_source import LiveDataSource, snapshot_observed_row
from ._base import CAPTION_PT
from ._pose import Pose, fine_pose, row_pose
from ._round import _SidesWindow
from ._symbols import paint_car
from ._zoom import ZOOM_STEP, _ZoomWindow

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)

#: Metres of road between the car and the top of the glass, and its limits.
AHEAD_M = ROAD_DIAL.ahead_m
_MIN_AHEAD_M = 40.0
_MAX_AHEAD_M = 250.0

#: Road and line are kept as points at most this far apart.
_STEP_M = 2.0
#: And drawn with points at least this far apart, in pixels of the design.
_APART = 4.0
#: The stretch round the car does until it has gone this far, or turned this much.
_NEAR_M = 5.0
_NEAR_RAD = 0.2


@dataclass(frozen=True, slots=True)
class _View:
    """What the window shows."""

    track: str = ""
    message: str = ""
    lap: int | None = None
    last: int | None = None
    pose: Pose | None = None
    in_pit: bool = False
    #: The rows of the racing table where the sectors of the session end.
    splits: tuple[int, ...] = ()


# ---------------------------------------------------------------------------
# The road
# ---------------------------------------------------------------------------


def _resampled(points: np.ndarray) -> np.ndarray:
    """A closed line as points at even steps. It still ends where it begins."""
    step = np.hypot(*np.diff(points, axis=0).T)
    at = np.concatenate(([0.0], np.cumsum(step)))
    even = np.linspace(0.0, at[-1], max(8, math.ceil(at[-1] / _STEP_M)))
    return np.column_stack([np.interp(even, at, points[:, axis]) for axis in (0, 1)])


def _rounded(edges: np.ndarray, *, closed: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Both edges of a road through the same nodes, but curved between them.

    The nodes are 3 to 18 m apart. Joined by straight lines, as on the maps, a
    hairpin seen from the car would be a polygon. A closed road ends where it
    begins. Also which of the points every node is.
    """
    nodes = len(edges)
    at = np.arange(nodes if closed else nodes - 1)[:, None] + np.arange(-1, 3)
    at = at % nodes if closed else at.clip(0, nodes - 1)
    before, start, end, after = (edges[at[:, k]] for k in range(4))
    widest = np.linalg.norm(end - start, axis=2).max(axis=1)
    count = np.maximum(1, np.ceil(widest / _STEP_M)).astype(int)
    first = np.cumsum(count) - count
    node = np.repeat(np.arange(len(at)), count)
    t = ((np.arange(node.size) - first[node]) / count[node])[:, None, None]
    a, b, c, d = before[node], start[node], end[node], after[node]
    # A Catmull-Rom spline.
    curve = b + t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))) / 2.0
    return np.concatenate((curve, end[-1:])), first


def _lane(path: Iterable[tuple[float, float]]) -> np.ndarray:
    """The two sides of a way through the pits. It opens from the road and closes into it."""
    points = np.array([*path], dtype=float)
    along = np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))))
    open_ = np.clip(np.minimum(along, along[-1] - along) / ROAD_DIAL.lane_opens_m, 0.0, 1.0)
    left = np.gradient(points, axis=0)[:, ::-1] * (-1.0, 1.0)
    left *= (MAP_PIT_WIDTH_M / 2.0 * open_ / np.maximum(np.hypot(*left.T), 1e-6))[:, None]
    return _rounded(np.stack((points + left, points - left), axis=1), closed=False)[0]


@dataclass(frozen=True, slots=True, eq=False)
class _Course:
    """A circuit as points in driving order. Road and line end where they begin."""

    edges: np.ndarray  # (N, 2, 2): left and right
    line: np.ndarray  # (M, 2)
    #: Which of the *edges* is every row of the racing table. The finish is the first.
    rows: np.ndarray
    #: The two sides of each way through the pits, like *edges*.
    pits: tuple[np.ndarray, ...] = ()


@per_table(4)
def _course(code: str) -> _Course | None:
    """``None`` for a track without a line to follow."""
    line = cached_theoretical_line(code)
    geometry = cached_track_geometry(code)
    if line is None or geometry is None or (sections := geometry.drive_edges()) is None:
        return None
    edges, rows = _rounded(sections)
    return _Course(edges, _resampled(line), rows, tuple(map(_lane, map_pit_paths(code, geometry))))


def _project(points: np.ndarray, scale: float) -> np.ndarray:
    """Metres to the right of the car and ahead of it, on the leaning ground."""
    q = points[..., 1] * scale + ROAD_DIAL.pivot
    z = np.maximum(1.0 + ROAD_DIAL.depth * q, 0.05)  # never behind the eye
    return np.stack((points[..., 0] * scale / z, -ROAD_DIAL.lean * q / z), axis=-1)


def _to_glass(pose: Pose, scale: float) -> QTransform:
    """The same, from the world."""
    ahead_x, ahead_y = -math.sin(pose.heading), math.cos(pose.heading)
    turned = QTransform(ahead_y, ahead_x, -ahead_x, ahead_y, 0.0, 0.0)
    lean, depth, pivot = ROAD_DIAL.lean, ROAD_DIAL.depth, ROAD_DIAL.pivot
    leaning = QTransform(
        *(scale, 0.0, 0.0),
        *(0.0, -lean * scale, depth * scale),
        *(0.0, -lean * pivot, 1.0 + depth * pivot),
    )
    return QTransform.fromTranslate(-pose.x, -pose.y) * turned * leaning


def _drawn(points: np.ndarray, numbers: np.ndarray) -> np.ndarray:
    """Which *points* of the glass to draw, of one path or of two side by side.

    From the first one on it to the last, with room for what the car goes until
    they are chosen again. Far away they are very close together, and only those
    of every second, fourth or eighth of their *numbers* do. They stay the same
    ones as the car comes nearer: with others each time the bend would tremble.
    """
    paths = points.reshape(len(points), -1)
    x, y = paths[:, ::2], paths[:, 1::2]
    on = np.flatnonzero(
        ((np.abs(x) < 1.7 * DIAL_GLASS) & (y > -1.2 * DIAL_GLASS) & (y < 2.0 * ROAD_DIAL.foot)).any(
            axis=1
        )
    )
    if on.size < 2:
        return on[:0]  # the car is far from the road
    shown = np.arange(on[0], on[-1] + 1)
    apart = np.abs(np.gradient(paths[shown], axis=0)).max(axis=1)
    every = 1 << np.log2(np.clip(_APART / np.maximum(apart, 1e-6), 1.0, 16.0)).astype(int)
    kept = numbers[shown] % every == 0
    kept[[0, -1]] = True
    return shown[kept]


def _outline(*paths: np.ndarray) -> QPolygonF:
    """Along the first path, and back along the second if there is one."""
    points = np.concatenate((paths[0], *(path[::-1] for path in paths[1:])))
    if not points.size:
        return QPolygonF()  # there is none of it on the glass
    return arrayToQPolygonF(points[:, 0], points[:, 1])


class _Ground(NamedTuple):
    """What there is round the car, in metres of the world or in pixels of the glass."""

    road: tuple[QPolygonF, ...]
    pits: tuple[QPolygonF, ...]
    #: The edges of both, as lines.
    sides: tuple[QPolygonF, ...]
    #: Painted across the road: where each sector ends and, in white with its
    #: dark squares, the finish.
    sectors: tuple[QPolygonF, ...]
    finish: tuple[QPolygonF, ...]
    squares: tuple[QPolygonF, ...]
    #: The line as a ribbon, and under it a wider one that is its dark edge.
    dark: tuple[QPolygonF, ...]
    line: tuple[QPolygonF, ...]

    def on(self, glass: QTransform) -> _Ground:
        return _Ground(*(tuple(map(glass.map, shapes)) for shapes in self))


def _ground(
    course: _Course,
    road: np.ndarray,
    way: np.ndarray,
    pose: Pose,
    scale: float,
    splits: tuple[int, ...] = (),
) -> _Ground:
    """What there is round a car of these points of the road and of the line.

    *splits* are the rows of the racing table where a sector ends.
    """
    ahead_x, ahead_y = -math.sin(pose.heading), math.cos(pose.heading)
    turned = np.array(((ahead_y, ahead_x), (-ahead_x, ahead_y)))
    here = pose.x, pose.y

    def wide(seen: np.ndarray) -> np.ndarray:
        """Metres of a pixel: paint is as wide at every zoom, and wider far away."""
        return np.maximum(1.0, 0.4 + seen[..., 1:] * scale / ROAD_DIAL.line_far) / scale

    edges, line = course.edges[road], course.line[way]
    edges = edges[_drawn(_project((edges - here) @ turned, scale), road)]
    tarmac, pits = [edges] if len(edges) else [], []
    reach = (ROAD_DIAL.top - ROAD_DIAL.pivot) / scale
    for lane in course.pits:
        seen = (lane - here) @ turned
        # The rest of it is behind the eye or out of sight.
        near = np.flatnonzero(
            ((seen[..., 1] > -0.3 * reach) & (np.abs(seen) < 2.0 * reach).all(axis=2)).all(axis=1)
        )
        for part in np.split(near, np.flatnonzero(np.diff(near) > 1) + 1):
            if part.size > 1:
                shown = part[_drawn(_project(seen[part], scale), part)]
                pits.append(lane[shown])

    def paint(at: int, half: float, squares: int = 1) -> np.ndarray:
        """Points across the road, *squares* from edge to edge, in three rows ahead."""
        left, right = course.edges[at]
        across = right - left
        along = np.array((-across[1], across[0])) / max(math.hypot(*across), 1e-6)
        along *= half * wide(((left + right) / 2.0 - here) @ turned)
        steps = np.linspace(0.0, 1.0, squares + 1)[:, None, None]
        return left + steps * across + np.array((-1.0, 0.0, 1.0))[:, None] * along

    ends = [paint(at, ROAD_DIAL.sector) for at in course.rows[[*splits]] if at in road]
    finish = [paint(0, ROAD_DIAL.finish, ROAD_DIAL.squares)] if 0 in road else []
    squares = [grid[n : n + 2, n % 2 : n % 2 + 2] for grid in finish for n in range(len(grid) - 1)]

    seen = (line - here) @ turned
    across = np.gradient(line, axis=0)[:, ::-1] * (1.0, -1.0)
    across *= wide(seen) / np.maximum(np.hypot(across[:, :1], across[:, 1:]), 1e-6)
    shown = _drawn(_project(seen, scale), way)
    line, across = line[shown], across[shown]
    dark, light = (
        (_outline(line - across * half, line + across * half),)
        for half in (ROAD_DIAL.line_edge, ROAD_DIAL.line)
    )

    def surface(shapes: list[np.ndarray]) -> tuple[QPolygonF, ...]:
        return tuple(_outline(shape[:, 0], shape[:, -1]) for shape in shapes)

    sides = tuple(_outline(shape[:, side]) for shape in (*pits, *tarmac) for side in (0, 1))
    return _Ground(
        surface(tarmac),
        surface(pits),
        sides,
        surface(ends),
        surface(finish),
        surface(squares),
        dark,
        light,
    )


@dataclass(frozen=True, slots=True)
class _Scene:
    """What is behind the glass at one moment, in pixels of the design from its centre."""

    ground: _Ground
    #: How far the line is from the middle of the car, and on which side of it.
    offset_m: float
    on_right: bool


class TheoreticalLineWindow(_SidesWindow, _ZoomWindow):
    """The road ahead with the theoretical line, and how much of the lap runs on it."""

    MODULE_ID = "theoretical_line"
    TITLE = "LFS Live - theoretical line"
    FOOT = ROAD_DIAL.foot
    CONTROLS = ("adjust", "out", "in")

    def __init__(self, source: LiveDataSource, *, opacity: float = 0.85) -> None:
        self._ahead_m = AHEAD_M
        # The car on the road and on the line, and what there is round it: for
        # which circuit, zoom and sectors, where the car was, and the shapes.
        self._followed = ""
        self._on_road: LineFollower | None = None
        self._on_line: LineFollower | None = None
        self._near: tuple[tuple[object, ...], Pose, _Ground] | None = None
        super().__init__(source, opacity=opacity)
        if not self._example:
            stored = settings_float(self._settings().value(self._settings_key("ahead_m")), 0.0)
            if math.isfinite(stored) and stored > 0:
                self._ahead_m = max(_MIN_AHEAD_M, min(_MAX_AHEAD_M, stored))

    # ----- Zoom ----------------------------------------------------------

    def _code(self) -> str:
        track = self._snap.get("track") if self._snap else None
        code = track.strip().upper() if isinstance(track, str) else ""
        return code if code.isascii() and code.isalnum() else ""

    def _has_zoom(self) -> bool:
        code = self._code()
        return bool(code) and _course(code) is not None

    def zoom(self, steps: float) -> None:
        self._show_ahead(self._ahead_m / ZOOM_STEP ** max(-20.0, min(20.0, steps)))

    def _reset_zoom(self) -> None:
        self._show_ahead(AHEAD_M)

    def _show_ahead(self, metres: float) -> None:
        metres = max(_MIN_AHEAD_M, min(_MAX_AHEAD_M, metres))
        if metres == self._ahead_m:
            return
        self._ahead_m = metres
        if not self._example:
            self._settings().setValue(self._settings_key("ahead_m"), metres)
        self._invalidate()

    def _can_zoom(self, name: str) -> bool:
        return self._ahead_m > _MIN_AHEAD_M if name == "in" else self._ahead_m < _MAX_AHEAD_M

    def _control_place(self, index: int, side: float) -> QPointF:
        """In the corners the round face leaves free. The fourth one is the resize grip."""
        near = self._px(3.0)
        x, y = self.width() - near - side, self.height() - near - side
        return (QPointF(near, y), QPointF(near, near), QPointF(x, near))[index]

    # ----- View ----------------------------------------------------------

    def _ingest(self, snap: dict[str, Any]) -> None:
        self._source.line_share.update(snap)

    def _build_view(self) -> _View:
        snap = self._snap
        if not snap or snap.get("capture_ended") or snap.get("insim_connected") is False:
            return _View(message=tr("Waiting for InSim"))
        code = self._code()
        if not code:
            return _View(message=tr("Waiting for InSim"))
        if _course(code) is None:
            return _View(message=tr("Track reference unavailable"))
        own = snapshot_observed_row(snap)
        pose = fine_pose(self._live("view_pose")) or row_pose(own) if own else None
        if own is None or pose is None:
            return _View(message=tr("Track position unavailable"))
        lap, last = self._source.line_share.shares()
        splits = map_split_rows(code, snap.get("split_nodes"))
        return _View(code, "", lap, last, pose, bool(own.get("in_pit")), splits)

    def _moving(self) -> bool:
        return self._build_view().pose is not None

    def _in_motion(self, view: _View) -> _View:
        if view.pose is None:
            return view
        age = self._source.pose_age_s if view.pose.fine else self._source.cars_age_s
        return replace(view, pose=view.pose.after(age))

    # ----- The ground ------------------------------------------------------

    def _around(
        self, course: _Course, code: str, pose: Pose, splits: tuple[int, ...] = ()
    ) -> _Ground:
        """The ground round the car, a little more of it than is seen."""
        key = code, self._ahead_m, splits
        if self._near is not None:
            of, then, ground = self._near
            if (
                of == key
                and math.hypot(pose.x - then.x, pose.y - then.y) < _NEAR_M
                and abs(math.remainder(pose.heading - then.heading, math.tau)) < _NEAR_RAD
            ):
                return ground
        if code != self._followed or self._on_road is None or self._on_line is None:
            self._followed = code
            self._on_road = LineFollower(course.edges.mean(axis=1))
            self._on_line = LineFollower(course.line)
        along = self._on_road.locate(pose.x, pose.y).along_m
        # The road that is seen is the one the car points along: the one behind
        # it after a spin, and both ways across the track.
        start, *_, end = course.edges[self._on_road.stretch(along, 1.0, 1.0)].mean(axis=1)
        way = (end - start) @ (-math.sin(pose.heading), math.cos(pose.heading))
        way /= math.dist(start, end)
        far, near = 2.0 * self._ahead_m, 0.3 * self._ahead_m
        back, ahead = far if way < 0.5 else near, far if way > -0.5 else near
        on_line = self._on_line.locate(pose.x, pose.y).along_m
        ground = _ground(
            course,
            self._on_road.stretch(along, back, ahead),
            self._on_line.stretch(on_line, back, ahead),
            pose,
            self._scale(),
            splits,
        )
        self._near = key, pose, ground
        return ground

    def _scale(self) -> float:
        """Pixels of the design for one metre, where the ground turns."""
        return (ROAD_DIAL.top - ROAD_DIAL.pivot) / self._ahead_m

    def _scene(
        self, course: _Course, code: str, pose: Pose, splits: tuple[int, ...] = ()
    ) -> _Scene:
        """The ground round the car, turned with it."""
        ground = self._around(course, code, pose, splits).on(_to_glass(pose, self._scale()))
        assert self._on_line is not None
        spot = self._on_line.locate(pose.x, pose.y)
        aside = (spot.x - pose.x) * math.cos(pose.heading)
        aside += (spot.y - pose.y) * math.sin(pose.heading)
        return _Scene(ground, abs(spot.offset_m), aside > 0.0)

    # ----- Painting ---------------------------------------------------------

    def _look(self) -> tuple[Any, ...]:
        return (self._ahead_m,)

    def _paint_mask(self, p: QPainter) -> None:
        """What of the road is seen. Without a card it melts into the scenery."""
        self._to_design(p)
        solid, clear = QColor(OVERLAY_INK), QColor(OVERLAY_INK)  # only how solid counts
        solid.setAlpha(255)
        clear.setAlpha(0)
        fade = QRadialGradient(QPointF(), DIAL_GLASS)
        fade.setColorAt(0.78, solid)
        fade.setColorAt(1.0, clear)
        p.fillPath(self._glass(), fade)
        foot = QLinearGradient(0.0, self.FOOT - 10.0, 0.0, self.FOOT)
        foot.setColorAt(0.0, solid)
        foot.setColorAt(1.0, clear)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        p.fillRect(QRectF(-DIAL_GLASS, self.FOOT - 10.0, 2 * DIAL_GLASS, 12.0), foot)

    def _paint_front(self, p: QPainter) -> None:
        """What the road passes under: the car and the edge of the glass."""
        p.save()
        self._to_design(p)
        at = QPointF(0.0, ROAD_DIAL.car_y)
        paint_car(p, at, CAR_RADIUS, 0.0, MAP_ARROW_COLORS["own"], edge=1.5)
        p.restore()
        self._paint_rim(p)

    def _paint_road(self, p: QPainter, scene: _Scene) -> None:
        """Road and line, up to the edge of the glass."""
        if not self._edged():
            p.save()
            self._to_design(p)
            p.setClipPath(self._glass())  # the rim covers its steps
            _paint_on_glass(p, scene.ground)
            p.restore()
            return
        mask = self._still(p, self._paint_mask)
        at = QPointF(mask.offset()) / mask.devicePixelRatio()
        layer = QImage(mask.size(), QImage.Format.Format_ARGB32_Premultiplied)
        layer.setDevicePixelRatio(mask.devicePixelRatio())
        layer.fill(0)
        brush = QPainter(layer)
        brush.setRenderHints(p.renderHints())
        brush.save()
        brush.translate(-at)
        self._to_design(brush)
        _paint_on_glass(brush, scene.ground)
        brush.restore()
        brush.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        brush.drawImage(0, 0, mask)
        brush.end()
        p.drawImage(at, layer)

    def _paint_content(self, p: QPainter, view: _View) -> None:
        middle = QRectF(self.rect()).center()
        px = self._px
        self._paint_ground(p)
        course = _course(view.track) if view.track else None
        if course is None or view.pose is None:
            self._draw_still(p, self._paint_rim)
            if not self.is_stale:
                room = QRectF(middle.x() - px(62), middle.y() - px(40), px(124), px(80))
                flags = _CENTRE | int(Qt.TextFlag.TextWordWrap)
                self._draw_text(p, room, flags, view.message, self._caption_font(), OVERLAY_CAPTION)
            return
        scene = self._scene(course, view.track, view.pose, view.splits)
        self._paint_road(p, scene)
        self._draw_still(p, self._paint_front)
        out = scene.offset_m - UNDER_M
        if out > 0.0 and not view.in_pit:
            # Longer the farther out from under the car the line is.
            self._light(
                p,
                OVERLAY_GUIDE,
                on_right=scene.on_right,
                half_deg=SIDE_LAMP_DEG * min(1.0, 0.3 + out / 4.0),
                strength=min(1.0, out / ROAD_DIAL.lit_m),
            )
        self._paint_figures(p, view, under=out <= 0.0)
        if self._adjusting:
            top = QRectF(middle.x() - px(40), middle.y() - px(76), px(80), px(14))
            text = f"{round(self._ahead_m)} m"
            self._draw_text(p, top, _CENTRE, text, self._font(CAPTION_PT), OVERLAY_DRIVER)
        self._paint_controls(p)

    def _paint_figures(self, p: QPainter, view: _View, *, under: bool) -> None:
        middle = QRectF(self.rect()).center()
        px = self._px
        known = view.lap is not None
        colour = OVERLAY_ABSENT if not known else OVERLAY_GUIDE if under else OVERLAY_TEXT
        this = QRectF(middle.x() - px(40), middle.y() + px(52), px(80), px(24))
        text = f"{view.lap}%" if known else NO_VALUE
        self._draw_text(p, this, _CENTRE, text, self._font(18.0, clock=known), colour)
        if view.last is not None:
            last = QRectF(middle.x() - px(40), middle.y() + px(74), px(80), px(14))
            text = f"{view.last}%"
            self._draw_text(p, last, _CENTRE, text, self._font(CAPTION_PT), OVERLAY_CAPTION)


def _paint_on_glass(p: QPainter, ground: _Ground) -> None:
    # The surfaces cover the inner half of the edges, and all of them where the
    # way to the pits leaves the road: it opens there as in the circuit.
    edge = QPen(OVERLAY_ROAD_EDGE, 2.6)
    edge.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    edge.setCapStyle(Qt.PenCapStyle.FlatCap)
    p.setPen(edge)
    for side in ground.sides:
        p.drawPolyline(side)
    p.setPen(Qt.PenStyle.NoPen)
    for shapes, colour in (
        (ground.pits, OVERLAY_PIT_LANE),
        (ground.road, OVERLAY_ROAD),
        (ground.sectors, QColor(MAP_SECTOR_COLOR)),
        (ground.finish, QColor(MAP_FINISH_COLOR)),
        (ground.squares, OVERLAY_INK),
        (ground.dark, OVERLAY_INK),
        (ground.line, OVERLAY_GUIDE),
    ):
        p.setBrush(colour)
        for shape in shapes:
            p.drawPolygon(shape, Qt.FillRule.WindingFill)
