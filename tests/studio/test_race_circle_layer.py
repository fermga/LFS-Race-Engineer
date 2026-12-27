"""The layer of the race circle: every car where it is round the lap."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import math
from typing import Any

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from lfs_telemetry.signs import CIRCLE, DIAL_GLASS
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import MAP_ARROW_COLORS, OVERLAY_CAPTION
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import race_circle as layer_module
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules.race_circle import (
    CircleCar,
    CircleContent,
    RaceCircleWindow,
    build_circle_content,
)
from lfs_telemetry.studio.widgets.live_modules.radar import RadarWindow
from lfs_telemetry.studio.widgets.live_tab import _GROUPS, _MODULES
from lfs_telemetry.telemetry import map_markers
from lfs_telemetry.telemetry import race_circle as circle_module
from lfs_telemetry.telemetry.map_markers import map_roles
from lfs_telemetry.telemetry.track.loader import cached_track_geometry
from lfs_telemetry.telemetry.track.proximity import TrackProximity
from tests.telemetry.test_track_proximity import _path

from ._live_fixtures import ManualClock, dispose, go_stale, next_picture, show


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def square(monkeypatch):
    """A lap of 40 m round a square. Its line is at node 2, and node 3 is 10 m after it."""
    route = TrackProximity(_path([(0, 0), (10, 0), (10, 10), (0, 10)], [2, 3, 0, 1], closed=True))
    monkeypatch.setattr(
        circle_module, "cached_proximity", lambda track: route if track == "SQ1" else None
    )


def _row(place: int, **facts: Any) -> dict[str, Any]:
    return {"plid": 10 + place, "pos": place, "view": False, "name": f"D{place}"} | {
        "laps_vs_view": 0,
        **facts,
    }


def _snapshot(**changes: Any) -> dict[str, Any]:
    rows = [
        _row(1, node=0, x=10, y=10),  # half the lap
        _row(2, node=3, x=8, y=0.5, view=True),  # two metres before node 3: a fifth of it
        _row(3, node=1, x=0, y=5, in_pit=True),  # 35 m, in the pit lane
        _row(4, node=2, x=0, y=0),  # on the line
    ]
    return {
        "ts": 1.0,
        "armed": True,
        "connected": True,
        "session_mode": "race",
        "track": "SQ1",
        "standings": rows,
    } | changes


@pytest.fixture
def layer(qapp, monkeypatch, square):
    """``layer()``: the window, its source, and the cars and the texts it paints."""
    made: list[Any] = []

    def make(opacity: float = 0.85):
        clock = ManualClock()
        source = LiveDataSource(clock=clock)
        win = RaceCircleWindow(source, opacity=opacity)
        written: dict[str, QColor] = {}
        cars: list[tuple[float, float, float, float, str]] = []
        draw = win._draw_text

        def note(p, box, flags, text, font, colour):
            written[text] = colour
            draw(p, box, flags, text, font, colour)

        def car(p, at, radius, heading, colour, *, edge):
            cars.append(
                (round(at.x(), 3), round(at.y(), 3), radius, heading % 360.0, colour.name())
            )

        monkeypatch.setattr(win, "_draw_text", note)
        monkeypatch.setattr(layer_module, "paint_car", car)
        made.append(win)
        show(win)
        qapp.processEvents()

        def feed(snap):
            written.clear()
            cars.clear()
            clock.now += 0.1
            source.feed(snap)
            next_picture(source, clock)
            qapp.processEvents()
            return cars, written

        return win, source, clock, feed

    yield make
    dispose(*made)


def _spot(share: float, radius: float) -> tuple[float, float]:
    angle = 2.0 * math.pi * share
    return (round(radius * math.sin(angle), 3), round(-radius * math.cos(angle), 3))


def test_the_layer_is_offered_with_the_race_next_to_the_cars_along_the_track():
    ids = [mid for mid, _label, _factory in _MODULES]
    assert ids.index("race_circle") == ids.index("track_traffic") + 1
    labels = {mid: label for mid, label, _factory in _MODULES}
    assert labels["race_circle"] == "Race circle"
    (group,) = [members for _name, members in _GROUPS if "race_circle" in members]
    assert "track_traffic" in group and "grip" not in group


def test_it_is_a_round_instrument_as_the_radar_is(qapp):
    source = LiveDataSource(clock=ManualClock())
    circle, radar = RaceCircleWindow(source), RadarWindow(source)
    try:
        assert circle.size() == radar.size()
        assert circle.GLASS == radar.GLASS == DIAL_GLASS
        # The road and the cars on it are inside the glass, and the pit lane inside the road.
        assert CIRCLE.road + CIRCLE.road_width / 2 + CIRCLE.car_own < DIAL_GLASS
        assert CIRCLE.pit + CIRCLE.car_pit < CIRCLE.road - CIRCLE.road_width / 2
    finally:
        dispose(circle, radar)


def test_every_car_is_at_its_share_of_the_lap_in_its_colour_of_the_maps(square):
    snap = _snapshot()
    roles = map_roles(snap)
    content = build_circle_content(snap)
    # In the order they are painted: the pits under the road, and the observed car over them all.
    assert content == CircleContent(
        (
            CircleCar(875, False, True, roles[13]),
            CircleCar(500, False, False, roles[11]),
            CircleCar(0, False, False, roles[14]),
            CircleCar(200, True, False, "own"),
        )
    )
    assert len({car.role for car in content.cars}) == 4
    # A car the standings do not name is one more, in the neutral colour.
    stranger = _snapshot()
    del stranger["standings"][0]["plid"]
    assert build_circle_content(stranger).cars[1].role == "unknown"


def test_the_finish_line_is_at_the_top_and_the_cars_go_round_clockwise(layer):
    _win, _source, _clock, feed = layer()
    snap = _snapshot()
    roles = map_roles(snap)
    cars, written = feed(snap)
    colour = {place: MAP_ARROW_COLORS[role].name() for place, role in roles.items()}
    assert cars == [
        # In the pits: inside the road and smaller, seven eighths of the way round.
        (*_spot(0.875, CIRCLE.pit), CIRCLE.car_pit, 45.0, colour[13]),
        # Half the lap is at the foot, and the car there goes to the left.
        (*_spot(0.5, CIRCLE.road), CIRCLE.car, 270.0, colour[11]),
        # On the line, at the top, it goes to the right.
        (*_spot(0.0, CIRCLE.road), CIRCLE.car, 90.0, colour[14]),
        (*_spot(0.2, CIRCLE.road), CIRCLE.car_own, 162.0, MAP_ARROW_COLORS["own"].name()),
    ]
    assert cars[1][:2] == (0.0, CIRCLE.road) and cars[2][:2] == (0.0, -CIRCLE.road)
    # A fifth of the lap is at the right, on the way down.
    assert cars[3][0] > 0.0 and cars[3][1] < 0.0
    assert not written


def test_it_is_painted_again_only_when_a_car_has_moved_in_it(layer):
    win, _source, _clock, feed = layer()
    feed(_snapshot())
    painted = win.paint_count
    for n in range(3):
        same = _snapshot(ts=2.0 + n)
        for row in same["standings"]:
            row.update(speed_kmh=100.0 + n, lap=3 + n)
        feed(same)
    assert win.paint_count == painted
    moved = _snapshot(ts=9.0)
    moved["standings"][0].update(x=9.0)  # a metre of a lap of forty
    cars, _written = feed(moved)
    assert win.paint_count == painted + 1
    assert cars[1][:2] == _spot(0.525, CIRCLE.road)


def test_without_the_cars_the_glass_says_why_and_without_data_it_says_nothing(layer, qapp):
    win, source, clock, feed = layer()
    nowhere = _snapshot()
    for row in nowhere["standings"]:
        row.update(node=None, x=None, y=None)
    for snap, text in (
        (_snapshot(track="XX9"), "Track reference unavailable"),
        (nowhere, "Track position unavailable"),
        (_snapshot(insim_connected=False), "Waiting for InSim"),
    ):
        cars, written = feed(snap)
        assert cars == [] and written == {tr(text): OVERLAY_CAPTION}, text
    # Some cars without a place leave the others where they are, and no text over them.
    some = _snapshot()
    some["standings"][0].update(node=None, x=None, y=None)
    cars, written = feed(some)
    assert len(cars) == 3 and not written
    cars, written = feed(_snapshot(track="XX9"))
    written.clear()
    go_stale(source, clock)
    next_picture(source, clock)
    qapp.processEvents()
    win.repaint()
    assert not written


def test_the_marks_of_the_sectors_are_part_of_the_face_and_come_with_the_checkpoints(qapp):
    geometry = cached_track_geometry("BL1")
    assert geometry is not None
    nodes = map_markers._map_layout("BL1", geometry)["split_nodes"]
    car = _row(
        1,
        view=True,
        node=int(geometry.pth_node[0]),
        x=float(geometry.xy[0][0]),
        y=float(geometry.xy[0][1]),
    )
    snap = _snapshot(track="BL1", standings=[car])
    clock = ManualClock()
    source = LiveDataSource(clock=clock)
    win = show(RaceCircleWindow(source))
    try:

        def picture(shot):
            clock.now += 0.1
            source.feed(shot)
            next_picture(source, clock)
            qapp.processEvents()
            return win.render_to_image()

        bare = picture(snap)
        assert win._look() == ((),)
        marked = picture(snap | {"ts": 2.0, "split_nodes": nodes})
        (splits,) = win._look()
        assert len(splits) == len(nodes) >= 1 and all(0.0 < share < 1.0 for share in splits)
        assert marked != bare
        # Where the first sector ends, the road has a mark across it.
        middle, unit = win._middle(), win._unit()
        x, y = _spot(splits[0], CIRCLE.road)
        at = (round(middle.x() + unit * x), round(middle.y() + unit * y))
        assert marked.pixelColor(*at) != bare.pixelColor(*at)
        assert picture(snap | {"ts": 3.0}) == bare
    finally:
        dispose(win)


def test_the_example_of_the_settings_shows_a_field_round_the_lap(qapp):
    source = ExampleSource("race_circle")
    win = RaceCircleWindow(source)
    try:
        content = build_circle_content(source.snapshot)
        assert not content.note and len(content.cars) >= 6
        assert content.cars[-1].own and sum(car.own for car in content.cars) == 1
        assert any(car.pit for car in content.cars) and content.splits
        assert len({car.at for car in content.cars}) == len(content.cars)
    finally:
        dispose(win)
