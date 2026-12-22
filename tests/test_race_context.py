"""RaceContext keeps a consistent picture of the session (ERR-30).

Each test feeds the context the packets LFS sends in one situation and
checks what a consumer would read afterwards.
"""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry import build_lap_records
from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    PITLANE_DT,
    PITLANE_ENTER,
    PITLANE_EXIT,
    PITLANE_NO_PURPOSE,
    PITLANE_SG,
    PTYPE_AI,
    PTYPE_REMOTE,
    SMALL_VTA,
    TINY_CLR,
    TINY_MPE,
    TINY_NONE,
    TINY_REN,
    TINY_VTC,
    VOTE_RESTART,
    CompCar,
    InSimCameraChange,
    InSimCarStateChanged,
    InSimConnectionLeft,
    InSimConnPlayerRename,
    InSimFinish,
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


def lap(plid: int, ms: int = 90_000, *, fuel200: int = 100) -> InSimLap:
    return InSimLap(
        player_id=plid,
        laps_done=1,
        lap_time_ms=ms,
        elapsed_time_ms=ms,
        flags=0,
        penalty=0,
        num_stops=0,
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


def test_reset_session_returns_every_field_to_its_default():
    import dataclasses

    ctx = _busy_context()
    feed(ctx, InSimVersion(req_i=1, version="0.8B", product="S3", insim_ver=10), pit(1))
    ctx.connected = True
    logs = (ctx.pit_stops, ctx.obh_events)
    generation = ctx.session_generation

    ctx.reset_session()

    blank = RaceContext()
    for spec in dataclasses.fields(RaceContext):
        if spec.name != "session_generation":
            assert getattr(ctx, spec.name) == getattr(blank, spec.name), spec.name
    assert ctx.session_generation == generation + 1
    # The event logs are still bounded after the reset.
    assert ctx.pit_stops.maxlen == insim._EVENT_LOG_MAX
    assert ctx.pit_stops is not logs[0]
