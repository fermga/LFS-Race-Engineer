"""What the observer page is sent: the picture of the session, as data."""

from __future__ import annotations

import json
from typing import Any

import pytest

from lfs_telemetry.telemetry import observer_feed as feed
from lfs_telemetry.telemetry.observer_feed import (
    GapWatch,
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
        "track": "BL1",
        "laps_total": 8,
        "leader_lap": 5,
        "cars": 3,
        "sectors": 0,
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
        "heading_rad": None,
        "arrow": "ahead",
        "blue": False,
        "yellow": False,
        "finished": False,
        "me": False,
        "fastest": False,
        "move": 0,
        "sectors": None,
    }
    mine = state["rows"][1]
    assert (mine["me"], mine["fastest"], mine["gap_s"], mine["int_s"]) == (True, True, 2.4, 2.4)
    assert (state["rows"][2]["pit"], state["rows"][2]["laps_down"]) == (True, 1)
    assert state["fastest"] == {"name": "Me", "ms": 89_900}
    assert state["flags"] == {"yellow": [], "finish": False}
    json.dumps(state, allow_nan=False)  # plain data, ready to be sent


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
        "view_throttle": 0.835,
        "view_brake": 0.0,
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
        "tyres": [
            {
                "corner": c,
                "temp_c": None,
                "delta_c": None,
                "lock": None,
                "spin": None,
                "slide": None,
            }
            for c in ("FL", "FR", "RL", "RR")
        ],
        "pace_3_ms": 71_240,
        "fuel_burn_pct_per_lap": 3.75,
        "lap_ms": 45_310,
        "delta_ms": -310,
        "fuel_pct": 47.29,
        "fuel_laps": 12.6,
        "fuel_margin_laps": 1.25,
    }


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
def test_stale_standings_keep_their_times_but_lose_the_live_fuel_estimate(signal):
    rows = [car(1, 1, "A", view=True, last_lap_ms=90_000)]
    current = snap(rows, fuel_margin_laps=-0.3)
    assert observer_state(current)["me"]["fuel_margin_laps"] == -0.3
    state = observer_state({**current, **signal})
    assert not state["live"] and state["rows"][0]["last_ms"] == 90_000
    assert state["me"]["fuel_margin_laps"] is None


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


def test_tyre_events_belong_to_the_last_lap_but_air_temperatures_are_live():
    rows = [car(1, 1, "Me", view=True)]
    shot = snap(
        rows,
        tyres=[{"corner": "RR", "temp_c": 82}, {"corner": "FL", "temp_c": 90}, None],
        last_lap_tyres={
            "FL": {"temp_c": 89, "delta_c": 2, "lock": 1, "spin": 0, "slide": 2},
            "RL": {"temp_c": 81, "delta_c": 0, "lock": -2, "spin": True, "slide": 0},
        },
    )
    fl, fr, rl, rr = observer_state(shot)["me"]["tyres"]
    assert fl == {"corner": "FL", "temp_c": 90, "delta_c": 2, "lock": 1, "spin": 0, "slide": 2}
    assert fr["temp_c"] is fr["lock"] is None
    assert rl == {
        "corner": "RL",
        "temp_c": None,
        "delta_c": 0,
        "lock": None,
        "spin": None,
        "slide": 0,
    }
    assert rr["temp_c"] == 82 and rr["delta_c"] is rr["slide"] is None


def test_without_a_sample_of_the_car_its_figures_are_left_out():
    # The garage, a pause: the capture publishes the standings and no value of the car.
    me = observer_state(snap([car(1, 1, "Me", view=True)]))["me"]
    for figure in ("speed_kmh", "gear", "pace_3_ms", "fuel_burn_pct_per_lap", "lap_ms", "delta_ms"):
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
        "sectors": 0,
    }


# ---------------------------------------------------------------------------
# The sectors of the last lap
# ---------------------------------------------------------------------------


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
    "change", [{"track": "AS1"}, {"session_mode": "qualifying"}], ids=["track", "mode"]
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
