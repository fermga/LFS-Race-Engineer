"""What the observer page is sent: the picture of the session, as data."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pytest

from lfs_telemetry.telemetry import observer_feed as feed
from lfs_telemetry.telemetry.lap_pace import lap_pace
from lfs_telemetry.telemetry.map_markers import map_splits
from lfs_telemetry.telemetry.observer_feed import (
    OPEN_GROUND_M,
    GapWatch,
    PlaceWatch,
    TyreWatch,
    observer_state,
    track_outline,
    venue_outline,
)
from lfs_telemetry.telemetry.protocol import packets as og
from lfs_telemetry.telemetry.track import loader
from lfs_telemetry.telemetry.track.loader import cached_track_geometry, tabled_tracks


def car(pos: int, plid: int, name: str, **facts: Any) -> dict[str, Any]:
    """A row of the standings as the capture publishes it."""
    row: dict[str, Any] = {
        "pos": pos,
        "plid": plid,
        "x": 10.0 * plid,
        "y": -5.0 * plid,
        "name": name,
        "lap": 1,
        "last_lap_ms": None,
        "best_lap_ms": None,
        "view": False,
        "gap_to_leader_s": None,
        "gap_to_leader_ms": None,
        "interval_s": None,
        "interval_ms": None,
        "laps_down": 0,
        "in_pit": False,
        "pit_stops": 0,
        "blue_flag": False,
        "yellow_flag": False,
        "finished": False,
        "sectors_ms": None,
        "sector_marks": None,
    }
    row.update(facts)
    return row


def snap(rows: list[dict[str, Any]], ts: float = 0.0, **facts: Any) -> dict[str, Any]:
    out: dict[str, Any] = {
        "ts": ts,
        "track": "BL1",
        "session_mode": "race",
        "race_laps_total": 8,
        "num_sectors": None,
        "current_lap_ms": None,
        "delta_vs_best_ms": None,
        "view_speed_kmh": None,
        "view_gear": None,
        "view_rpm": None,
        "view_throttle": None,
        "view_brake": None,
        "view_fuel_pct": None,
        "fuel_laps_remaining": None,
        "standings": rows,
    }
    out.update(facts)
    return out


# ---------------------------------------------------------------------------
# The picture of the moment
# ---------------------------------------------------------------------------


def test_state_of_a_race():
    rows = [
        car(1, 4, "A", lap=5, last_lap_ms=90_500, best_lap_ms=90_100, pit_stops=1),
        car(2, 7, "Me", lap=5, view=True, best_lap_ms=89_900, gap_to_leader_s=2.4, interval_s=2.4),
        car(3, 9, "C", lap=4, laps_down=1, in_pit=True, interval_s=31.0),
    ]
    state = observer_state(snap(rows))

    assert state["live"] is True
    assert state["session"] == {
        "mode": "race",
        "epoch": None,
        "at_ms": 0,
        "track": "BL1",
        "laps_total": 8,
        "leader_lap": 5,
        "cars": 3,
        "sectors": 0,
        "split_lines": [],
    }
    assert state["rows"][0] == {
        "plid": 4,
        "grid_pos": None,
        "checkpoint": None,
        "speed_kmh": None,
        "pos": 1,
        "name": "A",
        "lap": 5,
        "last_ms": 90_500,
        "last_mark": "bad",
        "pace_3_ms": None,
        "best_ms": 90_100,
        "gap_s": None,
        "gap_ms": None,
        "int_s": None,
        "int_ms": None,
        "laps_down": 0,
        "pit": False,
        "penalty": "",
        "events": {},
        "stops": 1,
        "x": 40.0,
        "y": -20.0,
        "heading_rad": None,
        "arrow": "ahead",
        "blue": False,
        "yellow": False,
        "finished": False,
        "me": False,
        "fastest": False,
        "move": 0,
        "sectors": None,
        "current_sectors": None,
        "best_lap_sectors_ms": None,
    }
    mine = state["rows"][1]
    assert (mine["me"], mine["fastest"], mine["gap_s"], mine["int_s"]) == (True, True, 2.4, 2.4)
    assert (state["rows"][2]["pit"], state["rows"][2]["laps_down"]) == (True, 1)
    assert state["fastest"] == {"name": "Me", "ms": 89_900}
    assert state["flags"] == {"yellow": [], "finish": False}
    json.dumps(state, allow_nan=False)  # plain data, ready to be sent


def test_pace_stays_with_each_driver_and_the_view_keeps_its_capture_checks():
    rows = [
        car(1, 4, "A", pace_3_ms=71_100),
        car(2, 7, "B", pace_3_ms=72_100, view=True),
        car(3, 5, "C", pace_3_ms=73_100, in_pit=True),
        car(4, 6, "D"),
    ]
    for value in (None, 72_250):
        state = observer_state(snap(rows, pace_3_ms=value))
        assert [row["pace_3_ms"] for row in state["rows"]] == [71_100, value, None, None]
        assert state["me"]["pace_3_ms"] == value


def test_map_preserves_orientation_and_pit_state_even_without_a_track_node():
    rows = [
        car(1, 1, "A", heading_rad=0.0),
        car(2, 2, "B", view=True, in_pit=True, node=None, heading_rad=1.5708, blue_flag=True),
        car(3, 3, "C", heading_rad=float("nan")),
        car(4, 4, "D"),  # Earlier captures have coordinates but no heading.
    ]
    state = observer_state(snap(rows))
    assert [row["heading_rad"] for row in state["rows"]] == [0.0, 1.5708, None, None]
    mine = state["rows"][1]
    assert (mine["me"], mine["pit"], mine["blue"]) == (True, True, True)
    assert (mine["x"], mine["y"]) == (20.0, -10.0)
    json.dumps(state, allow_nan=False)


def test_the_observed_driver_and_the_cars_next_to_it():
    rows = [
        car(1, 4, "A"),
        car(2, 7, "Me", view=True, interval_s=2.4),
        car(3, 9, "C", interval_s=0.8),
    ]
    figures = {
        "current_lap_ms": 45_310,
        "delta_vs_best_ms": -310,
        "view_speed_kmh": 173.2,
        "speed_delta_kmh_vs_best": -3.2,
        "view_gear": 4,
        "view_rpm": 6543.0,
        "view_local_driver": True,
        "insim_connected": True,
        "view_throttle": 0.835,
        "view_brake": 0.0,
        "view_clutch": 1.0,
        "view_steer_deg": -12.8,
        "view_fuel_pct": 47.29,
        "fuel_laps_remaining": 12.6,
        "fuel_margin_laps": 1.25,
        "pace_3_ms": 71_240,
        "fuel_burn_pct_per_lap": 3.75,
    }
    me = observer_state(snap(rows, **figures))["me"]
    assert me == {
        "row": 1,
        "previous_best_sectors_ms": None,
        "qualifying_ref_sectors_ms": None,
        # The gap in front is this car's interval; the gap behind, the next car's.
        "ahead": {"pos": 1, "name": "A", "gap_s": 2.4, "gap_ms": None, "trend_s": None},
        "behind": {"pos": 3, "name": "C", "gap_s": 0.8, "gap_ms": None, "trend_s": None},
        # How it is being driven: third gear is LFS's 4 (0 reverse, 1 neutral).
        "speed_kmh": 173.2,
        "speed_delta_kmh": -3.2,
        "gear": "3",
        "rpm": 6543.0,
        "limiter": None,
        "throttle_pct": 83.5,
        "brake_pct": 0.0,
        "clutch_pct": 100.0,
        "steer_deg": -12.8,
        "warnings": [],
        "tyres": [
            {
                "corner": c,
                "temp_c": None,
                "mean_c": None,
                "grip_pct": None,
                "active": [],
            }
            for c in ("FL", "FR", "RL", "RR")
        ],
        "tyre_laps": 0,
        # Without a node there is no knowing who is near on the track, nor where on the lap.
        "traffic": {"ahead": [], "behind": [], "note": "no_position"},
        "circle": {"cars": [], "splits": [], "note": "no_position"},
        # Without a whole lap there is no line to draw of the tyres.
        "grip_trend": {"trend": None, "count": 0, "tyres": [], "marks": [], "laps": []},
        "air_trend": {"trend": None, "count": 0, "tyres": [], "marks": [], "laps": []},
        "pace": {"trend_s": None, "count": 0, "cars": [], "best": None, "seconds": [], "laps": []},
        "pace_3_ms": 71_240,
        "fuel_burn_pct_per_lap": 3.75,
        "lap_ms": 45_310,
        "delta_ms": -310,
        "fuel_pct": 47.29,
        "fuel_laps": 12.6,
        "fuel_margin_laps": 1.25,
    }


def test_the_moment_of_the_places_is_told_with_them():
    """The page moves the cars by it, however late an answer arrives."""
    rows = [car(1, 4, "A", view=True)]
    assert observer_state(snap(rows, ts=12.3456))["session"]["at_ms"] == 12_346
    # The places are of a moment before the snapshot that brings them.
    assert observer_state(snap(rows, ts=12.3456, cars_age_s=0.045))["session"]["at_ms"] == 12_301
    assert observer_state({"standings": rows})["session"]["at_ms"] is None


def test_the_pace_of_the_observed_driver_and_of_the_cars_being_raced():
    def laps(*times):
        return [[n, ms] for n, ms in enumerate(times, 1)]

    rows = [
        car(1, 4, "A", recent_laps=laps(60_000, 60_400)),
        car(2, 7, "Me", view=True, recent_laps=laps(60_500, 60_300)),
        car(3, 9, "C", recent_laps=laps(61_000, 60_900)),
    ]
    pace = observer_state(snap(rows))["me"]["pace"]
    shown = [(c["row"], c["place"], c["own"], c["last_ms"]) for c in pace["cars"]]
    assert shown == [(1, 2, True, 60_300), (0, 1, False, 60_400), (2, 3, False, 60_900)]
    assert pace["count"] == 2
    # The picture is the one of the overlay, as plain data.
    view = lap_pace(rows, "race")
    told = json.loads(json.dumps(pace, allow_nan=False))
    assert told["cars"][0]["lines"] == json.loads(json.dumps(view.cars[0].lines))
    assert told["seconds"] == json.loads(json.dumps(view.seconds))
    # Outside a race nobody else is raced, and nobody without the engineer's page sees it.
    alone = observer_state(snap(rows, session_mode="practice"))["me"]["pace"]["cars"]
    assert [(c["row"], c["place"]) for c in alone] == [(1, None)]
    assert "recent_laps" not in json.dumps(observer_state(snap(rows), public_only=True))


def test_the_circle_of_the_race_is_the_one_of_the_overlay_as_plain_data(monkeypatch):
    """Every car at its share of the lap, by its row, and who is in the pits told apart."""
    from lfs_telemetry.telemetry import race_circle as circle
    from lfs_telemetry.telemetry.track.proximity import TrackProximity
    from tests.telemetry.test_track_proximity import _path

    # A lap of 40 m round a square, with its line at node 2.
    route = TrackProximity(_path([(0, 0), (10, 0), (10, 10), (0, 10)], [2, 3, 0, 1], closed=True))
    monkeypatch.setattr(circle, "cached_proximity", lambda track: route if track == "SQ1" else None)
    rows = [
        car(1, 4, "A", node=0, x=10, y=10),
        car(2, 7, "Me", view=True, node=3, x=8, y=0.5),
        car(3, 9, "C", node=1, x=0, y=5, in_pit=True),
    ]
    shot = snap(rows, track="SQ1")
    state = observer_state(shot)
    told = state["me"]["circle"]
    assert told == {
        "cars": [[0, 0.5, False], [1, 0.2, False], [2, 0.875, True]],
        "splits": [],
        "note": "",
    }
    assert [state["rows"][row]["name"] for row, _share, _pit in told["cars"]] == ["A", "Me", "C"]
    assert state["me"]["row"] == 1
    view = circle.race_circle(shot)
    assert [[c.row, c.share, c.pit] for c in view.cars] == told["cars"]
    assert json.loads(json.dumps(told, allow_nan=False)) == told
    # A track the application has no table of has no lap to go round, and the page is told so.
    assert observer_state(snap(rows))["me"]["circle"] == {
        "cars": [],
        "splits": [],
        "note": "no_track",
    }
    # Without a signal there is no saying where anybody is.
    assert observer_state(dict(shot, capture_ended=True))["me"]["circle"] is None
    # Nobody without the engineer's page is sent it.
    assert "circle" not in json.dumps(observer_state(shot, public_only=True))


def test_the_tyres_lap_after_lap_are_the_pictures_of_the_overlay_as_plain_data():
    from lfs_telemetry.telemetry.tyre_trend import air_trend, grip_trend

    wheels = ("FL", "FR", "RL", "RR")

    def lap(number, grip, *air):
        return {
            "lap": number,
            "grip_pct": dict(zip(wheels, grip, strict=True)),
            "sectors_c": [dict(zip(wheels, sector, strict=True)) for sector in air],
        }

    laps = [
        lap(3, (60, 64, 70, 72), (50, 52, 40, 42), (52, 54, 41, 43)),
        lap(4, (58, 62, 69, 71), (53, 55, 42, 44), (54, 56, 43, 45)),
        lap(5, (57, 60, 68, 70), (55, 57, 44, 46), (56, 58, 45, 47)),
        lap(6, (55, 59, 66, 69), (57, 59, 46, 48), (58, 60, 47, 49)),
    ]
    shot = snap([car(1, 1, "Me", view=True)], tyre_trend={"laps": laps})
    me = observer_state(shot)["me"]

    def plain(value):
        return json.loads(json.dumps(value, allow_nan=False))

    for told, view in ((me["grip_trend"], grip_trend(shot)), (me["air_trend"], air_trend(shot))):
        assert plain(told) == told
        assert (told["trend"], told["count"]) == (view.trend, view.known)
        assert [tyre["wheel"] for tyre in told["tyres"]] == [tyre.wheel for tyre in view.tyres]
        assert [tyre["last"] for tyre in told["tyres"]] == [tyre.last for tyre in view.tyres]
        assert [tyre["lines"] for tyre in told["tyres"]] == plain([t.lines for t in view.tyres])
        assert told["marks"] == plain(view.marks) and told["laps"] == plain(view.laps)
    # The mean of the four is the first line of the grip, and the air has none.
    assert [tyre["wheel"] for tyre in me["grip_trend"]["tyres"]] == ["", *wheels]
    assert [tyre["wheel"] for tyre in me["air_trend"]["tyres"]] == list(wheels)
    assert (me["grip_trend"]["trend"], me["air_trend"]["trend"]) == (-1.4, None)
    assert me["grip_trend"]["count"] == me["air_trend"]["count"] == 4
    # They are of laps that are over: they stay when the signal is lost.
    lost = observer_state(dict(shot, capture_ended=True))["me"]
    assert (lost["grip_trend"], lost["air_trend"]) == (me["grip_trend"], me["air_trend"])
    # Nobody without the engineer's page is sent them.
    public = json.dumps(observer_state(shot, public_only=True))
    assert "grip_trend" not in public and "air_trend" not in public and "sectors_c" not in public


def test_controls_are_private_and_follow_a_single_verified_local_driver():
    rows = [car(1, 1, "A"), car(2, 2, "B", view=True, in_pit=True)]
    source = snap(
        rows,
        view_local_driver=True,
        insim_connected=True,
        view_throttle=1,
        view_brake=0.4,
        view_clutch=0.5,
        view_steer_deg=9.1,
    )
    fields = ("throttle_pct", "brake_pct", "clutch_pct", "steer_deg")
    state = observer_state(source)
    assert tuple(state["me"][f] for f in fields) == (100, 40, 50, 9.1)
    public = observer_state(source, public_only=True)
    assert public["me"] is None
    assert all(f not in json.dumps(public) for f in fields)
    assert all(f not in row for row in state["rows"] for f in fields)
    for changes in (
        {"view_local_driver": False},
        {"insim_connected": False},
        {"capture_ended": True},
        {"standings": [dict(row, view=True) for row in rows]},
        {"standings": [dict(rows[1], plid=0)]},
        {"standings": [dict(rows[1], is_ai=True)]},
        {"standings": [dict(rows[1], retired=True)]},
    ):
        me = observer_state({**source, **changes})["me"]
        assert all(me[f] is None for f in fields)


@pytest.mark.parametrize("bad", [None, False, "1", float("inf"), float("nan"), [], {}])
def test_missing_or_invalid_controls_never_look_like_released_pedals_or_straight_wheels(bad):
    source = snap(
        [car(1, 1, "A", view=True)],
        view_local_driver=True,
        insim_connected=True,
        view_throttle=bad,
        view_brake=-0.1,
        view_clutch=1.1,
        view_steer_deg=bad,
    )
    me = observer_state(source)["me"]
    assert all(me[f] is None for f in ("throttle_pct", "brake_pct", "clutch_pct", "steer_deg"))
    json.dumps(me, allow_nan=False)


@pytest.mark.parametrize(
    "bits, expected",
    [
        (og.DL_ENGINE, ["engine"]),
        (og.DLF_ENGINE_SEVERE, []),
        (og.DLF_ENGINE_SEVERE | og.DL_BATTERY, ["battery"]),
        (og.DL_OILWARN, ["oil_warn"]),
        (og.DL_FUELWARN, ["fuel_warn"]),
        (og.DL_ABS | og.DL_TC | og.DL_FULLBEAM | og.DL_HANDBRAKE | og.DL_PITSPEED, []),
        (
            og.DL_ENGINE | og.DLF_ENGINE_SEVERE | og.DL_OILWARN | og.DL_BATTERY | og.DL_FUELWARN,
            ["engine_severe", "oil_warn", "battery", "fuel_warn"],
        ),
    ],
)
def test_only_the_observed_driver_has_active_outgauge_warnings(bits, expected):
    rows = [car(1, 1, "Other"), car(2, 2, "Me", view=True)]
    state = observer_state(snap(rows, view_show_lights=bits))
    assert json.loads(json.dumps(state))["me"]["warnings"] == expected
    assert all("warnings" not in row for row in state["rows"])
    assert observer_state(snap(rows[:1], view_show_lights=bits))["me"] is None


@pytest.mark.parametrize("mode", ["practice", "qualifying", "race"])
def test_public_notices_are_per_car_and_require_a_live_session(mode):
    repair = {"repair": "repairing", "zones": ["front", "rl", "body_major"]}
    rows = [
        car(1, 4, "Me", view=True, off_path=True, events={"incident": "contact"}),
        car(2, 5, "In pits", in_pit=True, off_path=True, events=repair),
        car(3, 6, "Out", retired=True, off_path=True, events={"incident": "wall"}),
        car(4, 7, "Old data", events={"repair": "repaired", "zones": ["bad"], "incident": 5}),
    ]
    current = snap(rows, session_mode=mode)
    assert [r["events"] for r in observer_state(current)["rows"]] == [
        {"off_path": True, "incident": "contact"},
        repair,
        {"retired": True, "incident": "wall"},
        {},
    ]
    rows[1]["events"] = {"repair": "repaired", "zones": ["fr", "unknown"]}
    assert observer_state(current)["rows"][1]["events"] == {"repair": "repaired", "zones": ["fr"]}
    for change in ({"insim_connected": False}, {"capture_ended": True}):
        assert not any(row["events"] for row in observer_state({**current, **change})["rows"])


@pytest.mark.parametrize(
    ("speed", "level"),
    [(0, "light"), (4.9, "light"), (5, "medium"), (19.9, "medium"), (20, "strong"), (45, "strong")],
)
def test_contact_intensity_only_uses_measured_closing_speed(speed, level):
    rows = [
        car(i, i, str(i), speed_kmh=200, events={"incident": kind, "closing_kmh": speed})
        for i, kind in enumerate(("contact", "object", "wall"), 1)
    ]
    first, second, third = observer_state(snap(rows))["rows"]
    assert first["events"] == {"incident": "contact", "closing_kmh": speed, "impact": level}
    assert second["events"] == {"incident": "object", "closing_kmh": speed, "impact": level}
    assert third["events"] == {"incident": "wall"}


@pytest.mark.parametrize("speed", [None, "55", True, float("nan"), -1, 2000])
def test_invalid_closing_speed_preserves_only_the_reported_incident(speed):
    contact = car(1, 5, "Car", events={"incident": "object", "closing_kmh": speed})
    assert observer_state(snap([contact]))["rows"][0]["events"] == {"incident": "object"}


def test_dashboard_warnings_also_follow_the_live_lamps_in_the_pit_lane():
    rows = [car(1, 1, "Me", view=True, in_pit=True, node=None)]
    current = snap(rows, view_show_lights=og.DL_OILWARN | og.DL_BATTERY)
    assert observer_state(current)["me"]["warnings"] == ["oil_warn", "battery"]
    for change in (
        {"view_show_lights": 0},
        {"view_show_lights": None},
        {"insim_connected": False},
        {"capture_ended": True},
    ):
        assert observer_state({**current, **change})["me"]["warnings"] == []
    assert observer_state(snap(rows))["me"]["warnings"] == []


@pytest.mark.parametrize("raw", [True, -1, 2**32 + og.DL_ENGINE, "2048", 2048.5, [], {}])
def test_invalid_dashboard_bits_cannot_trigger_a_warning(raw):
    rows = [car(1, 1, "Me", view=True)]
    assert observer_state(snap(rows, view_show_lights=raw))["me"]["warnings"] == []


@pytest.mark.parametrize("driver", [{"in_pit": True}, {"finished": True}, {}])
def test_speed_comparison_needs_a_live_lap_on_track(driver):
    rows = [car(1, 1, "Me", view=True, **driver)]
    state = observer_state(snap(rows, speed_delta_kmh_vs_best=3.0, capture_ended=not driver))
    assert state["me"]["speed_delta_kmh"] is None


@pytest.mark.parametrize(
    "session, driver",
    [
        ({"session_mode": "qualifying"}, {}),
        ({"session_mode": "practice"}, {}),
        ({"race_laps_total": None}, {}),
        ({"race_laps_total": 0}, {}),
        ({}, {"laps_down": 1}),
        ({}, {"finished": True}),
    ],
)
def test_fuel_range_stays_visible_when_the_distance_to_the_flag_is_unknown(session, driver):
    rows = [car(1, 1, "A"), car(2, 2, "B", view=True, **driver)]
    state = observer_state(snap(rows, fuel_margin_laps=-0.3, fuel_laps_remaining=7.7, **session))
    assert state["live"] and state["me"]["fuel_laps"] == 7.7
    assert state["me"]["fuel_margin_laps"] is None


@pytest.mark.parametrize("signal", [{"insim_connected": False}, {"capture_ended": True}])
def test_stale_standings_keep_times_but_lose_speed_and_live_fuel_estimate(signal):
    rows = [car(1, 1, "A", view=True, last_lap_ms=90_000, speed_kmh=120)]
    current = snap(rows, fuel_margin_laps=-0.3)
    assert observer_state(current)["me"]["fuel_margin_laps"] == -0.3
    state = observer_state({**current, **signal})
    assert not state["live"] and state["rows"][0]["last_ms"] == 90_000
    assert state["rows"][0]["speed_kmh"] is None
    assert state["me"]["fuel_margin_laps"] is None


def test_each_row_has_its_own_player_id_and_insim_speed_even_when_names_match():
    rows = [
        car(1, 4, "A", speed_kmh=125.4),
        car(2, 7, "A", view=True, speed_kmh=0),
        car(3, 5, "C", speed_kmh=17.2, node=None),
        car(4, 8, "D", speed_kmh=float("nan")),
        car(5, 6, "E", speed_kmh=-1),
        car(6, 9, "F", speed_kmh=60.3, node=None, in_pit=True, off_path=True),
        {"name": "No ID"},
    ]
    state = observer_state(snap(rows, view_speed_kmh=12.3))
    assert [(r["plid"], r["speed_kmh"]) for r in state["rows"]] == [
        (4, 125.4),
        (7, 0),
        (5, None),
        (8, None),
        (6, None),
        (9, 60.3),
        (None, None),
    ]
    assert "plid" not in state["me"] and state["me"]["speed_kmh"] == 12.3
    del rows[1]["speed_kmh"]
    assert observer_state(snap(rows, view_speed_kmh=12.3))["rows"][1]["speed_kmh"] is None


def test_what_the_gaps_changed_over_the_last_lap_goes_with_the_cars_next_to_the_driver():
    rows = [
        car(1, 4, "A"),
        car(2, 7, "Me", view=True, interval_s=2.4),
        car(3, 9, "C", interval_s=0.8),
    ]
    me = observer_state(snap(rows), None, {"ahead": -0.4, "behind": 0.25})["me"]
    assert (me["ahead"]["trend_s"], me["behind"]["trend_s"]) == (-0.4, 0.25)
    one = observer_state(snap(rows), None, {"behind": 0.25})["me"]
    assert (one["ahead"]["trend_s"], one["behind"]["trend_s"]) == (None, 0.25)
    odd = observer_state(snap(rows), None, {"ahead": float("nan"), "behind": "closing"})["me"]
    assert (odd["ahead"]["trend_s"], odd["behind"]["trend_s"]) == (None, None)


@pytest.mark.parametrize(
    ("raw", "said"),
    [(0, "R"), (1, "N"), (2, "1"), (3, "2"), (7, "6"), (None, None), (-1, None), ("x", None)],
)
def test_the_gear_is_said_as_the_driver_sees_it(raw, said):
    rows = [car(1, 1, "Me", view=True)]
    assert observer_state(snap(rows, view_gear=raw))["me"]["gear"] == said


def test_tyre_events_are_live_beside_the_temperatures_of_now_and_of_the_last_laps():
    rows = [car(1, 1, "Me", view=True)]
    shot = snap(
        rows,
        tyres=[
            {"corner": "RR", "temp_c": 82, "spin": True},
            {"corner": "FL", "temp_c": 90, "lock": True, "spin": 1, "slide": True},
            None,
        ],
        tyre_laps={
            "laps": 2,
            "mean_c": {"FL": 88.4, "RL": 81.0, "RR": float("nan")},
        },
    )
    me = observer_state(shot)["me"]
    shown = [(w["corner"], w["temp_c"], w["mean_c"], w["active"]) for w in me["tyres"]]
    assert shown == [
        ("FL", 90, 88.4, ["lock", "slide"]),
        ("FR", None, None, []),
        ("RL", None, 81.0, []),
        ("RR", 82, None, ["spin"]),
    ]
    assert me["tyre_laps"] == 2


@pytest.mark.parametrize("laps", [None, [], {}, {"laps": 1, "mean_c": None}, {"mean_c": 3}])
def test_without_a_whole_lap_the_tyres_have_only_the_reading_of_now(laps):
    shot = snap(
        [car(1, 1, "Me", view=True)], tyres=[{"corner": "FL", "temp_c": 41}], tyre_laps=laps
    )
    me = observer_state(shot)["me"]
    front = me["tyres"][0]
    assert (front["temp_c"], front["mean_c"]) == (41, None)
    assert me["tyre_laps"] == (1 if laps and laps.get("laps") else 0)


@pytest.mark.parametrize(
    ("lights", "on"), [(None, None), (-1, None), (True, None), (0, False), (8, True), (12, True)]
)
def test_the_pit_limiter_is_the_lamp_of_the_dashboard(lights, on):
    from lfs_telemetry.telemetry.protocol.packets import DL_PITSPEED

    assert DL_PITSPEED == 8
    rows = [car(1, 1, "Me", view=True)]
    assert observer_state(snap(rows, view_show_lights=lights))["me"]["limiter"] is on


def test_the_grip_of_a_tyre_is_the_least_since_the_snapshot_before():
    tyres = [
        {"corner": "FL", "slip_frac": 0.2, "load_n": 3000.0, "touching": True},
        {
            "corner": "FR",
            "slip_frac": 0.2,
            "slip_frac_peak": 0.758,
            "load_n": 3e3,
            "touching": True,
        },
        {"corner": "RL", "slip_frac": 0.2, "load_n": 3000.0, "touching": False},
        {"corner": "RR", "slip_frac": None, "load_n": 3000.0, "touching": True},
    ]
    me = observer_state(snap([car(1, 1, "Me", view=True)], tyres=tyres))["me"]
    # In the air and without a reading there is no figure to show.
    assert [wheel["grip_pct"] for wheel in me["tyres"]] == [80.0, 24.2, None, None]


def test_wheel_events_survive_a_page_poll_and_expire_independently_on_the_capture_clock():
    watch = TyreWatch()
    driver = car(1, 7, "Me", view=True)

    def update(ts, **flags):
        tyres = [{"corner": "RR", "spin": ts == 10}, {"corner": "FL", **flags}]
        shot = snap([driver], ts=ts, tyres=tyres)
        wheels = observer_state(shot, active=watch.update(shot))["me"]["tyres"]
        return [wheel["active"] for wheel in wheels]

    assert update(10, lock=True) == [["lock"], [], [], ["spin"]]
    assert update(10.25) == [["lock"], [], [], ["spin"]]
    driver.update(pos=2, lap=2)
    assert update(10.5, lock=True, slide=True) == [["lock", "slide"], [], [], ["spin"]]
    assert update(11, slide=True) == [["lock", "slide"], [], [], []]
    assert update(11.5) == [["slide"], [], [], []]
    assert update(12) == [[], [], [], []]


def test_missing_wheel_clears_only_its_own_events():
    watch = TyreWatch()
    driver = car(1, 7, "Me", view=True)
    first = [{"corner": "FL", "lock": True}, {"corner": "RR", "spin": True}]
    watch.update(snap([driver], tyres=first))
    for ts, wheels in [(0.1, [{"corner": "RR"}]), (0.2, [{"corner": "RR"}, {"corner": "FL"}])]:
        assert watch.update(snap([driver], ts=ts, tyres=wheels)) == {"RR": ["spin"]}


@pytest.mark.parametrize(
    ("driver_change", "change"),
    [
        ({"plid": 8}, {}),
        ({"name": "New driver"}, {}),
        ({"view": False}, {}),
        ({"lap": 1}, {}),
        ({"pit_stops": 1}, {}),
        ({"in_pit": True}, {}),
        ({"finished": True}, {}),
        ({}, {"track": "AS3"}),
        ({}, {"session_mode": "qualifying"}),
        ({}, {"session_generation": 2}),
        ({}, {"ts": 9.9}),
        ({}, {"ts": None}),
        ({}, {"insim_connected": False}),
        ({}, {"capture_ended": True}),
        ({}, {"tyres": []}),
    ],
)
def test_live_wheel_events_do_not_cross_interruptions(driver_change, change):
    watch = TyreWatch()
    driver = car(1, 7, "Me", lap=2, view=True)
    first = snap([driver], ts=10, tyres=[{"corner": "FL", "lock": True}])
    assert watch.update(first) == {"FL": ["lock"]}
    quiet = snap([driver], ts=10.1, tyres=[{"corner": "FL", "lock": False}])
    assert watch.update({**quiet, "standings": [{**driver, **driver_change}], **change}) == {}
    assert watch.update({**quiet, "ts": 10.2}) == {}


@pytest.mark.parametrize("reason", ["in_pit", "finished", "capture_ended", "insim_connected"])
def test_live_wheel_events_are_suppressed_outside_live_running(reason):
    driver = car(1, 7, "Me", view=True)
    shot = snap([driver], tyres=[{"corner": "FL", "lock": True}])
    if reason in ("in_pit", "finished"):
        driver[reason] = True
    else:
        shot[reason] = reason == "capture_ended"
    assert not TyreWatch().update(shot)
    assert not observer_state(shot)["me"]["tyres"][0]["active"]


def test_without_a_sample_of_the_car_its_figures_are_left_out():
    # The garage, a pause: the capture publishes the standings and no value of the car.
    me = observer_state(snap([car(1, 1, "Me", view=True)]))["me"]
    for figure in (
        "speed_kmh",
        "gear",
        "rpm",
        "limiter",
        "pace_3_ms",
        "fuel_burn_pct_per_lap",
        "lap_ms",
        "delta_ms",
    ):
        assert me[figure] is None, figure


def test_the_leader_has_nobody_ahead_and_the_last_nobody_behind():
    rows = [car(1, 1, "Me", view=True), car(2, 2, "B", interval_s=1.5)]
    me = observer_state(snap(rows))["me"]
    assert me["ahead"] is None and me["behind"]["name"] == "B"
    alone = observer_state(snap([car(1, 1, "Me", view=True)]))["me"]
    assert alone["ahead"] is None and alone["behind"] is None
    last = observer_state(snap([car(1, 2, "B"), car(2, 1, "Me", view=True)]))["me"]
    assert last["ahead"]["name"] == "B" and last["behind"] is None


def test_without_an_observed_car_there_is_no_driver_to_show():
    assert observer_state(snap([car(1, 1, "A"), car(2, 2, "B")]))["me"] is None


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "full", None])
def test_figures_that_are_not_numbers_are_left_out(bad):
    rows = [car(1, 1, "Me", view=True)]
    me = observer_state(
        snap(rows, view_fuel_pct=bad, fuel_laps_remaining=bad, fuel_margin_laps=bad)
    )["me"]
    assert me["fuel_margin_laps"] is None
    assert me["fuel_pct"] is None and me["fuel_laps"] is None


def test_outside_a_race_the_place_is_the_order_by_best_lap():
    # LFS gives every car a "position" in practice too; it says nothing there.
    rows = [
        car(3, 1, "A", best_lap_ms=88_000),
        car(1, 2, "B", view=True, best_lap_ms=89_000, gap_to_leader_ms=1000, interval_ms=1000),
        car(2, 3, "C", finished=True),
    ]
    state = observer_state(snap(rows, session_mode="practice", race_laps_total=None))
    assert [(row["pos"], row["name"]) for row in state["rows"]] == [(1, "A"), (2, "B"), (3, "C")]
    assert state["session"]["mode"] == "practice" and state["session"]["laps_total"] is None
    assert state["me"]["ahead"] == {
        "pos": 1,
        "name": "A",
        "gap_s": None,
        "gap_ms": 1000,
        "trend_s": None,
    }
    assert state["flags"]["finish"] is False  # no chequered flag outside a race


@pytest.mark.parametrize("mine", [0, 1, 2])
def test_qualifying_uses_the_best_other_lap_and_the_drivers_previous_best(mine):
    rows = [car(9, i, str(i), view=i == mine, best_lap_ms=70_000 + i * 100) for i in range(3)]
    best = [30_000, 40_100 if mine == 0 else 40_000]
    data = snap(
        rows,
        session_mode="qualifying",
        num_sectors=2,
        view_previous_best_sectors_ms=[33_000, 39_000],
        qualifying_ref_sectors_ms=best,
    )
    me = observer_state(data)["me"]
    assert me["qualifying_ref_sectors_ms"] == best
    assert me["previous_best_sectors_ms"] == [33_000, 39_000]
    data["session_mode"] = "practice"
    me = observer_state(data)["me"]
    assert me["qualifying_ref_sectors_ms"] is None
    assert me["previous_best_sectors_ms"] == [33_000, 39_000]
    data["session_mode"] = "race"
    me = observer_state(data)["me"]
    assert me["qualifying_ref_sectors_ms"] is me["previous_best_sectors_ms"] is None


@pytest.mark.parametrize("bad", [None, [31_000], [0, 70_000], [True, 69_999], ["1", 69_999]])
def test_an_incomplete_reference_or_a_new_leader_never_reuses_old_sectors(bad):
    rows = [car(1, 1, "Leader", best_lap_ms=70_000), car(2, 2, "Me", view=True)]
    data = snap(
        rows,
        session_mode="qualifying",
        num_sectors=2,
        view_previous_best_sectors_ms=bad,
        qualifying_ref_sectors_ms=[31_000, 40_000],
    )
    me = observer_state(data)["me"]
    assert me["qualifying_ref_sectors_ms"] is me["previous_best_sectors_ms"] is None


@pytest.mark.parametrize(
    "bad", [[], [1, 1], [1, 1, 0], [1, 3, 55_000], [0, 1, 10], [1, True, 20], "1,2,3"]
)
def test_grid_and_checkpoint_reject_invalid_or_out_of_session_values(bad):
    row = car(2, 7, "Me", grid_pos=-1, checkpoint=bad)
    seen = observer_state(snap([row], num_sectors=3))["rows"][0]
    assert seen["grid_pos"] is None and seen["checkpoint"] is None
    row.update(grid_pos=1, checkpoint=[1, 1, 25_100])
    seen = observer_state(snap([row], session_mode="qualifying"))["rows"][0]
    assert seen["grid_pos"] is None and seen["checkpoint"] is None


def test_state_of_an_empty_track():
    for nothing in ({}, snap([]), {"standings": "none"}, {"standings": [None, "car"]}):
        state = observer_state(nothing)
        assert state["live"] is False
        assert state["rows"] == [] and state["fastest"] is None and state["me"] is None
        assert state["flags"] == {"yellow": [], "finish": False}
        assert state["session"]["leader_lap"] == 0 and state["session"]["cars"] == 0
    assert observer_state({})["session"] == {
        "mode": "practice",
        "epoch": None,
        "at_ms": None,
        "track": None,
        "laps_total": None,
        "leader_lap": 0,
        "cars": 0,
        "sectors": 0,
        "split_lines": [],
    }


# ---------------------------------------------------------------------------
# The sectors of the last lap
# ---------------------------------------------------------------------------


def test_live_sector_cells_keep_separate_laps_and_a_real_reference():
    row = car(
        1,
        4,
        "A",
        view=True,
        sectors_ms=[30_000, 32_000, 28_000],
        best_lap_ms=89_000,
        best_lap_sectors_ms=[29_000, 31_000, 29_000],
        current_sectors_ms=[28_500, 33_000],
        current_sector_marks=[2, 0],
    )
    for mode in ("practice", "qualifying", "race"):
        state = observer_state(snap([row], num_sectors=3, session_mode=mode))
        first = state["rows"][0]
        assert first["current_sectors"] == [{"ms": 28_500, "mark": 2}, {"ms": 33_000, "mark": 0}]
        assert first["sectors"][0]["ms"] == 30_000
        assert first["best_lap_sectors_ms"] == [29_000, 31_000, 29_000]
    for times in ([], [0], [1, None], [1000, 1000, 1000], None):
        invalid = {**row, "current_sectors_ms": times, "best_lap_ms": 90_000}
        first = observer_state(snap([invalid], num_sectors=3))["rows"][0]
        assert first["current_sectors"] is first["best_lap_sectors_ms"] is None
    for change in ({"capture_ended": True}, {"insim_connected": False}):
        assert (
            observer_state(snap([row], num_sectors=3, **change))["rows"][0]["current_sectors"]
            is None
        )


@pytest.mark.parametrize(
    ("code", "label"),
    [
        (1, "DT"),
        (2, "DT"),
        (3, "SG"),
        (4, "SG"),
        (5, "+30 s"),
        (6, "+45 s"),
        (0, ""),
        (True, ""),
        (8, ""),
        (None, ""),
    ],
)
def test_penalty_labels_only_follow_active_insim_codes(code, label):
    rows = [car(1, 1, "A", penalty=code), car(2, 2, "B", view=True)]
    assert [r["penalty"] for r in observer_state(snap(rows))["rows"]] == [label, ""]
    assert not observer_state(snap(rows, insim_connected=False))["rows"][0]["penalty"]


def test_each_car_has_the_sectors_of_its_last_lap_with_their_marks():
    rows = [
        car(1, 4, "A", sectors_ms=[29_000, 31_000, 29_500], sector_marks=[2, 0, 1]),
        car(2, 7, "Me", view=True, sectors_ms=[29_400, 30_500, 29_000], sector_marks=[1, 0, 2]),
        car(3, 9, "C"),  # no lap yet, or its last one lacks a split
    ]
    state = observer_state(snap(rows, num_sectors=3))
    assert state["session"]["sectors"] == 3
    assert state["rows"][0]["sectors"] == [
        {"ms": 29_000, "mark": 2},
        {"ms": 31_000, "mark": 0},
        {"ms": 29_500, "mark": 1},
    ]
    # The observed driver's are those of its row.
    assert [s["mark"] for s in state["rows"][state["me"]["row"]]["sectors"]] == [1, 0, 2]
    assert state["rows"][2]["sectors"] is None
    json.dumps(state, allow_nan=False)


@pytest.mark.parametrize("mode", ["race", "qualifying", "practice"])
def test_the_sectors_are_shown_in_every_kind_of_session(mode):
    rows = [car(1, 1, "A", sectors_ms=[25_000, 35_000], sector_marks=[2, 2], best_lap_ms=60_000)]
    state = observer_state(snap(rows, session_mode=mode, num_sectors=2))
    assert state["session"]["sectors"] == 2
    assert state["rows"][0]["sectors"] == [{"ms": 25_000, "mark": 2}, {"ms": 35_000, "mark": 2}]


@pytest.mark.parametrize("count", [None, 0, 1, 5, "three"])
def test_without_a_number_of_sectors_that_makes_sense_there_are_none(count):
    rows = [car(1, 1, "A", sectors_ms=[29_000, 31_000, 29_500], sector_marks=[2, 0, 1])]
    state = observer_state(snap(rows, num_sectors=count))
    assert state["session"]["sectors"] == 0 and state["rows"][0]["sectors"] is None


@pytest.mark.parametrize(
    "times",
    [
        None,
        "fast",
        [29_000, 31_000],
        [29_000, 31_000, 29_500, 30_000],
        [29_000, None, 29_500],
        [29_000, 0, 29_500],
        [29_000, -5, 29_500],
        [29_000, "x", 29_500],
    ],
)
def test_sectors_that_are_not_those_of_a_whole_lap_are_left_out(times):
    rows = [car(1, 1, "A", sectors_ms=times, sector_marks=[2, 0, 1])]
    assert observer_state(snap(rows, num_sectors=3))["rows"][0]["sectors"] is None


@pytest.mark.parametrize(
    ("marks", "read"),
    [(None, [0, 0, 0]), ([2], [2, 0, 0]), ([1, 7, "x"], [1, 0, 0]), ("best", [0, 0, 0])],
)
def test_a_mark_that_is_missing_or_unknown_is_no_mark(marks, read):
    rows = [car(1, 1, "A", sectors_ms=[29_000, 31_000, 29_500], sector_marks=marks)]
    sectors = observer_state(snap(rows, num_sectors=3))["rows"][0]["sectors"]
    assert [s["ms"] for s in sectors] == [29_000, 31_000, 29_500]
    assert [s["mark"] for s in sectors] == read


# ---------------------------------------------------------------------------
# Flags
# ---------------------------------------------------------------------------


def test_a_yellow_flag_names_the_cars_it_is_out_for():
    rows = [car(1, 1, "A"), car(2, 2, "B", yellow_flag=True), car(3, 3, "C", yellow_flag=True)]
    state = observer_state(snap(rows))
    assert state["flags"]["yellow"] == ["B", "C"]
    assert [row["yellow"] for row in state["rows"]] == [False, True, True]


def test_the_blue_flag_is_of_the_car_it_is_shown_to():
    rows = [car(1, 1, "A"), car(2, 2, "B", blue_flag=True)]
    state = observer_state(snap(rows))
    assert [row["blue"] for row in state["rows"]] == [False, True]
    assert state["flags"] == {"yellow": [], "finish": False}  # not a flag of the track


def test_a_car_past_the_flag_is_on_the_last_lap_not_on_one_more():
    # LFS goes on counting: on its slowing-down lap a car is "on lap 7" of 6.
    rows = [car(1, 1, "A", lap=9, finished=True, view=True), car(2, 2, "B", lap=8)]
    state = observer_state(
        snap(rows, delta_vs_best_ms=3900, current_lap_ms=41_000), None, {"behind": -0.5}
    )
    assert [row["lap"] for row in state["rows"]] == [8, 8]
    assert state["session"]["leader_lap"] == 8 and state["session"]["laps_total"] == 8
    assert state["me"]["delta_ms"] is None, "a slowing-down lap is not compared with the best"
    assert state["me"]["lap_ms"] is None, "nor timed"
    assert state["me"]["behind"]["trend_s"] is None, "and the gaps say nothing any more"
    # Outside a race there is no last lap to stop at.
    free = observer_state(snap(rows, session_mode="practice", race_laps_total=None))
    assert [row["lap"] for row in free["rows"]] == [9, 8]


def test_the_lap_in_progress_of_the_driver_is_compared_with_the_best_while_racing():
    rows = [car(1, 1, "A", view=True), car(2, 2, "B")]
    me = observer_state(snap(rows, delta_vs_best_ms=-250, current_lap_ms=30_250))["me"]
    assert (me["lap_ms"], me["delta_ms"]) == (30_250, -250)


def test_the_chequered_flag_falls_when_a_car_finishes_the_race():
    rows = [car(1, 1, "A", finished=True), car(2, 2, "B")]
    state = observer_state(snap(rows))
    assert state["flags"]["finish"] is True
    assert [row["finished"] for row in state["rows"]] == [True, False]


# ---------------------------------------------------------------------------
# Fastest lap
# ---------------------------------------------------------------------------


def test_fastest_lap_ignores_cars_without_a_time():
    rows = [car(1, 1, "A"), car(2, 2, "B", best_lap_ms=0), car(3, 3, "C", best_lap_ms=88_000)]
    state = observer_state(snap(rows))
    assert state["fastest"] == {"name": "C", "ms": 88_000}
    assert [row["fastest"] for row in state["rows"]] == [False, False, True]
    alone = observer_state(snap([car(1, 1, "A")]))
    assert (alone["fastest"], alone["rows"][0]["fastest"]) == (None, False)


# ---------------------------------------------------------------------------
# Places gained and lost
# ---------------------------------------------------------------------------


def _moves(watch: PlaceWatch, rows: list[dict[str, Any]], ts: float, **facts: Any) -> list[int]:
    shot = snap(rows, ts=ts, **facts)
    return [row["move"] for row in observer_state(shot, watch.update(shot))["rows"]]


def test_a_pass_marks_who_gained_and_who_lost_for_a_while():
    watch = PlaceWatch(hold_s=10.0)
    assert _moves(watch, [car(1, 1, "A"), car(2, 2, "B"), car(3, 3, "C")], 0.0) == [0, 0, 0]
    after = [car(1, 1, "A"), car(2, 3, "C"), car(3, 2, "B")]
    assert _moves(watch, after, 1.0) == [0, 1, -1]
    assert _moves(watch, after, 10.9) == [0, 1, -1]
    assert _moves(watch, after, 11.0) == [0, 0, 0]


def test_the_latest_change_of_a_car_is_the_one_shown():
    watch = PlaceWatch(hold_s=10.0)
    _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 0.0)
    assert _moves(watch, [car(1, 2, "B"), car(2, 1, "A")], 1.0) == [1, -1]
    assert _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 2.0) == [1, -1]  # A is back in front
    assert _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 11.5) == [1, -1]
    assert _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 12.0) == [0, 0]


def test_a_car_seen_for_the_first_time_has_not_moved():
    watch = PlaceWatch()
    _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 0.0)
    assert _moves(watch, [car(1, 1, "A"), car(2, 3, "New"), car(3, 2, "B")], 1.0) == [0, 0, -1]


def test_replacement_driver_does_not_inherit_a_place_change_from_the_same_plid():
    watch = PlaceWatch()
    assert _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 0) == [0, 0]
    assert _moves(watch, [car(1, 2, "B"), car(2, 1, "A")], 1) == [1, -1]
    assert _moves(watch, [car(1, 2, "C"), car(2, 1, "A")], 2) == [0, -1]
    assert _moves(watch, [car(1, 1, "New"), car(2, 2, "C")], 3) == [0, -1]


def test_place_arrows_do_not_announce_a_pass_when_a_replay_rewinds():
    watch = PlaceWatch()
    before = [car(1, 1, "A"), car(2, 2, "B")]
    after = [car(1, 2, "B"), car(2, 1, "A")]
    assert _moves(watch, before, 0, spectator_replay=True, spectator_replay_ms=12000) == [0, 0]
    assert _moves(watch, after, 1, spectator_replay=True, spectator_replay_ms=13000) == [1, -1]
    assert _moves(watch, before, 2, spectator_replay=True, spectator_replay_ms=11000) == [0, 0]
    assert _moves(watch, after, 3) == [0, 0]


def test_duplicate_place_does_not_announce_a_pass_or_a_rival_trend():
    places = PlaceWatch()
    _moves(places, _field(3, 2, 1), 0)
    gaps = _watch_with_two_gaps()
    rows = _field(3, 1.9, 1.2)
    rows[1]["pos"] = 1
    assert _moves(places, rows, 0.1) == [0, 0, 0]
    assert gaps.update(snap(rows, ts=200.0)) == {}
    assert gaps.update(snap(_field(4, 1.5, 1.0), ts=270.0)) == {}


def test_two_cars_with_one_name_are_told_apart():
    watch = PlaceWatch()
    _moves(watch, [car(1, 1, "AI"), car(2, 2, "AI"), car(3, 3, "AI")], 0.0)
    assert _moves(watch, [car(1, 1, "AI"), car(2, 3, "AI"), car(3, 2, "AI")], 1.0) == [0, 1, -1]


def test_outside_a_race_a_better_lap_moves_a_car_up_the_order():
    watch = PlaceWatch()
    practice = {"session_mode": "practice"}
    before = [car(5, 1, "A", best_lap_ms=90_000), car(2, 2, "B", best_lap_ms=91_000)]
    assert _moves(watch, before, 0.0, **practice) == [0, 0]
    after = [car(2, 2, "B", best_lap_ms=89_000), car(5, 1, "A", best_lap_ms=90_000)]
    assert _moves(watch, after, 1.0, **practice) == [1, -1]


@pytest.mark.parametrize(
    "change",
    [{"track": "AS1"}, {"session_mode": "qualifying"}, {"session_generation": 2}],
    ids=["track", "mode", "restart"],
)
def test_another_track_or_kind_of_session_starts_from_nothing(change):
    watch = PlaceWatch()
    _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 0.0)
    assert _moves(watch, [car(1, 2, "B"), car(2, 1, "A")], 1.0) == [1, -1]
    assert _moves(watch, [car(1, 2, "B"), car(2, 1, "A")], 2.0, **change) == [0, 0]
    assert _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 3.0, **change) == [1, -1]


def test_a_clock_that_goes_back_forgets_the_marks():
    watch = PlaceWatch(hold_s=10.0)
    _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 500.0)
    assert _moves(watch, [car(1, 2, "B"), car(2, 1, "A")], 501.0) == [1, -1]
    assert _moves(watch, [car(1, 2, "B"), car(2, 1, "A")], 3.0) == [0, 0]  # another capture


@pytest.mark.parametrize(
    "signal",
    [{"capture_ended": True}, {"insim_connected": False}, {}],
    ids=["end", "disconnect", "clock_reset"],
)
def test_new_capture_does_not_count_a_changed_grid_as_a_pass(signal):
    watch = PlaceWatch()
    before = [car(1, 1, "A"), car(2, 2, "B")]
    after = [car(1, 2, "B"), car(2, 1, "A")]
    _moves(watch, before, 100.0)
    if signal:
        assert _moves(watch, after, 101.0, **signal) == [0, 0]
    start = 102.0 if signal else 0.0
    assert _moves(watch, after, start) == [0, 0]
    assert _moves(watch, before, start + 1) == [1, -1]


def test_an_empty_snapshot_between_two_does_not_lose_the_places():
    watch = PlaceWatch()
    _moves(watch, [car(1, 1, "A"), car(2, 2, "B")], 0.0)
    assert watch.update(snap([], ts=1.0)) == {}
    assert watch.update({}) == {}
    assert _moves(watch, [car(1, 2, "B"), car(2, 1, "A")], 2.0) == [1, -1]


def test_a_snapshot_that_is_not_what_it_should_be_does_not_stop_the_watch():
    watch = PlaceWatch()
    bad = {"ts": "now", "standings": [None, "car", car(None, 1, "A"), car("x", 2, "B")]}
    assert watch.update(bad) == {}
    assert [row["pos"] for row in observer_state(bad)["rows"]] == [1, 2]  # practice: the order
    bad["session_mode"] = "race"
    assert [row["pos"] for row in observer_state(bad)["rows"]] == [None, None]


# ---------------------------------------------------------------------------
# Gaps that close and gaps that open
# ---------------------------------------------------------------------------


def _field(lap: int, ahead_s: float | None, behind_s: float | None, **mine: Any):
    """A leads, Me is second and observed, C is third; the gaps around Me."""
    return [
        car(1, 4, "A", lap=lap),
        car(2, 7, "Me", lap=lap, view=True, interval_s=ahead_s, **mine),
        car(3, 9, "C", lap=lap, interval_s=behind_s),
    ]


def test_the_change_of_a_gap_over_a_lap_needs_two_readings_a_lap_apart():
    watch = GapWatch()
    # Seen for the first time in the middle of lap 3: nothing to compare.
    assert watch.update(snap(_field(3, 2.4, 0.8), ts=0.0)) == {}
    assert watch.update(snap(_field(3, 2.9, 0.5), ts=40.0)) == {}
    # It crosses the line: the first reading.
    assert watch.update(snap(_field(4, 2.0, 1.0), ts=60.0)) == {}
    # Along the lap the gaps move, and nothing is said of it.
    assert watch.update(snap(_field(4, 1.2, 1.9), ts=100.0)) == {}
    # The line again: 0.4 s closer to the car in front, 0.25 s further from the one behind.
    trends = watch.update(snap(_field(5, 1.6, 1.25), ts=150.0))
    assert trends == {"ahead": pytest.approx(-0.4), "behind": pytest.approx(0.25)}
    # That stays until the next time over the line.
    assert watch.update(snap(_field(5, 0.9, 3.0), ts=200.0)) == trends
    assert watch.update(snap(_field(6, 1.9, 1.25), ts=240.0)) == {
        "ahead": pytest.approx(0.3),
        "behind": pytest.approx(0.0),
    }


def test_rolling_gap_change_uses_matching_positions_and_discards_an_old_rival():
    watch = GapWatch()
    for lap, node, gap, expected in (
        (1, 10, 3, None),
        (1, 20, 2.5, None),
        (2, 1, 2.8, None),
        (2, 10, 2.4, -0.6),
        (2, 10, 2.2, -0.6),
        (2, 20, 2.3, -0.2),
    ):
        data = _field(lap, gap, 1.0, node=node)
        assert watch.update(snap(data)).get("ahead") == expected
    data[0]["plid"] = 42
    assert "ahead" not in watch.update(snap(data))


def test_checkpoint_only_gap_compares_the_same_common_sector_one_lap_apart():
    watch = GapWatch()
    for lap, prefix, ms, expected in (
        (1, [30000], 1150, None),
        (2, [], 1150, None),
        (2, [29000], 900, -0.25),
    ):
        rows = _field(lap, None, None)
        for r in rows:
            r["current_sectors_ms"] = prefix
        rows[1]["interval_ms"] = ms
        assert watch.update(snap(rows)).get("ahead") == expected


def test_the_page_is_handed_the_change_with_the_cars_it_is_against():
    watch = GapWatch()
    for lap, ahead_s, ts in ((1, 3.0, 0.0), (2, 3.0, 90.0), (3, 2.5, 180.0)):
        shot = snap(_field(lap, ahead_s, 1.0), ts=ts)
        me = observer_state(shot, None, watch.update(shot))["me"]
    assert me["ahead"] == {"pos": 1, "name": "A", "gap_s": 2.5, "gap_ms": None, "trend_s": -0.5}
    assert me["behind"]["trend_s"] == 0.0


def test_a_change_is_only_said_against_the_same_car():
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90.0))
    assert set(watch.update(snap(_field(3, 1.5, 1.5), ts=180.0))) == {"ahead", "behind"}
    # Another car is behind now (D has passed C): what was read against C does not hold.
    passed = [
        car(1, 4, "A", lap=3),
        car(2, 7, "Me", lap=3, view=True, interval_s=1.4),
        car(3, 11, "D", lap=3, interval_s=0.3),
        car(4, 9, "C", lap=3, interval_s=0.6),
    ]
    assert set(watch.update(snap(passed, ts=200.0))) == {"ahead"}
    # At the line the reading is against D, the first one: no change to say yet.
    lap4 = [dict(row, lap=4) for row in passed]
    assert set(watch.update(snap(lap4, ts=270.0))) == {"ahead"}
    lap5 = [dict(row, lap=5) for row in passed]
    lap5[2]["interval_s"] = 0.9
    assert watch.update(snap(lap5, ts=360.0))["behind"] == pytest.approx(0.6)
    # If C comes back past D half-way round, the reading against D is not C's.
    back = [lap5[0], lap5[1], dict(lap5[3], pos=3), dict(lap5[2], pos=4)]
    assert set(watch.update(snap(back, ts=380.0))) == {"ahead"}


@pytest.mark.parametrize(
    "change", [{"name": "New"}, {"pit_stops": 1}, {"retired": True}, {"off_path": True}]
)
@pytest.mark.parametrize("index,kept", [(0, {"behind": 0.1}), (1, {}), (2, {"ahead": -0.1})])
def test_gap_trends_restart_for_the_affected_stint_only(change, index, kept):
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90))
    assert watch.update(snap(_field(3, 1.8, 0.9), ts=180)) == {"ahead": -0.2, "behind": -0.1}
    rows = _field(4, 1.7, 1.0)
    rows[index].update(change)
    assert watch.update(snap(rows, ts=270)) == kept


def test_two_cars_with_one_name_are_not_taken_for_the_same_rival():
    watch = GapWatch()

    def field(lap: int, behind_plid: int, behind_s: float):
        return [
            car(1, 7, "Me", lap=lap, view=True),
            car(2, behind_plid, "AI", lap=lap, interval_s=behind_s),
        ]

    watch.update(snap(field(1, 2, 1.0), ts=0.0))
    watch.update(snap(field(2, 2, 1.0), ts=90.0))
    assert watch.update(snap(field(3, 3, 0.4), ts=180.0)) == {}  # another "AI" is behind now
    assert watch.update(snap(field(4, 3, 0.7), ts=270.0)) == {"behind": pytest.approx(0.3)}


def test_the_leader_has_a_change_behind_alone_and_the_last_car_in_front_alone():
    first, last = GapWatch(), GapWatch()
    for lap, gap_s, ts in ((1, 1.0, 0.0), (2, 1.0, 90.0), (3, 1.6, 180.0)):
        leads = [car(1, 1, "Me", lap=lap, view=True), car(2, 2, "B", lap=lap, interval_s=gap_s)]
        trails = [car(1, 2, "B", lap=lap), car(2, 1, "Me", lap=lap, view=True, interval_s=gap_s)]
        ahead_of_all = first.update(snap(leads, ts=ts))
        behind_all = last.update(snap(trails, ts=ts))
    assert ahead_of_all == {"behind": pytest.approx(0.6)}
    assert behind_all == {"ahead": pytest.approx(0.6)}


def test_a_gap_that_is_not_known_gives_no_change():
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90.0))
    # The car in front is a lap ahead at the line: LFS gives no gap in seconds.
    assert watch.update(snap(_field(3, None, 1.2), ts=180.0)) == {"behind": pytest.approx(0.2)}
    # The next reading in front is the first one again.
    assert watch.update(snap(_field(4, 2.0, 1.2), ts=270.0)) == {"behind": pytest.approx(0.0)}
    assert watch.update(snap(_field(5, 1.0, 1.2), ts=360.0))["ahead"] == pytest.approx(-1.0)


def test_readings_more_than_a_lap_apart_are_not_compared():
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90.0))
    # The data stopped for a lap and more: the gap of lap 2 is not the gap of a lap ago.
    assert watch.update(snap(_field(4, 5.0, 1.0), ts=300.0)) == {}
    assert watch.update(snap(_field(5, 5.5, 1.0), ts=390.0)) == {
        "ahead": pytest.approx(0.5),
        "behind": pytest.approx(0.0),
    }


@pytest.mark.parametrize(
    "change",
    [{"track": "AS1"}, {"session_mode": "qualifying"}, {"session_generation": 2}],
    ids=["track", "mode", "restart"],
)
def test_another_session_starts_the_readings_again(change):
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90.0))
    assert watch.update(snap(_field(3, 1.5, 1.0), ts=180.0)) != {}
    assert watch.update(snap(_field(3, 1.5, 1.0), ts=181.0, **change)) == {}
    # Back in the race, a lap later: what was read before the change is not used.
    assert watch.update(snap(_field(4, 1.0, 1.0), ts=270.0)) == {}


def test_a_restarted_race_starts_the_readings_again():
    watch = GapWatch()
    watch.update(snap(_field(4, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(5, 2.0, 1.0), ts=90.0))
    assert watch.update(snap(_field(6, 1.5, 1.0), ts=180.0)) != {}
    # Same track, same kind of session, and the laps are back at 1.
    assert watch.update(snap(_field(1, 0.5, 0.5), ts=200.0)) == {}
    assert watch.update(snap(_field(2, 1.0, 0.8), ts=290.0)) == {}  # the first reading
    assert watch.update(snap(_field(3, 1.2, 0.8), ts=380.0))["ahead"] == pytest.approx(0.2)


def test_a_clock_that_goes_back_starts_the_readings_again():
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=500.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=590.0))
    assert watch.update(snap(_field(3, 1.5, 1.0), ts=680.0)) != {}
    assert watch.update(snap(_field(3, 1.5, 1.0), ts=3.0)) == {}  # another capture
    assert watch.update(snap(_field(4, 1.0, 1.0), ts=93.0)) == {}


def test_another_observed_car_starts_the_readings_again():
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90.0))
    assert watch.update(snap(_field(3, 1.5, 1.0), ts=180.0)) != {}
    # The camera goes to C, which is on the same lap.
    rows = _field(3, 1.5, 1.0)
    rows[1]["view"], rows[2]["view"] = False, True
    assert watch.update(snap(rows, ts=181.0)) == {}
    rows = [dict(row, lap=4) for row in rows]
    assert watch.update(snap(rows, ts=270.0)) == {}  # the first reading of C


def test_outside_a_race_the_gaps_are_not_followed():
    watch = GapWatch()
    for lap, ts in ((1, 0.0), (2, 90.0), (3, 180.0)):
        rows = _field(lap, None, None)
        rows[1]["interval_ms"], rows[2]["interval_ms"] = 400 - 100 * lap, 250
        assert watch.update(snap(rows, ts=ts, session_mode="qualifying")) == {}


def test_past_the_flag_the_gaps_are_not_followed():
    watch = GapWatch()
    watch.update(snap(_field(6, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(7, 2.0, 1.0), ts=90.0))
    assert watch.update(snap(_field(8, 1.5, 1.0), ts=180.0)) != {}
    assert watch.update(snap(_field(9, 6.0, 4.0, finished=True), ts=270.0)) == {}
    assert watch.update(snap(_field(10, 9.0, 8.0, finished=True), ts=400.0)) == {}


def test_an_empty_snapshot_between_two_does_not_lose_the_readings():
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90.0))
    assert watch.update(snap([], ts=100.0)) == {}
    assert watch.update({}) == {}
    assert watch.update(snap(_field(3, 1.5, 1.0), ts=180.0))["ahead"] == pytest.approx(-0.5)


def test_without_an_observed_car_there_is_nothing_to_follow():
    watch = GapWatch()
    rows = [car(1, 1, "A", lap=1), car(2, 2, "B", lap=1, interval_s=1.0)]
    assert watch.update(snap(rows, ts=0.0)) == {}
    assert watch.update(snap([dict(row, lap=2) for row in rows], ts=90.0)) == {}


def test_a_snapshot_that_is_not_what_it_should_be_does_not_stop_the_gap_watch():
    watch = GapWatch()
    bad = {
        "ts": "now",
        "session_mode": "race",
        "standings": [None, "car", car(1, 1, "Me", lap="x", view=True), car(2, 2, "B")],
    }
    assert watch.update(bad) == {}
    odd = _field(2, "close", float("nan"))
    assert watch.update(snap(odd, ts=1.0)) == {}
    assert watch.update(snap(_field(3, "close", float("inf")), ts=2.0)) == {}


# ---------------------------------------------------------------------------
# The outline of the track
# ---------------------------------------------------------------------------


def test_split_lines_use_raw_insim_nodes_and_are_ready_before_a_timed_lap():
    state = observer_state(snap([car(1, 1, "Driver")], num_sectors=3, split_nodes=[94, 254]))
    lines = state["session"]["split_lines"]
    # BL1 starts at raw node 364. Its splits are rows 132 and 292 in the
    # table. The first is north of the finish, the second is far south.
    assert [line[:2] for line in lines] == [[227.99, 138.88], [97.51, -539.3]]
    for _, _, nx, ny in lines:
        assert nx * nx + ny * ny == pytest.approx(1.0, abs=2e-5)
    assert json.loads(json.dumps(lines, allow_nan=False)) == lines
    assert observer_state(snap([], num_sectors=3))["session"]["split_lines"] == []


@pytest.mark.parametrize("track", ["BL1", "BL1R", "AS5", "AS5R"])
def test_split_lines_cross_the_original_path_in_driving_order(track):
    from lfs_telemetry.telemetry.track.loader import cached_track_geometry

    geo = cached_track_geometry(track)
    assert geo is not None and geo.pth_node is not None
    indices = [13, 61, 111]
    nodes = geo.pth_node[indices].tolist()
    for count in (1, 2, 3):
        lines = map_splits(track, nodes[:count])
        assert len(lines) == count
        for i, line in zip(indices[:count], lines, strict=True):
            assert (line.x, line.y) == pytest.approx(geo.xy[i])
            dx, dy = geo.xy[i + 1] - geo.xy[i - 1]
            assert dx * line.nx + dy * line.ny == pytest.approx(0.0, abs=1e-8)
    assert not map_splits(track, nodes[::-1])


@pytest.mark.parametrize(
    "nodes",
    [None, [], [True], ["94"], [1.5], [94, 94], [364], [94, 65535], [94, 9999], [1, 2, 3, 4]],
)
def test_bad_split_data_cannot_leave_partial_or_invented_lines(nodes):
    assert not map_splits("BL1", nodes)


def test_unknown_track_and_real_node_zero():
    assert not map_splits("ZZ9", [94])
    assert len(map_splits("BL1", [0, 94, 254])) == 3


def test_outline_of_a_track_that_comes_with_the_application():
    outline = track_outline("BL1")
    assert outline is not None
    assert outline["track"] == "BL1" and outline["closed"] is True
    points = outline["xy"]
    assert 100 < len(points) <= 2 * feed.OUTLINE_POINTS
    x_min, y_min, x_max, y_max = outline["bounds"]
    assert all(x_min < x < x_max and y_min < y < y_max for x, y in points)
    assert 5.0 < outline["width"] < 30.0
    assert "line" not in outline
    json.dumps(outline, allow_nan=False)


def test_an_outline_brings_the_theoretical_line_when_asked_for():
    line = track_outline("BL1", line=True)["line"]
    assert line[0] == line[-1] and 300 < len(line) < 1000
    drawn = cached_track_geometry("BL1").theoretical_line()
    np.testing.assert_allclose(line, drawn, atol=0.006)
    # The longest circuit stays small enough to send once to every browser.
    assert len(json.dumps(track_outline("KY4", line=True)["line"])) < 40_000
    # A line needs a lap: not an open area, nor the road that ends at its finish.
    for track in ("AU1", "WE3"):
        assert "line" not in track_outline(track, line=True), track


def test_an_outline_says_where_the_number_of_each_corner_goes():
    """Beside the road on the outside of the bend, as the map of Analysis writes them."""
    import json
    import math

    from lfs_telemetry.telemetry.corners import track_corners
    from lfs_telemetry.telemetry.track.loader import cached_track_geometry
    from lfs_telemetry.telemetry.track_map import TrackAxis

    outline = track_outline("BL1")
    corners = track_corners("BL1")
    axis = TrackAxis.from_geometry(cached_track_geometry("BL1"))
    assert corners and len(outline["corners"]) == len(corners)
    low_x, low_y, high_x, high_y = outline["bounds"]
    for corner, (number, x, y, east, north) in zip(corners, outline["corners"], strict=True):
        place = axis.outside(corner.apex_m, corner.kind)
        assert number == corner.number
        assert (x, y) == pytest.approx(place[:2], abs=0.051)
        assert (east, north) == pytest.approx(place[2:], abs=0.00051)
        assert math.hypot(east, north) == pytest.approx(1.0, abs=0.002)
        assert low_x <= x <= high_x and low_y <= y <= high_y
    assert [number for number, *_place in outline["corners"]] == list(range(1, len(corners) + 1))
    assert json.loads(json.dumps(outline["corners"])) == outline["corners"]
    assert track_corners(None) is None and track_corners("no such track") is None


@pytest.mark.parametrize("track", [None, "", "ZZ9"])
def test_no_outline_for_a_track_the_application_has_no_table_of(track):
    assert track_outline(track) is None


def test_an_open_configuration_is_shown_on_the_roads_of_its_environment():
    """It has no path of its own: a map opens on what the configurations beside it take up."""
    codes = tabled_tracks("BL")
    assert codes == ["BL1", "BL1R", "BL2", "BL2R", "BL3", "BL3R", "BL4"]
    boxes = [track_outline(code)["bounds"] for code in codes]
    venue = venue_outline("BL1X")
    assert venue == {
        "track": "BL1X",
        "venue": "BL",
        "bounds": [
            min(box[0] for box in boxes),
            min(box[1] for box in boxes),
            max(box[2] for box in boxes),
            max(box[3] for box in boxes),
        ],
    }
    # The grid LFS gave it in a trial (27 December 2026) is on those roads.
    x_min, y_min, x_max, y_max = venue["bounds"]
    assert x_min < -60.23 < x_max and y_min < 111.17 < y_max
    assert json.loads(json.dumps(venue, allow_nan=False)) == venue
    # The reversed open configuration is of the same environment.
    assert venue_outline("bl1y") == {**venue, "track": "bl1y"}


def test_layout_square_is_open_ground_and_says_no_roads_to_open_on():
    """A layout takes up a corner of its 4 km: a map of them all would show the cars as a dot."""
    assert venue_outline("LA1X") == {"track": "LA1X", "venue": "LA"}
    assert venue_outline("LA2Y") == {"track": "LA2Y", "venue": "LA"}
    # The widest of the others, the car park of Autocross, is still a place in its environment.
    widths = {
        environment: max(track_outline(name)["width"] for name in tabled_tracks(environment))
        for environment in ("AS", "AU", "BL", "FE", "KY", "LA", "RO", "SO", "WE")
    }
    assert widths.pop("LA") > 2 * OPEN_GROUND_M
    assert max(widths.values()) < OPEN_GROUND_M / 2
    for environment in widths:
        assert len(venue_outline(f"{environment}1X")["bounds"]) == 4


@pytest.mark.parametrize("track", [None, "", "BL1", "AU1", "ZZ9", "ZZ1X", "B", "1X"])
def test_no_venue_for_a_track_with_a_table_or_of_an_environment_without_any(track):
    assert venue_outline(track) is None


def test_the_tables_of_an_environment_are_those_of_every_folder(tmp_path, monkeypatch):
    bundled = loader.candidate_racing_lines_dirs()
    names = (
        "bl9_racing.csv",
        "BL10R_racing.csv",
        "AS77_racing.csv",
        "BLACK_racing.csv",
        "9_racing.csv",
    )
    for name in names:
        (tmp_path / name).write_text("", encoding="utf-8")
    (tmp_path / "BL8_racing.csv").mkdir()
    monkeypatch.setattr(loader, "_candidate_racing_lines_dirs", lambda: [tmp_path, *bundled])
    assert tabled_tracks("bl") == [
        "BL1",
        "BL10R",
        "BL1R",
        "BL2",
        "BL2R",
        "BL3",
        "BL3R",
        "BL4",
        "BL9",
    ]
    assert "AS77" in tabled_tracks("AS") and not tabled_tracks("ZZ") and not tabled_tracks("")
    # What is no environment has no tables, whatever it would match as a pattern.
    assert not tabled_tracks("B*") and not tabled_tracks("..") and not tabled_tracks("BLA")
    # A folder that is not there is passed over: the ones after it are read.
    monkeypatch.setattr(
        loader, "_candidate_racing_lines_dirs", lambda: [tmp_path / "none", tmp_path]
    )
    assert tabled_tracks("BL") == ["BL10R", "BL9"]


# ---------------------------------------------------------------------------
# Continuity of the gaps to the two rivals
# ---------------------------------------------------------------------------


def _watch_with_two_gaps() -> GapWatch:
    watch = GapWatch()
    watch.update(snap(_field(1, 2.0, 1.0), ts=0.0))
    watch.update(snap(_field(2, 2.0, 1.0), ts=90.0))
    assert watch.update(snap(_field(3, 1.5, 1.5), ts=180.0)) == {"ahead": -0.5, "behind": 0.5}
    return watch


@pytest.mark.parametrize(
    "change",
    [
        {"plid": 11},
        {"in_pit": True},
        {"finished": True},
        {"yellow_flag": True},
        {"node": None},
        {"interval_s": None},
        {"pos": 4},
    ],
    ids=["new rival", "pits", "finish", "yellow", "lag", "lost interval", "missing car"],
)
def test_a_break_between_crossings_discards_only_the_affected_rival(change):
    watch = _watch_with_two_gaps()
    rows = _field(3, 1.5, 1.5)
    rows[2].update(change)
    assert watch.update(snap(rows, ts=200.0)) == {"ahead": -0.5}
    # Even if the same rival returns, we need two new readings at the line.
    assert watch.update(snap(_field(3, 1.5, 1.5), ts=220.0)) == {"ahead": -0.5}
    assert watch.update(snap(_field(4, 1.7, 1.2), ts=270.0)) == {"ahead": 0.2}
    assert watch.update(snap(_field(5, 1.8, 0.9), ts=360.0)) == {"ahead": 0.1, "behind": -0.3}


def test_a_car_pitting_ahead_invalidates_its_gap_even_if_our_interval_is_present():
    watch = _watch_with_two_gaps()
    rows = _field(4, 8.0, 1.0)
    rows[0]["in_pit"] = True
    assert watch.update(snap(rows, ts=270.0)) == {"behind": -0.5}
    assert watch.update(snap(_field(5, 3.0, 1.1), ts=360.0)) == {"behind": 0.1}


@pytest.mark.parametrize("change", [{"in_pit": True}, {"node": None}, {"yellow_flag": True}])
def test_a_break_for_the_observed_car_discards_both_rivals(change):
    watch = _watch_with_two_gaps()
    assert watch.update(snap(_field(3, 1.5, 1.5, **change), ts=200.0)) == {}
    assert watch.update(snap(_field(3, 1.5, 1.5), ts=220.0)) == {}
    assert watch.update(snap(_field(4, 1.7, 1.2), ts=270.0)) == {}
    assert watch.update(snap(_field(5, 1.8, 0.9), ts=360.0)) == {"ahead": 0.1, "behind": -0.3}


@pytest.mark.parametrize("flags", [{"capture_ended": True}, {"insim_connected": False}])
@pytest.mark.parametrize("empty", [True, False])
def test_disconnect_discards_trends_even_if_the_last_standings_are_still_present(flags, empty):
    watch = _watch_with_two_gaps()
    rows = [] if empty else _field(3, 1.5, 1.5)
    assert watch.update(snap(rows, ts=200.0, **flags)) == {}
    assert watch.update(snap(_field(3, 1.5, 1.5), ts=220.0)) == {}
    assert watch.update(snap(_field(4, 1.7, 1.2), ts=270.0)) == {}
    assert watch.update(snap(_field(5, 1.8, 0.9), ts=360.0)) == {"ahead": 0.1, "behind": -0.3}


def test_a_close_rival_can_still_be_on_the_previous_lap_at_the_line():
    watch = _watch_with_two_gaps()
    rows = _field(4, 1.6, 1.0, node=0)
    rows[2].update(lap=3, node=420)
    assert watch.update(snap(rows, ts=270.0)) == {"ahead": 0.1, "behind": -0.5}
