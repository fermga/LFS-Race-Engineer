"""Verify the shared radar without importing Qt or starting a live session."""

import json
import math
from copy import deepcopy

import pytest

from lfs_telemetry.telemetry.radar import (
    CAR_LENGTH_M,
    CAR_WIDTH_M,
    RadarModel,
    body_distance_m,
    quantize_view,
)


def _car(x, y, **fields):
    return {"x": x, "y": y, "d": math.hypot(x, y), **fields}


def _seen(radar, snap, scale_m=30.0, red_m=2.0, *, tags=None, after_s=0.0):
    """The range and the view of a snapshot, or of *after_s* seconds later."""
    radar.read(snap, tags)
    return radar.view(scale_m, red_m, after_s=after_s)


def _lamps(*cars, scale_m=30.0, red_m=2.0):
    return _seen(RadarModel(), {"cars": list(cars)}, scale_m, red_m)[1][3]


def test_radar_returns_only_geometry_and_never_mutates_the_driver_snapshot():
    left = _car(-2.2234, 1.0923, h=31, plid=72, name="Left car")
    right = _car(3.008, -7, h=-19.4, plid=61, name="Right car")
    snap = {
        "cars": [_car(1.1, 0, view=True), left, right, _car(0, -21)],
        "traffic": {"ahead_plid": 72, "behind_plid": 61, "ahead_gap_m": 2, "behind_gap_m": 9},
        "private": "driver data",
    }
    original = deepcopy(snap)
    reach, view = _seen(RadarModel(), snap, tags={72: "ahead"})
    assert reach == 10
    assert view == (
        ((-2.2234, 1.0923, 31, "ahead"), (3.008, -7, -19, None)),
        None,
        None,
        (True, False),
    )
    assert snap == original


def test_each_radar_owns_its_zoom_and_resets_on_scale_changes_or_signal_loss():
    radar, other = RadarModel(), RadarModel()
    near, middle = {"cars": [_car(0, 7)]}, {"cars": [_car(0, 9)]}
    assert _seen(radar, near)[0] == 10
    assert _seen(radar, middle)[0] == 10
    assert _seen(other, middle)[0] == 15
    assert _seen(radar, middle, 60)[0] == 20
    assert _seen(radar, middle, 30)[0] == 15
    assert _seen(radar, near)[0] == 10
    assert _seen(radar, {})[0] == 30
    assert _seen(radar, middle)[0] == 15


def test_rounding_follows_zoom_but_cannot_change_a_lamp_or_rim_membership():
    snap = {
        # The body of the first one is 2.004 m from our centre, just out of the red ring.
        "cars": [_car(-2.904, 1.0), _car(0, 10.001, plid=9)],
        "traffic": {"ahead_plid": 9, "ahead_gap_m": 19.7, "behind_gap_m": 31.3},
    }
    reach, view = _seen(RadarModel(), snap, tags={9: "gold"})
    assert reach == 10
    # To the nearest 40 cm it would be in it, and the other car on the dial.
    rest = ((20, "gold"), (31, None), (False, False))
    assert view == (((-2.904, 1.0, 0, None),), *rest)
    assert quantize_view(view, 0.4) == (((-2.8, 0.8, 0, None),), *rest)
    for unusable in (0.0, -1.0, math.nan):
        assert quantize_view(view, unusable) == view


@pytest.mark.parametrize("heading", [0, 45, -45, 90, 160, -135, 723])
@pytest.mark.parametrize(
    "centre", [(0, 9), (0.7, -6), (3, 4), (-3, 4), (3.5, -1), (-2, -2.5), (0.3, 0.2)]
)
def test_the_distance_to_a_car_is_to_the_closest_point_of_its_body(centre, heading):
    turn, steps = math.radians(heading), 80
    # Forward and to the right of that car. Its heading grows to the left.
    forward, right = (-math.sin(turn), math.cos(turn)), (math.cos(turn), math.sin(turn))
    closest = min(
        math.hypot(
            *(c + f * along + r * across for c, f, r in zip(centre, forward, right, strict=True))
        )
        for along in (CAR_LENGTH_M * (n / steps - 0.5) for n in range(steps + 1))
        for across in (CAR_WIDTH_M * (n / steps - 0.5) for n in range(steps + 1))
    )
    assert body_distance_m(*centre, heading) == pytest.approx(closest, abs=0.04)


@pytest.mark.parametrize(
    ("cars", "expected"),
    [
        ([_car(2.8, 0.5)], (False, True)),  # door to door on the right
        ([_car(-2.6, -3.0)], (True, False)),  # half a length back on the left
        ([_car(-2.6, 1.0), _car(2.8, -2.0)], (True, True)),  # three wide
        ([_car(0.4, 3.9)], (True, True)),  # in our line, on its bumper: no side
        ([_car(0.4, -3.9)], (True, True)),
        ([_car(3.0, 0.5)], (False, False)),  # 2.1 m from our centre to its door
        ([_car(0.4, 4.3)], (False, False)),
        # The same centre twice: turned to the right, its tail is nearer.
        ([_car(2.8, 2.9)], (False, False)),
        ([_car(2.8, 2.9, h=-45)], (False, True)),
        ([_car(0, 0, view=True)], (False, False)),  # the observed car itself
        ([], (False, False)),
    ],
)
def test_the_lamp_of_a_side_is_lit_while_a_car_there_is_inside_the_red_ring(cars, expected):
    assert _lamps(*cars) == expected


def test_the_lamps_follow_the_red_ring_of_the_settings_also_beyond_the_dial():
    beside = _car(-6.0, 0.0)
    assert [_lamps(beside, red_m=red)[0] for red in (2.0, 5.0, 5.2, 20.0)] == [0, 0, 1, 1]
    # The one in front closes the dial in to 10 m, and the other is left out of it.
    reach, view = _seen(RadarModel(), {"cars": [_car(0, 7), _car(12, 0)]}, 30.0, 11.5)
    assert (reach, len(view[0]), view[3]) == (10, 1, (True, True))
    assert _lamps(_car(-7, 0), _car(12, 0), red_m=11.0) == (1, 0)


@pytest.mark.parametrize("bad", [None, "bad", False, float("nan"), math.inf, -math.inf, 10**400])
def test_unusable_readings_cannot_trigger_zoom_lamps_or_invalid_json(bad):
    cars = [_car(-2.0, 0.1, d=bad), {"x": bad, "y": 2, "d": 3}, {"x": 2, "y": bad, "d": 2}]
    snap = {
        "cars": [None, *cars, _car(0, 18, h=bad, vx=bad, vy=bad, w=bad)],
        "traffic": {"ahead_gap_m": bad, "behind_gap_m": bad},
    }
    radar = RadarModel()
    reach, view = _seen(radar, snap, scale_m=bad, after_s=0.1)
    assert reach == 30 and not radar.moving
    assert view == (((0, 18, 0, None),), None, None, (False, False))
    assert quantize_view(view, bad) == view
    json.dumps(view, allow_nan=False)


def test_malformed_snapshot_collections_cannot_freeze_the_previous_frame():
    radar = RadarModel()
    assert _seen(radar, {"cars": [_car(2, 1)]})[1][3] == (False, True)
    assert _seen(radar, {"cars": 1, "traffic": ["invalid"]}) == _seen(RadarModel(), {})


def test_between_two_snapshots_a_car_goes_on_with_its_lamp_the_zoom_and_the_rim():
    """A car that comes from behind at 20 m/s is beside us in half a second."""
    radar = RadarModel()
    snap = {
        "cars": [_car(-2.5, -14.0, h=10.0, vx=0.5, vy=20.0, w=-40.0, plid=4)],
        "traffic": {"behind_plid": 4, "behind_gap_m": 14.2},
    }
    radar.read(snap, {4: "behind"})
    assert radar.moving
    seen = [radar.view(after_s=after_s) for after_s in (0.0, 0.25, 0.6, 1.5)]
    assert [reach for reach, _view in seen] == [30, 15, 10, 30]
    placed = [(x, y, heading) for _reach, ((car,), *_rest) in seen for x, y, heading, _tag in [car]]
    assert placed == [(-2.5, -14, 10), (-2.375, -9, 0), (-2.2, -2, -14), (-1.75, 16, -50)]
    assert [view[3] for _reach, view in seen] == [(0, 0), (0, 0), (1, 0), (0, 0)]
    # The dial that closed in on it leaves it out again, with its distance at the rim.
    radar.read(snap | {"cars": [_car(0.0, 7.0), *snap["cars"]]}, {4: "behind"})
    assert [radar.view(after_s=after_s)[1][2] for after_s in (0.0, 0.25)] == [(14, "behind"), None]
    # Nothing is taken on from a car that stands beside ours.
    radar.read({"cars": [_car(3, 3, vx=0.0, vy=0.0, w=0.0)]})
    assert not radar.moving
