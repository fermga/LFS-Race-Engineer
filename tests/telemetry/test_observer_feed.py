"""What the observer page is sent: the picture of the session, as data."""

from __future__ import annotations

import json
from typing import Any

import pytest

from lfs_telemetry.telemetry import observer_feed as feed
from lfs_telemetry.telemetry.observer_feed import (
    PlaceWatch,
    fastest_lap,
    observer_state,
    track_outline,
)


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
    }
    row.update(facts)
    return row


def snap(rows: list[dict[str, Any]], ts: float = 0.0, **facts: Any) -> dict[str, Any]:
    out: dict[str, Any] = {
        "ts": ts,
        "track": "BL1",
        "session_mode": "race",
        "race_laps_total": 8,
        "delta_vs_best_ms": None,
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
        "track": "BL1",
        "laps_total": 8,
        "leader_lap": 5,
        "cars": 3,
    }
    assert state["rows"][0] == {
        "pos": 1,
        "name": "A",
        "lap": 5,
        "last_ms": 90_500,
        "best_ms": 90_100,
        "gap_s": None,
        "gap_ms": None,
        "int_s": None,
        "int_ms": None,
        "laps_down": 0,
        "pit": False,
        "stops": 1,
        "x": 40.0,
        "y": -20.0,
        "blue": False,
        "yellow": False,
        "finished": False,
        "me": False,
        "fastest": False,
        "move": 0,
    }
    mine = state["rows"][1]
    assert (mine["me"], mine["fastest"], mine["gap_s"], mine["int_s"]) == (True, True, 2.4, 2.4)
    assert (state["rows"][2]["pit"], state["rows"][2]["laps_down"]) == (True, 1)
    assert state["fastest"] == {"name": "Me", "ms": 89_900}
    assert state["flags"] == {"yellow": [], "finish": False}
    json.dumps(state, allow_nan=False)  # plain data, ready to be sent


def test_the_observed_driver_and_the_cars_next_to_it():
    rows = [
        car(1, 4, "A"),
        car(2, 7, "Me", view=True, interval_s=2.4),
        car(3, 9, "C", interval_s=0.8),
    ]
    figures = {"delta_vs_best_ms": -310, "view_fuel_pct": 47.29, "fuel_laps_remaining": 12.6}
    me = observer_state(snap(rows, **figures))["me"]
    assert me == {
        "row": 1,
        # The gap in front is this car's interval; the gap behind, the next car's.
        "ahead": {"pos": 1, "name": "A", "gap_s": 2.4, "gap_ms": None},
        "behind": {"pos": 3, "name": "C", "gap_s": 0.8, "gap_ms": None},
        "delta_ms": -310,
        "fuel_pct": 47.29,
        "fuel_laps": 12.6,
    }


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
    me = observer_state(snap(rows, view_fuel_pct=bad, fuel_laps_remaining=bad))["me"]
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
    assert state["me"]["ahead"] == {"pos": 1, "name": "A", "gap_s": None, "gap_ms": 1000}
    assert state["flags"]["finish"] is False  # no chequered flag outside a race


def test_state_of_an_empty_track():
    for nothing in ({}, snap([]), {"standings": "none"}, {"standings": [None, "car"]}):
        state = observer_state(nothing)
        assert state["live"] is False
        assert state["rows"] == [] and state["fastest"] is None and state["me"] is None
        assert state["flags"] == {"yellow": [], "finish": False}
        assert state["session"]["leader_lap"] == 0 and state["session"]["cars"] == 0
    assert observer_state({})["session"] == {
        "mode": "practice",
        "track": None,
        "laps_total": None,
        "leader_lap": 0,
        "cars": 0,
    }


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
    state = observer_state(snap(rows, delta_vs_best_ms=3900))
    assert [row["lap"] for row in state["rows"]] == [8, 8]
    assert state["session"]["leader_lap"] == 8 and state["session"]["laps_total"] == 8
    assert state["me"]["delta_ms"] is None, "a slowing-down lap is not compared with the best"
    # Outside a race there is no last lap to stop at.
    free = observer_state(snap(rows, session_mode="practice", race_laps_total=None))
    assert [row["lap"] for row in free["rows"]] == [9, 8]


def test_the_lap_in_progress_of_the_driver_is_compared_with_the_best_while_racing():
    rows = [car(1, 1, "A", view=True), car(2, 2, "B")]
    assert observer_state(snap(rows, delta_vs_best_ms=-250))["me"]["delta_ms"] == -250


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
    assert fastest_lap(rows) == ("C", 88_000)
    assert fastest_lap([car(1, 1, "A")]) is None
    assert fastest_lap([]) is None
    assert observer_state(snap([car(1, 1, "A")]))["rows"][0]["fastest"] is False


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
    "change", [{"track": "AS1"}, {"session_mode": "qualifying"}], ids=["track", "mode"]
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
# The outline of the track
# ---------------------------------------------------------------------------


def test_outline_of_a_track_that_comes_with_the_application():
    outline = track_outline("BL1")
    assert outline is not None
    assert outline["track"] == "BL1" and outline["closed"] is True
    points = outline["xy"]
    assert 100 < len(points) <= 2 * feed.OUTLINE_POINTS
    x_min, y_min, x_max, y_max = outline["bounds"]
    assert all(x_min < x < x_max and y_min < y < y_max for x, y in points)
    assert 5.0 < outline["width"] < 30.0
    json.dumps(outline, allow_nan=False)


@pytest.mark.parametrize("track", [None, "", "ZZ9"])
def test_no_outline_for_a_track_the_application_has_no_table_of(track):
    assert track_outline(track) is None
