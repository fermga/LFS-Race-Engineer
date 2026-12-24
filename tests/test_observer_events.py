"""Session event history is based on changes to public Observer data."""

import pytest

from lfs_telemetry.telemetry.observer_events import EventWatch
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol.packets import PENALTY_DT, PENALTY_DT_VALID, PENALTY_SG


def _car(plid=1, **fields):
    return {"plid": plid, "name": f"AI {plid}", "pos": plid, "lap": 3, "x": 1.0, **fields}


def _state(*cars, mode="race", track="BL1", epoch=1):
    state = observer_state({"track": track, "session_mode": mode, "standings": list(cars)})
    state["session"]["epoch"] = epoch
    return state


def test_new_facts_not_current_status_and_the_page_can_cache_the_list():
    watch = EventWatch()
    in_pit = _car(in_pit=True, penalty=PENALTY_DT)
    baseline = watch.update(_state(in_pit), 0)
    assert baseline == []
    assert watch.update(_state(in_pit), 0.05) is baseline
    normal = _state(_car())
    cleared = watch.update(normal, 0.1)
    assert cleared == [
        {"plid": 1, "name": "AI 1", "lap": 3, "kind": "penalty_clear", "value": "DT"},
        {"plid": 1, "name": "AI 1", "lap": 3, "kind": "pit_exit"},
    ]
    events = watch.update(_state(in_pit), 0.2)
    assert events == [
        {"plid": 1, "name": "AI 1", "lap": 3, "kind": "penalty", "value": "DT"},
        {"plid": 1, "name": "AI 1", "lap": 3, "kind": "pit"},
        *cleared,
    ]
    assert baseline == []
    in_pit["penalty"] = PENALTY_DT_VALID
    assert watch.update(_state(in_pit), 0.3) is events
    in_pit["penalty"] = PENALTY_SG
    assert watch.update(_state(in_pit), 0.4)[0]["value"] == "SG"
    assert len(events) == 4


def test_retirement_after_loss_of_position_is_logged_once_without_guessing_flag_changes():
    watch = EventWatch()
    watch.update(_state(_car(yellow_flag=True)), 0)
    assert not watch.update(_state(_car(x=None)), 1)
    retired = _state(_car(x=None, retired=True))
    events = watch.update(retired, 2)
    assert [entry["kind"] for entry in events] == ["retired"]
    assert watch.update(retired, 3) is events
    recovered = watch.update(_state(_car(retired=True)), 4)
    assert [entry["kind"] for entry in recovered] == ["yellow_clear", "retired"]


def test_missing_position_cannot_repeat_a_retirement_or_mask_a_new_one():
    watch = EventWatch()
    running = _state(_car())
    retired = _state(_car(retired=True))
    watch.update(running, 0)
    events = watch.update(retired, 1)
    assert [event["kind"] for event in events] == ["retired"]
    # MCI lag suppresses the retirement bit until a fresh position arrives.
    for now in (1.1, 1.2):
        assert watch.update(_state(_car(x=None)), now) is events
    assert watch.update(retired, 2) is events
    assert watch.update(running, 3) is events
    assert [event["kind"] for event in watch.update(retired, 4)] == ["retired", "retired"]


@pytest.mark.parametrize("mode", ["race", "qualifying", "practice"])
def test_same_lap_replay_seek_drops_future_events_and_rebuilds_the_record(mode):
    watch = EventWatch()

    def replay(now, ms, **changes):
        state = _state(_car(**changes), mode=mode)
        state["session"].update(replay=True, replay_ms=ms)
        return watch.update(state, now)

    assert replay(1, 90000) == []
    events = replay(2, 91000, in_pit=True, last_lap_ms=61000, best_lap_ms=61000)
    assert [e["kind"] for e in events] == ["fastest", "pit"]
    assert replay(2.1, 80000) == []
    # No phantom pit exit or faster record from a future part of the replay.
    earlier = replay(3, 81000, last_lap_ms=62000, best_lap_ms=62000)
    assert [(e["kind"], e["at_ms"]) for e in earlier] == [("fastest", 81000)]
    live = _state(_car(), mode=mode)
    live["session"]["replay"] = False
    assert watch.update(live, 3.1) == []


def test_incident_severity_repairs_retirement_and_lost_position():
    watch = EventWatch()
    watch.update(_state(_car()), 0)
    for i, (speed, severity) in enumerate([(2, "light"), (10, "medium"), (24, "strong")], 1):
        contact = _car(events={"incident": "contact", "closing_kmh": speed})
        events = watch.update(_state(contact), i)
        assert events[0]["impact"] == severity and events[0]["closing_kmh"] == speed
        assert watch.update(_state(contact), i + 0.05) is events
    assert [e["kind"] for e in events] == ["contact"] * 3
    assert watch.update(_state(_car(x=None)), 3.1) is events
    assert watch.update(_state(contact), 3.2) is events
    watch.update(_state(_car(events={"incident": "object", "closing_kmh": 31})), 4)
    watch.update(_state(_car(events={"incident": "wall"})), 5)
    watch.update(_state(_car(events={"repair": "repairing", "zones": ["fl"]})), 6)
    watch.update(_state(_car(events={"repair": "repaired", "zones": ["fl"]})), 7)
    events = watch.update(_state(_car(retired=True)), 8)
    assert [e["kind"] for e in events] == [
        "retired",
        "repaired",
        "repairing",
        "wall",
        "object",
        "contact",
        "contact",
        "contact",
    ]
    assert events[1]["zones"] == events[2]["zones"] == ["fl"]
    assert "impact" not in events[3] and "closing_kmh" not in events[3]
    assert events[4]["impact"] == "strong" and events[4]["closing_kmh"] == 31
    assert watch.update(_state(_car(retired=True)), 9) is events


@pytest.mark.parametrize("mode", ["race", "qualifying", "practice"])
def test_fastest_from_completed_laps_only(mode):
    watch = EventWatch()
    watch.update(_state(_car(), _car(2), mode=mode), 0)
    lap = _car(lap=4, last_lap_ms=75_321, best_lap_ms=75_321)
    events = watch.update(_state(lap, _car(2), mode=mode), 1)
    assert events == [
        {"plid": 1, "name": "AI 1", "kind": "fastest", "lap": 3, "value": 75_321},
    ]
    # A tie, followed by the leader leaving, is not a new record.
    other = _car(2, lap=4, last_lap_ms=75_321, best_lap_ms=75_321)
    tied = watch.update(_state(lap, other, mode=mode), 2)
    assert tied[0]["kind"] == "lap" and tied[1:] == events
    assert watch.update(_state(other, mode=mode), 3) is tied
    faster = _car(2, lap=5, last_lap_ms=74_000, best_lap_ms=74_000)
    assert watch.update(_state(faster, mode=mode), 4)[0]["value"] == 74_000


def test_checkpoint_identifies_completed_lap_even_when_position_advanced_first():
    watch = EventWatch()
    watch.update(_state(_car(lap=5)), 0)
    state = _state(_car(lap=5, best_lap_ms=70_001, last_lap_ms=70_001))
    state["rows"][0]["checkpoint"] = [4, 0, 291_300]
    assert watch.update(state, 1)[0]["lap"] == 4


def test_race_leader_requires_two_unambiguous_classifications_before_the_flag():
    watch = EventWatch()
    a, b = _car(), _car(2)
    ahead = _state(a, b)
    behind = _state({**b, "pos": 1}, {**a, "pos": 2})
    watch.update(ahead, 0)
    assert watch.update(_state(a, {**b, "pos": 1}), 1) == []
    events = watch.update(behind, 2)
    assert events == [{"plid": 2, "name": "AI 2", "lap": 3, "kind": "leader"}]
    assert watch.update(behind, 3) is events
    finish = _state({**a, "finished": True, "in_pit": True}, b)
    flag = watch.update(finish, 4)
    assert flag == [
        {"plid": 1, "name": "AI 1", "lap": 3, "kind": "finish", "value": 1},
        *events,
    ]
    assert watch.update(finish, 4.1) is flag
    assert watch.update(_state(a, b, mode="qualifying"), 5) == []
    assert watch.update(_state(b, a, mode="qualifying"), 6) == []


def test_signal_loss_rejoin_and_identity_reuse_do_not_replay_active_notices():
    watch = EventWatch()
    normal = _state(_car())
    changed = _state(_car(penalty=PENALTY_DT))
    watch.update(normal, 0)
    events = watch.update(changed, 1)
    assert watch.update(_state(), 1.1) is events
    assert watch.update(_state(_car(retired=True)), 1.2) is events
    assert watch.update(changed, 10) is events
    new_car = _state(_car(name="Other", in_pit=True))
    assert watch.update(new_car, 11) is events
    assert watch.update(_state(_car(2), _car(retired=True)), 12) is events


@pytest.mark.parametrize(
    ("kwargs", "now", "lap"),
    [({"track": "WE1"}, 2, 3), ({"epoch": 2}, 2, 3), ({}, 0, 3), ({}, 2, 1)],
)
def test_session_reset_clears_the_log_and_baseline(kwargs, now, lap):
    watch = EventWatch()
    watch.update(_state(_car()), 0)
    assert watch.update(_state(_car(in_pit=True)), 1)
    assert watch.update(_state(_car(lap=lap, penalty=PENALTY_DT), **kwargs), now) == []


def test_bounded_history_is_newest_first():
    watch = EventWatch()
    watch.update(_state(_car()), 0)
    for lap in range(4, 54):
        watch.update(_state(_car(lap=lap)), lap - 3)
        events = watch.update(_state(_car(lap=lap, in_pit=True)), lap - 2.9)
    assert [e["kind"] for e in events] == ["pit", "pit_exit"] * 20
    assert [e["lap"] for e in events] == [lap for lap in range(53, 33, -1) for _ in range(2)]


@pytest.mark.parametrize("mode", ["race", "practice", "qualifying"])
def test_pit_lane_is_distinct_from_a_recorded_stop_and_work(mode):
    watch = EventWatch()
    watch.update(_state(_car(pit_stops=1), mode=mode), 0)
    lane = _car(in_pit=True, pit_stops=1)
    events = watch.update(_state(lane, mode=mode), 1)
    assert [e["kind"] for e in events] == ["pit"]
    repair = {"repair": "repairing", "zones": ["rear", "body_minor"]}
    stopped = _state({**lane, "pit_stops": 2, "events": repair}, mode=mode)
    events = watch.update(stopped, 2)
    assert [e["kind"] for e in events] == ["repairing", "stop", "pit"]
    assert events[1]["value"] == 2
    assert watch.update(stopped, 2.1) is events
    stopped["rows"][0]["events"]["zones"].clear()
    assert events[0]["zones"] == ["rear", "body_minor"]
    # Leaving without confirmation of completed repairs is only a lane exit.
    left = _state(_car(pit_stops=2), mode=mode)
    assert [e["kind"] for e in watch.update(left, 3)] == ["pit_exit", "repairing", "stop", "pit"]


def test_flag_transitions_need_reliable_positions_and_independent_notices():
    watch = EventWatch()
    watch.update(_state(_car()), 0)
    flags = _state(_car(blue_flag=True, yellow_flag=True, off_path=True))
    events = watch.update(flags, 1)
    assert {e["kind"] for e in events} == {"blue", "yellow", "off_path"}
    assert watch.update(_state(_car(x=None)), 2) is events
    assert watch.update(flags, 3) is events
    yellow = _state(_car(yellow_flag=True, off_path=True))
    assert watch.update(yellow, 4)[0]["kind"] == "blue_clear"
    cleared = watch.update(_state(_car(off_path=True)), 5)
    assert [e["kind"] for e in cleared[:2]] == ["yellow_clear", "blue_clear"]
    assert cleared[2:] == events
    assert watch.update(_state(_car(off_path=True)), 6) is cleared


def test_initial_position_delay_does_not_invent_an_incident_or_hide_a_penalty():
    watch = EventWatch()
    watch.update(_state(_car(x=None)), 0)
    events = watch.update(_state(_car(x=None, penalty=PENALTY_SG)), 1)
    assert [e["kind"] for e in events] == ["penalty"]
    ready = _state(_car(penalty=PENALTY_SG, events={"incident": "wall"}, blue_flag=True))
    assert watch.update(ready, 2) is events


@pytest.mark.parametrize("mode", ["race", "qualifying", "practice"])
def test_best_lap_and_session_record_each_have_one_line(mode):
    watch = EventWatch()
    leader = _car(last_lap_ms=75_000, best_lap_ms=75_000)

    def timed(lap, last, best):
        return _state(leader, _car(2, lap=lap, last_lap_ms=last, best_lap_ms=best), mode=mode)

    watch.update(timed(3, 83_000, 80_000), 0)
    improved = watch.update(timed(4, 76_001, 76_001), 1)
    assert improved == [{"plid": 2, "name": "AI 2", "lap": 3, "kind": "best", "value": 76_001}]
    assert watch.update(timed(5, 76_001, 76_001), 2) is improved
    slower = watch.update(timed(5, 80_001, 76_001), 2.1)
    # A late timing report alone cannot reliably number the lap.
    assert slower[0]["kind"] == "lap" and slower[0]["value"] == 80_001
    assert slower[0]["lap"] is None
    record = watch.update(timed(6, 74_999, 74_999), 3)
    assert record[0]["kind"] == "fastest" and record[1:] == slower
    assert watch.update(timed(7, 0, 74_999), 4) is record


@pytest.mark.parametrize("position, x", [(0, 1.0), (1, 1.0), (2, None)])
def test_finish_does_not_claim_an_ambiguous_position(position, x):
    watch = EventWatch()
    watch.update(_state(_car(), _car(2)), 0)
    finish = _state(_car(), _car(2, finished=True, pos=position, x=x))
    events = watch.update(finish, 1)
    assert events == [{"plid": 2, "name": "AI 2", "lap": 3, "kind": "finish"}]


@pytest.mark.parametrize("mode", ["practice", "qualifying", "race"])
def test_new_splits_are_reported_once_and_missing_frames_do_not_repeat_them(mode):
    def picture(*times, lap=3, located=True):
        state = _state(_car(lap=lap, x=1 if located else None), mode=mode)
        state["rows"][0]["current_sectors"] = [{"ms": t} for t in times]
        return state

    watch = EventWatch()
    assert watch.update(picture(22_345), 0) == []
    for now in (0.1, 0.2):
        assert watch.update(picture(22_345, 28_016, located=False), now) == []
    events = watch.update(picture(22_345, 28_016), 1)
    assert events == [
        {"plid": 1, "name": "AI 1", "lap": 3, "kind": "split", "sector": 2, "value": 28_016}
    ]
    assert watch.update(picture(located=False), 2) is events
    assert watch.update(picture(), 3) is events
    assert watch.update(picture(22_345, 28_016), 4) is events
    assert watch.update(picture(lap=4), 5) is events
    assert watch.update(picture(22_345, lap=4), 6)[0]["sector"] == 1


def test_dashboard_and_wheel_data_never_enter_the_public_history():
    watch = EventWatch()
    watch.update(_state(_car(view=True)), 0)
    state = _state(_car(view=True, events={"incident": "object"}))
    state["me"].update(warnings=["engine"], tyres=[{"spin": True}], fuel_pct=42)
    assert watch.update(state, 1) == [{"plid": 1, "name": "AI 1", "lap": 3, "kind": "object"}]


def _entry(name, *, entry_id=72, handover=None, epoch=1, **fields):
    """Public Observer picture of one entry, optionally after a driver change."""
    state = _state(_car(name=name, **fields), _car(2), epoch=epoch)
    row = state["rows"][0]
    row["entry_id"] = entry_id
    if handover is not None:
        row["handover"] = handover
    return state


def test_handover_keeps_both_drivers_colours_and_the_reported_lap():
    watch = EventWatch()
    watch.update(_entry("Lee", name_runs=[[1, "Lee"]]), 0)
    change = {"count": 1, "previous": "Lee", "previous_runs": [[1, "Lee"]], "lap": 3}
    after = _entry("Sol", handover=change, name_runs=[[3, "S"], [6, "ol"]], lap=4)
    after["session"]["clock_ms"] = 228_000
    events = watch.update(after, 1)
    assert watch.update(after, 1.1) is events
    after["rows"][0]["name_runs"][0][1] = "X"
    change["previous_runs"][0][0] = 4
    assert events == [
        {
            "kind": "handover",
            "plid": 1,
            "name": "Sol",
            "name_runs": [[3, "S"], [6, "ol"]],
            "previous": "Lee",
            "previous_runs": [[1, "Lee"]],
            "lap": 3,
            "at_ms": 228_000,
        }
    ]


def test_handover_keeps_car_events_and_never_treats_the_new_driver_as_a_new_leader():
    watch = EventWatch()
    watch.update(_entry("A", in_pit=True), 0)
    change = {"count": 1, "previous": "A", "lap": 3}
    after = _entry("B", handover=change, pit_stops=1, penalty=PENALTY_SG, finished=True)
    events = watch.update(after, 1)
    assert [(event["kind"], event.get("value")) for event in events] == [
        ("finish", 1),
        ("penalty", "SG"),
        ("stop", 1),
        ("handover", None),
    ]
    assert all(event["name"] == "B" for event in events)
    assert watch.update(after, 2) is events


def test_repeated_row_does_not_duplicate_a_handover_or_a_stop():
    watch = EventWatch()
    watch.update(_entry("A"), 0)
    change = {"count": 1, "previous": "A", "lap": 3}
    after = _entry("B", handover=change, pit_stops=1)
    after["rows"].append(after["rows"][0].copy())
    events = watch.update(after, 1)
    assert [event["kind"] for event in events] == ["stop", "handover"]
    assert watch.update(after, 2) is events


def test_only_a_new_takeover_count_on_the_same_entry_can_report_a_handover():
    watch = EventWatch()
    prior = {"count": 2, "previous": "A", "lap": 2}
    assert watch.update(_entry("B", handover=prior), 0) == []  # Joined mid-race.
    assert watch.update(_entry("C", handover=prior), 1) == []  # Renamed.
    assert watch.update(_entry("C"), 1.1) == []
    assert watch.update(_entry("C", handover=prior), 1.2) == []
    # A same-name swap is real. Never guess a missing lap or departing name.
    change = {"count": 3, "previous": None, "lap": None}
    events = watch.update(_entry("C", handover=change), 2)
    assert events == [{"kind": "handover", "name": "C", "plid": 1, "previous": None, "lap": None}]
    assert watch.update(_entry("C", handover=prior), 2.1) is events
    assert watch.update(_entry("C", handover=change), 2.2) is events
    # The latest report cannot reconstruct the driver of an unseen stint.
    later = {"count": 5, "previous": "D", "lap": 3}
    new = watch.update(_entry("E", handover=later), 3)
    assert new == [{"kind": "handover", "name": "E", "plid": 1, "previous": "D", "lap": 3}, *events]


def test_reused_plid_or_missing_entry_and_gaps_start_a_fresh_baseline():
    watch = EventWatch()
    watch.update(_entry("A"), 0)
    previous = {"count": 1, "previous": "B", "lap": 3}
    for now, entry_id in enumerate((73, None, 74), 1):
        state = _entry("A", entry_id=entry_id, handover=previous, pit_stops=now)
        assert watch.update(state, now) == []
    later = {"count": 2, "previous": "A", "lap": 3}
    assert watch.update(_entry("C", entry_id=74, handover=later), 9) == []
    assert watch.update(_state(), 9.1) == []
    assert watch.update(_entry("D", entry_id=74, handover={**later, "count": 3}), 9.2) == []


def test_handover_in_the_lead_never_masks_a_later_genuine_position_change():
    watch = EventWatch()
    watch.update(_entry("A"), 0)
    change = {"count": 1, "previous": "A", "lap": 3}
    after = _entry("B", handover=change)
    events = watch.update(after, 1)
    assert [event["kind"] for event in events] == ["handover"]
    after["rows"][0]["pos"] = 2
    after["rows"][1]["pos"] = 1
    overtaken = watch.update(after, 2)
    assert overtaken == [{"kind": "leader", "plid": 2, "name": "AI 2", "lap": 3}, *events]
    after["rows"][0]["pos"] = 1
    after["rows"][1]["pos"] = 2
    assert watch.update(after, 3) == [
        {"kind": "leader", "plid": 1, "name": "B", "lap": 3},
        *overtaken,
    ]


def test_rewind_then_restart_clear_the_handover_and_its_counter():
    watch = EventWatch()

    def replay(now, ms, swapped=False, epoch=1):
        change = {"count": 1, "previous": "A", "lap": 3} if swapped else None
        state = _entry("B" if swapped else "A", handover=change, epoch=epoch)
        state["session"].update(replay=True, replay_ms=ms)
        return watch.update(state, now)

    assert replay(1, 21_000) == []
    first = replay(2, 22_000, True)
    assert len(first) == 1 and first[0]["kind"] == "handover"
    assert replay(3, 21_000) == []
    assert replay(4, 22_000, True) == first
    assert replay(5, 23_000, True, epoch=2) == []
