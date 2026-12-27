"""The dial of the theoretical line, on the overlay and on the engineer's page.

Pinned here:

* the car stays and the road comes towards it and turns, whichever way it points;
* the finish, the ends of the sectors and the way through the pits are those of the maps;
* the lamp of a side is lit when the line is out from under the car on that side;
* between two readings the road flows, and it stands still when the game does;
* the zoom is changed on the layer, only after its magnifier, and is remembered;
* the page draws the same road at the same place.
"""

from __future__ import annotations

import dataclasses
import itertools
import json
import math
import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QWheelEvent

from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.signs import DIAL_GLASS, DIAL_LAMPS, ROAD_DIAL, SIDE_LAMP_DEG
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import (
    MAP_ARROW_COLORS,
    MAP_FINISH_COLOR,
    MAP_SECTOR_COLOR,
    OVERLAY_GUIDE,
    OVERLAY_PIT_LANE,
    OVERLAY_ROAD,
)
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import _zoom, theoretical_line
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules._pose import Pose
from lfs_telemetry.studio.widgets.live_modules.theoretical_line import (
    AHEAD_M,
    TheoreticalLineWindow,
    _course,
    _resampled,
    _rounded,
)
from lfs_telemetry.telemetry.map_markers import map_split_rows, map_splits
from lfs_telemetry.telemetry.map_style import MAP_PIT_WIDTH_M
from lfs_telemetry.telemetry.observer_feed import track_outline
from lfs_telemetry.telemetry.radar import CAR_WIDTH_M
from lfs_telemetry.telemetry.track.loader import cached_theoretical_line, cached_track_geometry
from tests.studio._live_fixtures import (
    ManualClock,
    dispose,
    go_stale,
    next_picture,
    real_snapshot,
    show,
)
from tests.test_observer_server import _DRIVER_DOM, _run_page_script

#: Points of the line of Blackwood: on its back straight, in its first corner and in its chicane.
PLACES = (40, 130, 300)
#: The time of each snapshot. The same one again is the snapshot on show.
_STAMPS = itertools.count(1)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def clock():
    return ManualClock()


@pytest.fixture()
def source(qapp, clock):
    return LiveDataSource(clock=clock)


@pytest.fixture()
def make(source):
    made = []

    def build(source=source, **options):
        made.append(TheoreticalLineWindow(source, **options))
        return made[-1]

    yield build
    dispose(*made)


@pytest.fixture()
def win(make):
    return show(make())


def _on_line(n: int, right_m: float = 0.0, turn_deg: float = 0.0, track="BL1") -> Pose:
    """A car at a point of the line, *right_m* to its right and turned from it."""
    here, there = cached_theoretical_line(track)[[n, n + 1]]
    ahead_x, ahead_y = (there - here) / math.dist(here, there)
    return Pose(
        float(here[0] + ahead_y * right_m),
        float(here[1] - ahead_x * right_m),
        math.atan2(-ahead_x, ahead_y) + math.radians(turn_deg),
    )


def _told(pose: Pose) -> dict[str, float]:
    """*pose* as the capture tells it, from OutSim."""
    keys = ("x", "y", "heading_rad", "vx_ms", "vy_ms", "yaw_rate")
    return dict(zip(keys, dataclasses.astuple(pose)[:6], strict=True))


def _snap(pose: Pose | None, *, own: dict | None = None, **more) -> dict:
    fine = _told(pose) if pose else None
    snap = real_snapshot(**({"track": "BL1", "view_pose": fine, "ts": next(_STAMPS)} | more))
    next(row for row in snap["standings"] if row["view"]).update(own or {})
    return snap


def _lamp(win, image, on_right: bool, deg: float = 0.0):
    """The colour of a lamp, *deg* above the middle of its side."""
    unit, turn = image.width() / win._default_size[0], math.radians(deg)
    across = math.cos(turn) * (1 if on_right else -1)
    x, y = across * DIAL_LAMPS, -math.sin(turn) * DIAL_LAMPS
    return image.pixelColor(
        int(image.width() / 2 + x * unit), int(image.height() / 2 + y * unit)
    ).getRgb()[:3]


GUIDE = OVERLAY_GUIDE.getRgb()[:3]


def _points(shape) -> np.ndarray:
    return np.array([(point.x(), point.y()) for point in shape])


def _edges(scene) -> tuple[np.ndarray, np.ndarray]:
    """The left and the right edge of the road on the glass, from the foot up."""
    left, right = scene.ground.sides[-2:]
    return _points(left), _points(right)


def _middle(ribbon) -> np.ndarray:
    """The line that *ribbon* is wide round: out along one side, and back along the other."""
    points = _points(ribbon)
    half = len(points) // 2
    return (points[:half] + points[: half - 1 : -1]) / 2.0


# ---------------------------------------------------------------------------
# The road
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("place", PLACES)
def test_the_road_comes_from_the_foot_and_passes_under_the_car(win, place):
    scene = win._scene(_course("BL1"), "BL1", _on_line(place))
    # The line passes under the middle of the car, and the road has an edge on each side.
    sides = _edges(scene)
    left, line, right = (
        np.interp(-ROAD_DIAL.car_y, -path[:, 1], path[:, 0])
        for path in (sides[0], _middle(scene.ground.line[0]), sides[1])
    )
    assert left < -5.0 and abs(line) < 0.5 and right > 5.0
    assert scene.offset_m < 0.05
    # From behind the car to beyond the top of the glass: further up is further ahead.
    for side in sides:
        assert side[0, 1] > ROAD_DIAL.foot and side[-1, 1] < ROAD_DIAL.car_y - 40.0
    # Its dark edge goes along with it, a little wider.
    dark, line = (_middle(ribbon[0]) for ribbon in (scene.ground.dark, scene.ground.line))
    np.testing.assert_allclose(dark, line, atol=0.2)


def test_the_road_is_seen_the_way_the_car_points(win):
    """After a spin it is the one behind, and across the track there is some on both sides."""
    course, straight = _course("BL1"), PLACES[0]
    for turn_deg in (0.0, 180.0):
        scene = win._scene(course, "BL1", _on_line(straight, turn_deg=turn_deg))
        tops = [side[:, 1].min() for side in _edges(scene)]
        assert max(tops) < -DIAL_GLASS + 25.0, turn_deg
    scene = win._scene(course, "BL1", _on_line(straight, turn_deg=90.0))
    for side in _edges(scene):
        assert side[:, 0].min() < -DIAL_GLASS / 2 and side[:, 0].max() > DIAL_GLASS / 2


@pytest.mark.parametrize("away_m", [150.0, 400.0, 5000.0])
def test_a_car_far_from_the_road_has_none_on_its_glass(win, source, away_m):
    """In the garage of another layout, for instance. The layer once went blank for good."""
    source.feed(_snap(_on_line(PLACES[0], away_m)))
    image = win.render_to_image()
    assert not win.is_stale and win._build_view().pose is not None
    assert _lamp(win, image, False) == GUIDE, "the line is over there"
    middle = image.pixelColor(image.width() // 2, image.height() // 3).getRgb()[:3]
    assert middle != OVERLAY_ROAD.getRgb()[:3]
    source.feed(_snap(_on_line(PLACES[0])))
    image = win.render_to_image()
    assert not win.is_stale and _lamp(win, image, False) != GUIDE


def test_what_is_kept_of_the_road_is_the_road_the_car_has_reached(win):
    """The points round the car serve for a few metres. They must never show another place."""
    course = _course("BL1")
    for n in range(PLACES[1] - 20, PLACES[1] + 20):
        for turn_deg in (0.0, 9.0):
            pose = _on_line(n, 0.4, turn_deg)
            seen, win._near = win._scene(course, "BL1", pose), None
            afresh = win._scene(course, "BL1", pose)
            for path, other in zip(_edges(seen), _edges(afresh), strict=True):
                rows = np.arange(-60.0, ROAD_DIAL.foot, 5.0)
                across = [np.interp(-rows, -p[:, 1], p[:, 0]) for p in (path, other)]
                np.testing.assert_allclose(*across, atol=1.0, err_msg=f"{n} {turn_deg}")


def test_further_away_everything_is_smaller_and_the_zoom_brings_it_closer(win):
    course, pose = _course("BL1"), _on_line(PLACES[0])

    def width(level: float) -> float:
        sides = _edges(win._scene(course, "BL1", pose))
        ends = [np.interp(-level, -side[:, 1], side[:, 0]) for side in sides]
        return ends[1] - ends[0]

    near, far = width(ROAD_DIAL.car_y), width(-40.0)
    assert far < 0.75 * near
    win.zoom(3)
    assert width(ROAD_DIAL.car_y) == pytest.approx(near * _zoom.ZOOM_STEP**3, rel=0.03)


@pytest.mark.parametrize("track", ["BL1", "SO3", "KY4"])
def test_road_and_line_are_fine_enough_to_be_seen_from_the_car(track):
    nodes = cached_track_geometry(track).drive_edges()
    (edges, rows), line = _rounded(nodes), _resampled(cached_theoretical_line(track))
    for points in (edges[:, 0], edges[:, 1], line):
        assert np.hypot(*np.diff(points, axis=0).T).max() < 2.6
    # Every node of the road is on the curve, and road and line still close.
    np.testing.assert_allclose(edges[rows], nodes, atol=1e-9)
    np.testing.assert_allclose(edges[0], edges[-1])
    np.testing.assert_allclose(line[0], line[-1])


# ---------------------------------------------------------------------------
# What the maps mark: the finish, the sectors and the pits
# ---------------------------------------------------------------------------

#: The splits of Blackwood, as InSim numbers them.
SPLITS = [94, 254]


def _before(middle: np.ndarray, metres: float, track: str = "BL1") -> Pose:
    """A car on the line, *metres* before it gets to a place of the road."""
    line = cached_theoretical_line(track)[:-1]
    n = int(np.argmin(np.hypot(*(line - middle).T)))
    while metres > 0.0:
        metres -= math.dist(line[n], line[n - 1])
        n -= 1
    return _on_line(n % len(line), track=track)


def _corners(mark) -> np.ndarray:
    """Of a mark across the road: the near ones from left to right, and the far ones back."""
    points = _points(mark)
    half = len(points) // 2
    return points[[0, half - 1, half, -1]]


def _marks(scene) -> tuple[int, int, int]:
    return tuple(
        len(shapes) for shapes in (scene.ground.sectors, scene.ground.finish, scene.ground.squares)
    )


def test_the_finish_and_the_sectors_are_across_the_road_where_the_maps_have_them(win):
    course, rows = _course("BL1"), map_split_rows("BL1", SPLITS)
    assert len(rows) == 2
    for row, want in ((0, (0, 1, ROAD_DIAL.squares)), (rows[0], (1, 0, 0)), (rows[1], (1, 0, 0))):
        section = cached_track_geometry("BL1").drive_edges()[row]
        pose = _before(section.mean(axis=0), 25.0)
        scene = win._scene(course, "BL1", pose, rows)
        assert _marks(scene) == want
        near_left, near_right, far_right, far_left = _corners(
            (scene.ground.finish or scene.ground.sectors)[0]
        )
        # From one edge of the road to the other, ahead of the car.
        for corners, side in (((near_left, far_left), 0), ((near_right, far_right), 1)):
            x, y = np.mean(corners, axis=0)
            edge = _edges(scene)[side]
            assert x == pytest.approx(np.interp(-y, -edge[:, 1], edge[:, 0]), abs=1.0)
        assert far_left[1] < near_left[1] < ROAD_DIAL.car_y
        # There, and not a node before or after.
        there = theoretical_line._to_glass(pose, win._scale()).map(QPointF(*section.mean(axis=0)))
        middle = np.mean([near_left, near_right, far_right, far_left], axis=0)
        assert middle == pytest.approx((there.x(), there.y()), abs=1.0)
    # The two maps are given the same places.
    for row, split in zip(rows, map_splits("BL1", SPLITS), strict=True):
        assert tuple(cached_track_geometry("BL1").xy[row]) == (split.x, split.y)


def test_only_the_marks_of_the_road_in_sight_are_painted(win):
    course, rows = _course("BL1"), map_split_rows("BL1", SPLITS)
    assert _marks(win._scene(course, "BL1", _on_line(PLACES[0]), rows)) == (0, 0, 0)
    # Until LFS has told the splits there is still a finish.
    finish = _before(course.edges[0].mean(axis=0), 10.0)
    assert _marks(win._scene(course, "BL1", finish)) == (0, 1, ROAD_DIAL.squares)


def test_a_mark_is_as_deep_at_every_zoom(win):
    course = _course("BL1")
    pose = _before(course.edges[0].mean(axis=0), 0.0)

    def depth() -> float:
        near, _right, _far_right, far = _corners(win._scene(course, "BL1", pose).ground.finish[0])
        return near[1] - far[1]

    first = depth()
    win.zoom(2)
    assert depth() == pytest.approx(first, rel=0.05) and first > 3.0


def test_the_sectors_appear_as_soon_as_they_are_known(win, source):
    """The shapes round a car that stands are kept: they are of the splits known then."""
    course = _course("BL1")
    pose = _before(course.edges[course.rows[map_split_rows("BL1", SPLITS)[0]]].mean(axis=0), 8.0)
    colour = QColor(MAP_SECTOR_COLOR).getRgb()[:3]

    def painted(nodes) -> bool:
        source.feed(_snap(pose, split_nodes=nodes))
        return _seen(win, colour)

    assert not painted(None)
    assert painted(SPLITS)


def _seen(win, colour: tuple[int, int, int]) -> bool:
    """Whether some of the glass has exactly this colour."""
    image = win.render_to_image()
    unit = image.width() / win._default_size[0]
    half = int(DIAL_GLASS * 0.7 * unit)
    middle = image.width() // 2
    return any(
        image.pixelColor(middle + x, middle + y).getRgb()[:3] == colour
        for x in range(-half, half)
        for y in range(-half, int(ROAD_DIAL.foot * unit) - 3)
    )


@pytest.mark.parametrize("opacity_pct", [0, 85])
def test_the_finish_is_chequered(win, source, opacity_pct):
    win.set_opacity_pct(opacity_pct)
    white = QColor(MAP_FINISH_COLOR).getRgb()[:3]
    source.feed(_snap(_on_line(PLACES[0])))
    assert not _seen(win, white)
    source.feed(_snap(_before(_course("BL1").edges[0].mean(axis=0), 6.0)))
    assert _seen(win, white)


def _way_through_the_pits(lane: np.ndarray, every: int = 5):
    """A car driven along the middle of a way through the pits."""
    middle = lane.mean(axis=1)
    for n in range(0, len(middle) - 1, every):
        ahead_x, ahead_y = middle[n + 1] - middle[n]
        yield Pose(*map(float, middle[n]), math.atan2(-ahead_x, ahead_y))


@pytest.mark.parametrize("track", ["BL1", "BL1R", "KY1", "SO1", "RO1"])
def test_a_car_in_the_pits_has_ground_under_it_all_the_way(win, track):
    """It once looked as if it went into nothing."""
    course = _course(track)
    assert course.pits
    car, off_road = QPointF(0.0, ROAD_DIAL.car_y), 0
    for lane in course.pits:
        for pose in _way_through_the_pits(lane):
            ground = win._scene(course, track, pose).ground
            on_road, in_pits = (
                any(
                    shape.containsPoint(car, Qt.FillRule.WindingFill)
                    for shape in shapes
                    if not shape.isEmpty()
                )
                for shapes in (ground.road, ground.pits)
            )
            assert on_road or in_pits
            off_road += not on_road
    assert off_road > 50  # the most of it


@pytest.mark.parametrize("track", ["BL1", "KY1", "SO1", "RO1"])
def test_the_way_through_the_pits_opens_from_the_road_and_closes_into_it(track):
    course = _course(track)
    road = theoretical_line._outline(course.edges[:, 0], course.edges[:, 1])
    for lane in course.pits:
        wide = np.hypot(*(lane[:, 0] - lane[:, 1]).T)
        assert wide[[0, -1]].max() < 1e-6 and wide.max() == pytest.approx(MAP_PIT_WIDTH_M, rel=0.03)
        for end in lane[[0, -1], 0]:
            assert road.containsPoint(QPointF(*end), Qt.FillRule.WindingFill)
        assert np.hypot(*np.diff(lane.mean(axis=1), axis=0).T).max() < 2.6


@pytest.mark.parametrize("opacity_pct", [0, 85])
def test_the_pit_lane_is_painted_darker_than_the_road_and_its_lamp_is_off(win, source, opacity_pct):
    win.set_opacity_pct(opacity_pct)
    lane = _course("BL1").pits[0]
    pose = list(_way_through_the_pits(lane))[len(lane) // 10]
    source.feed(_snap(pose, own={"in_pit": True}))
    pit, road = (colour.getRgb()[:3] for colour in (OVERLAY_PIT_LANE, OVERLAY_ROAD))
    image = win.render_to_image()
    unit, middle = image.width() / win._default_size[0], image.width() // 2
    beside = [
        image.pixelColor(middle + int(x * unit), middle + int((ROAD_DIAL.car_y - 14.0) * unit))
        for x in (-12.0, 12.0)
    ]
    assert [colour.getRgb()[:3] for colour in beside] == [pit, pit]
    assert sum(pit) < sum(road)
    assert not any(_lamp(win, image, on_right) == GUIDE for on_right in (False, True))


# ---------------------------------------------------------------------------
# The lamps
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize("opacity_pct", [0, 85])
@pytest.mark.parametrize(
    ("right_m", "lit"),
    [
        (0.0, (False, False)),
        (CAR_WIDTH_M / 2 - 0.05, (False, False)),  # still under a wheel
        (CAR_WIDTH_M / 2 + 0.6, (True, False)),  # the car is right of the line
        (-CAR_WIDTH_M / 2 - 0.6, (False, True)),
    ],
)
def test_the_lamp_says_on_which_side_the_line_is(win, source, right_m, lit, scale, opacity_pct):
    win.set_opacity_pct(opacity_pct)
    win.resize(*(round(n * scale) for n in win._default_size))
    source.feed(_snap(_on_line(PLACES[0], right_m)))
    image = win.render_to_image()
    assert tuple(_lamp(win, image, on_right) == GUIDE for on_right in (False, True)) == lit


def test_the_lamp_grows_with_the_distance_and_is_off_in_the_pit_lane(win, source):
    def reach(out_m: float, **own) -> int:
        source.feed(_snap(_on_line(PLACES[0], -CAR_WIDTH_M / 2 - out_m), own=own))
        image = win.render_to_image()
        return sum(_lamp(win, image, True, deg) == GUIDE for deg in range(int(SIDE_LAMP_DEG)))

    lengths = [reach(out_m) for out_m in (0.4, 1.2, 2.0, 2.8, 6.0)]
    assert lengths == sorted(lengths) and lengths[0] > 10
    assert lengths[-2] == lengths[-1] > 40  # all of it
    assert reach(2.0, in_pit=True) == 0


# ---------------------------------------------------------------------------
# The figures and the notes
# ---------------------------------------------------------------------------


def test_the_figures_are_the_share_of_this_lap_and_of_the_last_one(win, source):
    line = cached_theoretical_line("BL1")
    for lap, right_m in ((3, 0.0), (4, 1.2)):
        for n in range(0, len(line) - 1, 2):
            source.feed(_snap(_on_line(n, right_m), own={"lap": lap}))
    view = win._build_view()
    assert view.lap <= 2 and view.last == 100
    source.feed(_snap(_on_line(0), own={"lap": 1}))
    view = win._build_view()
    assert (view.lap, view.last) == (None, None)


@pytest.mark.parametrize(
    ("snap", "message"),
    [
        ({"insim_connected": False}, "Waiting for InSim"),
        ({"capture_ended": True}, "Waiting for InSim"),
        ({"track": None}, "Waiting for InSim"),
        ({"track": "AU1"}, "Track reference unavailable"),
        ({"own": {"x": None}, "pose": None}, "Track position unavailable"),
    ],
)
def test_what_is_missing_is_said_on_the_glass(win, source, snap, message):
    more = dict(snap)
    source.feed(_snap(more.pop("pose", _on_line(PLACES[0])), **more))
    view = win._build_view()
    assert (view.message, view.pose) == (tr(message), None)
    image = win.render_to_image()
    assert not win.is_stale
    middle = image.pixelColor(image.width() // 2, round(image.height() * 0.65)).getRgb()[:3]
    assert middle not in (OVERLAY_ROAD.getRgb()[:3], MAP_ARROW_COLORS["own"].getRgb()[:3])


def test_without_outsim_the_place_is_the_one_of_the_table(win, source):
    pose = _on_line(PLACES[0])
    row = {"x": round(pose.x, 2), "y": round(pose.y, 2), "heading_rad": round(pose.heading, 4)}
    source.feed(_snap(None, own=row | {"vx": 3.0, "vy": -4.0, "w": 0.1}))
    shown = win._build_view().pose
    assert shown == Pose(*row.values(), 3.0, -4.0, 0.1, fine=False)
    # How it moves is not always known. Where it is, it is.
    source.feed(_snap(None, own=row | {"vx": None, "vy": None, "w": None}))
    assert win._build_view().pose == Pose(*row.values(), fine=False)


# ---------------------------------------------------------------------------
# Between two readings
# ---------------------------------------------------------------------------


def _moving(n: int, speed_ms: float = 40.0) -> Pose:
    pose = _on_line(n)
    ahead = -math.sin(pose.heading), math.cos(pose.heading)
    return dataclasses.replace(pose, vx=ahead[0] * speed_ms, vy=ahead[1] * speed_ms, turn=0.2)


def _shown(win) -> Pose:
    """Where the car is in the picture on screen."""
    return win._shown_state[1].pose


def _gone(pose: Pose, now: Pose) -> float:
    return math.hypot(now.x - pose.x, now.y - pose.y)


def test_the_road_flows_between_two_readings_at_the_speed_of_the_car(win, source, clock):
    pose = _moving(PLACES[0])
    source.feed(_snap(pose, ts=10.0, cars_age_s=0.08))
    now = _shown(win)
    assert _gone(pose, now) < 0.01 and now.heading == pytest.approx(pose.heading, abs=1e-4)
    for picture in range(1, 7):
        revision = win.content_revision
        next_picture(source, clock)
        now = _shown(win)
        assert _gone(pose, now) == pytest.approx(40.0 * picture / 60.0, abs=0.02)
        assert now.heading == pytest.approx(pose.heading + 0.2 * picture / 60.0, abs=1e-3)
        assert win.content_revision == revision + 1, "for the screen and for VR"
    # A reading that does not come is not made up for long.
    next_picture(source, clock, 1.0)
    assert _gone(pose, _shown(win)) == pytest.approx(40.0 * 0.25, abs=0.05)


def test_the_place_that_insim_gives_was_already_old_when_it_was_told(win, source, clock):
    pose = _moving(PLACES[0])
    own = {"x": pose.x, "y": pose.y, "heading_rad": pose.heading, "vx": pose.vx, "vy": pose.vy}
    source.feed(_snap(None, own=own, ts=10.0, cars_age_s=0.08))
    assert _gone(pose, _shown(win)) == pytest.approx(40.0 * 0.08, abs=0.02)
    next_picture(source, clock)
    assert _gone(pose, _shown(win)) == pytest.approx(40.0 * (0.08 + 1 / 60), abs=0.02)


def test_a_reading_that_comes_late_does_not_hold_the_road_back(win, source, clock):
    for n in range(5):
        source.feed(_snap(_moving(PLACES[0] + n), ts=10.0 + n / 10))
        clock.now += 0.1
    pose = _moving(PLACES[0] + 5)
    clock.now += 0.06  # it was taken on time
    source.feed(_snap(pose, ts=10.5))
    next_picture(source, clock, 0.0)
    assert _gone(pose, _shown(win)) == pytest.approx(40.0 * 0.06, abs=0.05)


@pytest.mark.parametrize(("pace", "gone_m"), [(0.0, 0.0), (0.25, 0.5), (4.0, 8.0)])
def test_the_road_goes_as_fast_as_the_game(win, source, clock, pace, gone_m):
    """None in a pause, and a quarter in a replay in slow motion."""
    pose = _moving(PLACES[0])
    source.feed(_snap(pose, ts=10.0, game_pace=pace))
    next_picture(source, clock, 0.05)
    assert _gone(pose, _shown(win)) == pytest.approx(gone_m, abs=0.02)


def test_the_screen_is_followed_only_while_there_is_a_road_to_move(win, source, clock):
    assert not source._beat.is_running
    source.feed(_snap(_moving(PLACES[0])))
    assert source._beat.is_running
    source.feed(_snap(None, own={"x": None}))
    assert not source._beat.is_running
    source.feed(_snap(_moving(PLACES[0])))
    win.hide()
    assert not source._beat.is_running
    win.show()
    source.feed(_snap(_moving(PLACES[0])))
    assert source._beat.is_running
    go_stale(source, clock)
    assert win.is_stale and not source._beat.is_running


def test_a_car_that_stands_needs_one_picture_only(qapp, win, source, clock):
    source.feed(_snap(_on_line(PLACES[0])))
    qapp.processEvents()
    revision, painted = win.content_revision, win.paint_count
    for _ in range(20):
        next_picture(source, clock)
    qapp.processEvents()
    assert (win.content_revision, win.paint_count) == (revision, painted)


def test_the_sample_of_the_overlay_tab_does_not_move(make):
    sample = make(ExampleSource("theoretical_line"))
    sample._apply_snapshot(sample._source.snapshot)
    view = sample._build_view()
    assert view.track and view.pose and view.lap is not None and view.last is not None
    first = sample.render_to_image()
    assert sample.render_to_image() == first


# ---------------------------------------------------------------------------
# The zoom, on the layer
# ---------------------------------------------------------------------------


def _mouse(kind: QEvent.Type, pos: QPointF) -> QMouseEvent:
    held = kind != QEvent.Type.MouseButtonRelease
    left = Qt.MouseButton.LeftButton
    return QMouseEvent(
        kind, pos, pos, left, left if held else Qt.MouseButton.NoButton, Qt.KeyboardModifier(0)
    )


def _click(win, name: str) -> None:
    pos = win._controls()[name].center()
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, pos))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, pos))


def _wheel(win, notches: float) -> None:
    middle = QPointF(win.rect().center())
    win.wheelEvent(
        QWheelEvent(
            middle,
            middle,
            QPoint(),
            QPoint(0, round(120 * notches)),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier(0),
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
    )


def test_the_zoom_answers_only_after_its_magnifier(win, source):
    assert win._controls() == {}  # nothing to bring closer yet
    source.feed(_snap(_on_line(PLACES[0])))
    _wheel(win, 2)
    assert win._ahead_m == AHEAD_M and list(win._controls()) == ["adjust"]
    _click(win, "adjust")
    assert list(win._controls()) == ["adjust", "out", "in"]
    _wheel(win, 2)
    assert win._ahead_m == pytest.approx(AHEAD_M / _zoom.ZOOM_STEP**2)
    _click(win, "out")
    assert win._ahead_m == pytest.approx(AHEAD_M / _zoom.ZOOM_STEP)
    # A double click on the road goes back to the first view.
    middle = QPointF(win.rect().center())
    win.mouseDoubleClickEvent(_mouse(QEvent.Type.MouseButtonDblClick, middle))
    assert win._ahead_m == AHEAD_M
    for name, end in (("in", 40.0), ("out", 250.0)):
        _wheel(win, 40 if name == "in" else -40)
        assert win._ahead_m == end and not win._can_zoom(name)
    _click(win, "adjust")
    assert list(win._controls()) == ["adjust"]


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_its_buttons_are_in_the_corners_that_the_round_face_leaves_free(win, source, scale):
    win.resize(*(round(n * scale) for n in win._default_size))
    source.feed(_snap(_on_line(PLACES[0])))
    win.set_adjusting(True)
    middle, reach = QPointF(win.width() / 2, win.height() / 2), win.width() / 2
    corners = set()
    for box in win._controls().values():
        away = box.center() - middle
        corners.add((away.x() > 0, away.y() > 0))
        assert win.rect().contains(box.toAlignedRect())
        assert math.hypot(away.x(), away.y()) > 1.08 * reach
    # The one left is where the layer is resized.
    assert corners == {(False, True), (False, False), (True, False)}


def test_the_zoom_is_remembered_and_the_samples_ignore_it(win, source, make):
    source.feed(_snap(_on_line(PLACES[0])))
    win.set_adjusting(True)
    _wheel(win, 2)
    chosen = win._ahead_m
    again, sample = make(), make(ExampleSource("theoretical_line"))
    assert again._ahead_m == pytest.approx(chosen) and not again._adjusting
    assert sample._ahead_m == AHEAD_M and sample._controls() == {}
    sample.zoom(3)
    assert make()._ahead_m == pytest.approx(chosen)
    for broken in ("x", math.nan, -4.0):
        settings().setValue("overlay/theoretical_line/ahead_m", broken)
        assert make()._ahead_m == AHEAD_M
    settings().setValue("overlay/theoretical_line/ahead_m", 5000.0)
    assert make()._ahead_m == theoretical_line._MAX_AHEAD_M


def test_a_locked_layer_has_no_controls(win, source):
    source.feed(_snap(_on_line(PLACES[0])))
    win.set_adjusting(True)
    win.set_locked(True)
    try:
        assert win._controls() == {}
        _wheel(win, 2)
        assert win._ahead_m == AHEAD_M
    finally:
        win.set_locked(False)


# ---------------------------------------------------------------------------
# The same road for the engineer
# ---------------------------------------------------------------------------


def test_the_page_draws_the_road_where_the_overlay_does(win):
    course = _course("BL1")
    poses = [
        _on_line(place, right_m, turn_deg)
        for place in PLACES
        for right_m, turn_deg in ((0.0, 0.0), (2.5, 8.0), (-1.5, 180.0), (0.0, 90.0))
    ]
    rows = map_split_rows("BL1", SPLITS)
    gates = [course.edges[course.rows[row]].mean(axis=0) for row in (0, *rows)]
    poses += [_before(gate, metres) for gate in gates for metres in (30.0, 6.0)]
    poses += [*_way_through_the_pits(course.pits[0], len(course.pits[0]) // 9)]
    away = _on_line(PLACES[0], 400.0)  # no road on the glass, and no error either
    seen = []
    for pose in poses:
        win._near = None
        scene = win._scene(course, "BL1", pose, rows)
        seen.append(
            {
                name: [of(shape).tolist() for shape in shapes]
                for name, shapes in scene.ground._asdict().items()
                for of in [_corners if name in ("sectors", "finish", "squares") else _points]
            }
            | {
                "car": {"x": pose.x, "y": pose.y, "heading_rad": pose.heading},
                "metres": scene.offset_m,
                "onRight": bool(scene.on_right),
            }
        )
    splits = [[round(s.x, 2), round(s.y, 2), 0, 0] for s in map_splits("BL1", SPLITS)]
    _run_page_script(
        _DRIVER_DOM
        + f"const outline = {json.dumps(track_outline('BL1', line=True))}, roads = {json.dumps(seen)};"
        + f"const away = {json.dumps({'x': away.x, 'y': away.y, 'heading_rad': away.heading})};"
        + f"const splits = {json.dumps(splits)};"
        + r"""
const course = courseOf(outline);
assert.equal(courseOf(outline),course);  // worked out once
const from = ([x,y],path) => Math.min(...path.slice(1).map(([bx,by],i) => {
  const [ax,ay] = path[i], [ux,uy] = [bx-ax,by-ay], length = ux*ux+uy*uy;
  const t = length ? Math.max(0,Math.min(1,((x-ax)*ux+(y-ay)*uy)/length)) : 0;
  return Math.hypot(x-ax-t*ux,y-ay-t*uy);
}));
const onGlass = ([x,y]) => Math.hypot(x,y) < DIAL.glass && y < LINE.foot;
const seenMarks = [0,0,0];
for (const [n,want] of roads.entries()) {
  const got = roadScene(course,want.car,splits);
  // The sides of the ways through the pits first, and those of the road last.
  const lanes = got.pits.flatMap(({left,right}) => [left,right]);
  for (const [mine,theirs] of [[lanes,want.sides.slice(0,-2)],[[got.road.left],want.sides.slice(-2,-1)],
      [[got.road.right],want.sides.slice(-1)],[[got.line[0]],want.dark],[[got.line[1]],want.line]]) {
    for (const [some,others] of [[mine,theirs],[theirs,mine]])
      for (const point of some.flat().filter(onGlass))
        assert.ok(Math.min(...others.filter(path => path.length > 1).map(path => from(point,path))) < .8,
          `${n}: ${point}`);
  }
  // The paint across the road, corner by corner.
  const marks = [got.sectors,got.finish ? [got.finish.whole] : [],got.finish?.dark ?? []];
  marks.forEach((mine,i) => {
    const theirs = [want.sectors,want.finish,want.squares][i];
    assert.equal(mine.length,theirs.length,`${n}: ${i}`);
    seenMarks[i] += mine.length;
    mine.forEach((shape,k) => shape.forEach(([x,y],c) => {
      const [wx,wy] = theirs[k][c];
      assert.ok(Math.hypot(x-wx,y-wy) < .3,`${n}: ${i} ${[x,y,wx,wy]}`);
    }));
  });
  assert.ok(Math.abs(got.metres-want.metres) < .03,`${n}: ${got.metres} ${want.metres}`);
  if (want.metres > .1) assert.equal(got.onRight,want.onRight,String(n));
}
assert.ok(seenMarks[0] >= 4 && seenMarks[1] >= 2,String(seenMarks));
const far = roadScene(course,away,splits);
assert.ok(far.metres > 100 && !far.onRight && !far.pits.length);
for (const path of [far.road.left,far.road.right,...far.line]) {
  assert.ok(path.length >= 2 && path.flat().every(Number.isFinite));
  assert.ok(!path.some(onGlass));
}
"""
    )
