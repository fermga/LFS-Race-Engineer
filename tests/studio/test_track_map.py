"""The map keeps the same orientation as the Observer and uses LFS arrow colours."""

from __future__ import annotations

import itertools
import math
import sys
from copy import deepcopy
from dataclasses import replace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QPointF
from PySide6.QtGui import QFontMetricsF, QImage, QPainter

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import MAP_ARROW_COLORS
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules.track_map import (
    TrackMapWindow,
    _circuit,
    _draw_car,
    _pit_badges,
    _projection,
)
from lfs_telemetry.telemetry.observer_feed import observer_state
from tests.studio._live_fixtures import dispose


@pytest.fixture()
def panel():
    app = create_app([sys.argv[0]])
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
            assert r["arrow"] == marker.arrow
    else:
        assert all(r["arrow"] == ("own" if r["me"] else "unknown") for r in web)
        assert all(c.arrow == ("own" if c.own else "unknown") for c in overlay)


def test_lfs_palette_and_pit_badges(panel):
    win, source, example = panel
    source.feed(example)
    cars = {car.position: car for car in win._build_view().cars}
    assert cars[4].own and cars[11].pit
    expected = {
        1: (255, 255, 192),
        2: (32, 176, 240),
        3: (224, 224, 32),
        4: (32, 224, 32),
        5: (255, 160, 0),
        8: (48, 48, 240),
        12: (208, 96, 0),
    }
    image = win.render_to_image()
    for pos, rgb in expected.items():
        car = cars[pos]
        assert MAP_ARROW_COLORS[car.arrow].getRgb()[:3] == rgb
        dpr = image.devicePixelRatio()
        assert image.pixelColor(round(car.x * dpr), round(car.y * dpr)).getRgb()[:3] == rgb
    assert all(c.pit for c, _ in _badges(win, tuple(cars.values())))


def test_driver_and_rivals_have_identical_size_and_no_glow(panel):
    win, source, example = panel
    source.feed(example)
    own = win._build_view().cars[0]
    assert own.own

    def marker(arrow):
        image = QImage(64, 64, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        with QPainter(image) as painter:
            car = replace(own, x=32, y=32, arrow=arrow)
            _draw_car(painter, car, 2.0)
        return image

    def coverage(image):
        return [image.pixelColor(x, y).alpha() for x in range(64) for y in range(64)]

    assert coverage(marker("own")) == coverage(marker("ai_ahead"))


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
    return _pit_badges(cars, win._area(), win._unit(), QFontMetricsF(win._font(10)))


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


@pytest.mark.parametrize("track", ["BL1", "BL1R", "SO4", "AS5"])
def test_projection_has_one_scale_and_keeps_north_up(panel, track):
    win, _, _ = panel
    route = _circuit(track)
    assert route is not None
    projection = _projection(route, win._area(), 13)
    assert projection.m11() == -projection.m22() > 0
    assert win._area().contains(projection.map(route.path).boundingRect())
    assert projection.map(route.start) == projection.map(route.path).pointAtPercent(0)
