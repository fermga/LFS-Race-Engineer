"""The map keeps the same orientation as the Observer and uses LFS arrow colours."""

from __future__ import annotations

import itertools
import math
import sys
from copy import deepcopy

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QEvent, QLineF, QPoint, QPointF, Qt
from PySide6.QtGui import (
    QColor,
    QEnterEvent,
    QFontMetricsF,
    QHelpEvent,
    QImage,
    QMouseEvent,
    QPainter,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import QApplication

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import MAP_ARROW_COLORS, OVERLAY_GUIDE
from lfs_telemetry.studio.widgets._plot_items import TrackOutlineItem
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules._symbols import paint_car
from lfs_telemetry.studio.widgets.live_modules.track_map import (
    _MIN_SPAN_M,
    ZOOM_STEP,
    TrackMapWindow,
    _circuit,
    _gate,
    _pit_badges,
    _projection,
    _theoretical_line,
)
from lfs_telemetry.telemetry.map_markers import map_podium, map_splits
from lfs_telemetry.telemetry.map_pits import map_pit_paths
from lfs_telemetry.telemetry.map_style import (
    MAP_PIT_WIDTH_M,
    MAP_RGBA,
    MAP_SECTOR_COLORS,
    MAP_STYLE,
)
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.track.loader import cached_track_geometry
from tests.studio._live_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def panel(qapp):
    app = qapp
    source = LiveDataSource()
    win = TrackMapWindow(source)
    win.resize(*win._default_size)
    win.show()
    app.processEvents()
    yield win, source, deepcopy(ExampleSource("track_map").snapshot)
    dispose(win)


@pytest.mark.parametrize("mode", ["race", "practice", "qualifying"])
def test_observer_and_overlay_agree_for_the_same_capture(panel, mode):
    win, source, example = panel
    example["session_mode"] = mode
    source.feed(deepcopy(example))
    before = win.render_to_image()
    revision = win.content_revision
    for row in example["standings"]:
        row.update(blue_flag=True, yellow_flag=True)
    source.feed(example)
    assert win.render_to_image() == before
    assert win.content_revision == revision
    web = observer_state(example)["rows"]
    assert all(r["blue"] and r["yellow"] for r in web)
    overlay = win._build_view().cars
    assert len(overlay) == len(web) > 1
    if mode == "race":
        by_pos = {c.position: c for c in overlay}
        for r in web:
            marker = by_pos[r["pos"]]
            # The page draws the podium from the place. Its relative colour stays in the data.
            assert marker.arrow == ((not r["me"] and map_podium(r["pos"])) or r["arrow"])
            assert marker.own == r["me"]
        assert [by_pos[pos].arrow for pos in (1, 2, 3)] == ["gold", "silver", "bronze"]
    else:
        assert all(r["arrow"] == ("own" if r["me"] else "unknown") for r in web)
        assert all(c.arrow == ("own" if c.own else "unknown") for c in overlay)


def test_position_colours_include_ai_and_preserve_pit_badges(panel):
    win, source, example = panel
    source.feed(example)
    cars = {car.position: car for car in win._build_view().cars}
    assert cars[7].own and cars[11].pit
    # The podium of a race keeps its colours, also a full lap ahead.
    expected = {
        1: "gold",
        2: "silver",
        3: "bronze",
        4: "lap_ahead",
        5: "ahead",
        6: "ahead",
        7: "own",
        8: "behind",
        12: "lap_behind",
    }
    image = win.render_to_image()
    for pos, role in expected.items():
        car = cars[pos]
        assert car.arrow == role
        rgb = MAP_ARROW_COLORS[role].getRgb()[:3]
        dpr = image.devicePixelRatio()
        assert image.pixelColor(round(car.x * dpr), round(car.y * dpr)).getRgb()[:3] == rgb
    assert all(c.pit for c, _ in _badges(win, tuple(cars.values())))


def test_driver_and_rivals_have_identical_size_and_no_glow(qapp):
    def marker(role, heading):
        image = QImage(64, 64, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        with QPainter(image) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            paint_car(painter, QPointF(32, 32), 11.6, heading, MAP_ARROW_COLORS[role], edge=3.0)
        return image

    def coverage(image):
        return [image.pixelColor(x, y).alpha() for x in range(64) for y in range(64)]

    for heading in (0, 30, None):  # None: which way it points is not known
        shapes = [coverage(marker(role, heading)) for role in MAP_ARROW_COLORS]
        assert all(shape == shapes[0] for shape in shapes[1:])


@pytest.mark.parametrize("mode", ["practice", "qualifying"])
def test_timed_sessions_have_no_race_order(panel, mode):
    win, source, example = panel
    source.feed({**example, "session_mode": mode})
    cars = win._build_view().cars
    assert cars[0].own and cars[0].arrow == "own"
    assert all(c.position is None for c in cars)
    assert all(c.arrow == "unknown" for c in cars[1:])


@pytest.mark.parametrize("mode", ["race", "practice", "qualifying"])
def test_fastest_lap_never_changes_map_colours_or_repaints(panel, mode):
    win, source, example = panel
    example["session_mode"] = mode
    source.feed(example)
    image = win.render_to_image()
    revision = win.content_revision
    for index in (6, 3, 0):
        frame = deepcopy(example)
        frame["standings"][index]["best_lap_ms"] = 90000
        source.feed(frame)
        assert observer_state(frame)["rows"][index]["fastest"]
        assert win.render_to_image() == image
        assert win.content_revision == revision


def test_real_heading_only_and_delayed_cars_do_not_linger(panel):
    win, source, example = panel
    rows = example["standings"]
    for i, car in enumerate(rows[:4]):
        car["heading_rad"] = i * math.pi / 2
    rows[4].pop("heading_rad")
    rows[4].pop("node")  # old capture
    rows[5].update(node=None, heading_rad=None, in_pit=True)  # lag
    rows[6].update(x=math.nan)
    rows[7].update(y=math.inf)
    rows[8].update(x=900000)
    rows[10].update(node=None)  # pit lane off the main path, heading still valid
    source.feed(example)
    cars = {c.position: c for c in win._build_view().cars}
    assert [cars[i].heading for i in range(1, 6)] == [0, 270, 180, 90, None]
    assert not cars.keys() & {6, 7, 8, 9}
    assert cars[11].pit
    assert not win.render_to_image().isNull()


@pytest.mark.parametrize(
    ("updates", "message"),
    [
        ({"capture_ended": True}, "Waiting for InSim"),
        ({"insim_connected": False}, "Waiting for InSim"),
        ({"standings": []}, "Track position unavailable"),
        ({"track": "NO1"}, "Track reference unavailable"),
    ],
)
def test_missing_or_unreliable_positions_clear_the_map(panel, updates, message):
    win, source, example = panel
    source.feed(example)
    assert win._build_view().cars
    source.feed({**example, **updates})
    view = win._build_view()
    assert not view.cars and view.message == tr(message)
    assert not win.render_to_image().isNull()


def _badges(win, cars):
    return _pit_badges(
        cars, win._area(), win._unit(), QFontMetricsF(win._font(9.5)), win._timing_areas
    )


@pytest.mark.parametrize("place", [1, 4, 12])
def test_no_rank_labels_even_for_the_leader_or_observed_driver(panel, place):
    win, source, example = panel
    for row in example["standings"]:
        row.update(view=row["pos"] == place, in_pit=False)
    source.feed(example)
    assert not _badges(win, win._build_view().cars)
    pit = deepcopy(example)
    pit["standings"][place - 1]["in_pit"] = True
    source.feed(pit)
    assert [(car.own, car.pit) for car, _ in _badges(win, win._build_view().cars)] == [(True, True)]


@pytest.mark.parametrize("size", [(146, 137), (244, 228), (488, 456), (170, 360)])
def test_dense_grid_never_hides_the_driver_or_overlaps_labels(panel, size):
    win, source, example = panel
    win.resize(*size)
    rows = example["standings"]
    own = rows[3]
    rows.extend({**own, "pos": i, "view": False} for i in range(13, 41))
    source.feed(example)
    cars = win._build_view().cars
    assert len(cars) == 40 and cars[0].own
    labels = _badges(win, cars)
    for car, box in labels:
        assert car.pit
        assert win._area().contains(box)
        assert not any(box.contains(QPointF(c.x, c.y)) for c in cars)
    for a, b in itertools.combinations(labels, 2):
        assert not a[1].intersects(b[1])
    image = win.render_to_image()
    dpr = image.devicePixelRatio()
    # Pixel centres are at half coordinates. Rounding can sample the
    # antialiased edge of a small arrow instead of the pixel containing it.
    center = image.pixelColor(int(cars[0].x * dpr), int(cars[0].y * dpr))
    assert center == MAP_ARROW_COLORS["own"]


def test_reuse_the_road_and_ignore_nonvisual_changes(panel):
    win, source, example = panel
    source.feed(example)
    first = win.render_to_image()
    key = win._road.cacheKey()
    previous = win.content_revision
    source.feed({**example, "view_rpm": 8000, "ts": 205})
    assert win.content_revision == previous
    assert win.render_to_image() == first
    changed = deepcopy(example)
    changed["standings"][3]["heading_rad"] += math.pi
    source.feed(changed)
    assert win.render_to_image() != first
    assert win._road.cacheKey() == key
    win.resize(360, 342)
    win.render_to_image()
    assert win._road.cacheKey() != key
    key = win._road.cacheKey()
    source.feed({**example, "track": "AS5R"})
    win.render_to_image()
    assert win._road.cacheKey() != key


def test_cached_timing_lines_use_white_and_light_grey_without_text(panel, monkeypatch):
    from lfs_telemetry.studio.widgets.live_modules import track_map

    class RoadPainter(QPainter):
        def drawText(self, *args):
            pytest.fail("The static road layer must not draw timing labels")

    win, _, _ = panel
    win.resize(488, 456)
    monkeypatch.setattr(track_map, "QPainter", RoadPainter)
    route = _circuit("BL1")
    geometry = cached_track_geometry("BL1")
    nodes = [int(geometry.pth_node[geometry.num_nodes * n // 4]) for n in (1, 2, 3)]
    splits = map_splits("BL1", nodes)
    image = win._background("BL1", splits)
    projection = _projection(route, win._area(), win._px(13))
    assert MAP_SECTOR_COLORS == ("#b6c4d2",) * 3
    for line, colour in zip((route.start, *splits), ("#ffffff", *MAP_SECTOR_COLORS), strict=True):
        centre, _, _ = _gate(route, line, projection, 0)
        pixel = centre * image.devicePixelRatio()
        assert image.pixelColor(int(pixel.x()), int(pixel.y())).name() == colour


def test_split_lines_refresh_the_cached_track_and_stay_under_the_cars(panel):
    win, source, _ = panel
    car = {"view": True, "node": 94, "x": 227.99, "y": 138.88, "heading_rad": 0}
    sample = {"track": "BL1", "standings": [car], "session_mode": "race"}
    source.feed(sample)
    plain = win.render_to_image()
    timed = {**sample, "split_nodes": [94, 254], "num_sectors": 3}
    source.feed(timed)
    image = win.render_to_image()
    assert image != plain
    view = win._build_view()
    key = win._road.cacheKey()
    lines = observer_state(timed)["session"]["split_lines"]
    assert len(view.splits) == len(lines) == 2
    for split, line in zip(view.splits, lines, strict=True):
        assert tuple(split) == pytest.approx(line, abs=0.005)
    own = view.cars[0]
    dpr = image.devicePixelRatio()
    assert image.pixelColor(int(own.x * dpr), int(own.y * dpr)) == MAP_ARROW_COLORS["own"]
    source.feed({**timed, "standings": [{**car, "y": 100}]})
    assert win.render_to_image() != image
    assert win._road.cacheKey() == key
    source.feed({**timed, "split_nodes": None})
    assert win.render_to_image() == plain
    assert win._road.cacheKey() != key


def _assert_gate_visible(win, image, circuit, line, colour):
    projection = _projection(circuit, win._area(), win._px(13))
    middle, normal, span = _gate(circuit, line, projection, win._px(10))
    expected = QColor(colour).getRgb()[:3]
    dpr = image.devicePixelRatio()
    # Look near either end, outside the marker of a driver on the line.
    # The middle can be hidden by that driver. Edge pixels are antialiased.
    for sign in (-1, 1):
        point = (middle + normal * (sign * (span - win._px(1)))) * dpr
        x0, y0 = int(point.x()), int(point.y())
        for x in range(x0 - 1, x0 + 2):
            for y in range(y0 - 1, y0 + 2):
                pixel = image.pixelColor(x, y).getRgb()[:3]
                if max(abs(a - b) for a, b in zip(pixel, expected, strict=True)) < 18:
                    return
    pytest.fail(f"Timing stripe {colour} not visible at {middle}")


def test_preview_shows_aston_finish_and_all_three_splits_even_at_minimum_size(panel):
    win, source, example = panel
    win.resize(146, 137)
    source.feed(example)
    view = win._build_view()
    assert view.track == "AS5" and example["num_sectors"] == 4
    assert view.splits == map_splits("AS5", [93, 308, 641])
    image = win.render_to_image()
    circuit = _circuit(view.track)
    colours = (MAP_STYLE["finish"], *MAP_SECTOR_COLORS)
    for gate, colour in zip((circuit.start, *view.splits), colours, strict=True):
        _assert_gate_visible(win, image, circuit, gate, colour)
    assert len(win._timing_areas) == 5  # Finish, direction arrow and three timing lines.
    ((car, badge),) = _badges(win, view.cars)
    assert car.position == 11
    assert not any(badge.intersects(area) for area in win._timing_areas)


@pytest.mark.parametrize("size", [(146, 137), (244, 228)])
@pytest.mark.parametrize("track,nodes", [("BL1", [94, 254]), ("AS7R", [285, 481, 15])])
def test_timing_lines_survive_crossings_and_the_loss_of_positions(panel, size, track, nodes):
    win, source, _ = panel
    win.resize(*size)
    circuit = _circuit(track)
    frame = {"track": track, "split_nodes": nodes, "num_sectors": len(nodes) + 1}
    lines = (circuit.start, *map_splits(track, nodes))
    cars = [
        {"view": idx == 0, "x": line.x, "y": line.y, "heading_rad": 0}
        for idx, line in enumerate(lines)
    ]
    for positions in (cars, []):
        source.feed({**frame, "standings": positions})
        image = win.render_to_image()
        assert len(win._build_view().cars) == len(positions)
        colours = (MAP_STYLE["finish"], *MAP_SECTOR_COLORS[: len(nodes)])
        for line, colour in zip(lines, colours, strict=True):
            _assert_gate_visible(win, image, circuit, line, colour)


@pytest.mark.parametrize("track", ["AU3", "AU4"])
def test_drag_strip_finish_is_not_the_first_point(panel, track):
    win, source, _ = panel
    source.feed({"track": track, "split_nodes": [57], "num_sectors": 2, "standings": []})
    circuit = _circuit(track)
    geometry = cached_track_geometry(track)
    assert not geometry.closed
    (split,) = win._build_view().splits
    image = win.render_to_image()
    for line, node, colour in [
        (circuit.start, 79, MAP_STYLE["finish"]),
        (split, 57, MAP_SECTOR_COLORS[0]),
    ]:
        (point,) = geometry.xy[geometry.pth_node == node]
        assert (line.x, line.y) == pytest.approx(point, abs=0.005)
        _assert_gate_visible(win, image, circuit, line, colour)


@pytest.mark.parametrize("track", ["AU1", "AU2", "BL4", "LA1", "LA2", "WE3"])
def test_untimed_areas_have_no_invented_finish(track):
    assert _circuit(track).start is None


@pytest.mark.parametrize("track", ["AS5", "AS5R", "BL1", "BL1R", "AU3", "LA1"])
def test_cached_finish_arrow_follows_the_real_direction_of_travel(panel, monkeypatch, track):
    from lfs_telemetry.studio.widgets.live_modules import track_map

    win, _, _ = panel
    win.resize(146, 137)
    calls = []
    make_arrow = track_map.direction_arrow

    def observe(finish, area, unit):
        path = make_arrow(finish, area, unit)
        calls.append((finish, area, unit, path))
        return path

    monkeypatch.setattr(track_map, "direction_arrow", observe)
    image = win._background(track, ())
    assert win._background(track, ()).cacheKey() == image.cacheKey()
    if track == "LA1":
        assert not calls
        return
    ((finish, area, unit, arrow),) = calls
    assert area == win._area() and unit == win._unit()
    assert not arrow.isEmpty() and area.contains(arrow.boundingRect())
    geometry = cached_track_geometry(track)
    row = 0 if geometry.closed else int((geometry.pth_node == 79).nonzero()[0][0])
    projection = _projection(_circuit(track), area, win._px(13))
    edges = [projection.map(QPointF(*p)) for p in geometry.drive_edges()[row]]
    # Even where the mark extends beyond the road, it runs from driver's
    # left to driver's right, so the shared arrow points along the lap.
    assert QLineF(finish.center(), (edges[0] + edges[1]) / 2).length() < 0.01
    assert QPointF.dotProduct(finish.p2() - finish.p1(), edges[1] - edges[0]) > 0
    base, tip = arrow.elementAt(0), arrow.elementAt(1)
    forward = QPointF(tip.x - base.x, tip.y - base.y)
    dx, dy = geometry.xy[row + 1] - geometry.xy[row]
    assert QPointF.dotProduct(forward, QPointF(dx, -dy)) > 0
    assert math.hypot(forward.x(), forward.y()) >= 11.99


@pytest.mark.parametrize("code,counts", [("RO1", [138, 167]), ("BL1", [146]), ("AU3", [])])
def test_pit_paths_are_open_and_drawn_under_the_cached_road(panel, monkeypatch, code, counts):
    from lfs_telemetry.studio.widgets.live_modules import track_map

    win, _, _ = panel
    lanes = map_pit_paths(code, cached_track_geometry(code))
    assert [len(lane) for lane in lanes] == counts
    circuit = _circuit(code)
    path = circuit.pit_lanes
    assert path.elementCount() == sum(counts)
    index = 0
    for lane in lanes:
        for i, point in enumerate(lane):
            element = path.elementAt(index)
            assert element.isMoveTo() == (i == 0)
            assert (element.x, element.y) == pytest.approx(point, abs=0.005001)
            index += 1

    strokes = []

    class RoadPainter(QPainter):
        def strokePath(self, path, pen):
            strokes.append((path, pen))
            super().strokePath(path, pen)

    monkeypatch.setattr(track_map, "QPainter", RoadPainter)
    win._background(code, ())
    projection = _projection(circuit, win._area(), win._px(13))
    assert strokes[2 if lanes else 0][0] == projection.map(circuit.path)
    if lanes:
        guide, pen = strokes[0]
        assert guide == projection.map(path)
        assert win._area().contains(guide.boundingRect())
        assert pen.color().getRgb() == MAP_RGBA["pitLane"]
        assert pen.widthF() == pytest.approx(MAP_PIT_WIDTH_M * projection.m11())
        assert strokes[1][0] == guide
        assert strokes[1][1].color().getRgb() == MAP_RGBA["pitGuide"]
        assert strokes[1][1].isCosmetic()


@pytest.mark.parametrize("track", ["FE3", "FE4", "KY3", "KY4", "KY7"])
@pytest.mark.parametrize("reverse", ["", "R"])
def test_bridge_crossings_stay_paved_in_analysis_and_overlay(panel, track, reverse):
    code = track + reverse
    geometry = cached_track_geometry(code)
    edges = geometry.drive_edges()
    item = TrackOutlineItem()
    item.set_edges(edges[:, 0], edges[:, 1], closed=geometry.closed)
    analysis = item.path()
    overlay = _circuit(code).path
    for i, (x, y) in enumerate(edges.mean(axis=1)):
        middle = QPointF(x, y)
        assert analysis.contains(middle), (code, i)
        assert overlay.contains(middle), (code, i)


@pytest.mark.parametrize("track", ["BL1", "BL1R", "SO4", "AS5", "RO1", "RO3", "RO11", "LA1"])
def test_projection_has_one_scale_and_keeps_north_up(panel, track):
    win, _, _ = panel
    route = _circuit(track)
    assert route is not None
    projection = _projection(route, win._area(), 13)
    assert projection.m11() == -projection.m22() > 0
    assert win._area().contains(projection.map(route.path).boundingRect())
    geometry = cached_track_geometry(track)
    edges = geometry.drive_edges()
    assert len(route.sections) == geometry.num_nodes
    if not geometry.closed:
        assert route.start is None
        return
    gate, normal, span = _gate(route, route.start, projection, 0)
    # Both ends of the finish must coincide with the two edges, even
    # when the first PTH node is close to one side of the road.
    for edge in edges[0]:
        point = projection.map(QPointF(*edge))
        assert min(QLineF(point, gate + normal * span * sign).length() for sign in (-1, 1)) < 0.01


def test_rockingham_uses_both_edges_without_snapping_the_car(panel):
    win, source, _ = panel
    route = _circuit("RO1")
    geometry = cached_track_geometry("RO1")
    # At node 377 there are about 13 m on the right, but only 3 m
    # on the left. A symmetric stroke gets both sides wrong.
    split = map_splits("RO1", [377])[0]
    i = int((geometry.pth_node == 377).nonzero()[0][0])
    heading = geometry.heading_rad[i]
    right = QPointF(math.sin(heading), -math.cos(heading))
    path = QPointF(split.x, split.y)
    on_road = path + right * 10
    off_road = path - right * 5
    assert route.path.contains(on_road)
    assert not route.path.contains(off_road)
    gate, normal, span = _gate(route, split, QTransform().scale(1, -1), 0)
    left, right = geometry.drive_edges()[i]
    assert (gate.x(), -gate.y()) == pytest.approx((left + right) / 2, abs=0.01)
    assert 2 * span == pytest.approx(geometry.width_m[i], abs=0.01)
    assert QPointF.dotProduct(normal, QPointF(split.nx, -split.ny)) > 0
    for point in (on_road, off_road):
        car = {"node": 377, "x": point.x(), "y": point.y(), "view": True}
        source.feed({"track": "RO1", "standings": [car], "session_mode": "race"})
        marker = win._build_view().cars[0]
        screen = _projection(route, win._area(), win._px(13)).map(point)
        assert (marker.x, marker.y) == pytest.approx((screen.x(), screen.y()), abs=0.25)


def test_open_road_has_no_shortcut_and_legacy_outline_still_draws(panel, monkeypatch):
    from lfs_telemetry.studio.widgets.live_modules import track_map

    win, _, _ = panel
    outline = {
        "xy": [[0, 0], [20, 0], [20, 20]],
        "edges": [[0, 2, 0, -2], [18, 2, 22, -2], [18, 20, 22, 20]],
        "closed": False,
        "width": 4,
        "bounds": [-4, -4, 24, 24],
    }
    monkeypatch.setattr(track_map, "track_outline", lambda code: outline)
    try:
        road = _circuit("OPEN")
        assert road.path.contains(QPointF(20, 10))
        assert not road.path.contains(QPointF(10, 10))
        del outline["edges"]
        legacy = _circuit("LEGACY")
        assert not legacy.sections and legacy.path.elementCount() == 3
        assert legacy.path.pointAtPercent(0) == QPointF(0, 0)
        assert legacy.path.pointAtPercent(1) == QPointF(20, 20)
        assert not win._background("LEGACY", ()).isNull()
    finally:
        _circuit.cache_clear()


@pytest.mark.parametrize("place", [1, 2, 3])
def test_the_observed_car_stays_green_on_the_podium_of_a_race(panel, place):
    win, source, example = panel
    for row in example["standings"]:
        row["view"] = row["pos"] == place
        row["laps_vs_view"] = 0
    source.feed(deepcopy(example))
    view = win._build_view()
    cars = {car.position: car for car in view.cars}
    # The other two keep the colour of their place, never the one the driver leaves free.
    podium = {1: "gold", 2: "silver", 3: "bronze", place: "own"}
    assert {pos: cars[pos].arrow for pos in (1, 2, 3)} == podium
    mine = cars[place]
    assert mine.own
    assert [car.own for car in view.cars].count(True) == 1 and view.cars[0] is mine
    image = win.render_to_image()
    dpr = image.devicePixelRatio()
    assert image.pixelColor(round(mine.x * dpr), round(mine.y * dpr)) == MAP_ARROW_COLORS["own"]
    # Everyone off the podium is behind the driver here.
    assert {cars[pos].arrow for pos in range(4, 13)} == {"behind"}
    win.zoom(8)
    close = win._build_view()
    row = next(r for r in example["standings"] if r["view"])
    assert close.frame[1:] == pytest.approx((row["x"], row["y"]))
    assert _own(close).arrow == "own"

    # Outside a race the order is a ranking of best laps: no podium on the driver's map.
    win.fit_circuit()
    for mode in ("practice", "qualifying"):
        timed = deepcopy(example)
        timed["session_mode"] = mode
        source.feed(timed)
        shown = win._build_view().cars
        assert {car.arrow for car in shown} == {"own", "unknown"}
        assert [car.arrow for car in shown if car.own] == ["own"]


# ---------------------------------------------------------------------------
# Zoom from the layer itself
# ---------------------------------------------------------------------------


def _mouse(kind: QEvent.Type, win, pos: QPointF) -> QMouseEvent:
    left = Qt.MouseButton.LeftButton
    held = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else left
    spot = QPointF(win.mapToGlobal(pos.toPoint()))
    return QMouseEvent(kind, pos, spot, left, held, Qt.KeyboardModifier.NoModifier)


def _click(win, pos: QPointF) -> None:
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, pos))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, pos))


def _double_click(win, pos: QPointF) -> None:
    _click(win, pos)
    win.mouseDoubleClickEvent(_mouse(QEvent.Type.MouseButtonDblClick, win, pos))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, pos))


def _wheel(win, notches: float) -> QWheelEvent:
    pos = QPointF(win.rect().center())
    event = QWheelEvent(
        pos,
        QPointF(win.mapToGlobal(pos.toPoint())),
        QPoint(0, 0),
        QPoint(0, round(120 * notches)),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    event.ignore()
    win.wheelEvent(event)
    return event


def _own(view):
    return next(car for car in view.cars if car.own)


def test_the_whole_circuit_is_the_view_until_the_zoom_is_switched_on(panel):
    win, source, example = panel
    source.feed(example)
    whole = win._build_view()
    picture = win.render_to_image()
    revision = win.content_revision
    middle = win._area().center()
    assert win._span is None and whole.frame is None and not win._adjusting
    # The magnifier is always there to be pressed. Nothing else is.
    assert list(win._controls()) == ["adjust"]
    # The pointer passing over the layer shows nothing new and repaints nothing.
    pos = QPointF(win.rect().center())
    QApplication.processEvents()
    painted = win.paint_count
    win.enterEvent(QEnterEvent(pos, pos, QPointF(win.mapToGlobal(pos.toPoint()))))
    win.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, win, pos))
    win.leaveEvent(QEvent(QEvent.Type.Leave))
    QApplication.processEvents()
    assert list(win._controls()) == ["adjust"] and win.paint_count == painted

    # Turning the wheel or clicking the layer changes no view either.
    assert not _wheel(win, 3).isAccepted()
    _double_click(win, middle)
    assert win._span is None and win._build_view() == whole
    assert win.content_revision == revision
    assert win.render_to_image() == picture  # the buttons never go to VR

    # The magnifier switches the zoom on, and the rest of the buttons with it.
    _click(win, win._controls()["adjust"].center())
    assert win._adjusting and list(win._controls()) == ["adjust", "out", "in", "fit"]
    assert win._span is None and win.content_revision == revision
    assert _wheel(win, 1).isAccepted()
    assert win._span is not None and win.content_revision > revision

    # And off again: the view stays as chosen and the mouse changes nothing.
    chosen = win._span
    _click(win, win._controls()["adjust"].center())
    assert not win._adjusting and list(win._controls()) == ["adjust"]
    assert not _wheel(win, -5).isAccepted()
    _double_click(win, middle)
    assert win._span == chosen


def test_a_closer_view_follows_the_observed_car_north_up(panel):
    win, source, example = panel
    source.feed(deepcopy(example))
    circuit = _circuit("AS5")
    whole = win._build_view()
    fit = win._fit_span(circuit)
    area = win._area()
    win.set_adjusting(True)

    _wheel(win, 1)
    view = win._build_view()
    row = next(r for r in example["standings"] if r["view"])
    assert win._span == pytest.approx(fit / ZOOM_STEP)
    assert view.frame == pytest.approx((fit / ZOOM_STEP, row["x"], row["y"]))
    # The observed car is in the middle and every arrow keeps its heading.
    assert (_own(view).x, _own(view).y) == pytest.approx(
        (area.center().x(), area.center().y()), abs=0.5
    )
    headings = {car.position: car.heading for car in whole.cars}
    assert all(headings[car.position] == car.heading for car in view.cars)
    # The span is the road across the shorter side of the map, at any size of the layer.
    projection = win._map_projection(circuit, view.frame)
    assert projection.m11() == pytest.approx(min(area.width(), area.height()) / win._span)
    assert projection.m22() == pytest.approx(-projection.m11()) and projection.m12() == 0

    # Closer still, the cars that fall outside the map are left out.
    _wheel(win, 8)
    close = win._build_view()
    assert 1 <= len(close.cars) < len(whole.cars)
    assert all(area.contains(QPointF(car.x, car.y)) for car in close.cars)
    assert (_own(close).x, _own(close).y) == pytest.approx(
        (area.center().x(), area.center().y()), abs=0.5
    )

    # The map moves with the car, not the car over the map.
    moved = deepcopy(example)
    next(r for r in moved["standings"] if r["view"]).update(x=row["x"] + 40.0, y=row["y"] - 25.0)
    revision = win.content_revision
    source.feed(moved)
    after = win._build_view()
    assert after.frame[1:] == pytest.approx((row["x"] + 40.0, row["y"] - 25.0))
    assert (_own(after).x, _own(after).y) == (_own(close).x, _own(close).y)
    assert win.content_revision > revision

    # A larger layer shows the same stretch of road, drawn larger.
    span = win._span
    scale = win._map_projection(circuit, after.frame).m11()
    win.resize(win.width() * 2, win.height() * 2)
    larger = win._build_view()
    assert larger.frame == after.frame and win._span == span
    assert win._map_projection(circuit, larger.frame).m11() == pytest.approx(2 * scale)


def test_zoom_runs_from_the_whole_circuit_to_the_closest_view(panel):
    win, source, example = panel
    source.feed(example)
    whole = win.render_to_image()
    win.set_adjusting(True)
    controls = win._controls()
    assert not win._can_zoom("out") and win._can_zoom("in")

    # A press on a button zooms and never drags the layer.
    place = win.pos()
    centre = controls["in"].center()
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, centre))
    win.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, win, centre + QPointF(3, 2)))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, centre + QPointF(3, 2)))
    assert win.pos() == place
    once = win._span
    assert once == pytest.approx(win._fit_span(_circuit("AS5")) / ZOOM_STEP)
    # Letting go off the button cancels the press.
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, centre))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, win._area().center()))
    assert win._span == once and win.pos() == place
    # A quick pair of clicks counts twice.
    _double_click(win, centre)
    assert win._span == pytest.approx(once / ZOOM_STEP**2)
    _click(win, controls["out"].center())
    assert win._span == pytest.approx(once / ZOOM_STEP)

    # The wheel stops at the closest view, and the plus has nothing left to do.
    _wheel(win, 60)
    assert win._span == _MIN_SPAN_M and not win._can_zoom("in")
    close = win.render_to_image()
    _click(win, controls["in"].center())
    _wheel(win, 2)
    assert win._span == _MIN_SPAN_M and win.render_to_image() == close

    # Back out, the whole circuit returns exactly as it was.
    _wheel(win, -60)
    assert win._span is None and not win._can_zoom("out")
    assert win.render_to_image() == whole
    _wheel(win, 4)
    _click(win, controls["fit"].center())
    assert win._span is None and win.render_to_image() == whole
    # A double click on the map does the same, as on the Analysis and Observer maps.
    _wheel(win, 4)
    _double_click(win, win._area().center())
    assert win._span is None

    # Up close the road runs past the map. None of it reaches the caption.
    _wheel(win, 12)
    view = win._build_view()
    road = win._background(view.track, view.splits, view.frame)
    dpr = road.devicePixelRatio()
    top = int(win._area().top() * dpr) - 1
    assert any(
        road.pixelColor(x, y).alpha()
        for x in range(0, road.width(), 3)
        for y in range(top + 2, road.height(), 3)
    )
    assert not any(
        road.pixelColor(x, y).alpha() for x in range(road.width()) for y in range(0, top, 2)
    )


def test_the_chosen_zoom_comes_back_and_the_samples_ignore_it(panel):
    win, source, example = panel
    source.feed(example)
    win.set_adjusting(True)
    _wheel(win, 5)
    chosen = win._span
    assert chosen == pytest.approx(win._fit_span(_circuit("AS5")) / ZOOM_STEP**5)

    again = TrackMapWindow(source)
    sample = TrackMapWindow(ExampleSource("track_map"))
    try:
        # The stretch of road is kept. Whether the mouse may change it is not.
        assert again._span == chosen and not again._adjusting
        again.resize(*again._default_size)
        again.show()
        assert again._build_view().frame == win._build_view().frame
        # The sample of the layer picker always shows the whole circuit, with no buttons.
        assert sample._span is None
        sample.set_adjusting(True)
        assert not sample._adjusting and sample._controls() == {}
        sample.zoom(3)
        assert TrackMapWindow(source)._span == chosen
    finally:
        dispose(again, sample)

    win.fit_circuit()
    fresh = TrackMapWindow(source)
    try:
        assert fresh._span is None
    finally:
        dispose(fresh)


def test_locking_or_hiding_the_layer_switches_its_zoom_off(panel):
    win, source, example = panel
    source.feed(example)
    win.set_adjusting(True)
    _wheel(win, 3)
    chosen = win._span

    win.set_locked(True)
    try:
        assert not win._adjusting and win._controls() == {}
        assert not _wheel(win, 3).isAccepted() and win._span == chosen
        win.set_adjusting(True)
        assert not win._adjusting  # a locked layer does not see the mouse at all
        assert win._controls() == {}
    finally:
        win.set_locked(False)
    assert not win._adjusting and win._span == chosen
    assert win._build_view().frame[0] == chosen  # the view itself stays

    win.set_adjusting(True)
    win.hide()
    assert not win._adjusting
    win.show()
    source.feed(deepcopy(example))
    assert not win._adjusting and list(win._controls()) == ["adjust"]


def test_a_closer_view_needs_a_position_and_keeps_the_last_one(panel):
    win, source, example = panel
    blind = deepcopy(example)
    own = next(r for r in blind["standings"] if r["view"])
    place = own["x"], own["y"]
    own.update(x=None, y=None)
    source.feed(blind)
    win.set_adjusting(True)
    win.zoom(6)
    # Nothing to follow yet: the whole circuit stays, and the choice is kept.
    assert win._span is not None and win._build_view().frame is None

    source.feed(deepcopy(example))
    assert win._build_view().frame[1:] == pytest.approx(place)

    # A delayed car has no fresh position: the map stays where it last saw it.
    late = deepcopy(example)
    next(r for r in late["standings"] if r["view"]).update(node=None, x=0.0, y=0.0)
    source.feed(late)
    assert win._build_view().frame[1:] == pytest.approx(place)
    source.feed(blind)
    assert win._build_view().frame[1:] == pytest.approx(place)

    # Another circuit starts whole: the old position means nothing there.
    elsewhere = deepcopy(blind)
    elsewhere["track"] = "BL1"
    source.feed(elsewhere)
    assert win._build_view().track == "BL1" and win._build_view().frame is None

    # No circuit, no buttons: there is nothing to bring closer.
    source.feed({"track": "", "standings": []})
    assert win._controls() == {}
    kept = win._span
    win.zoom(2)
    assert win._span == kept


def test_each_zoom_button_says_what_it_does(panel):
    win, source, example = panel
    source.feed(example)
    win.set_adjusting(True)
    shown = []
    from PySide6.QtWidgets import QToolTip

    original = QToolTip.showText
    QToolTip.showText = staticmethod(lambda *args: shown.append(args[1]))
    try:
        for box in win._controls().values():
            spot = box.center().toPoint()
            assert win.event(QHelpEvent(QEvent.Type.ToolTip, spot, win.mapToGlobal(spot)))
        elsewhere = win._area().center().toPoint()
        assert win.event(QHelpEvent(QEvent.Type.ToolTip, elsewhere, win.mapToGlobal(elsewhere)))
    finally:
        QToolTip.showText = original
    assert shown == [tr("Change the map zoom"), tr("Zoom out"), tr("Zoom in"), tr("Full map")]


def _guide_pixels(win) -> int:
    """How much of the road wears the colour of the theoretical line.

    Of the road alone: where letters are smoothed in colour, the edge of the P of
    a pit badge is a light cyan too.
    """
    win.render_to_image()
    if win._road.isNull():
        return 0
    road = win._road.convertToFormat(QImage.Format.Format_RGB32)
    rows = np.frombuffer(road.constBits(), dtype=np.uint8).reshape(road.height(), -1, 4)
    line = (OVERLAY_GUIDE.blue(), OVERLAY_GUIDE.green(), OVERLAY_GUIDE.red())
    # No timing line or road surface comes near it.
    near = np.abs(rows[:, : road.width(), :3].astype(int) - line) < 40
    return int(near.all(axis=2).sum())


def test_the_theoretical_line_is_on_the_road_only_when_asked_for(panel):
    win, source, example = panel
    win.resize(488, 456)
    source.feed(example)
    plain = win.render_to_image()
    road = win._road.cacheKey()
    assert not win._guide and _guide_pixels(win) == 0

    previous = win.content_revision
    win.set_theoretical_line(True)
    assert win.content_revision != previous
    whole = win.render_to_image()
    # Drawn once with the road, under the timing lines and the arrows.
    assert whole != plain and win._road.cacheKey() != road
    road = win._road.cacheKey()
    win.set_theoretical_line(True)
    assert win.render_to_image() == whole and win._road.cacheKey() == road

    # Up close the line shows where it runs inside the road.
    win.set_adjusting(True)
    _wheel(win, 9)
    assert win._build_view().frame is not None
    close = _guide_pixels(win)
    assert close > 300
    win.set_theoretical_line(False)
    assert _guide_pixels(win) == 0
    win.fit_circuit()
    assert win.render_to_image() == plain


@pytest.mark.parametrize("track", ["BL1", "BL1R", "AS5", "KY3", "RO1"])
def test_the_theoretical_line_stays_inside_the_road_it_is_drawn_on(track):
    circuit, line = _circuit(track), _theoretical_line(track)
    assert circuit is not None and line is not None
    points = [line.elementAt(i) for i in range(line.elementCount())]
    assert len(points) > 300
    assert all(circuit.path.contains(QPointF(point.x, point.y)) for point in points)
    # A closed circuit: the line ends where it began.
    assert (points[0].x, points[0].y) == (points[-1].x, points[-1].y)


@pytest.mark.parametrize("track", ["AU1", "LA1", "ZZ9"])
def test_an_open_area_or_an_unknown_track_has_no_theoretical_line(panel, track):
    """Autocross, a car park and a track without a table: there is no line to follow."""
    win, source, example = panel
    assert _theoretical_line(track) is None
    win.set_theoretical_line(True)
    source.feed({**example, "track": track})
    assert _guide_pixels(win) == 0


def test_the_choice_of_the_line_comes_back_and_the_samples_do_not_read_it(panel):
    win, source, _example = panel
    assert not win._guide
    win._settings().setValue(win._settings_key("theoretical_line"), True)
    again = TrackMapWindow(source)
    sample = TrackMapWindow(ExampleSource("track_map"))
    try:
        assert again._guide
        # The sample of the layer picker shows what its check box says, not the saved value.
        assert not sample._guide
        sample.set_theoretical_line(True)
        assert sample._guide
    finally:
        dispose(again, sample)


def test_the_circuit_follows_its_table_when_it_is_replaced_while_the_overlay_is_open(monkeypatch):
    """Each drawing was kept by the code of the track until the program closed."""
    import os

    from lfs_telemetry import user_dirs
    from lfs_telemetry.studio.widgets.live_modules.theoretical_line import _course
    from lfs_telemetry.telemetry.track import table_cache
    from tests.track_scenes import make_track

    monkeypatch.setattr(table_cache, "LOOK_AGAIN_S", 0.0)
    folder = user_dirs.data_dir() / "racing_lines"
    assert _circuit("XX1") is None and _course("XX1") is None

    def table(radius: float, age_s: int) -> None:
        path = make_track(folder, "XX1", radius=radius).table_path
        os.utime(path, (1_700_000_000 + age_s,) * 2)

    table(100.0, 0)
    circuit, line, course = _circuit("XX1"), _theoretical_line("XX1"), _course("XX1")
    assert circuit is not None and line is not None and course is not None
    assert _circuit("XX1") is circuit and _course("XX1") is course

    table(200.0, 10)
    assert _circuit("XX1").bounds.width() == pytest.approx(2 * circuit.bounds.width(), rel=0.1)
    assert _theoretical_line("XX1").boundingRect().width() > 1.5 * line.boundingRect().width()
    assert _course("XX1") is not course
