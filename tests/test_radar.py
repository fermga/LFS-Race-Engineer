"""Verify the shared radar without importing Qt or starting a live session."""

import json
import math
from copy import deepcopy

import pytest

from lfs_telemetry.telemetry.radar import (
    OUTLINE_AHEAD,
    OUTLINE_BEHIND,
    SIDE_ALONGSIDE,
    SIDE_CLEAR,
    SIDE_CLOSING,
    RadarModel,
    side_states,
    side_warnings,
)


def _car(x, y, **fields):
    return {"x": x, "y": y, "d": math.hypot(x, y), **fields}


def test_radar_returns_only_geometry_and_never_mutates_the_driver_snapshot():
    left = _car(-2.2234, 1.0923, h=31, plid=72, name="Left car")
    right = _car(3.008, -7, h=-19, plid=61, name="Right car")
    snap = {
        "cars": [_car(1.1, 0, view=True), left, right, _car(0, -21)],
        "traffic": {"ahead_plid": 72, "behind_plid": 61, "ahead_gap_m": 2, "behind_gap_m": 9},
        "private": "driver data",
    }
    original = deepcopy(snap)
    reach, view = RadarModel().update(snap)
    assert reach == 10
    assert view == (
        (
            (left["x"], left["y"], left["d"], OUTLINE_AHEAD, 30),
            (right["x"], right["y"], right["d"], OUTLINE_BEHIND, -18),
        ),
        True,
        False,
        None,
        None,
        ((SIDE_ALONGSIDE, left["y"]), (SIDE_CLOSING, right["y"])),
    )
    assert snap == original


def test_each_radar_owns_its_zoom_and_resets_on_scale_changes_or_signal_loss():
    radar, other = RadarModel(), RadarModel()
    near, middle = {"cars": [_car(0, 7)]}, {"cars": [_car(0, 9)]}
    assert radar.update(near)[0] == 10
    assert radar.update(middle)[0] == 10
    assert other.update(middle)[0] == 15
    assert radar.update(middle, 60)[0] == 20
    assert radar.update(middle, 30)[0] == 15
    assert radar.update(near)[0] == 10
    assert radar.update({})[0] == 30
    assert radar.update(middle)[0] == 15


def test_rounding_follows_zoom_but_cannot_change_overlap_or_rim_membership():
    snap = {
        "cars": [_car(-2.22, 4.5001), _car(0, 10.001, plid=9)],
        "traffic": {"ahead_plid": 9, "ahead_gap_m": 19.7, "behind_gap_m": 31.3},
    }
    radar = RadarModel()
    reach, view = radar.update(snap, dial_px=220)
    assert reach == 10 and (reach, view) == radar.update(snap, step_m=10 / 220)
    assert len(view[0]) == 1
    assert view[0][0][:2] == (-2.227, 4.5)
    assert view[1:] == (False, False, 20, 31, ((SIDE_CLOSING, 4.5), (SIDE_CLEAR, 0)))
    assert radar.update(snap, step_m=0.0)[1][0][0][:2] == (-2.22, 4.5001)


@pytest.mark.parametrize("bad", [None, "bad", False, float("nan"), math.inf, -math.inf, 10**400])
def test_unusable_readings_cannot_trigger_zoom_side_warnings_or_invalid_json(bad):
    cars = [_car(-2.0, 0.1, d=bad), {"x": bad, "y": 2, "d": 3}, {"x": 2, "y": bad, "d": 2}]
    snap = {
        "cars": [None, *cars, _car(0, 18, h=bad)],
        "traffic": {"ahead_gap_m": bad, "behind_gap_m": bad},
    }
    reach, view = RadarModel().update(snap, scale_m=bad, step_m=bad, dial_px=bad)
    assert reach == 30
    assert view == (((0, 18, 18, 0, 0),), False, False, None, None, ((0, 0), (0, 0)))
    assert side_states(cars[1:]) == view[-1]
    assert side_warnings(cars[1:]) == (False, False)
    json.dumps(view, allow_nan=False)


def test_malformed_snapshot_collections_cannot_freeze_the_previous_frame():
    radar = RadarModel()
    assert radar.update({"cars": [_car(2, 1)]})[1][2]
    assert radar.update({"cars": 1, "traffic": ["invalid"]}) == RadarModel().update({})
