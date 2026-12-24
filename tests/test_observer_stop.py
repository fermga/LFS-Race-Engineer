"""Completed stop evidence and frozen post-stop readings in Engineer."""

from __future__ import annotations

from copy import deepcopy

import pytest

from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.observer_stop import completed_stop
from lfs_telemetry.telemetry.observer_timing import TimingWatch
from lfs_telemetry.telemetry.protocol.packets import (
    PSE_BODY_MAJOR,
    PSE_BODY_MINOR,
    PSE_FR_WHL,
    PSE_LE_FR_DAM,
    PSE_REFUEL,
    PSE_SETUP,
    PSE_STOP,
)

_STOP = {
    "plid": 7,
    "laps_done": 18,
    "num_stops": 2,
    "stop_time_ms": 8420,
    "work": PSE_STOP | PSE_LE_FR_DAM | PSE_SETUP | PSE_REFUEL,
    "tyres": [255, 255, 1, 1],
    "fuel_add": None,
}


def _snapshot():
    return {
        "standings": [
            {
                "plid": 7,
                "name": "Local",
                "view": True,
                "pos": 1,
                "lap": 19,
                "in_pit": True,
                "pit_stops": 2,
                "speed_kmh": 20,
            }
        ],
        "session_mode": "race",
        "session_generation": 2,
        "track": "BL1",
        "race_laps_total": 30,
        "view_local_driver": True,
        "insim_connected": True,
        "view_last_stop": deepcopy(_STOP),
        "fuel_laps_remaining": 12.5,
        "fuel_margin_laps": -1.6,
    }


def _report(watch, snap, now):
    state = observer_state(snap)
    watch.update(state, now)
    return state["me"].get("last_stop")


def test_completed_stop_reports_lfs_work_and_tyre_changes_by_corner():
    snap = _snapshot()
    original = deepcopy(snap)
    report = observer_state(snap)["me"]["last_stop"]
    assert report == {
        "time_ms": 8420,
        "number": 2,
        "laps_done": 18,
        "refuel": True,
        "setup": True,
        "zones": ["fl"],
        "tyres": {"FL": "R2", "FR": "R2", "RL": None, "RR": None},
    }
    assert snap == original
    report = completed_stop(
        {**_STOP, "tyres": [0, 3, 4, 5], "work": PSE_BODY_MINOR | PSE_BODY_MAJOR}, 7
    )
    assert report["tyres"] == {"FL": "Road Super", "FR": "Road Normal", "RL": "R1", "RR": "R4"}
    assert report["zones"] == ["body_major"]
    assert not report["refuel"] and not report["setup"]
    report = completed_stop(
        {**_STOP, "tyres": [6, 7, 2, 255], "work": PSE_FR_WHL, "fuel_add": 20}, 7
    )
    assert report["tyres"] == {"FL": "R3", "FR": None, "RL": "Hybrid", "RR": "Knobbly"}
    assert report["refuel"] and not report["zones"]


def test_only_finish_confirms_and_no_start_means_no_details():
    for value in (None, {}, "stop", {**_STOP, "plid": 8}, {**_STOP, "plid": 7.0}):
        assert completed_stop(value, 7) is None
    for time in (None, True, 0, -1, "42", 2**32):
        assert completed_stop({**_STOP, "stop_time_ms": time}, 7) is None
    for work in (None, True, -1, "1", 2**32):
        stop = completed_stop({**_STOP, "tyres": [0] * 4, "work": work}, 7)
        assert stop == {"time_ms": 8420}
    report = completed_stop(
        {**_STOP, "tyres": [None, True, 255, 42], "work": PSE_FR_WHL, "fuel_add": 255}, 7
    )
    assert report["tyres"] == {"FL": None}
    assert not report["refuel"]
    for tyres in (None, [], [1, 2], "1111", [8] * 4):
        assert "tyres" not in completed_stop({**_STOP, "tyres": tyres}, 7)


def test_timing_only_and_other_cars_cannot_see_the_drivers_stop():
    snap = _snapshot()
    assert observer_state(snap, public_only=True)["me"] is None
    for change in (
        {"view_local_driver": False},
        {"insim_connected": False},
        {"capture_ended": True},
        {"view_last_stop": None},
        {"spectator_replay": True},
    ):
        assert "last_stop" not in observer_state({**snap, **change})["me"]
    for row in ({"is_ai": True}, {"retired": True}, {"plid": 8}):
        other = {**snap, "standings": [{**snap["standings"][0], **row}]}
        assert "last_stop" not in observer_state(other)["me"]
    snap["standings"].append({"plid": 8, "name": "Other", "view": True})
    assert "last_stop" not in observer_state(snap)["me"]


def test_pit_exit_and_first_settled_margin_remain_historical():
    snap = _snapshot()
    watch = TimingWatch()
    in_lane = _report(watch, snap, 0)
    assert "fuel_laps" not in in_lane
    row = snap["standings"][0]
    row["in_pit"] = False
    snap["fuel_laps_remaining"] = 12.4
    first = _report(watch, snap, 0.2)
    assert first["fuel_laps"] == 12.4
    # Never carry a stale pre-refuel finish estimate into the receipt.
    assert "margin_laps" not in _report(watch, snap, 1.5)
    row["lap"] = 20
    snap["fuel_laps_remaining"] = 11.8
    assert "margin_laps" not in _report(watch, snap, 2)
    snap["fuel_margin_laps"] = 0.8
    post = _report(watch, snap, 3.2)
    assert post["margin_laps"] == 0.8 and post["fuel_laps"] == 12.4
    assert "margin_laps" not in first
    snap.update(fuel_laps_remaining=7.6, fuel_margin_laps=-0.2)
    row["lap"] = 24
    assert _report(watch, snap, 5) == post
    row["in_pit"] = True
    assert _report(watch, snap, 6) == post
    snap["view_last_stop"].update(num_stops=3, laps_done=23, tyres=[255] * 4)
    following = _report(watch, snap, 7)
    assert following["number"] == 3 and "fuel_laps" not in following
    assert all(value is None for value in following["tyres"].values())


@pytest.mark.parametrize(
    "later", ["join", "new-session", "new-driver", "gap", "late-lane", "orphan"]
)
def test_no_fictitious_exit_sample_on_join_or_after_loss(later):
    snap = _snapshot()
    row = snap["standings"][0]
    watch = TimingWatch()
    if later == "orphan":
        snap["view_last_stop"]["work"] = None
    if later == "late-lane":
        row["lap"] = 25
    if later != "join":
        _report(watch, snap, 0)
    if later == "new-session":
        snap["session_generation"] += 1
    if later == "new-driver":
        row["name"] = "Replacement"
    row["in_pit"] = False
    report = _report(watch, snap, 6 if later == "gap" else 1)
    assert "fuel_laps" not in report and "margin_laps" not in report


def test_unavailable_fuel_is_never_reconstructed_from_the_pit_order():
    snap = _snapshot()
    snap.update(session_mode="practice", fuel_laps_remaining=None)
    watch = TimingWatch()
    _report(watch, snap, 0)
    snap["standings"][0]["in_pit"] = False
    assert "fuel_laps" not in _report(watch, snap, 1)
    snap["fuel_laps_remaining"] = 5
    later = _report(watch, snap, 3)
    assert "fuel_laps" not in later and "margin_laps" not in later
