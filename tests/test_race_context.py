"""RaceContext keeps a consistent picture of the session (ERR-30).

Each test feeds the context the packets LFS sends in one situation and
checks what a consumer would read afterwards.
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from lfs_telemetry.telemetry import build_lap_records
from lfs_telemetry.telemetry.live_publisher import build_snapshot, race_laps_to_go
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    CCI_FIRST,
    CCI_LAG,
    CCI_LAST,
    CCI_OOB,
    CCI_RETIRED,
    FLG_BLUE,
    HLVC_GROUND,
    HLVC_WALL,
    ISS_PAUSED,
    PENALTY_DT,
    PENALTY_NONE,
    PENALTY_SG,
    PITLANE_DT,
    PITLANE_ENTER,
    PITLANE_EXIT,
    PITLANE_NO_PURPOSE,
    PITLANE_SG,
    PSE_BODY_MAJOR,
    PSE_BODY_MINOR,
    PSE_FR_DAM,
    PSE_FR_WHL,
    PSE_LE_FR_DAM,
    PSE_LE_RE_DAM,
    PSE_RE_DAM,
    PSE_REFUEL,
    PSE_RI_FR_DAM,
    PSE_RI_RE_DAM,
    PSE_RI_RE_WHL,
    PTYPE_AI,
    PTYPE_REMOTE,
    SMALL_VTA,
    TINY_CLR,
    TINY_MPE,
    TINY_NONE,
    TINY_REN,
    TINY_VTC,
    VOTE_RESTART,
    CarContact,
    CompCar,
    InSimCameraChange,
    InSimCarContact,
    InSimCarStateChanged,
    InSimConnectionLeft,
    InSimConnPlayerRename,
    InSimFinish,
    InSimFlag,
    InSimHotLapValid,
    InSimInterfaceMode,
    InSimLap,
    InSimMCI,
    InSimNewConnection,
    InSimNewPlayer,
    InSimObjectHit,
    InSimPenalty,
    InSimPit,
    InSimPitLane,
    InSimPitStopFinish,
    InSimPlayerLeaves,
    InSimPlayerTelepit,
    InSimRaceStart,
    InSimResult,
    InSimSelectedCar,
    InSimSplit,
    InSimState,
    InSimTakeOverCar,
    InSimTiny,
    InSimVersion,
    InSimVoteAction,
)


def npl(plid: int, *, ucid: int = 0, ptype: int = 0, name: str = "Driver", **overrides):
    values = {
        "player_id": plid,
        "connection_id": ucid,
        "player_type": ptype,
        "flags": 0,
        "player_name": name,
        "plate": "PLATE",
        "car_name": "XFG",
        "skin_name": "",
        "tyres": (2, 2, 2, 2),
        "handicap_mass_kg": 0,
        "handicap_t_res": 0,
        "model": 0,
        "passengers": 0,
        "rear_wheel_adjust": 0,
        "front_wheel_adjust": 0,
        "set_flags": 0,
        "num_in_race": 1,
        "config": 0,
        "fuel_pct": 50,
        "req_i": 0,
    }
    values.update(overrides)
    return InSimNewPlayer(**values)


def lap(
    plid: int, ms: int = 90_000, *, fuel200: int = 100, done: int = 1, stops: int = 0
) -> InSimLap:
    return InSimLap(
        player_id=plid,
        laps_done=done,
        lap_time_ms=ms,
        elapsed_time_ms=ms,
        flags=0,
        penalty=0,
        num_stops=stops,
        fuel200=fuel200,
    )


def split(plid: int, index: int, ms: int) -> InSimSplit:
    return InSimSplit(
        player_id=plid,
        split_time_ms=ms,
        elapsed_time_ms=ms,
        split=index,
        penalty=0,
        num_stops=0,
        fuel200=100,
    )


def rst(*, req_i: int = 0, timing: int = 0x40 | 2, flags: int = 64 | 128) -> InSimRaceStart:
    return InSimRaceStart(
        req_i=req_i,
        race_laps=5,
        qual_minutes=0,
        num_players=2,
        timing=timing,
        track="BL1",
        weather=1,
        wind=0,
        flags=flags,
        num_nodes=402,
        finish_node=364,
        split1_node=120,
        split2_node=250,
        split3_node=65535,
    )


def sta(*, view_plid: int = 0) -> InSimState:
    return InSimState(
        replay_speed=1.0,
        flags=1,
        in_game_cam=3,
        view_plid=view_plid,
        num_players=1,
        num_connections=1,
        num_finished=0,
        race_in_progress=1,
        qual_minutes=0,
        race_laps=5,
        track="BL1",
        weather=1,
        wind=0,
    )


def car(plid: int) -> CompCar:
    return CompCar(
        node=10,
        lap=1,
        player_id=plid,
        position=1,
        info=0,
        x_m=float(plid),
        y_m=0.0,
        z_m=0.0,
        speed_ms=30.0,
        direction_rad=0.0,
        heading_rad=0.0,
        ang_vel_rads=0.0,
    )


def pit(plid: int, *, fuel_add: int | None = 20) -> InSimPit:
    return InSimPit(
        player_id=plid,
        laps_done=1,
        flags=0,
        fuel_add=fuel_add,
        penalty=0,
        num_stops=1,
        tyres=(255, 255, 255, 255),
        work=2,
    )


def object_hit(plid: int) -> InSimObjectHit:
    return InSimObjectHit(
        player_id=plid,
        closing_speed_ms=5.0,
        time_ms=1000,
        contact_direction_rad=0.0,
        contact_heading_rad=0.0,
        contact_speed_ms=20,
        contact_x_m=0.0,
        contact_y_m=0.0,
        map_x_m=0.0,
        map_y_m=0.0,
        map_z_m=0.0,
        object_index=1,
        flags=1,
    )


def feed(ctx: RaceContext, *packets: object) -> RaceContext:
    for packet in packets:
        ctx.update(packet)
    return ctx


# ---------------------------------------------------------------------------
# Players come and go
# ---------------------------------------------------------------------------


def test_a_player_who_leaves_is_no_longer_a_player():
    ctx = feed(
        RaceContext(), npl(1), npl(2, ucid=5, ptype=PTYPE_REMOTE), InSimMCI(cars=[car(1), car(2)])
    )
    assert ctx.snapshot()["num_players"] == 2

    feed(
        ctx,
        InSimPitLane(player_id=2, fact=PITLANE_ENTER),
        InSimPenalty(player_id=2, old_penalty=0, new_penalty=1, reason=4),
        InSimCameraChange(player_id=2, camera=4),
        InSimPlayerLeaves(player_id=2),
    )

    assert set(ctx.players) == {1}
    assert ctx.snapshot()["num_players"] == 1
    assert 2 not in ctx.pit_lane
    assert 2 not in ctx.penalties
    assert 2 not in ctx.camera
    assert ctx.last_mci is not None
    assert [c.player_id for c in ctx.last_mci.cars] == [1]


def test_the_view_is_cleared_when_the_viewed_player_leaves():
    ctx = feed(RaceContext(), npl(1), sta(view_plid=1))
    assert ctx.view_player_id == 1

    feed(ctx, InSimPlayerLeaves(player_id=1))
    assert ctx.view_player_id is None
    assert ctx.players == {}

    # With nobody left, an IS_STA that names no car keeps it cleared ...
    feed(ctx, sta(view_plid=0))
    assert ctx.view_player_id is None
    # ... and rejoining makes the new car the viewed one again.
    feed(ctx, npl(3))
    assert ctx.view_player_id == 3


@pytest.mark.parametrize("ptype", [PTYPE_AI, PTYPE_REMOTE, PTYPE_AI | PTYPE_REMOTE])
def test_only_the_local_driver_is_taken_for_the_viewed_car(ptype):
    """An AI on the grid or another guest's car is not the car being driven."""
    ctx = feed(RaceContext(), npl(4, ptype=ptype))
    assert ctx.view_player_id is None
    # A local human whose connection is not UCID 0 (a guest on a host) is.
    feed(ctx, npl(9, ucid=7))
    assert ctx.view_player_id == 9


def test_a_join_request_is_not_a_player():
    # "NumP: number in race - ZERO if this is a join request".
    ctx = feed(RaceContext(), npl(0, num_in_race=0))
    assert ctx.players == {}
    assert ctx.view_player_id is None


def test_a_reused_plid_does_not_inherit_the_previous_driver():
    ctx = feed(
        RaceContext(),
        npl(7, name="First"),
        split(7, 1, 30_000),
        lap(7, 91_000),
        lap(7, 90_000),
        pit(7),
        object_hit(7),
        InSimPenalty(player_id=7, old_penalty=0, new_penalty=1, reason=4),
        InSimPlayerLeaves(player_id=7),
    )
    # Leaving does not erase what the driver did ...
    assert ctx.lap_times_ms[7] == [91_000, 90_000]
    assert len(ctx.pit_stops) == 1

    # ... but the next driver to get PLID 7 starts from nothing.
    feed(ctx, npl(7, ucid=3, ptype=PTYPE_REMOTE, name="Second"))
    for table in (ctx.lap_count, ctx.lap_times_ms, ctx.last_lap_ms, ctx.split_times_ms):
        assert 7 not in table
    assert 7 not in ctx.race_laps_done
    assert 7 not in ctx.last_split_ms
    assert 7 not in ctx.lap_fuel_pct
    assert list(ctx.pit_stops) == []
    assert list(ctx.obh_events) == []
    assert list(ctx.penalty_events) == []
    assert ctx.players[7].player_name == "Second"


def test_listing_the_players_again_keeps_their_laps():
    """The client asks for the player list every 5 s: that must not wipe anything."""
    ctx = feed(RaceContext(), npl(7), lap(7, 91_000))
    feed(ctx, npl(7, req_i=1), npl(7, req_i=1))
    assert ctx.lap_times_ms[7] == [91_000]
    assert ctx.lap_count[7] == 1


@pytest.mark.parametrize("fact", [PITLANE_ENTER, PITLANE_DT, PITLANE_NO_PURPOSE, PITLANE_SG])
def test_observer_marks_the_pit_lane_until_exit_even_without_a_stop(fact):
    ctx = feed(RaceContext(), npl(1), InSimMCI(cars=[car(1)]))

    def row():
        return observer_state(build_snapshot(ctx, armed=True, samples_count=0))["rows"][0]

    assert not row()["pit"]
    feed(ctx, InSimPitLane(player_id=1, fact=fact))
    assert row()["pit"]
    if fact == PITLANE_ENTER:
        feed(ctx, pit(1), InSimPitStopFinish(player_id=1, stop_time_ms=5200))
        assert row()["pit"] and row()["stops"] == 1
    feed(ctx, InSimPitLane(player_id=1, fact=PITLANE_EXIT))
    assert not row()["pit"]


@pytest.mark.parametrize("mode", [0, 1, 2])
def test_observer_pace_uses_official_crossings_even_before_a_driver_is_selected(mode):
    ctx = feed(RaceContext(connected=True, race_in_progress=mode), npl(7, ptype=PTYPE_REMOTE))

    def pace(shown_lap):
        rival = car(7)
        rival.lap = shown_lap
        feed(ctx, InSimMCI(cars=[rival]))
        snap = build_snapshot(ctx, armed=True, samples_count=0)
        return observer_state(snap)["rows"][0]["pace_3_ms"]

    # First crossing sets a baseline. Equal lap times may be genuine,
    # but a repeated packet and a player-list refresh add no new lap.
    feed(ctx, lap(7, 150_000, done=5), lap(7, 74_000, done=6), lap(7, 74_000, done=7))
    feed(ctx, lap(7, 74_000, done=7), npl(7, ptype=PTYPE_REMOTE, req_i=1))
    assert pace(8) is None
    feed(ctx, lap(7, 71_001, done=8))
    assert pace(9) == 73_000
    if mode == 1:
        assert pace(8) is None
        assert pace(10) is None
    feed(ctx, lap(7, 71_001, done=9))
    assert pace(10) == 72_001


@pytest.mark.parametrize(
    "interruption",
    [
        (InSimPitLane(7, PITLANE_DT), lap(7, done=5), InSimPitLane(7, PITLANE_EXIT)),
        (pit(7), InSimPitStopFinish(7, 4300)),
        (pit(7), InSimPitLane(7, PITLANE_EXIT)),  # Finish packet lost.
        (InSimPitStopFinish(7, 4300),),
        (InSimPlayerTelepit(7), lap(7, done=5), npl(7)),
        (InSimTakeOverCar(7, 0, 1),),
        (InSimPlayerLeaves(7), npl(7)),
        (rst(),),
    ],
)
def test_no_pace_across_a_pit_visit_driver_change_or_restart(interruption):
    ctx = feed(RaceContext(), npl(7), *(lap(7, done=i) for i in range(1, 5)))
    assert ctx.three_lap_pace_ms(7) == 90_000
    feed(ctx, *interruption)
    assert ctx.three_lap_pace_ms(7) is None
    feed(ctx, lap(7, 180_000, done=6), lap(7, 80_000, done=7), lap(7, 81_000, done=8))
    assert ctx.three_lap_pace_ms(7) is None
    feed(ctx, lap(7, 82_000, done=9))
    assert ctx.three_lap_pace_ms(7) == 81_000


@pytest.mark.parametrize(
    ("interruption", "kept"),
    [
        ((InSimPitLane(7, PITLANE_DT), lap(7, done=5), InSimPitLane(7, PITLANE_EXIT)), True),
        ((pit(7), InSimPitStopFinish(7, 4300)), True),
        ((InSimTakeOverCar(7, 0, 1),), True),  # The same car goes on, with another driver.
        ((InSimPlayerLeaves(7), npl(7)), False),
        ((rst(),), False),
    ],
)
def test_the_laps_before_a_stop_are_kept_with_their_numbers(interruption, kept):
    ctx = feed(RaceContext(), npl(7), *(lap(7, 90_000 + i, done=i) for i in range(1, 5)))
    # The first one that is seen may have begun anywhere.
    before = [(2, 90_002), (3, 90_003), (4, 90_004)]
    assert ctx.recent_laps(7) == before
    feed(ctx, *interruption)
    assert ctx.recent_laps(7) == (before if kept else [])
    # The lap into the pits and the one out of them are missing.
    feed(ctx, lap(7, 180_000, done=6), lap(7, 80_000, done=7), lap(7, 81_000, done=8))
    assert ctx.recent_laps(7) == [*(before if kept else []), (7, 80_000), (8, 81_000)]


def test_a_car_that_starts_again_from_the_garage_begins_another_set_of_laps():
    ctx = feed(RaceContext(), npl(7), *(lap(7, done=i) for i in range(1, 9)))
    feed(ctx, InSimPlayerTelepit(7), npl(7), lap(7, done=1), lap(7, 80_000, done=2))
    assert ctx.recent_laps(7) == [(2, 80_000)]
    assert ctx.recent_laps(9) == []


def test_only_the_last_ten_whole_laps_of_a_car_are_kept():
    ctx = feed(RaceContext(), npl(7), *(lap(7, done=i) for i in range(1, 30)))
    assert [number for number, _ms in ctx.recent_laps(7)] == list(range(20, 30))


def test_one_hour_lap_resets_pace_but_one_hour_on_the_race_clock_is_valid():
    ctx = RaceContext(race_in_progress=1)
    feed(ctx, *(lap(7, done=i) for i in range(1, 5)))
    assert ctx.three_lap_pace_ms(7) == 90_000
    feed(ctx, replace(lap(7, 3_600_000, done=5), elapsed_time_ms=3_330_000))
    assert ctx.three_lap_pace_ms(7) is None
    for i in range(6, 9):
        feed(ctx, replace(lap(7, done=i), elapsed_time_ms=3_330_000 + (i - 5) * 90_000))
    assert ctx.three_lap_pace_ms(7) == 90_000
    assert ctx.last_checkpoint(7) == [8, 0, 3_600_000]


@pytest.mark.parametrize(
    "packet", [lap(7, 0, done=5), lap(7, done=5, stops=1), lap(7, done=6), lap(7, done=2)]
)
def test_missing_lap_or_changed_stop_count_only_breaks_one_drivers_pace(packet):
    ctx = RaceContext()
    for plid in (7, 9):
        feed(ctx, *(lap(plid, done=i) for i in range(1, 5)))
    feed(ctx, packet)
    assert ctx.three_lap_pace_ms(7) is None
    assert ctx.three_lap_pace_ms(9) == 90_000
    ctx.reset_session()
    assert ctx.three_lap_pace_ms(9) is None


@pytest.mark.parametrize("packet", [lap(1), split(1, 1, 18_000), pit(1)])
def test_current_penalty_is_synchronised_without_creating_an_event(packet):
    ctx = feed(RaceContext(), sta(), rst(), npl(1), npl(2))
    feed(ctx, replace(packet, penalty=PENALTY_DT))
    assert ctx.penalties == {1: PENALTY_DT}
    assert not ctx.penalty_events
    change = InSimPenalty(1, PENALTY_DT, PENALTY_SG, 4)
    feed(ctx, change)
    assert ctx.penalties[1] == PENALTY_SG
    feed(ctx, replace(packet, penalty=PENALTY_NONE))
    assert ctx.penalties[1] == PENALTY_NONE
    assert list(ctx.penalty_events) == [change]
    feed(ctx, replace(packet, penalty=PENALTY_DT), InSimPlayerLeaves(1), npl(1))
    assert 1 not in ctx.penalties
    feed(ctx, replace(packet, penalty=PENALTY_SG), rst())
    assert not ctx.penalties


def test_a_late_split_in_the_garage_does_not_change_the_current_penalty():
    ctx = feed(RaceContext(), npl(1), InSimPenalty(1, PENALTY_NONE, PENALTY_DT, 4))
    feed(ctx, InSimPlayerTelepit(1), split(1, 1, 19_000))
    assert ctx.penalties == {1: PENALTY_DT}
    assert len(ctx.penalty_events) == 1


def test_observer_checkpoint_keeps_the_official_clock_and_the_lap_it_belongs_to():
    ctx = feed(RaceContext(connected=True), sta(), rst(), npl(1), InSimMCI([car(1)]))

    def point():
        snap = build_snapshot(ctx, armed=True, samples_count=0)
        return observer_state(snap)["rows"][0]["checkpoint"]

    assert point() is None
    feed(ctx, split(1, 1, 20_000))
    assert point() == [1, 1, 20_000]
    feed(ctx, split(1, 2, 50_000), lap(1))
    assert point() == [1, 0, 90_000]  # IS_LAP before position update
    feed(ctx, InSimMCI([replace(car(1), lap=2)]))
    assert point() == [1, 0, 90_000]
    feed(ctx, replace(split(1, 1, 19_500), elapsed_time_ms=109_500))
    assert point() == [2, 1, 109_500]
    feed(ctx, InSimMCI([replace(car(1), lap=2, info=CCI_LAG)]))
    assert point() is None
    feed(ctx, InSimPitLane(1, PITLANE_ENTER), InSimMCI([replace(car(1), lap=2)]))
    assert point() is None
    feed(ctx, InSimPitLane(1, PITLANE_EXIT))
    assert point() is None
    feed(ctx, replace(lap(1, done=2), elapsed_time_ms=180_100))
    assert point() == [2, 0, 180_100]


def test_checkpoint_gap_uses_race_clocks_at_the_latest_shared_point():
    ctx = feed(RaceContext(), sta(), rst(), npl(1), npl(2))
    # A connection in the middle of lap 6 has no IS_LAP history yet.
    feed(ctx, InSimMCI([replace(car(i), lap=6) for i in (1, 2)]))
    first = replace(split(1, 1, 20_000), elapsed_time_ms=470_000)
    second = replace(split(2, 1, 19_500), elapsed_time_ms=471_250)
    feed(ctx, first, second)
    assert ctx.checkpoint_gap_ms(1, 2, 6) == 1250
    assert ctx.checkpoint_gap_ms(1, 2, 1) is None
    assert ctx.checkpoint_gap_ms(2, 1, 6) is None
    assert ctx.checkpoint_gap_ms(1, 1, 6) is None
    feed(ctx, replace(split(1, 2, 50_000), elapsed_time_ms=500_000))
    assert ctx.checkpoint_gap_ms(1, 2, 6) == 1250
    feed(ctx, replace(split(2, 2, 49_000), elapsed_time_ms=500_750))
    assert ctx.checkpoint_gap_ms(1, 2, 6) == 750

    feed(ctx, replace(lap(1, done=6), elapsed_time_ms=540_000))
    assert ctx.checkpoint_gap_ms(1, 2, 6) is None
    assert ctx.checkpoint_gap_ms(1, 2, 7) is None
    feed(ctx, replace(lap(2, done=6), elapsed_time_ms=540_400))
    assert ctx.checkpoint_gap_ms(1, 2, 7) == 400
    assert ctx.checkpoint_gap_ms(1, 2, 6) is None
    # The positions still refer to the outgoing lap. A delayed split
    # must not bring that lap back or remove the new timing at the line.
    feed(ctx, first, second)
    assert ctx.checkpoint_gap_ms(1, 2, 7) == 400
    assert ctx.checkpoint_gap_ms(1, 2, 6) is None


def test_checkpoint_gap_requires_a_known_lap_and_positive_clocks():
    ctx = feed(RaceContext(), sta(), rst(), split(1, 1, 10_000), split(2, 1, 11_000))
    assert ctx.checkpoint_gap_ms(1, 2, 1) is None
    feed(ctx, lap(1, done=1), lap(2, 91_000, done=1))
    assert ctx.checkpoint_gap_ms(1, 2, 2) == 1000
    # The last lap packet gives the lap number even without a position.
    feed(ctx, replace(split(1, 1, 10_000), elapsed_time_ms=100_000))
    feed(ctx, replace(split(2, 1, 9_000), elapsed_time_ms=0))
    assert ctx.checkpoint_gap_ms(1, 2, 2) == 1000
    feed(ctx, replace(split(2, 1, 9_000), elapsed_time_ms=100_000))
    assert ctx.checkpoint_gap_ms(1, 2, 2) == 0
    feed(ctx, replace(lap(1, done=2), elapsed_time_ms=0), lap(2, done=2))
    assert ctx.checkpoint_gap_ms(1, 2, 3) is None


def test_splits_cannot_infer_a_lap_from_a_delayed_or_missing_position(monkeypatch):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    cars = [car(1), replace(car(2), info=CCI_LAG), replace(car(3), lap=0), car(4)]
    ctx = feed(RaceContext(), sta(), rst(), InSimMCI(cars))
    for plid in (1, 2, 3):
        feed(ctx, split(plid, 1, 20_000 + plid))
    now += 3.0
    feed(ctx, split(4, 1, 20_004))
    assert all(ctx.checkpoint_gap_ms(1, other, 1) is None for other in (2, 3, 4))


def test_checkpoint_gap_excludes_a_split_beyond_the_tracks_last_checkpoint():
    ctx = feed(RaceContext(), sta(), rst(timing=0x41), InSimMCI([car(1), car(2)]))
    feed(ctx, split(1, 1, 20_000), split(2, 1, 21_000))
    feed(ctx, split(1, 2, 40_000), split(2, 2, 42_000))
    assert ctx.checkpoint_gap_ms(1, 2, 1) == 1000


@pytest.mark.parametrize(
    "interruption",
    [
        (InSimPitLane(1, PITLANE_ENTER), lap(1), InSimPitLane(1, PITLANE_EXIT)),
        (pit(1),),
        (InSimPitStopFinish(1, 4000),),
        (InSimPlayerTelepit(1), lap(1), npl(1)),
        (InSimTakeOverCar(1, 0, 1),),
        (InSimPlayerLeaves(1), npl(1)),
        (rst(),),
        (replace(sta(), track="AS1"), sta()),
        (replace(sta(), race_in_progress=2), sta()),
        (InSimTiny(req_i=0, sub_t=TINY_REN),),
        (InSimTiny(req_i=0, sub_t=TINY_CLR),),
        (InSimTiny(req_i=0, sub_t=TINY_MPE),),
    ],
)
def test_checkpoint_gap_does_not_survive_an_interruption(interruption):
    ctx = feed(RaceContext(), sta(), rst(), npl(1), npl(2), lap(1), lap(2, 91_000))
    feed(ctx, rst(req_i=1), npl(1, req_i=1))
    assert ctx.checkpoint_gap_ms(1, 2, 2) == 1000
    feed(ctx, *interruption)
    assert ctx.checkpoint_gap_ms(1, 2, 2) is None


def test_checkpoint_gap_drops_on_disconnect_even_when_history_remains():
    ctx = feed(RaceContext(connected=True), sta(), rst(), lap(1), lap(2, 91_000))
    assert ctx.checkpoint_gap_ms(1, 2, 2) == 1000
    ctx.mark_disconnected()
    assert ctx.checkpoint_gap_ms(1, 2, 2) is None
    assert ctx.last_lap_ms[2] == 91_000


@pytest.mark.parametrize("mode", [0, 1, 2])
def test_driver_events_follow_both_contact_participants_and_expire_per_driver(monkeypatch, mode):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    a, b = (CarContact.parse(bytes([plid]) + bytes(15), 0) for plid in (1, 2))
    contact = InSimCarContact(2.0, 1_000, a, b)
    ctx = feed(RaceContext(race_in_progress=mode), npl(1), npl(2), npl(3), contact)
    expected = {"incident": "contact", "closing_kmh": 7.2}
    assert ctx.driver_events(1) == ctx.driver_events(2) == expected
    assert ctx.driver_events(3) == {}
    now += 1
    wall = InSimHotLapValid(3, HLVC_WALL, 2_000, 30, 0.0, 0.0, 1.0, 2.0)
    feed(ctx, object_hit(2), wall, replace(wall, player_id=1, hlvc=HLVC_GROUND))
    assert ctx.driver_events(2) == {"incident": "object", "closing_kmh": 18.0}
    assert ctx.driver_events(3) == {"incident": "wall"}
    now += 4
    assert ctx.driver_events(1) == {}
    assert ctx.driver_events(2) == {"incident": "object", "closing_kmh": 18.0}
    now += 1
    assert ctx.driver_events(2) == ctx.driver_events(3) == {}
    assert list(ctx.car_contacts) == [contact] and len(ctx.hlv_events) == 2


def test_minor_contacts_and_wall_reports_cannot_hide_or_extend_a_faster_hit(monkeypatch):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    a, b = (CarContact.parse(bytes([plid]) + bytes(15), 0) for plid in (1, 2))
    ctx = feed(RaceContext(), InSimCarContact(8.7, 1_000, a, b))
    wall = InSimHotLapValid(1, HLVC_WALL, 1_010, 50, 0.0, 0.0, 1.0, 2.0)
    for instant in (100.1, 101.0, 102.0, 103.0, 104.9):
        now = instant
        feed(ctx, replace(object_hit(1), closing_speed_ms=0.5), wall)
        assert ctx.driver_events(1) == {"incident": "contact", "closing_kmh": 31.3}
    now = 105.0
    assert ctx.driver_events(1) == {"incident": "object", "closing_kmh": 1.8}
    assert ctx.driver_events(2) == {}
    now = 109.9
    assert ctx.driver_events(1) == {}


def test_later_incidents_keep_their_own_speed_and_expiry(monkeypatch):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    ctx = feed(RaceContext(), object_hit(1))
    now = 101.0
    feed(ctx, replace(object_hit(1), closing_speed_ms=0.0))
    now = 102.0
    feed(ctx, InSimHotLapValid(1, HLVC_WALL, 3_000, 55, 0.0, 0.0, 1.0, 2.0))
    now = 105.0
    assert ctx.driver_events(1) == {"incident": "object", "closing_kmh": 0.0}
    now = 106.0
    assert ctx.driver_events(1) == {"incident": "wall"}
    now = 107.0
    assert ctx.driver_events(1) == {}


@pytest.mark.parametrize("speed", [None, True, "bad", -1.0, 409.6, float("nan"), float("inf")])
def test_unusable_closing_speed_leaves_the_incident_unrated(speed):
    ctx = feed(RaceContext(), replace(object_hit(1), closing_speed_ms=speed))
    assert ctx.driver_events(1) == {"incident": "object"}


def test_only_reported_repair_work_lights_the_zones_until_a_confirmed_finish(monkeypatch):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    work = (
        PSE_FR_DAM
        | PSE_RE_DAM
        | PSE_LE_FR_DAM
        | PSE_RI_FR_DAM
        | PSE_LE_RE_DAM
        | PSE_RI_RE_DAM
        | PSE_BODY_MINOR
        | PSE_BODY_MAJOR
    )
    zones = ["front", "rear", "fl", "fr", "rl", "rr", "body_major"]
    ctx = feed(RaceContext(), npl(1), InSimPitLane(1, PITLANE_ENTER), replace(pit(1), work=work))
    assert ctx.driver_events(1) == {"repair": "repairing", "zones": zones}
    ctx.driver_events(1)["zones"].clear()
    now += 20
    feed(ctx, InSimPitStopFinish(1, 20_000), InSimPitLane(1, PITLANE_EXIT))
    assert ctx.driver_events(1) == {"repair": "repaired", "zones": zones}
    now += 5.9
    assert ctx.driver_events(1)["repair"] == "repaired"
    now += 0.1
    assert ctx.driver_events(1) == {}
    assert ctx.pit_stops[0].stop_time_ms == 20_000


def test_wheels_fuel_and_unmatched_stop_finish_are_not_repairs():
    ctx = feed(RaceContext(), npl(1), InSimPitStopFinish(1, 4_000))
    assert ctx.driver_events(1) == {}
    feed(ctx, replace(pit(1), work=PSE_FR_WHL | PSE_RI_RE_WHL | PSE_REFUEL))
    assert ctx.driver_events(1) == {}
    feed(ctx, InSimPitStopFinish(1, 10_000))
    assert ctx.driver_events(1) == {}
    feed(ctx, replace(pit(1), work=PSE_FR_WHL | PSE_RI_RE_DAM | PSE_BODY_MINOR))
    assert ctx.driver_events(1) == {"repair": "repairing", "zones": ["rr", "body_minor"]}
    feed(ctx, InSimPitLane(1, PITLANE_EXIT), InSimPitStopFinish(1, 5_000))
    assert ctx.driver_events(1) == {}


@pytest.mark.parametrize("crossing", [split(1, 1, 20_000), lap(1, done=2)])
def test_new_timing_cancels_an_unconfirmed_repair_without_claiming_success(crossing):
    ctx = feed(RaceContext(), npl(1), replace(pit(1), work=PSE_FR_DAM))
    assert ctx.driver_events(1)["repair"] == "repairing"
    feed(ctx, crossing)
    assert ctx.driver_events(1) == {}
    feed(ctx, InSimPitStopFinish(1, 5_000))
    assert ctx.driver_events(1) == {}


@pytest.mark.parametrize(
    "interruption",
    [
        (InSimPlayerTelepit(1), object_hit(1), npl(1)),
        (InSimPlayerLeaves(1), npl(1, name="Next")),
        (npl(1, ucid=2, req_i=1),),
        (rst(),),
        (replace(sta(), track="AS1"),),
        (replace(sta(), race_in_progress=2),),
        (InSimTiny(req_i=0, sub_t=TINY_REN),),
        (InSimTiny(req_i=0, sub_t=TINY_CLR),),
        (InSimTiny(req_i=0, sub_t=TINY_MPE),),
    ],
)
def test_driver_events_never_transfer_to_a_new_driver_or_session(interruption):
    ctx = feed(RaceContext(), sta(), rst(), npl(1), object_hit(1), replace(pit(1), work=PSE_FR_DAM))
    feed(ctx, rst(req_i=1), npl(1, req_i=1))
    assert ctx.driver_events(1) == {
        "incident": "object",
        "closing_kmh": 18.0,
        "repair": "repairing",
        "zones": ["front"],
    }
    feed(ctx, *interruption, InSimPitStopFinish(1, 5_000))
    assert ctx.driver_events(1) == {}


def test_handover_drops_the_old_drivers_incident_but_keeps_repairs_on_the_same_car():
    ctx = feed(RaceContext(), sta(), rst(), npl(1), object_hit(1), replace(pit(1), work=PSE_FR_DAM))
    feed(ctx, InSimTakeOverCar(1, 0, 2), npl(1, ucid=2, req_i=1, ptype=PTYPE_REMOTE))
    assert ctx.driver_events(1) == {"repair": "repairing", "zones": ["front"]}
    feed(ctx, InSimPitStopFinish(1, 5_000))
    assert ctx.driver_events(1) == {"repair": "repaired", "zones": ["front"]}
    assert len(ctx.pit_stops) == 1 and ctx.pit_stops[0].completed


def test_driver_events_clear_on_disconnect_and_reconnection():
    ctx = feed(RaceContext(connected=True), npl(1), object_hit(1), replace(pit(1), work=PSE_RE_DAM))
    ctx.mark_disconnected()
    assert ctx.driver_events(1) == {}
    ctx.reset_session()
    assert ctx.driver_events(1) == {}


def test_telepit_and_return():
    ctx = feed(RaceContext(), npl(1), InSimMCI(cars=[car(1)]), InSimPlayerTelepit(player_id=1))
    assert ctx.tele_pits == {1}
    assert 1 in ctx.players  # "player pit (keeps slot in race)"
    assert ctx.last_mci is not None and ctx.last_mci.cars == []  # not on the track

    # A reply to TINY_NPL only lists the player. A late position must not
    # put the car back on the map or suppress other cars in the packet.
    feed(ctx, npl(1, req_i=1), InSimMCI(cars=[car(1), car(2)]))
    assert ctx.tele_pits == {1}
    assert ctx.last_mci is not None and ctx.last_mci.cars == [car(2)]
    feed(ctx, npl(1))  # "if PLID already exists, then leaving pits"
    assert ctx.tele_pits == set()
    assert ctx.last_mci.cars == [car(2)]  # wait for the first fresh position
    feed(ctx, InSimMCI(cars=[car(1), car(2)]))
    assert {c.player_id for c in ctx.last_mci.cars} == {1, 2}


@pytest.mark.parametrize("leave", [InSimPlayerTelepit(1), InSimPlayerLeaves(1)])
def test_late_alerts_do_not_follow_a_driver_back_onto_the_track(leave):
    flag = InSimFlag(1, 1, FLG_BLUE, 2)
    entry = InSimPitLane(1, PITLANE_ENTER)
    ctx = feed(RaceContext(), sta(view_plid=1), npl(1), flag, entry, leave)
    assert 1 not in ctx.flag_state and 1 not in ctx.pit_lane
    feed(ctx, flag, entry, npl(1), sta(view_plid=1), InSimMCI([car(1)]))
    snap = build_snapshot(ctx, armed=True, samples_count=1)
    assert not snap["traffic"]["blue_flag"]
    assert not snap["standings"][0]["in_pit"]
    feed(ctx, flag, entry)
    assert FLG_BLUE in ctx.flag_state[1] and ctx.pit_lane[1] == PITLANE_ENTER


def test_telepit_clears_one_pit_visit_and_keeps_stop_history():
    ctx = feed(
        RaceContext(),
        npl(1),
        npl(2),
        InSimPitLane(player_id=1, fact=PITLANE_ENTER),
        InSimPitLane(player_id=2, fact=PITLANE_ENTER),
        pit(1),
        pit(2),
        InSimPlayerTelepit(player_id=1),
    )
    assert ctx.pit_lane == {2: PITLANE_ENTER}
    assert set(ctx._pending_pits) == {2}
    assert [stop.player_id for stop in ctx.pit_stops] == [1, 2]


def test_telepit_discards_splits_from_the_abandoned_lap_only():
    ctx = feed(
        RaceContext(),
        sta(view_plid=1),
        rst(),
        npl(1),
        npl(2),
        split(1, 1, 17_000),
        split(2, 1, 18_000),
        InSimPlayerTelepit(1),
    )
    assert not ctx.current_lap_splits(1)
    feed(ctx, split(1, 1, 17_000), npl(1), split(1, 2, 40_500), lap(1, 60_000))
    assert ctx.current_lap_splits(2) == {1: 18_000}
    assert ctx.split_times_ms[1][-1] == {2: 40_500}
    viewed = car(1)
    viewed.lap = 2
    ctx.update(InSimMCI([viewed]))
    assert build_snapshot(ctx, armed=True, samples_count=1)["standings"][0]["sectors_ms"] is None


@pytest.mark.parametrize("name,ptype", [("Next", PTYPE_REMOTE), ("", 0), ("First", PTYPE_AI)])
def test_reused_slot_keeps_the_old_finish_out_of_the_live_grid(name, ptype):
    finish = InSimFinish(7, 600_000, 90_000, 0, 2, 5, 0)
    ctx = feed(RaceContext(), sta(view_plid=7), rst(), npl(7, name="First"), finish)
    feed(ctx, npl(7, name="First", req_i=1))
    assert ctx.has_finished(7)
    feed(ctx, InSimPlayerLeaves(7), npl(7, ucid=3, name=name, ptype=ptype), InSimMCI([car(7)]))
    assert ctx.finishes[7] is finish
    row = build_snapshot(ctx, armed=True, samples_count=1)["standings"][0]
    assert not row["finished"]
    assert race_laps_to_go(ctx, 7) == 5
    ctx.update(InSimFinish(7, 590_000, 88_000, 0, 2, 5, 0))
    assert build_snapshot(ctx, armed=True, samples_count=1)["standings"][0]["finished"]
    assert race_laps_to_go(ctx, 7) is None


def test_race_restart_puts_a_telepitted_car_back_on_the_grid():
    ctx = feed(RaceContext(), npl(1), InSimPlayerTelepit(player_id=1))
    feed(ctx, rst(req_i=1), InSimMCI(cars=[car(1)]))
    assert ctx.last_mci is not None and ctx.last_mci.cars == []
    feed(ctx, rst(), InSimMCI(cars=[car(1)]))
    assert ctx.last_mci is not None and ctx.last_mci.cars == [car(1)]


def test_rename():
    ctx = feed(
        RaceContext(),
        InSimNewConnection(
            connection_id=3, user_name="user", player_name="Old", admin=0, total=2, flags=0
        ),
        npl(5, ucid=3, name="Old"),
        npl(6, ucid=3, ptype=PTYPE_AI, name="AI 1"),
        npl(8, ucid=4, ptype=PTYPE_REMOTE, name="Other"),
    )

    feed(ctx, InSimConnPlayerRename(connection_id=3, player_name="New", plate="NEW-0001"))

    assert ctx.connections[3].player_name == "New"
    assert (ctx.players[5].player_name, ctx.players[5].plate) == ("New", "NEW-0001")
    assert ctx.players[6].player_name == "AI 1"  # the connection's AI keeps its own name
    assert ctx.players[8].player_name == "Other"


def test_a_driver_swap_moves_the_car_to_the_new_connection():
    """IS_TOC: from then on the car is the new driver's, renames included."""
    ctx = feed(
        RaceContext(),
        InSimNewConnection(
            connection_id=3, user_name="a", player_name="Anna", admin=0, total=3, flags=0
        ),
        InSimNewConnection(
            connection_id=4, user_name="b", player_name="Bert", admin=0, total=3, flags=0
        ),
        npl(5, ucid=3, name="Anna"),
        InSimTakeOverCar(player_id=5, old_connection_id=3, new_connection_id=4),
    )
    assert (ctx.players[5].connection_id, ctx.players[5].player_name) == (4, "Bert")
    assert len(ctx.driver_swaps) == 1

    feed(ctx, InSimConnPlayerRename(connection_id=3, player_name="Anna B.", plate="A"))
    assert ctx.players[5].player_name == "Bert"  # the old driver's rename is not the car's
    feed(ctx, InSimConnPlayerRename(connection_id=4, player_name="Bert C.", plate="B"))
    assert ctx.players[5].player_name == "Bert C."


def test_a_result_survives_the_reuse_of_its_plid():
    """A driver who finished and left keeps the result; the newcomer gets no laps."""
    result = InSimResult(
        player_id=7,
        user_name="first",
        player_name="First",
        plate="",
        car_name="XFG",
        total_time_ms=600_000,
        best_lap_ms=90_000,
        num_stops=0,
        confirm=2,
        laps_done=5,
        flags=0,
        result_num=0,
        num_results=1,
        penalty_seconds=0,
    )
    finish = InSimFinish(
        player_id=7,
        total_time_ms=600_000,
        best_lap_ms=90_000,
        num_stops=0,
        confirm=2,
        laps_done=5,
        flags=0,
    )
    ctx = feed(RaceContext(), npl(7, name="First"), lap(7), finish, result)
    feed(ctx, InSimPlayerLeaves(player_id=7), npl(7, ucid=3, ptype=PTYPE_REMOTE, name="Second"))

    assert ctx.results[7].player_name == "First"
    assert ctx.finishes[7].laps_done == 5
    assert 7 not in ctx.lap_times_ms
    feed(ctx, rst())  # the next race starts with no results
    assert (ctx.results, ctx.finishes) == ({}, {})


def test_a_connection_that_leaves_takes_its_state_with_it():
    ctx = feed(
        RaceContext(),
        InSimNewConnection(
            connection_id=3, user_name="u", player_name="p", admin=0, total=2, flags=0
        ),
        InSimSelectedCar(connection_id=3, car_name="XFG"),
        InSimInterfaceMode(connection_id=3, mode=3, sub_mode=6, sel_type=0),
        InSimConnectionLeft(connection_id=3, reason=0, total=1),
    )
    assert (ctx.connections, ctx.selected_cars, ctx.interface_mode) == ({}, {}, {})


# ---------------------------------------------------------------------------
# Race start, and the IS_RST the client asks for at connect
# ---------------------------------------------------------------------------


def test_observer_grid_is_frozen_at_the_start_and_reset_with_the_session():
    ctx = feed(RaceContext(connected=True), rst(), sta())
    pole = replace(car(7), position=1, speed_ms=0, info=CCI_FIRST)
    second = replace(car(3), position=2, speed_ms=0, info=CCI_LAST)

    def grid():
        snap = build_snapshot(ctx, armed=True, samples_count=0)
        state = observer_state(snap)
        return state["session"]["epoch"], [(r["plid"], r["grid_pos"]) for r in state["rows"]]

    # MCI can span packets and arrive before a requested NPL listing.
    feed(ctx, InSimMCI([pole]))
    assert grid() == (1, [(7, None)])
    feed(ctx, InSimMCI([second]), npl(7, req_i=1), npl(3, req_i=1))
    assert grid() == (1, [(7, 1), (3, 2)])
    changed = InSimMCI([replace(pole, position=2), replace(second, position=1)])
    feed(ctx, changed, rst(req_i=7), InSimPitLane(7, PITLANE_ENTER))
    assert grid() == (1, [(3, 2), (7, 1)])
    feed(ctx, InSimPlayerLeaves(7), npl(7, name="New"), changed)
    assert grid() == (1, [(3, 2), (7, None)])
    feed(ctx, rst(), changed)
    assert grid() == (2, [(3, 1), (7, 2)])
    feed(ctx, InSimTiny(0, TINY_REN), changed)
    assert not ctx.grid_positions
    ctx.reset_session()
    assert grid() == (3, [])


def test_the_grid_is_read_once_lfs_has_numbered_the_cars():
    """What LFS 0.8D sends: the cars drop onto the road, in place 0 for the first second."""
    dropped = [replace(car(plid), position=0, speed_ms=0.98) for plid in (7, 3)]
    ctx = feed(RaceContext(), sta(), rst(), InSimMCI(dropped))
    numbered = [replace(c, position=place, speed_ms=0.02) for place, c in enumerate(dropped, 1)]
    feed(ctx, InSimMCI(numbered[:1]))  # a large field takes several packets
    assert not ctx.grid_positions
    feed(ctx, InSimMCI(numbered[1:]))
    assert ctx.grid_positions == {7: 1, 3: 2}


@pytest.mark.parametrize(
    "change", [{"position": 2}, {"info": CCI_LAG}, {"info": CCI_OOB}, {"info": CCI_RETIRED}]
)
def test_a_grid_that_is_not_right_yet_is_waited_for(change):
    a = replace(car(1), speed_ms=0)
    b = replace(car(2), speed_ms=0, position=2)
    ctx = feed(RaceContext(), sta(), rst(), InSimMCI([replace(a, **change), b]))
    assert not ctx.grid_positions
    feed(ctx, InSimMCI([a, b]))
    assert ctx.grid_positions == {1: 1, 2: 2}


def test_a_field_with_a_car_in_the_pits_or_one_too_many_is_not_the_grid():
    standing = [replace(car(plid), speed_ms=0, position=min(plid, 2)) for plid in (1, 2, 3)]
    ctx = feed(RaceContext(), sta(), rst(), InSimPitLane(1, PITLANE_ENTER), InSimMCI(standing[:2]))
    assert not ctx.grid_positions
    feed(ctx, rst(), InSimMCI(standing))
    assert not ctx.grid_positions


@pytest.mark.parametrize("change", [{"lap": 2}, {"speed_ms": 5.0}])
def test_the_grid_is_never_taken_from_the_places_after_the_start(change):
    a = replace(car(1), speed_ms=0)
    b = replace(car(2), speed_ms=0, position=2)
    ctx = feed(RaceContext(), sta(), rst(), InSimMCI([replace(a, **change), b]), InSimMCI([a, b]))
    assert not ctx.grid_positions


@pytest.mark.parametrize("start", [rst(req_i=1), replace(rst(), qual_minutes=10)])
def test_joining_mid_race_and_qualifying_starts_have_no_grid(start):
    cars = [replace(car(i), speed_ms=0, position=i) for i in (1, 2)]
    ctx = feed(RaceContext(), sta(), start, InSimMCI(cars))
    assert not ctx.grid_positions


def test_a_race_start_clears_the_pit_lane_state():
    ctx = feed(RaceContext(), npl(1), InSimPitLane(player_id=1, fact=PITLANE_ENTER), lap(1))
    assert ctx.pit_lane == {1: PITLANE_ENTER}

    feed(ctx, rst())

    assert ctx.pit_lane == {}
    assert ctx.lap_count == {}
    assert ctx.race_laps_done == {}
    assert 1 in ctx.players  # the players stay for the restart


def test_a_requested_is_rst_describes_the_session_without_restarting_it():
    ctx = feed(RaceContext(), npl(1), lap(1, 91_000), InSimPitLane(player_id=1, fact=PITLANE_ENTER))

    feed(ctx, rst(req_i=1, timing=0x40 | 2, flags=64 | 128))

    # Known before any race start: rules, split count and the timing nodes.
    assert ctx.host_flags == 64 | 128
    assert ctx.num_splits == 2
    assert (ctx.num_nodes, ctx.finish_node) == (402, 364)
    assert ctx.split_nodes == (120, 250, 65535)
    assert ctx.snapshot()["num_splits"] == 2
    # ... and nothing of the running session was thrown away.
    assert ctx.lap_times_ms == {1: [91_000]}
    assert ctx.pit_lane == {1: PITLANE_ENTER}


def test_split_nodes_belong_to_the_current_track_and_session():
    ctx = RaceContext()

    def published():
        return build_snapshot(ctx, armed=False, samples_count=0)["split_nodes"]

    # At connection the requested timing packet can precede the track name.
    feed(ctx, rst(req_i=1))
    assert published() is None
    feed(ctx, sta())
    assert published() == [120, 250]
    other = sta()
    other.track = "SO1"
    feed(ctx, other)
    assert published() is None
    feed(ctx, sta())  # back on the earlier track, still waiting for its new timing
    assert published() is None
    fresh = rst(timing=0x41)
    fresh.split1_node = 94
    feed(ctx, fresh)
    assert published() == [94]
    late = rst(req_i=1)
    late.track = "SO1"
    feed(ctx, late)
    assert published() == [94]
    feed(ctx, InSimTiny(req_i=0, sub_t=TINY_REN))
    assert published() is None
    feed(ctx, rst())
    assert published() == [120, 250]
    ctx.reset_session()
    assert published() is None


def test_an_empty_answer_to_tiny_rst_is_ignored():
    """Asked while no session is loaded, LFS has nothing to report."""
    ctx = feed(RaceContext(), sta())
    empty = rst(req_i=1, timing=0, flags=0)
    empty.track = ""
    feed(ctx, empty)
    assert ctx.track == "BL1"
    assert ctx.host_flags is None
    assert ctx.num_splits is None


@pytest.mark.parametrize(
    ("timing", "splits"),
    [
        (None, None),  # no IS_RST seen yet
        (0x40 | 0, 0),  # standard lap timing, no split
        (0x40 | 3, 3),
        (0x80 | 1, 1),  # custom timing: user checkpoints
        (0xC0 | 2, None),  # "no lap timing"
        (0x00 | 2, None),  # neither timing bit: not a timed session
    ],
)
def test_num_splits_from_the_timing_byte(timing, splits):
    ctx = RaceContext()
    ctx.timing = timing
    assert ctx.num_splits == splits


# ---------------------------------------------------------------------------
# The IS_TINY notifications
# ---------------------------------------------------------------------------


def _busy_context() -> RaceContext:
    return feed(
        RaceContext(),
        InSimNewConnection(
            connection_id=0, user_name="u", player_name="p", admin=1, total=1, flags=0
        ),
        rst(req_i=1),
        npl(1),
        npl(2, ptype=PTYPE_AI),
        sta(view_plid=1),
        InSimMCI(cars=[car(1), car(2)]),
        InSimPitLane(player_id=2, fact=PITLANE_ENTER),
        lap(1, 91_000),
        InSimVoteAction(sub_t=SMALL_VTA, u_val=VOTE_RESTART, action=VOTE_RESTART),
    )


def test_clearing_the_race_removes_every_player():
    """TINY_CLR: "all players cleared from race (e.g. /clear)"."""
    ctx = feed(_busy_context(), InSimTiny(req_i=0, sub_t=TINY_CLR))

    assert ctx.players == {}
    assert ctx.last_mci is None  # no ghost cars on the radar
    assert ctx.pit_lane == {}
    assert ctx.view_player_id is None
    assert ctx.snapshot()["num_players"] == 0
    # The session itself is still there: track, rules, connections.
    assert ctx.track == "BL1"
    assert ctx.host_flags == 64 | 128
    assert ctx.connections != {}
    # A player who joins afterwards gets a PLID that may have been used.
    feed(ctx, npl(1, name="Newcomer"))
    assert 1 not in ctx.lap_times_ms


def test_a_race_end_empties_the_track_and_keeps_the_grid():
    """TINY_REN: "race end (return to pre-race screen)"."""
    ctx = feed(_busy_context(), InSimTiny(req_i=0, sub_t=TINY_REN))

    assert ctx.last_mci is None  # no ghost cars on the radar
    assert ctx.pit_lane == {}
    # The players keep their slot and PLID on the pre-race screen ...
    assert set(ctx.players) == {1, 2}
    assert ctx.view_player_id == 1
    # ... so the laps of the race that ended stay theirs, also after the
    # 5 s player listing, until the next race starts.
    feed(ctx, npl(1, req_i=1), npl(2, ptype=PTYPE_AI, req_i=1))
    assert ctx.lap_times_ms == {1: [91_000]}
    assert ctx.session_generation == 0
    feed(ctx, rst())
    assert ctx.lap_times_ms == {}
    assert set(ctx.players) == {1, 2}


def test_leaving_a_host_forgets_the_host():
    ctx = feed(_busy_context(), InSimTiny(req_i=0, sub_t=TINY_MPE))

    assert ctx.players == {}
    assert ctx.connections == {}
    assert ctx.last_mci is None
    assert ctx.last_vote_action is None
    assert ctx.host_flags is None
    assert ctx.num_splits is None
    assert ctx.split_nodes is None


def test_a_cancelled_vote_is_cleared():
    ctx = _busy_context()
    assert ctx.last_vote_action == VOTE_RESTART
    feed(ctx, InSimTiny(req_i=0, sub_t=TINY_VTC))
    assert ctx.last_vote_action is None


def test_the_keep_alive_changes_nothing():
    ctx = _busy_context()
    before = ctx.snapshot()
    feed(ctx, InSimTiny(req_i=0, sub_t=TINY_NONE))
    assert ctx.snapshot() == before
    assert set(ctx.players) == {1, 2}


# ---------------------------------------------------------------------------
# Fuel, splits, logs, export
# ---------------------------------------------------------------------------


def test_hidden_fuel_is_unknown_not_127_percent():
    ctx = feed(RaceContext(), npl(1), sta(view_plid=1))
    feed(ctx, lap(1, 91_000, fuel200=137), lap(1, 90_000, fuel200=255), pit(1, fuel_add=None))

    assert ctx.lap_fuel_pct[1] == [68.5, None]
    assert ctx.pit_stops[0].fuel_add is None
    records = build_lap_records(ctx)
    assert [r.fuel_pct_end for r in records] == [68.5, None]
    assert records[1].fuel_pct_used is None


def test_current_lap_splits_start_empty_on_every_lap():
    ctx = feed(RaceContext(), split(1, 1, 30_000), split(1, 2, 61_000))
    assert ctx.current_lap_splits(1) == {1: 30_000, 2: 61_000}

    feed(ctx, lap(1, 92_000))
    assert ctx.current_lap_splits(1) == {}
    assert ctx.last_split_ms[1] == {1: 30_000, 2: 61_000}  # the last time seen at each split

    feed(ctx, split(1, 1, 29_500))
    assert ctx.current_lap_splits(1) == {1: 29_500}
    assert ctx.current_lap_splits(99) == {}


def test_event_logs_are_bounded():
    ctx = RaceContext()
    limit = insim._EVENT_LOG_MAX
    for log in (
        ctx.hlv_events,
        ctx.obh_events,
        ctx.pit_stops,
        ctx.car_contacts,
        ctx.driver_swaps,
        ctx.penalty_events,
        ctx.flag_events,
        ctx.car_state_events,
    ):
        assert log.maxlen == limit

    for n in range(limit + 50):
        ctx.update(InSimCarStateChanged(player_id=1, action=n % 2, time_ms=n))
        ctx.update(object_hit(1))
    assert len(ctx.car_state_events) == len(ctx.obh_events) == limit
    assert ctx.car_state_events[-1].time_ms == limit + 49  # the newest are the ones kept
    assert ctx.car_state_events[0].time_ms == 50


def test_is_sta_state_flags_and_camera_are_kept():
    """What tells whether LFS is sending OutSim / OutGauge at the moment."""
    ctx = RaceContext()
    assert (ctx.state_flags, ctx.in_game_cam) == (None, None)
    packet = sta(view_plid=1)
    packet.flags = 1 | 4 | 512  # ISS_GAME | ISS_PAUSED | ISS_MULTI
    packet.in_game_cam = 4  # VIEW_CUSTOM
    feed(ctx, packet)
    assert (ctx.state_flags, ctx.in_game_cam) == (517, 4)


def test_snapshot_keys():
    ctx = feed(
        RaceContext(),
        InSimVersion(req_i=1, version="0.8B", product="S3", insim_ver=10),
        npl(1),
        sta(view_plid=1),
        rst(req_i=1),
        lap(1, 91_000),
    )
    assert ctx.snapshot() == {
        "lfs_version": "0.8B",
        "insim_version": 10,
        "track": "BL1",
        "weather": 1,
        "wind": 0,
        "race_laps": 5,
        "qual_minutes": 0,
        "race_in_progress": 1,
        "view_player_id": 1,
        "num_players": 1,
        "view_player": "XFG",
        "view_lap_count": 1,
        "view_last_lap_ms": 91_000,
        "host_flags": 64 | 128,
        "num_splits": 2,
        "insim_connected": False,  # no client feeds this context
        "session_generation": 0,
    }
    assert ctx.lfs_product == "S3"


# ---------------------------------------------------------------------------
# What a consumer can rely on across restarts and reconnections (ERR-45)
# ---------------------------------------------------------------------------


def test_session_generation_changes_when_the_laps_are_thrown_away():
    ctx = feed(RaceContext(), npl(1), lap(1, 91_000))
    assert ctx.session_generation == 0

    feed(ctx, rst(req_i=1))  # the answer to TINY_RST: nothing is lost
    assert ctx.session_generation == 0
    assert ctx.lap_times_ms == {1: [91_000]}

    feed(ctx, rst())  # a race start
    assert ctx.session_generation == 1
    assert ctx.lap_times_ms == {}

    feed(ctx, InSimTiny(req_i=0, sub_t=TINY_REN))  # the laps driven stay readable
    assert ctx.session_generation == 1


def test_mark_disconnected_drops_the_traffic_and_keeps_the_rest():
    ctx = feed(RaceContext(), npl(1), sta(view_plid=1), lap(1, 91_000), InSimMCI(cars=[car(1)]))
    ctx.connected = True

    ctx.mark_disconnected()

    assert ctx.connected is False
    assert ctx.last_mci is None
    assert ctx.lap_times_ms == {1: [91_000]}
    assert (ctx.track, ctx.view_player_id) == ("BL1", 1)
    # A car that reappears after the reconnection is not merged with old ones.
    feed(ctx, InSimMCI(cars=[car(7)]))
    assert ctx.last_mci is not None and [c.player_id for c in ctx.last_mci.cars] == [7]


@pytest.mark.parametrize(
    ("asked", "state", "even"),
    [
        (0.1, sta(), True),
        # On the clock of a slow replay, or without having asked for it, nobody
        # knows how far apart they are: a car was there when we heard of it.
        (0.1, replace(sta(), replay_speed=0.5), False),
        (0.0, sta(), False),
    ],
)
def test_the_cars_were_at_their_places_at_even_moments_however_late_they_come(
    monkeypatch, asked, state, even
):
    ctx = feed(RaceContext(cars_every_s=asked), state)
    late = [0.004, 0.021, 0.0, 0.013, 0.019, 0.008]
    seen = []
    for n, by in enumerate(late):
        monkeypatch.setattr(insim.time, "monotonic", lambda at=50.0 + 0.1 * n + by: at)
        # One moment of a full grid takes more than one packet.
        feed(ctx, InSimMCI(cars=[car(1)]), InSimMCI(cars=[car(2)]))
        assert ctx.car_seen_at(1) == ctx.car_seen_at(2) == ctx.cars_seen_at
        seen.append(round(ctx.car_seen_at(1) - 50.0 - 0.1 * n, 6))
    # From the first one that was not late on, all of them are in their moment.
    assert seen == ([0.004, 0.004, 0.0, 0.0, 0.0, 0.0] if even else late)


def test_a_context_knows_how_fast_the_race_goes():
    ctx = feed(RaceContext(), sta())
    assert ctx.game_pace == 1.0
    feed(ctx, replace(sta(), replay_speed=0.25))
    assert ctx.game_pace == 0.25
    feed(ctx, replace(sta(), flags=1 | ISS_PAUSED))
    assert ctx.game_pace == 0.0


def test_reset_session_returns_every_field_to_its_default():
    import dataclasses

    ctx = _busy_context()
    feed(ctx, InSimVersion(req_i=1, version="0.8B", product="S3", insim_ver=10), pit(1))
    ctx.connected = True
    ctx.cars_every_s = 0.1
    logs = (ctx.pit_stops, ctx.obh_events)
    generation, times = ctx.session_generation, ctx._car_times

    ctx.reset_session()

    # The next connection asks for the places of the cars as often as the last.
    blank = RaceContext(cars_every_s=0.1)
    for spec in dataclasses.fields(RaceContext):
        if spec.name != "session_generation" and spec.compare:
            assert getattr(ctx, spec.name) == getattr(blank, spec.name), spec.name
    assert ctx.session_generation == generation + 1
    assert ctx._car_times is not times
    # The event logs are still bounded after the reset.
    assert ctx.pit_stops.maxlen == insim._EVENT_LOG_MAX
    assert ctx.pit_stops is not logs[0]
