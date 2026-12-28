"""Battles are suggestions for the camera. Their interval history uses timing lines only."""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.observer_battles import BattleWatch
from lfs_telemetry.telemetry.observer_feed import observer_state


def _race(*gaps):
    return observer_state(
        {
            "track": "BL1",
            "session_mode": "race",
            "num_sectors": 3,
            "standings": [
                {
                    "plid": i + 10,
                    "pos": i,
                    "name": f"Driver {i}",
                    "lap": 4,
                    "x": i * 10,
                    "y": i * 20,
                    "interval_s": gap,
                }
                for i, gap in enumerate((None, *gaps), start=1)
            ],
        }
    )


def _point(state, lap, sector, *gaps):
    elapsed = (lap - 1) * 90_000 + (sector or 3) * 30_000
    for row, gap in zip(state["rows"], (0, *gaps), strict=True):
        row["lap"] = lap + (sector == 0)
        elapsed += gap
        row["checkpoint"] = [lap, sector, elapsed]


def _battles(watch, state, now):
    """What the camera can choose from after a new sample."""
    watch.update(state, now)
    return watch.camera_battles(None)


def _trace(watch, rear):
    """The last official intervals of a pair, behind the change that it reports.

    A finish is split 0 of the lap that starts there.
    """
    return [point for key, pair in watch._pairs.items() if key[1] == rear for point in pair.trace]


def test_same_lap_replay_rewind_restarts_battle_qualification_and_official_trace():
    state = _race(0.5)
    state["session"].update(replay=True, replay_ms=310000)
    watch = BattleWatch()
    _point(state, 4, 1, 615)
    assert not _battles(watch, state, 0)
    _point(state, 4, 2, 500)
    state["session"]["replay_ms"] = 335000
    assert _battles(watch, state, 2.1)[0]["change_ms"] == -115
    # The playhead moves within the same sector, so the checkpoints and
    # lap number alone cannot detect that this is a fresh baseline.
    state["session"]["replay_ms"] = 332000
    assert not _battles(watch, state, 2.2)
    assert _trace(watch, 12) == [[4, 2, 500]]
    state["session"]["replay_ms"] = 334100
    assert _battles(watch, state, 4.3)[0]["change_ms"] is None
    state["session"]["replay"] = False
    assert not _battles(watch, state, 4.4)


def test_duplicate_position_breaks_only_battles_involving_the_ambiguous_place():
    state = _race(0.5, 0.4, 0.7, 0.5)
    watch = BattleWatch()
    watch.update(state, 0)
    watch.update(state, 2)
    state["rows"][2]["pos"] = 2
    left = [{"front": 14, "rear": 15, "gap_ms": 500, "gap_s": 0.5, "change_ms": None}]
    assert _battles(watch, state, 2.1) == left
    assert watch.camera_battles(13) == left


def test_short_dips_and_spikes_never_toggle_the_suggestion_or_invent_a_trace():
    state = _race(0.5)
    rear = state["rows"][1]
    watch = BattleWatch()
    assert _battles(watch, state, 0) == []
    rear["int_s"] = 1.01
    assert _battles(watch, state, 1.9) == []
    rear["int_s"] = 1.0
    assert _battles(watch, state, 2) == []
    assert _battles(watch, state, 3.9) == []
    assert _battles(watch, state, 4) == [
        {"front": 11, "rear": 12, "gap_ms": 1000, "gap_s": 1.0, "change_ms": None}
    ]
    rear["int_s"] = 1.34
    battle = _battles(watch, state, 4.1)[0]
    assert (battle["gap_ms"], battle["gap_s"]) == (1340, 1.3)
    rear["int_s"] = 1.37  # not far enough from the tenth on show
    battle = _battles(watch, state, 5.3)[0]
    assert (battle["gap_ms"], battle["gap_s"]) == (1370, 1.3)
    rear["int_s"] = 1.3
    assert _battles(watch, state, 5.3)
    rear["int_s"] = 1.4
    assert _battles(watch, state, 5.4)
    assert _battles(watch, state, 6.8)
    assert not _battles(watch, state, 7)
    assert _trace(watch, 12) == []


def test_trace_uses_the_same_checkpoint_not_the_current_distance_estimate():
    state = _race(0.49)
    front, rear = state["rows"]
    _point(state, 3, 0, 623)
    watch = BattleWatch()
    watch.update(state, 0)
    assert _trace(watch, 12) == [[4, 0, 623]]
    front["checkpoint"] = [4, 1, 295_000]
    rear["int_s"] = 0.8
    assert _battles(watch, state, 2)[0]["change_ms"] is None
    assert _trace(watch, 12) == [[4, 0, 623]]
    rear["checkpoint"] = [4, 1, 295_571]
    assert _battles(watch, state, 2.5) == [
        {"front": 11, "rear": 12, "gap_ms": 800, "gap_s": 0.8, "change_ms": -52}
    ]
    # Repeated samples add nothing.
    assert _battles(watch, state, 2.6)[0]["change_ms"] == -52
    assert _trace(watch, 12) == [[4, 0, 623], [4, 1, 571]]
    _point(state, 4, 2, 602)
    assert _battles(watch, state, 3)[0]["change_ms"] == 31


def test_official_intervals_survive_staggered_lap_and_position_packets_without_geometry():
    state = _race(None)
    front, rear = state["rows"]
    _point(state, 4, 2, 765)
    rear["int_ms"] = 765
    watch = BattleWatch()
    watch.update(state, 0)
    assert _battles(watch, state, 2)[0]["gap_ms"] == 765
    # Front position turns over before the timing packet, rear does the opposite.
    front["lap"] = 5
    rear["int_ms"] = None
    assert _battles(watch, state, 2.1)[0]["gap_ms"] == 765
    front["checkpoint"] = [4, 0, 360_000]
    assert _battles(watch, state, 2.2)[0]["gap_ms"] == 765
    rear["checkpoint"] = [4, 0, 360_540]
    battle = _battles(watch, state, 2.7)[0]
    assert (battle["gap_s"], battle["change_ms"]) == (0.5, -225)
    rear.update(lap=5, int_ms=540)
    assert _battles(watch, state, 2.8)[0]["gap_ms"] == 540
    assert _trace(watch, 12) == [[4, 2, 765], [5, 0, 540]]


def test_points_are_bounded_and_missing_or_reversed_readings_break_the_comparison():
    state = _race(0.6)
    watch = BattleWatch()
    now = 0
    for lap in range(1, 5):
        for sector in (1, 2, 0):
            _point(state, lap, sector, 690)
            watch.update(state, now)
            now += 1
    assert _trace(watch, 12) == [[4, 2, 690], [5, 0, 690]]
    assert "trace" not in state["rows"][1]  # no browser needs them
    _point(state, 5, 2, 650)  # S1 was missed
    assert _battles(watch, state, now)[0]["change_ms"] is None
    assert _trace(watch, 12) == [[5, 2, 650]]
    _point(state, 5, 0, -100)  # Order at the line was different
    assert _battles(watch, state, now + 1)[0]["change_ms"] is None
    assert _trace(watch, 12) == []


@pytest.mark.parametrize(("sectors", "change"), [(2, -115), (3, None), (0, None)])
def test_a_split_and_the_finish_are_compared_only_when_no_line_was_missed(sectors, change):
    """With the number of splits unknown (0), one may have been missed between them."""
    state = _race(0.5)
    state["session"]["sectors"] = sectors
    watch = BattleWatch()
    _point(state, 4, 1, 615)
    watch.update(state, 0)
    _point(state, 4, 0, 500)
    assert _battles(watch, state, 2)[0]["change_ms"] == change


def test_a_large_gap_matches_the_front_cars_earlier_crossing():
    state = _race(32.0)
    front, rear = state["rows"]
    watch = BattleWatch()
    front["checkpoint"] = [4, 1, 300_000]
    rear["checkpoint"] = [3, 0, 272_000]
    watch.update(state, 0)
    assert _trace(watch, 12) == []
    front["checkpoint"] = [4, 2, 330_000]
    rear["checkpoint"] = [4, 1, 332_000]
    assert _battles(watch, state, 1) == []
    assert _trace(watch, 12) == [[4, 1, 32_000]]


def test_staggered_crossing_cannot_keep_a_battle_alive_on_a_stale_interval():
    state = _race(None)
    front, rear = state["rows"]
    _point(state, 4, 2, 650)
    rear["int_ms"] = 650
    watch = BattleWatch()
    watch.update(state, 0)
    assert _battles(watch, state, 2)
    front.update(lap=5, checkpoint=[4, 0, 360_000])
    rear["int_ms"] = None
    assert _battles(watch, state, 2.4)
    assert not _battles(watch, state, 3.6)
    assert _trace(watch, 12) == [[4, 2, 650]]


def test_cars_racing_for_position_a_lap_down_are_eligible_together():
    state = _race(0.7, 0.6)
    for row in state["rows"][1:]:
        row.update(laps_down=1, lap=3)
    watch = BattleWatch()
    watch.update(state, 0)
    assert _battles(watch, state, 2) == [
        {"front": 12, "rear": 13, "gap_ms": 600, "gap_s": 0.6, "change_ms": None}
    ]


@pytest.mark.parametrize(
    "change",
    [
        {"pit": True},
        {"finished": True},
        {"yellow": True},
        {"blue": True},
        {"laps_down": 1},
        {"speed_kmh": 0.0},
        {"events": {"off_path": True}},
        {"events": {"retired": True}},
        {"pos": 3},
        {"plid": 11},
        {"plid": 0},
        {"lap": 0},
        {"lap": 1},
        {"int_s": None},
        {"int_s": -0.5},
        {"int_s": float("nan")},
        {"checkpoint": None},
    ],
)
def test_ineligible_pairs_are_immediately_suppressed_and_do_not_reappear_stale(change):
    state = _race(0.6)
    _point(state, 4, 1, 500)
    rear = state["rows"][1]
    watch = BattleWatch()
    watch.update(state, 0)
    assert _battles(watch, state, 2)
    rear.update(change)
    assert _battles(watch, state, 2.1) == []
    assert not watch._pairs
    fresh = _race(0.6)
    _point(fresh, 4, 2, 400)
    assert not _battles(watch, fresh, 2.2)
    assert _trace(watch, 12) == [[4, 2, 400]]


def _lags(state, plid):
    """What is known of a car whose positions LFS marks as late: neither where it is nor its gaps."""
    for row in state["rows"]:
        if row["plid"] == plid:
            row.update(x=None, y=None, checkpoint=None, speed_kmh=None, int_s=None)
        elif row["plid"] == plid + 1:
            row["int_s"] = None


@pytest.mark.parametrize("who", [11, 12])
def test_a_car_that_lags_for_a_moment_does_not_end_its_battle(who):
    """The pair was forgotten at once and had to earn its two seconds again."""
    state = _race(0.6)
    _point(state, 4, 1, 500)
    watch = BattleWatch()
    watch.update(state, 0)
    before = _battles(watch, state, 2)
    assert before

    late = _race(0.6)
    _point(late, 4, 1, 500)
    _lags(late, who)
    for now in (2.1, 2.6, 3.1, 3.5):
        assert _battles(watch, late, now) == before, "with what was last known of it"
    assert _battles(watch, late, 3.9) == [], "but not for long"

    back = _race(0.55)
    _point(back, 4, 2, 480)
    (again,) = _battles(watch, back, 4.5)
    assert again["gap_ms"] == 550 and again["change_ms"] == -20


def test_a_car_that_lags_for_long_starts_its_battle_again():
    state = _race(0.6)
    watch = BattleWatch()
    watch.update(state, 0)
    assert _battles(watch, state, 2)
    late = _race(0.6)
    _lags(late, 12)
    for now in (3, 4, 5, 6, 6.1):
        watch.update(late, now)
    assert not watch._pairs
    assert not _battles(watch, _race(0.6), 6.2) and not _battles(watch, _race(0.6), 8)
    assert _battles(watch, _race(0.6), 8.3)


def test_the_time_that_a_car_lags_does_not_count_as_racing_closely():
    watch = BattleWatch()
    watch.update(_race(0.6), 0)
    watch.update(_race(0.6), 1)
    late = _race(0.6)
    _lags(late, 11)
    for now in (1.5, 2.0, 2.5, 3.0):
        watch.update(late, now)
    assert not _battles(watch, _race(0.6), 3.1)
    assert _battles(watch, _race(0.6), 4.1)


def test_cars_that_change_places_while_one_lags_are_another_pair():
    state = _race(0.6)
    watch = BattleWatch()
    watch.update(state, 0)
    assert _battles(watch, state, 2)
    late = _race(0.6)
    _lags(late, 12)
    late["rows"][0]["plid"], late["rows"][1]["plid"] = 12, 11
    assert _battles(watch, late, 2.2) == [] and not watch._pairs


@pytest.mark.parametrize(
    "change",
    [
        {"live": False},
        {"mode": "qualifying"},
        {"mode": "practice"},
        {"track": "WE1"},
        {"epoch": 2},
        {"stops": 1},
        {"name": "Replacement"},
        {"plid": 73},
        {"now": 1},
        {"now": 7},
    ],
)
def test_session_and_driver_changes_reset_eligibility_and_old_timing(change):
    state = _race(0.6)
    _point(state, 4, 1, 500)
    watch = BattleWatch()
    watch.update(state, 0)
    assert _battles(watch, state, 2)
    _point(state, 4, 2, 400)
    if "live" in change:
        state.update(change)
    elif {"stops", "name", "plid"} & change.keys():
        state["rows"][0].update(change)
    elif "now" not in change:
        state["session"].update(change)
    assert not _battles(watch, state, change.get("now", 2.1))
    assert len(_trace(watch, 12)) <= 1
    if not state["live"] or state["session"]["mode"] != "race":
        assert not watch._pairs


def test_camera_gets_every_active_battle_best_first():
    state = _race(0.65, 0.6, 0.55, 0.5, 0.4, 0.8)
    watch = BattleWatch()
    watch.update(state, 0)
    assert [b["rear"] for b in _battles(watch, state, 2)] == [16, 15, 14, 13, 12, 17]
    state["rows"][6]["int_s"] = 0.1
    assert _battles(watch, state, 4)[0]["rear"] == 17
    state["rows"][6]["pit"] = True
    assert 17 not in [b["rear"] for b in _battles(watch, state, 4.1)]


def test_a_closing_pair_goes_first_and_the_current_shot_keeps_a_margin():
    state = _race(0.6, 0.6, 0.6, 0.63)
    _point(state, 3, 0, 600, 600, 600, 850)
    watch = BattleWatch()
    watch.update(state, 0)
    # The last pair has the longest interval, but it was 220 ms longer one line ago.
    _point(state, 4, 1, 600, 600, 600, 630)
    assert [b["rear"] for b in _battles(watch, state, 2)] == [15, 12, 13, 14]
    state["rows"][3]["int_s"] = 0.55
    watch.update(state, 5)
    assert [b["rear"] for b in watch.camera_battles(None)] == [15, 14, 12, 13]
    assert [b["rear"] for b in watch.camera_battles(12)] == [15, 12, 14, 13]
