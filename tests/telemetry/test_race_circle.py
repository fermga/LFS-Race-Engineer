"""The cars round the lap on a circle, as the overlay and the engineer's page draw them."""

from __future__ import annotations

from typing import Any

import pytest

from lfs_telemetry.telemetry import map_markers
from lfs_telemetry.telemetry import race_circle as module
from lfs_telemetry.telemetry.race_circle import CircleCar, RaceCircle, race_circle
from lfs_telemetry.telemetry.track.loader import cached_track_geometry
from lfs_telemetry.telemetry.track.proximity import TrackProximity
from lfs_telemetry.telemetry.track_traffic import NO_POSITION, NO_TRACK, PARTIAL, WAITING
from tests.telemetry.test_track_proximity import _path


@pytest.fixture
def square(monkeypatch):
    """A lap of 40 m round a square. Its line is at node 2, and node 3 is 10 m after it."""
    route = TrackProximity(_path([(0, 0), (10, 0), (10, 10), (0, 10)], [2, 3, 0, 1], closed=True))
    monkeypatch.setattr(module, "cached_proximity", lambda track: route if track == "SQ1" else None)


def _car(node: Any, x: Any = None, y: Any = None, **more: Any) -> dict[str, Any]:
    return {"node": node, "x": x, "y": y, **more}


def test_every_car_is_at_its_share_of_the_lap_whatever_lap_it_is_on(square):
    rows = [
        _car(3, 8, 0.5, lap=7, view=True),  # two metres before node 3
        _car(0, 10, 10, lap=3),  # half the lap
        _car(1, 0, 5, lap=9, in_pit=True),  # 35 m, in the pit lane
        _car(2, 0.0, 0.0, lap=7),  # on the line
    ]
    circle = race_circle({"track": "SQ1", "standings": rows})
    assert circle == RaceCircle(
        (
            CircleCar(0, 0.2, True, False),
            CircleCar(1, 0.5, False, False),
            CircleCar(2, 0.875, False, True),
            CircleCar(3, 0.0, False, False),
        )
    )
    # The rows can be the caller's own: the places are those of the list it gave.
    assert race_circle({"track": "SQ1", "standings": []}, rows[:2]).cars == circle.cars[:2]


def test_a_car_a_hair_before_the_line_is_not_put_a_whole_lap_away(square):
    (car,) = race_circle({"track": "SQ1", "standings": [_car(1, 0, 0.001)]}).cars
    assert car.share == 0.0


def test_a_car_without_a_place_is_left_out_and_the_picture_says_it_is_not_whole(square):
    rows = [_car(3, 8, 0.5, view=True), _car(None, 4, 4), "not a row", _car(0)]
    circle = race_circle({"track": "SQ1", "standings": rows})
    # The last one is known to its node alone: it is there, and the picture is partial.
    assert [(car.row, car.share) for car in circle.cars] == [(0, 0.2), (3, 0.5)]
    assert circle.note == PARTIAL
    assert race_circle({"track": "SQ1", "standings": rows[:1]}).note == ""


def test_a_car_known_to_its_node_alone_is_there_and_the_picture_is_not_whole(square):
    """A node can be tens of metres long: the car is somewhere along it."""
    circle = race_circle({"track": "SQ1", "standings": [_car(0)]})
    assert [(car.row, car.share) for car in circle.cars] == [(0, 0.5)]
    assert circle.note == PARTIAL
    # With its place it is exact, and the picture whole.
    assert race_circle({"track": "SQ1", "standings": [_car(0, 10, 10)]}).note == ""


@pytest.mark.parametrize(
    ("snap", "note"),
    [
        ({"track": "SQ1", "standings": [_car(3, 8, 0)], "insim_connected": False}, WAITING),
        ({"track": "SQ1", "standings": [_car(3, 8, 0)], "capture_ended": True}, WAITING),
        ({"track": "SQ1", "standings": []}, WAITING),
        ({"track": "SQ1"}, WAITING),
        ({"track": "SQ1", "standings": [_car(None), _car(9, 1, 1)]}, NO_POSITION),
        ({"track": "XX9", "standings": [_car(3, 8, 0)]}, NO_TRACK),
        ({"track": None, "standings": [_car(3, 8, 0)]}, NO_TRACK),
        ({"standings": [_car(3, 8, 0)]}, NO_TRACK),
    ],
)
def test_without_a_circle_the_picture_says_why(square, snap, note):
    assert race_circle(snap) == RaceCircle(note=note)


def test_a_track_that_does_not_close_on_itself_has_no_lap_to_go_round(monkeypatch):
    route = TrackProximity(_path([(0, 0), (10, 0), (20, 0)], [11, 12, 13]))
    assert route.lap_m == 0.0 and route.position(12, 10, 0) == 10
    monkeypatch.setattr(module, "cached_proximity", lambda track: route)
    assert race_circle({"track": "DR1", "standings": [_car(12, 10, 0)]}) == RaceCircle(
        note=NO_TRACK
    )


def test_the_sectors_end_where_the_checkpoints_of_the_session_are():
    geometry = cached_track_geometry("BL1")
    assert geometry is not None
    nodes = map_markers._map_layout("BL1", geometry)["split_nodes"]
    rows = map_markers.map_split_rows("BL1", nodes)
    assert len(rows) == len(nodes) >= 1
    car = _car(int(geometry.pth_node[0]), float(geometry.xy[0][0]), float(geometry.xy[0][1]))
    circle = race_circle({"track": "BL1", "standings": [car], "split_nodes": nodes})
    assert circle.cars == (CircleCar(0, 0.0, False, False),)
    expected = tuple(round(float(geometry.s_m[row]) / geometry.lap_length_m, 4) for row in rows)
    assert circle.splits == expected
    assert list(circle.splits) == sorted(circle.splits) and 0.0 < circle.splits[0] < 1.0
    # Without the checkpoints of the session there are no marks: none is made up.
    assert race_circle({"track": "BL1", "standings": [car]}).splits == ()
    assert race_circle({"track": "BL1", "standings": [car], "split_nodes": [70000]}).splits == ()
