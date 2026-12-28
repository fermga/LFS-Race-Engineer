"""The Observer shows live gaps and deltas, and samples the secondary figures."""

from __future__ import annotations

from copy import deepcopy
from itertools import pairwise

import pytest

from lfs_telemetry.telemetry.observer_feed import next_line, observer_state, timing_line
from lfs_telemetry.telemetry.observer_timing import TimingWatch


def _snap(mode="race"):
    rows = [
        {
            "plid": i,
            "pos": i,
            "name": f"AI {i}",
            "x": i,
            "y": 1,
            "lap": 4,
            "speed_kmh": 150,
            "view": i == 2,
        }
        for i in (1, 2, 3)
    ]
    rows[1].update(interval_s=0.6, gap_to_leader_s=0.6, best_lap_ms=71000)
    rows[2].update(interval_s=0.5, gap_to_leader_s=1.1)
    return {
        "standings": rows,
        "session_mode": mode,
        "track": "BL1",
        "num_sectors": 3,
        "race_laps_total": 6,
        "view_speed_kmh": 150,
        "view_gear": 4,
        "view_fuel_pct": 8.5,
        "fuel_laps_remaining": 5.1,
        "fuel_burn_pct_per_lap": 1.66,
        "fuel_margin_laps": 2.1,
        "delta_vs_best_ms": 450,
        "speed_delta_kmh_vs_best": 4,
        "current_lap_ms": 21500,
    }


def _read(watch, snap, now=0, trend=None):
    state = observer_state(snap, trends={"ahead": trend})
    watch.update(state, now)
    return state


def _cross(snap, point, times):
    for row, elapsed in zip(snap["standings"], times, strict=True):
        row["checkpoint"] = [*point, elapsed]


def _changes(row):
    return row.get("gap_change_ms"), row.get("int_change_ms")


@pytest.mark.parametrize(
    "places,gaps,intervals,neighbours",
    [
        ((1, 1, 3), (None, None, None), (None, None, None), (None, None)),
        ((1, 2, 2), (None, None, None), (None, None, None), (None, None)),
        ((2, 3, 4), (None, None, None), (None, 0.6, 0.5), (2, 4)),
        ((1, 3, 4), (None, 0.6, 1.1), (None, None, 0.5), (None, 4)),
        ((1, 2, 4), (None, 0.6, 1.1), (None, 0.6, None), (1, None)),
    ],
)
def test_incomplete_classification_only_shows_identifiable_gaps(
    places, gaps, intervals, neighbours
):
    watch, snap = TimingWatch(), _snap()
    _cross(snap, (3, 0), (210000, 211000, 211500))
    for row, pos in zip(snap["standings"], places, strict=True):
        row["pos"] = pos
    state = _read(watch, snap)
    assert tuple(r["gap_s"] for r in state["rows"]) == gaps
    assert tuple(r["int_s"] for r in state["rows"]) == intervals
    assert all(r["gap_ms"] is None and r["int_ms"] is None for r in state["rows"])
    assert tuple((state["me"][side] or {}).get("pos") for side in ("ahead", "behind")) == neighbours


def test_a_missing_replay_timestamp_cannot_hide_a_rewind_within_the_same_sector():
    watch, snap = TimingWatch(), _snap()
    _cross(snap, (3, 0), (210000, 211000, 211500))
    for now, replay_ms in [(0, 220000), (0.1, None), (0.2, 215000)]:
        if now == 0.2:
            snap["speed_delta_kmh_vs_best"] = -2
        state = observer_state(snap)
        state["session"].update(replay=True, replay_ms=replay_ms)
        watch.update(state, now)
    assert state["me"]["speed_delta_kmh"] == -2


def test_same_car_and_same_name_do_not_carry_personal_readings_across_stints():
    snap = _snap()
    watch = TimingWatch()
    row = snap["standings"][1]
    row["entry_id"] = 101
    assert _read(watch, snap)["me"]["speed_delta_kmh"] == 4
    snap["speed_delta_kmh_vs_best"] = -10
    assert _read(watch, snap, 0.1)["me"]["speed_delta_kmh"] == 0.5  # still settling
    row["handover"] = {"count": 2, "lap": 4, "previous": row["name"]}
    after = _read(watch, snap, 0.2)
    assert after["me"]["speed_delta_kmh"] == -10
    assert after["rows"][1]["handover"] == row["handover"]


def test_public_relay_data_is_limited_to_valid_names_laps_and_identifiers():
    snap = _snap()
    row = snap["standings"][1]
    row.update(
        entry_id=100,
        handover={
            "count": 1,
            "lap": -1,
            "previous": "Previous",
            "previous_runs": [[2, "Different"]],
            "private": "do not publish",
        },
    )
    state = observer_state(snap, public_only=True)
    assert state["me"] is None
    assert state["rows"][1]["handover"] == {"count": 1, "lap": None, "previous": "Previous"}
    for bad in (False, 0, -2, "2", 2**53):
        row["entry_id"] = bad
        out = observer_state(snap, public_only=True)["rows"][1]
        assert "entry_id" not in out and "handover" not in out


def test_only_secondary_figures_wait_for_a_split():
    watch, snap = TimingWatch(), _snap()
    initial = _read(watch, snap, trend=-0.2)
    snap.update(
        current_lap_ms=21600,
        view_gear=5,
        view_speed_kmh=154,
        delta_vs_best_ms=110,
        speed_delta_kmh_vs_best=6,
        view_fuel_pct=8.4,
        fuel_laps_remaining=5.0,
        fuel_burn_pct_per_lap=1.68,
        fuel_margin_laps=2.06,
    )
    row = snap["standings"][1]
    row.update(x=10, speed_kmh=154, interval_s=0.42, gap_to_leader_s=0.42, yellow_flag=True)
    state = _read(watch, snap, 0.1, -0.5)
    me = state["me"]
    assert (me["lap_ms"], me["speed_kmh"], me["gear"]) == (21600, 154, "4")
    assert state["rows"][1]["yellow"] and state["rows"][1]["x"] == 10
    for key in ("fuel_pct", "fuel_laps", "fuel_burn_pct_per_lap", "fuel_margin_laps"):
        assert me[key] == initial["me"][key]
    # The comparison with the best lap is live. No line has been crossed yet.
    assert (me["delta_ms"], me["delta_s"], me["speed_delta_kmh"]) == (110, 0.1, 4.5)
    assert "split_delta_ms" not in me and "timing_sector" not in me
    assert me["ahead"] == {**initial["me"]["ahead"], "gap_s": 0.4}  # the trend waits
    assert state["rows"][1]["gap_s"] == state["rows"][1]["int_s"] == 0.4
    row.update(current_sectors_ms=[23400], best_lap_sectors_ms=[23000, 24000, 24000])
    split = _read(watch, snap, 0.2, -0.5)
    assert split["me"]["ahead"]["trend_s"] == -0.5
    assert split["me"]["ahead"]["gap_s"] == 0.4
    # The official times say the figure of the line. The live one goes on.
    assert (split["me"]["timing_sector"], split["me"]["split_delta_ms"]) == (1, 400)
    assert (split["me"]["delta_ms"], split["me"]["delta_s"]) == (110, 0.1)
    assert split["me"]["fuel_pct"] == 8.4
    assert row["interval_s"] == 0.42 and initial["rows"][1]["gap_s"] == 0.6


def test_the_time_against_the_best_lap_is_live_to_a_tenth_that_does_not_hop():
    watch, snap = TimingWatch(), _snap("practice")
    shown = []
    for i, live in enumerate((-120, -140, -160, -170, -130, -190, None, -160, 40, 1234)):
        snap["delta_vs_best_ms"] = live
        me = _read(watch, snap, i * 0.1)["me"]
        assert me["delta_ms"] == live, "the lamps have the reading as it is"
        shown.append(me["delta_s"])
    assert shown == [-0.1] * 5 + [-0.2, None, -0.2, 0.0, 1.2]


def test_the_speed_against_the_best_lap_settles_as_on_the_overlay():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio.widgets.live_modules.deltas import SpeedDeltaLightsWindow
    from lfs_telemetry.telemetry import observer_timing

    assert observer_timing._SPEED_ALPHA == SpeedDeltaLightsWindow.SMOOTHING
    watch, snap = TimingWatch(), _snap("practice")
    shown = []
    for i, live in enumerate((8, 0, 0, None, 3)):
        snap["speed_delta_kmh_vs_best"] = live
        shown.append(_read(watch, snap, i * 0.1)["me"]["speed_delta_kmh"])
    assert shown == [8, 6, 4.5, None, 3]


@pytest.mark.parametrize("change", [{"in_pit": True}, {"finished": True}, {"off_path": True}])
def test_a_car_out_of_the_race_line_has_no_live_comparison(change):
    watch, snap = TimingWatch(), _snap()
    assert _read(watch, snap)["me"]["delta_s"] == 0.5
    snap["standings"][1].update(change)
    assert _read(watch, snap, 0.1)["me"].get("delta_s") is None


def test_gaps_are_live_to_a_tenth_that_does_not_hop():
    """Around 0.65 s the plain rounding of every reading goes back and forth."""
    watch, snap = TimingWatch(), _snap()
    own = snap["standings"][1]
    shown = []
    for i, live in enumerate((0.6, 0.64, 0.66, 0.67, 0.63, 0.66, 0.69, 0.72, 0.64, 0.61, 0.9)):
        own.update(interval_s=live, gap_to_leader_s=live + 10.0)
        row = _read(watch, snap, i * 0.1)["rows"][1]
        assert row["gap_ms"] is row["int_ms"] is None
        assert row["gap_s"] == pytest.approx(row["int_s"] + 10.0)
        shown.append(row["int_s"])
    assert shown == [0.6] * 6 + [0.7] * 3 + [0.6, 0.9]
    # A gap that is not known leaves nothing on show.
    own.update(interval_s=None, gap_to_leader_s=None)
    row = _read(watch, snap, 1.2)["rows"][1]
    assert row["int_s"] is row["gap_s"] is None


def test_without_live_gaps_the_last_common_line_stands_even_when_cars_cross_apart():
    watch, snap = TimingWatch(), _snap()
    front, own, rear = snap["standings"]
    for row in (own, rear):
        row.update(interval_s=None, gap_to_leader_s=None)
    front["checkpoint"] = [3, 0, 222208]
    own["checkpoint"] = [3, 0, 222831]
    rear["checkpoint"] = [3, 0, 223482]
    initial = _read(watch, snap)
    assert initial["rows"][1]["int_ms"] == initial["rows"][1]["gap_ms"] == 623
    assert initial["rows"][1]["int_s"] is initial["rows"][1]["gap_s"] is None
    assert initial["me"]["behind"]["gap_ms"] == 651
    front["checkpoint"] = [4, 1, 245793]
    early = _read(watch, snap, 0.1)
    assert early["me"]["ahead"]["gap_ms"] == 623
    assert _changes(early["rows"][1]) == (None, None)
    own["checkpoint"] = [4, 1, 246364]
    second = _read(watch, snap, 0.2)
    assert second["rows"][0]["checkpoint"] == [4, 1, 245793]
    assert second["me"]["ahead"]["gap_ms"] == 571
    assert second["me"]["behind"]["gap_ms"] == 651
    assert _changes(second["rows"][1]) == (-52, -52)
    assert _changes(second["rows"][2]) == (None, None)
    front["checkpoint"] = [4, 2, 270000]
    rear["checkpoint"] = [4, 1, 246981]
    late = _read(watch, snap, 0.3)
    assert late["me"]["behind"]["gap_ms"] == 617
    assert late["rows"][2]["gap_ms"] == 1188
    assert _changes(late["rows"][1]) == (-52, -52)
    assert _changes(late["rows"][2]) == (-86, -34)


def test_spectator_changes_use_two_distinct_lines_and_keep_zero_separate_from_missing():
    watch, snap = TimingWatch(), _snap()
    snap["standings"][1]["view"] = False
    _cross(snap, (3, 0), (210000, 211000, 211500))
    first = _read(watch, snap)
    _cross(snap, (4, 1), (233000, 233600, 234500))
    original = deepcopy(snap)
    second = _read(watch, snap, 0.1)
    assert second["me"] is None
    assert [_changes(row) for row in second["rows"]] == [(None, None), (-400, -400), (0, 400)]
    assert _read(watch, snap, 0.2)["rows"] == second["rows"]
    assert snap == original
    assert all("gap_change_ms" not in row and "int_change_ms" not in row for row in first["rows"])
    # A corrected clock at the same line cannot itself create a gain.
    snap["standings"][1]["checkpoint"][2] += 10
    corrected = _read(watch, snap, 0.3)["rows"]
    assert _changes(corrected[1]) == (None, None)
    assert _changes(corrected[2]) == (0, None)
    assert _changes(second["rows"][2]) == (0, 400)


@pytest.mark.parametrize("rival, expected", [(0, (None, 100)), (1, (-100, None))])
@pytest.mark.parametrize("change", [{"name": "Other"}, {"plid": 8}, {"pit_stops": 1}])
def test_a_different_rival_resets_only_the_affected_change(rival, expected, change):
    watch, snap = TimingWatch(), _snap()
    _cross(snap, (3, 0), (210000, 211000, 211500))
    _read(watch, snap)
    snap["standings"][rival].update(change)
    _cross(snap, (4, 1), (233000, 233800, 234400))
    assert _changes(_read(watch, snap, 0.1)["rows"][2]) == expected


@pytest.mark.parametrize(
    "change",
    [
        {"in_pit": True},
        {"retired": True},
        {"finished": True},
        {"off_path": True},
        {"laps_down": 1},
        {"node": None},
        {"lap": None},
        {"checkpoint": None},
    ],
)
def test_interrupted_timing_needs_two_fresh_crossings(change):
    watch, snap = TimingWatch(), _snap()
    _cross(snap, (3, 0), (210000, 211000, 211500))
    _read(watch, snap)
    broken = deepcopy(snap)
    broken["standings"][1].update(change)
    _read(watch, broken, 0.1)
    _cross(snap, (4, 1), (233000, 233800, 234400))
    assert _changes(_read(watch, snap, 0.2)["rows"][1]) == (None, None)
    _cross(snap, (4, 2), (258000, 258750, 259400))
    assert _changes(_read(watch, snap, 0.3)["rows"][1]) == (-50, -50)


@pytest.mark.parametrize(
    "reason", ["stale", "disconnect", "epoch", "paused", "rewind", "clock", "skipped", "laps_down"]
)
def test_unreliable_pairs_never_show_changes(reason):
    watch, snap = TimingWatch(), _snap()
    _cross(snap, (3, 0), (210000, 211000, 211500))
    state = observer_state(snap)
    state["session"].update(replay=True, replay_ms=212000, paused=reason == "paused")
    watch.update(state, 0)
    if reason == "disconnect":
        offline = observer_state(dict(snap, insim_connected=False))
        offline["session"].update(replay=True, replay_ms=212100)
        watch.update(offline, 0.1)
    if reason == "epoch":
        snap["session_generation"] = 2
    if reason == "laps_down":
        for row in snap["standings"]:
            row["laps_down"] = 1
    _cross(snap, (4, 2 if reason == "skipped" else 1), (233000, 233800, 234400))
    if reason == "clock":
        snap["standings"][0]["checkpoint"][2] = 209000
    state = observer_state(snap)
    state["session"].update(replay=True, replay_ms=211000 if reason == "rewind" else 235000)
    watch.update(state, 5 if reason == "stale" else 0.2)
    assert _changes(state["rows"][1]) == (None, None)
    if reason == "clock":
        _cross(snap, (4, 2), (258000, 258750, 259400))
        state = observer_state(snap)
        state["session"].update(replay=True, replay_ms=260000)
        watch.update(state, 0.3)
        assert _changes(state["rows"][1]) == (None, None)


def test_distance_estimates_or_intervals_without_matched_clocks_are_never_compared():
    watch, snap = TimingWatch(), _snap()
    own = snap["standings"][1]
    for i in range(3):
        own.update(
            current_sectors_ms=[23000] * i, gap_to_leader_ms=650 - i * 10, interval_s=0.6 - i * 0.1
        )
        row = _read(watch, snap, i * 0.1)["rows"][1]
        assert _changes(row) == (None, None)


def test_a_finish_starts_the_next_lap_and_the_lines_follow_each_other():
    lines = [timing_line([lap, split, 1]) for lap in (4, 5) for split in (1, 2, 0)]
    assert lines == [(4, 1), (4, 2), (5, 0), (5, 1), (5, 2), (6, 0)]
    assert all(next_line(a, b, 3) for a, b in pairwise(lines))
    assert not any(next_line(a, b, 3) for a, b in zip(lines, lines[2:], strict=False))
    assert not any(next_line(b, a, 3) or next_line(a, a, 3) for a, b in pairwise(lines))
    # No split lines: from finish to finish. Not known how many: the same.
    assert next_line((5, 0), (6, 0), 1) and next_line((5, 0), (6, 0), 0)
    assert not next_line((5, 1), (6, 0), 0)


def test_finish_change_waits_for_both_official_clocks_even_if_mci_crosses_first():
    watch, snap = TimingWatch(), _snap()
    front, own, _ = snap["standings"]
    _cross(snap, (4, 2), (258000, 258750, 259400))
    _read(watch, snap)
    front.update(lap=5, checkpoint=[4, 0, 282000])
    own["lap"] = 5
    assert _changes(_read(watch, snap, 0.1)["rows"][1]) == (None, None)
    own["checkpoint"] = [4, 0, 282700]
    assert _changes(_read(watch, snap, 0.2)["rows"][1]) == (-50, -50)


@pytest.mark.parametrize("mode", ["practice", "qualifying", "race"])
def test_finish_only_tracks_and_lap_rewind(mode):
    watch, snap = TimingWatch(), _snap(mode)
    snap["num_sectors"] = 0
    _cross(snap, (3, 0), (210000, 211000, 211500))
    _read(watch, snap)
    for row in snap["standings"]:
        row["lap"] = 5
    _cross(snap, (4, 0), (280000, 280900, 281500))
    expected = (-100, -100) if mode == "race" else (None, None)
    assert _changes(_read(watch, snap, 0.1)["rows"][1]) == expected
    snap["standings"][1]["lap"] = 4
    assert _changes(_read(watch, snap, 0.2)["rows"][1]) == (None, None)


@pytest.mark.parametrize("mode", ["practice", "qualifying", "race"])
def test_finish_without_splits_uses_previous_best_and_allows_the_margin_to_settle(mode):
    watch, snap = TimingWatch(), _snap(mode)
    snap["num_sectors"] = 0
    _read(watch, snap)
    snap.update(view_fuel_pct=7.6, delta_vs_best_ms=0)
    assert _read(watch, snap, 0.1)["me"]["fuel_pct"] == 8.5
    own = snap["standings"][1]
    own.update(lap=5, best_lap_ms=70900, last_lap_ms=70900)
    finish = _read(watch, snap, 0.2)["me"]
    assert finish["timing_sector"] == 0 and finish["split_delta_ms"] == -100
    assert finish["delta_s"] == 0.0, "the new lap has just begun"
    assert finish["fuel_pct"] == 7.6
    snap.update(fuel_margin_laps=2.4, view_fuel_pct=7.5)
    settled = _read(watch, snap, 1.4)["me"]
    assert settled["fuel_margin_laps"] == (2.4 if mode == "race" else None)
    snap.update(fuel_margin_laps=2.5, delta_vs_best_ms=1200)
    assert _read(watch, snap, 1.7)["me"] == {**settled, "delta_ms": 1200, "delta_s": 1.2}


@pytest.mark.parametrize("mode", ["practice", "qualifying"])
def test_timed_modes_sample_on_personal_splits_without_freezing_the_best_lap_order(mode):
    watch, snap = TimingWatch(), _snap(mode)
    _read(watch, snap)
    snap.update(view_fuel_pct=8.2, delta_vs_best_ms=-95)
    own = snap["standings"][1]
    own.update(current_sectors_ms=[23100], gap_to_leader_ms=200)
    assert _read(watch, snap)["me"]["split_delta_ms"] == -95
    snap.update(view_fuel_pct=8, delta_vs_best_ms=-225)
    own.update(gap_to_leader_ms=250)
    other = _read(watch, snap)
    assert other["rows"][1]["gap_ms"] == 250
    assert other["me"]["fuel_pct"] == 8.2 and other["me"]["split_delta_ms"] == -95
    own.update(current_sectors_ms=[23100, 24000])
    assert _read(watch, snap)["me"]["split_delta_ms"] == -225


@pytest.mark.parametrize("line, clock, expected", [((4, 2), 257500, 1500), ((4, 1), 234500, None)])
def test_a_line_that_the_leader_crossed_a_lap_ago_still_gives_the_gap(line, clock, expected):
    """Four clocks per car, for when there is no live gap."""
    watch, snap = TimingWatch(), _snap()
    front, own, _ = snap["standings"]
    own.update(view=False, interval_s=None, gap_to_leader_s=None)
    for i, point in enumerate(((3, 0), (4, 1), (4, 2), (4, 0), (5, 1), (5, 2))):
        front["checkpoint"] = [*point, 210000 + i * 23000]
        _read(watch, snap, i * 0.1)
    own["checkpoint"] = [*line, clock]
    state = _read(watch, snap, 0.6)
    assert state["me"] is None
    assert (state["rows"][1]["gap_s"], state["rows"][1]["gap_ms"]) == (None, expected)


@pytest.mark.parametrize("change", [{"in_pit": True}, {"retired": True}, {"off_path": True}])
def test_unavailable_cars_cannot_keep_a_gap_or_trend(change):
    watch, snap = TimingWatch(), _snap()
    _read(watch, snap)
    snap["standings"][0].update(change)
    state = _read(watch, snap, 0.1, -0.5)
    assert state["me"]["ahead"]["trend_s"] is None
    assert state["me"]["ahead"]["gap_s"] is None
    assert state["rows"][1]["gap_s"] is None
    assert state["me"]["behind"]["gap_s"] == 0.5


def test_refuelling_missing_values_and_changes_of_car_do_not_wait_for_a_split():
    watch, snap = TimingWatch(), _snap()
    _read(watch, snap)
    front, own, rear = snap["standings"]
    front["name"] = "New leader"
    own.update(interval_s=1.2, gap_to_leader_s=1.2)
    snap.update(view_fuel_pct=15, fuel_laps_remaining=9)
    state = _read(watch, snap)
    assert state["me"]["ahead"]["gap_s"] == 1.2
    assert state["me"]["fuel_pct"] == 15 and state["me"]["fuel_laps"] == 9
    snap.update(fuel_margin_laps=None)
    assert _read(watch, snap)["me"]["fuel_margin_laps"] is None
    own["in_pit"] = True
    snap.update(view_fuel_pct=14.9)
    assert _read(watch, snap)["me"]["fuel_pct"] == 14.9
    own["in_pit"] = False
    snap.update(view_fuel_pct=14.7)
    assert _read(watch, snap)["me"]["fuel_pct"] == 14.7
    own["view"], rear["view"] = False, True
    snap.update(view_fuel_pct=14.4)
    assert _read(watch, snap)["me"]["fuel_pct"] == 14.4


@pytest.mark.parametrize("break_at", ["disconnect", "epoch", "pause", "clock", "pit", "retired"])
def test_old_clocks_never_match_across_a_break(break_at):
    watch, snap = TimingWatch(), _snap()
    front, own, _ = snap["standings"]
    own.update(interval_s=None, gap_to_leader_s=None)
    front.update(checkpoint=[4, 1, 245793])
    _read(watch, snap)
    if break_at == "disconnect":
        _read(watch, dict(snap, insim_connected=False))
    elif break_at == "epoch":
        snap["session_generation"] = 2
    elif break_at == "clock":
        front["checkpoint"] = None
        _read(watch, snap)
    elif break_at in ("pit", "retired"):
        field = "in_pit" if break_at == "pit" else "retired"
        front[field] = True
        _read(watch, snap)
        front[field] = False
    front.update(checkpoint=[4, 2, 270000])
    own.update(checkpoint=[4, 1, 246364])
    new = _read(watch, snap, 5 if break_at == "pause" else 0.1)
    assert new["me"]["ahead"]["gap_s"] is new["me"]["ahead"]["gap_ms"] is None


@pytest.mark.parametrize("mode", ["practice", "qualifying", "race"])
@pytest.mark.parametrize("first", ["lap", "position"])
def test_finish_waits_for_both_packets_and_keeps_the_old_pb(mode, first):
    watch, snap = TimingWatch(), _snap(mode)
    own = snap["standings"][1]
    own.update(last_lap_ms=72300, current_sectors_ms=[22600, 23600])
    _read(watch, snap)
    lap = {"last_lap_ms": 70650, "best_lap_ms": 70650, "current_sectors_ms": None}
    position = {"lap": 5}
    own.update(lap if first == "lap" else position)
    partial = _read(watch, snap, 0.1)["me"]
    assert partial.get("timing_sector") is None
    own.update(position if first == "lap" else lap)
    finish = _read(watch, snap, 0.2)["me"]
    assert finish["timing_sector"] == 0
    assert finish["split_delta_ms"] == -350
    assert _read(watch, snap, 0.3)["me"]["split_delta_ms"] == -350


def test_repeated_lap_time_without_splits_is_still_a_finish():
    watch, snap = TimingWatch(), _snap("practice")
    snap["num_sectors"] = 0
    own = snap["standings"][1]
    own.update(last_lap_ms=71400)
    _read(watch, snap)
    own.update(lap=5)
    _read(watch, snap, 0.1)
    finish = _read(watch, snap, 0.8)["me"]
    assert finish["timing_sector"] == 0
    assert finish["split_delta_ms"] == 400


def test_missing_personal_samples_do_not_borrow_data_from_after_the_split():
    watch, snap = TimingWatch(), _snap("qualifying")
    _read(watch, snap)
    own = snap["standings"][1]
    own.update(current_sectors_ms=[22600])
    snap.update(delta_vs_best_ms=None, speed_delta_kmh_vs_best=None)
    _read(watch, snap, 0.1)
    snap.update(delta_vs_best_ms=50, speed_delta_kmh_vs_best=3)
    after = _read(watch, snap, 0.2)["me"]
    assert after["timing_sector"] == 1 and after["split_delta_ms"] is None
    assert (after["delta_ms"], after["speed_delta_kmh"]) == (50, 3), "the live ones are back"
    own.update(current_sectors_ms=[22600, 23600])
    assert _read(watch, snap, 0.3)["me"]["split_delta_ms"] == 50
