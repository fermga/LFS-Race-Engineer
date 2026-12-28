"""Tests for the live snapshot publisher (radar projection + JSON I/O)."""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from lfs_telemetry.telemetry import live_publisher
from lfs_telemetry.telemetry.heading import motion_to_local, velocity
from lfs_telemetry.telemetry.live_publisher import (
    SECTOR_OWN_BEST,
    SECTOR_PLAIN,
    SECTOR_SESSION_BEST,
    FinishLineSeam,
    RadarCar,
    SectorBook,
    build_radar_cars,
    build_snapshot,
    car_values,
    lap_sectors,
    project_to_local,
    write_snapshot_atomic,
)
from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    CCI_LAG,
    CCI_OOB,
    CCI_RETIRED,
    CCI_YELLOW,
    HLVC_WALL,
    ISS_FRONT_END,
    ISS_GAME,
    ISS_MULTI,
    ISS_PAUSED,
    ISS_REPLAY,
    PENALTY_30,
    PENALTY_DT,
    PENALTY_NONE,
    PITLANE_DT,
    PITLANE_ENTER,
    PITLANE_EXIT,
    PSE_FR_DAM,
    PTYPE_AI,
    PTYPE_FEMALE,
    PTYPE_REMOTE,
    TINY_REN,
    VIEW_ANOTHER,
    VIEW_FOLLOW,
    CarContact,
    CompCar,
    InSimCarContact,
    InSimConnectionLeft,
    InSimConnPlayerRename,
    InSimFinish,
    InSimHotLapValid,
    InSimMCI,
    InSimNewConnection,
    InSimObjectHit,
    InSimPenalty,
    InSimPit,
    InSimPitLane,
    InSimPitStopFinish,
    InSimPlayerLeaves,
    InSimPlayerTelepit,
    InSimTakeOverCar,
    InSimTiny,
)
from lfs_telemetry.telemetry.traffic import traffic_snapshot
from tests._capture_sim import feed, is_spx, new_context
from tests._fake_insim import is_lap, is_mci, is_npl, is_rst, is_sta


def _car(
    *,
    plid: int,
    x: float = 0.0,
    y: float = 0.0,
    heading_rad: float = 0.0,
    speed_ms: float = 0.0,
    position: int = 1,
    lap: int = 0,
) -> CompCar:
    return CompCar(
        node=0,
        lap=lap,
        player_id=plid,
        position=position,
        info=0,
        x_m=x,
        y_m=y,
        z_m=0.0,
        speed_ms=speed_ms,
        direction_rad=0.0,
        heading_rad=heading_rad,
        ang_vel_rads=0.0,
    )


# ---------------------------------------------------------------- projection


def test_project_to_local_north_facing_returns_world_offset() -> None:
    """heading=0 (facing +y world) → local frame == world offset."""
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=0.0)
    other = _car(plid=2, x=0.0, y=10.0)
    x_l, y_l = project_to_local(view, other)
    assert math.isclose(x_l, 0.0, abs_tol=1e-9)
    assert math.isclose(y_l, 10.0, abs_tol=1e-9)


def test_project_to_local_west_facing_swaps_axes() -> None:
    """heading=π/2 (LFS = facing world -x, i.e. west) projects correctly.

    LFS InSim heading convention: 0 = world +y (north), increases
    anticlockwise. So at h=π/2 the car forward axis points to -x.
    A car at world +x is therefore directly behind the view car
    (y_local < 0, x_local = 0); a car at world -y is to the driver's
    right (x_local > 0, y_local = 0).
    """
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=math.pi / 2)
    behind = _car(plid=2, x=10.0, y=0.0)
    x_l, y_l = project_to_local(view, behind)
    assert math.isclose(x_l, 0.0, abs_tol=1e-9)
    assert math.isclose(y_l, -10.0, abs_tol=1e-9)
    # And a car at world south (dy=-10): the view faces west (-x), so
    # its right-hand side points north (+y). A car at -y is therefore
    # on the driver's LEFT (x_local < 0).
    left = _car(plid=3, x=0.0, y=-10.0)
    x_l, y_l = project_to_local(view, left)
    assert math.isclose(x_l, -10.0, abs_tol=1e-9)
    assert math.isclose(y_l, 0.0, abs_tol=1e-9)


def test_common_checkpoint_fills_race_gaps_only_without_a_distance_table() -> None:
    ctx = RaceContext(connected=True, race_in_progress=1)
    feed(ctx, is_rst(timing=0x42), is_mci(1, 2, 3))

    def rows(**kwargs):
        return build_snapshot(ctx, armed=True, samples_count=1, **kwargs)["standings"]

    feed(ctx, is_spx(1, 1, 23_000), is_spx(2, 1, 23_611), is_spx(3, 1, 24_000))
    a, b, c = rows()
    assert a["gap_to_leader_ms"] is None
    assert b["gap_to_leader_ms"] == b["interval_ms"] == 611
    assert c["gap_to_leader_ms"] == 1000 and c["interval_ms"] == 389
    feed(ctx, is_spx(1, 2, 50_000), is_spx(2, 2, 50_450))
    _, b, c = rows()
    assert b["interval_ms"] == 450 and c["interval_ms"] == 389
    course = [float(20 - i) for i in range(20)]
    live = rows(node_to_s_m=course, track_length_m=20.0)
    assert live[1]["interval_s"] is not None and live[1]["interval_ms"] is None
    ctx.pit_lane[2] = 1
    _, b, c = rows()
    assert b["gap_to_leader_ms"] is None and c["interval_ms"] is None
    assert c["gap_to_leader_ms"] == 1000


def test_build_radar_cars_marks_view_and_computes_distance() -> None:
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=0.0, speed_ms=30.0)
    other = _car(plid=2, x=3.0, y=4.0, speed_ms=25.0)
    radar = build_radar_cars(view, [view, other])
    by_plid = {c.plid: c for c in radar}
    assert by_plid[1].is_view is True
    assert by_plid[1].distance_m == 0.0
    assert by_plid[2].is_view is False
    assert math.isclose(by_plid[2].distance_m, 5.0, abs_tol=1e-9)
    assert math.isclose(by_plid[2].relative_speed_ms, -5.0, abs_tol=1e-9)


def test_radar_car_to_dict_uses_short_keys() -> None:
    rc = RadarCar(
        plid=7,
        x_local_m=1.234,
        y_local_m=-2.345,
        distance_m=2.6,
        relative_speed_ms=1.1,
        is_view=False,
    )
    d = rc.to_dict()
    # Only what the radar reads: where the car is around the view car and
    # which way it points against it (degrees, + to the left), and how the
    # three change in a second.
    still = {"vx": 0.0, "vy": 0.0, "w": 0.0}
    assert d == {"plid": 7, "x": 1.23, "y": -2.35, "d": 2.6, "h": 0.0, "view": False, **still}
    turned = RadarCar(7, 1.0, 2.0, 2.2, 0.0, False, relative_heading_rad=math.radians(-31.26))
    assert turned.to_dict()["h"] == -31.3
    moving = replace(
        rc, vx_local_ms=-3.456, vy_local_ms=12.348, relative_turn_rads=math.radians(-20.04)
    ).to_dict()
    assert (moving["vx"], moving["vy"], moving["w"]) == (-3.46, 12.35, -20.0)


def test_a_car_that_stands_goes_round_one_that_spins() -> None:
    spinning = replace(_car(plid=1, x=10.0, y=20.0), ang_vel_rads=0.5)
    ahead = _car(plid=2, x=10.0, y=24.0)
    # The nose goes to the left: what was ahead goes to the right.
    assert motion_to_local(spinning, ahead) == pytest.approx((2.0, 0.0))


@pytest.mark.parametrize("heading", [0.0, 0.7, -2.4, 3.1])
def test_the_movement_of_a_car_takes_it_to_where_it_is_a_moment_later(heading: float) -> None:
    view = replace(
        _car(plid=1, x=100.0, y=-50.0, heading_rad=heading, speed_ms=41.0),
        direction_rad=heading + 0.05,
        ang_vel_rads=0.4,
    )
    other = replace(
        _car(plid=2, x=106.0, y=-41.0, heading_rad=heading - 0.1, speed_ms=55.0),
        direction_rad=heading - 0.2,
        ang_vel_rads=-0.6,
    )

    def later(car: CompCar, seconds: float) -> CompCar:
        vx, vy = velocity(car)
        return replace(
            car,
            x_m=car.x_m + vx * seconds,
            y_m=car.y_m + vy * seconds,
            heading_rad=car.heading_rad + car.ang_vel_rads * seconds,
        )

    x, y = project_to_local(view, other)
    then_x, then_y = project_to_local(later(view, 1e-4), later(other, 1e-4))
    row = next(row for row in build_radar_cars(view, [view, other]) if not row.is_view)
    assert (row.vx_local_ms, row.vy_local_ms) == pytest.approx(
        ((then_x - x) / 1e-4, (then_y - y) / 1e-4), abs=0.01
    )
    assert row.relative_turn_rads == pytest.approx(-1.0)


# ------------------------------------------------ between two snapshots


def test_the_standings_say_how_every_car_moves_and_how_old_that_is(monkeypatch) -> None:
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: 100.0))
    ctx = new_context()
    feed(ctx, is_npl(2, ptype=PTYPE_REMOTE))
    cars = [
        replace(_car(plid=1, x=1.234, y=5.678, speed_ms=30.0), direction_rad=math.pi / 2),
        replace(_car(plid=2, x=9.0, y=5.0, speed_ms=10.0, position=2), ang_vel_rads=0.12345),
    ]
    ctx.update(InSimMCI(cars=cars))
    snap = build_snapshot(ctx, armed=True, samples_count=1, monotonic_ts=100.04)
    first, second = snap["standings"]
    # A heading of a quarter of a turn is west: the way the first car goes.
    assert (first["x"], first["y"], first["vx"], first["vy"]) == (1.23, 5.68, -30.0, 0.0)
    assert (second["vx"], second["vy"], second["w"]) == (0.0, 10.0, 0.123)
    assert snap["cars_age_s"] == pytest.approx(0.04, abs=1e-3)
    # Without a place there is nothing to move either.
    gone = build_snapshot(ctx, armed=True, samples_count=1, monotonic_ts=102.5)["standings"]
    assert len(gone) == 2
    assert all(row[key] is None for row in gone for key in ("x", "y", "vx", "vy", "w"))


@pytest.mark.parametrize(
    ("state", "speed", "pace"),
    [(ISS_GAME, 1.0, 1.0), (ISS_GAME | ISS_PAUSED, 1.0, 0.0), (ISS_REPLAY, 0.25, 0.25)],
)
def test_the_snapshot_says_how_fast_the_game_goes(state: int, speed: float, pace: float) -> None:
    ctx = new_context()
    ctx.state_flags, ctx.replay_speed = state, speed
    assert build_snapshot(ctx, armed=True, samples_count=1)["game_pace"] == pace
    assert build_snapshot(None, armed=True, samples_count=1)["game_pace"] == 1.0


@pytest.mark.parametrize(("in_race", "told"), [(1, [2, 3, 4]), (2, [3]), (0, [3])])
def test_the_laps_of_the_viewed_car_and_of_those_it_races(in_race: int, told: list[int]) -> None:
    ctx = new_context(plid=3)
    feed(ctx, *(is_npl(plid, ptype=PTYPE_REMOTE) for plid in (1, 2, 4, 5)))
    ctx.race_in_progress = in_race
    feed(ctx, *(is_lap(plid, laps_done=1) for plid in range(1, 6)))
    feed(ctx, *(is_lap(plid, laps_done=2, ltime=80_000 + plid) for plid in range(1, 6)))
    feed(ctx, is_mci(1, 2, 3, 4, 5, lap=3))
    rows = build_snapshot(ctx, armed=True, samples_count=1)["standings"]
    laps = {row["plid"]: row["recent_laps"] for row in rows}
    assert [plid for plid, kept in laps.items() if kept is not None] == told
    assert all(laps[plid][-1] == [2, 80_000 + plid] for plid in told)


def test_what_moves_of_the_car_is_the_same_told_apart_or_in_the_snapshot() -> None:
    told = {
        "last_sample_speed_ms": 41.234,
        "last_sample_rpm": 7321.4,
        "last_sample_gear": 4,
        "last_sample_throttle": 0.7512,
        "last_sample_brake": 0.0,
        "last_sample_clutch": 1.0,
        "last_sample_steer_rad": 0.1,
        "last_sample_pose": {
            "x": 12.34567,
            "y": -5.0,
            "heading_rad": 1.0,
            "vx_ms": 3.0,
            "vy_ms": 40.0,
            "yaw_rate": 0.2,
        },
        "last_sample_accel_lat_ms2": 9.8,
        "last_sample_accel_lon_ms2": -1.0,
    }
    ctx = new_context()
    values = car_values(live=True, **told)
    snap = build_snapshot(ctx, armed=True, samples_count=1, **told)
    assert values == {key: snap[key] for key in values}
    assert values["view_pose"]["x"] == 12.35
    # Without InSim it is not sure whose they are.
    lost = car_values(live=False, **told)
    assert [key for key, value in lost.items() if value is None] == [
        "view_throttle",
        "view_brake",
        "view_clutch",
        "view_steer_deg",
        "view_pose",
    ]


# ---------------------------------------------------------------- snapshot


def test_build_snapshot_no_ctx_only_view_sample_fields() -> None:
    snap = build_snapshot(
        None,
        armed=False,
        samples_count=0,
        last_sample_speed_ms=20.0,
        last_sample_rpm=4500.0,
        last_sample_gear=3,
        last_sample_fuel_pct=50.0,
        monotonic_ts=1.5,
    )
    assert snap["ts"] == 1.5
    assert snap["armed"] is False
    assert snap["samples"] == 0
    assert snap["view_speed_kmh"] == 72.0
    assert snap["view_rpm"] == 4500
    assert snap["view_show_lights"] is None
    assert snap["view_local_driver"] is False
    assert snap["view_gear"] == 3
    assert snap["view_fuel_pct"] == 50.0
    assert snap["view_throttle"] is None and snap["view_brake"] is None  # no pedals given
    assert snap["num_sectors"] is None
    assert snap["split_nodes"] is None
    assert snap["view_previous_best_sectors_ms"] is snap["qualifying_ref_sectors_ms"] is None
    assert snap["cars"] == []
    assert snap["standings"] == []
    assert snap["traffic"] is None
    # Must round-trip through JSON.
    assert json.loads(json.dumps(snap)) == snap


def _local_driver(ctx, **kwargs):
    return build_snapshot(ctx, armed=True, samples_count=1, **kwargs)["view_local_driver"]


@pytest.mark.parametrize("session", [0, 1, 2])
def test_local_driver_requires_an_explicit_view_and_a_live_human_participant(session):
    ctx = RaceContext(connected=True)
    feed(ctx, is_npl(7, ucid=9, ptype=PTYPE_FEMALE), is_mci(7, 2))
    assert ctx.view_player_id == 7  # The overlay fallback does not verify ownership.
    assert _local_driver(ctx) is False
    # A guest can be the local driver even with a non-zero connection ID.
    state = is_sta(
        view_plid=7, flags=ISS_GAME | ISS_MULTI, race_in_prog=session, in_game_cam=VIEW_FOLLOW
    )
    feed(ctx, state)
    assert _local_driver(ctx) is True
    assert _local_driver(ctx, ended=True) is False
    feed(ctx, is_sta(view_plid=0))
    assert ctx.view_player_id == 7 and _local_driver(ctx) is False
    feed(ctx, is_sta(view_plid=2))
    assert _local_driver(ctx) is False
    for kind in (PTYPE_REMOTE, PTYPE_AI, PTYPE_REMOTE | PTYPE_AI):
        feed(ctx, is_npl(2, ptype=kind))
        assert _local_driver(ctx) is False
    feed(ctx, state)
    assert _local_driver(ctx) is True
    ctx.mark_disconnected()
    assert _local_driver(ctx) is False


@pytest.mark.parametrize(
    "state",
    [
        is_sta(view_plid=1, flags=0),
        is_sta(view_plid=1, flags=ISS_GAME | ISS_REPLAY),
        is_sta(view_plid=1, flags=ISS_GAME | ISS_FRONT_END),
        is_sta(view_plid=1, in_game_cam=VIEW_ANOTHER),
    ],
)
def test_local_driver_excludes_replays_and_spectator_views(state):
    ctx = new_context()
    feed(ctx, is_mci(1), state)
    assert _local_driver(ctx) is False


def test_driver_swap_needs_a_player_refresh_even_if_the_car_swaps_back():
    ctx = new_context()
    feed(ctx, is_mci(1))
    assert _local_driver(ctx) is True
    ctx.update(InSimTakeOverCar(1, 0, 3))
    assert ctx.players[1].player_type == 0  # IS_TOC does not include PType.
    feed(ctx, is_sta(view_plid=1), is_mci(1))
    assert _local_driver(ctx) is False
    ctx.update(InSimTakeOverCar(1, 3, 0))
    assert _local_driver(ctx) is False
    feed(ctx, is_npl(1, req_i=1))
    assert _local_driver(ctx) is True
    ctx.update(InSimConnectionLeft(0, 0, 0))
    assert _local_driver(ctx) is False


def test_local_driver_fails_closed_on_remote_connection_or_a_new_session():
    ctx = new_context()
    feed(ctx, is_mci(1), is_npl(1, ucid=9))
    ctx.update(InSimNewConnection(9, "guest", "Guest", 0, 2, 4))
    assert _local_driver(ctx) is False
    feed(ctx, is_npl(1), is_rst(), is_mci(1))
    assert _local_driver(ctx) is False
    feed(ctx, is_npl(1, req_i=1))
    assert _local_driver(ctx) is True
    feed(ctx, is_sta(view_plid=1, track=b"SO1"))
    assert _local_driver(ctx) is False


def test_local_driver_excludes_absent_stale_retired_and_garaged_cars():
    ctx = new_context()
    assert _local_driver(ctx) is False
    feed(ctx, is_mci(1))
    assert _local_driver(ctx) is True
    assert _local_driver(ctx, monotonic_ts=insim.time.monotonic() + 30) is False
    ctx.last_mci.cars[0].info = CCI_RETIRED
    assert _local_driver(ctx) is False
    ctx.update(InSimPlayerTelepit(1))
    feed(ctx, is_mci(1), is_npl(1, req_i=1))
    assert _local_driver(ctx) is False
    feed(ctx, is_npl(1), is_mci(1))
    assert _local_driver(ctx) is True
    ctx.update(InSimPlayerLeaves(1))
    feed(ctx, is_npl(1), is_mci(1))
    assert _local_driver(ctx) is False  # The old camera target cannot verify a reused PLID.
    feed(ctx, is_sta(view_plid=1))
    assert _local_driver(ctx) is True
    ctx.update(InSimTiny(0, TINY_REN))
    feed(ctx, is_mci(1))
    assert _local_driver(ctx) is False


def _last_stop(ctx, **kwargs):
    return build_snapshot(ctx, armed=True, samples_count=1, **kwargs)["view_last_stop"]


def _stop_start(plid=1):
    return InSimPit(plid, 8, 0, 27, 0, 2, (255, 0, 2, 1), PSE_FR_DAM)


def test_last_stop_waits_for_the_finish_not_the_lane_exit_and_keeps_wire_order():
    ctx = new_context()
    feed(ctx, is_mci(1), is_npl(2, ptype=PTYPE_REMOTE))
    ctx.update(InSimPitLane(1, PITLANE_ENTER))
    ctx.update(_stop_start())
    assert _last_stop(ctx) is None
    ctx.update(InSimPitStopFinish(1, 13_515))
    stop = _last_stop(ctx)
    assert stop == {
        "plid": 1,
        "laps_done": 8,
        "num_stops": 2,
        "stop_time_ms": 13_515,
        "work": PSE_FR_DAM,
        "tyres": [255, 0, 2, 1],
        "fuel_add": 27,
    }
    assert json.loads(json.dumps(stop)) == stop
    ctx.update(InSimPitLane(1, PITLANE_EXIT))
    feed(ctx, is_rst(req_i=1), is_npl(1, req_i=1), is_lap(1))
    ctx.update(_stop_start(2))
    ctx.update(InSimPitStopFinish(2, 7_000))
    ctx.update(InSimPit(1, 14, 0, None, 0, 3, (255, 255, 255, 255), 0))
    assert _last_stop(ctx) == stop
    ctx.update(InSimPitStopFinish(1, 3_888))
    assert _last_stop(ctx) == dict(
        stop, laps_done=14, num_stops=3, stop_time_ms=3_888, work=0, tyres=[255] * 4, fuel_add=None
    )


def test_joining_mid_stop_only_publishes_the_confirmed_duration():
    ctx = new_context()
    feed(ctx, is_mci(1))
    ctx.update(InSimPitStopFinish(1, 4_510))
    assert _last_stop(ctx) == {
        "plid": 1,
        "stop_time_ms": 4_510,
        "laps_done": None,
        "num_stops": None,
        "work": None,
        "tyres": None,
        "fuel_add": None,
    }


@pytest.mark.parametrize("crossing", ["pit_exit", "lap", "split"])
def test_a_late_stop_finish_cannot_claim_old_work_or_count_a_second_visit(crossing):
    ctx = new_context()
    feed(ctx, is_mci(1))
    ctx.update(_stop_start())
    if crossing == "pit_exit":
        ctx.update(InSimPitLane(1, PITLANE_EXIT))
    else:
        feed(ctx, is_lap(1) if crossing == "lap" else is_spx(1, 1, 33_100))
    assert not ctx._pending_pits
    ctx.update(InSimPitStopFinish(1, 4_200))
    assert _last_stop(ctx) is None
    assert len(ctx.pit_stops) == 1 and not ctx.pit_stops[0].completed
    ctx.update(InSimPitLane(1, PITLANE_ENTER))
    ctx.update(InSimPitStopFinish(1, 5_000))
    assert _last_stop(ctx)["work"] is None
    assert _last_stop(ctx)["stop_time_ms"] == 5_000


@pytest.mark.parametrize("kind", [PTYPE_AI, PTYPE_REMOTE])
def test_no_stop_data_for_a_different_viewer_or_on_a_stale_capture(kind):
    ctx = new_context()
    feed(ctx, is_npl(2, ptype=kind), is_mci(1, 2))
    ctx.update(_stop_start())
    ctx.update(InSimPitStopFinish(1, 8_100))
    assert _last_stop(ctx, ended=True) is None
    assert _last_stop(ctx, monotonic_ts=insim.time.monotonic() + 30) is None
    feed(ctx, is_sta(view_plid=2))
    ctx.update(_stop_start(2))
    ctx.update(InSimPitStopFinish(2, 9_200))
    snap = build_snapshot(ctx, armed=True, samples_count=1)
    assert snap["view_last_stop"] is None
    assert all("fuel_add" not in row and "view_last_stop" not in row for row in snap["standings"])
    feed(ctx, is_sta(view_plid=1))
    assert _last_stop(ctx)["stop_time_ms"] == 8_100
    ctx.mark_disconnected()
    assert _last_stop(ctx) is None
    ctx.reset_session()
    ctx.connected = True
    feed(ctx, is_sta(view_plid=1), is_npl(1, req_i=1), is_mci(1))
    assert _local_driver(ctx) and _last_stop(ctx) is None


@pytest.mark.parametrize(
    "change",
    ["garage", "reuse", "owner", "model", "restart", "track", "mode", "replay", "connection"],
)
def test_old_stop_and_unfinished_work_cannot_follow_a_slot_across_changes(change):
    ctx = new_context()
    feed(ctx, is_mci(1))
    ctx.update(_stop_start())
    ctx.update(InSimPitStopFinish(1, 7_030))
    ctx.update(_stop_start())
    if change == "garage":
        ctx.update(InSimPlayerTelepit(1))
        feed(ctx, is_npl(1))
    elif change == "reuse":
        ctx.update(InSimPlayerLeaves(1))
    elif change == "owner":
        ctx.update(InSimTakeOverCar(1, 0, 3))
        ctx.update(InSimTakeOverCar(1, 3, 0))
    elif change == "model":
        feed(ctx, is_npl(1, req_i=1, cname=b"FBM"))
    elif change == "restart":
        feed(ctx, is_rst())
    elif change == "track":
        feed(ctx, is_sta(view_plid=1, track=b"SO1"))
    elif change == "mode":
        feed(ctx, is_sta(view_plid=1, race_in_prog=2))
    elif change == "replay":
        feed(ctx, is_sta(view_plid=1, flags=ISS_GAME | ISS_REPLAY))
    else:
        ctx.update(InSimConnectionLeft(0, 0, 0))
    feed(ctx, is_sta(view_plid=1), is_npl(1, req_i=1), is_mci(1))
    assert _local_driver(ctx) and _last_stop(ctx) is None
    ctx.update(InSimPitStopFinish(1, 7_110))
    assert _last_stop(ctx) is None
    ctx.update(_stop_start())
    ctx.update(InSimPitStopFinish(1, 13_910))
    assert _last_stop(ctx)["stop_time_ms"] == 13_910


def test_work_from_an_unconfirmed_owner_is_not_relabelled_on_a_roster_refresh():
    ctx = new_context()
    feed(ctx, is_mci(1))
    ctx.update(InSimTakeOverCar(1, 0, 3))
    ctx.update(_stop_start())
    # IS_TOC updates the connection ID but does not confirm the driver's type.
    feed(ctx, is_npl(1, req_i=1, ucid=3))
    ctx.update(InSimPitStopFinish(1, 6_000))
    assert _local_driver(ctx)
    assert _last_stop(ctx) is None


def _standing(ctx, plid=1):
    rows = build_snapshot(ctx, armed=True, samples_count=1)["standings"]
    return next(row for row in rows if row["plid"] == plid)


def test_handover_keeps_the_entry_and_reports_the_outgoing_public_name_once():
    ctx = new_context()
    feed(ctx, is_mci(1, lap=8))
    original = _standing(ctx)
    ctx.update(InSimConnPlayerRename(0, " Ada ", "tag", ((3, " A"), (1, "da "))))
    renamed = _standing(ctx)
    assert renamed["name"] == "Ada" and "handover" not in renamed
    assert renamed["entry_id"] == original["entry_id"]
    ctx.update(InSimTakeOverCar(1, 0, 7))
    pending = _standing(ctx)
    assert pending["entry_id"] == original["entry_id"]
    assert pending["name"] == "PLID 1" and "name_runs" not in pending
    assert pending["is_ai"] is None
    assert pending["handover"] == {
        "count": 1,
        "previous": "Ada",
        "previous_runs": [[3, "A"], [1, "da"]],
        "lap": 8,
    }
    ctx.update(InSimTakeOverCar(1, 0, 7))  # Duplicate notification.
    ctx.update(InSimNewConnection(7, "private-login", "Ben", 0, 2, 4, ((6, "Ben"),)))
    named = _standing(ctx)
    assert (named["name"], named["name_runs"]) == ("Ben", [[6, "Ben"]])
    assert "private-login" not in json.dumps(named)
    assert not _local_driver(ctx) and not ctx.local_spectator
    feed(ctx, is_npl(1, req_i=1, ucid=0, pname=b"Stale"))
    assert not _local_driver(ctx) and _standing(ctx) == named
    feed(ctx, is_npl(1, req_i=1, ucid=7, ptype=PTYPE_REMOTE, pname=b"^5Ben"), is_mci(1, lap=9))
    current = _standing(ctx)
    assert current["handover"] == pending["handover"] and current["is_ai"] is False
    assert ctx.local_spectator
    ctx.update(InSimTakeOverCar(1, 7, 0))
    assert not ctx.local_spectator and not _local_driver(ctx)
    feed(ctx, is_npl(1, req_i=1, ucid=0))
    assert _local_driver(ctx)
    assert _standing(ctx)["handover"] == {
        "count": 2,
        "previous": "Ben",
        "previous_runs": [[5, "Ben"]],
        "lap": 9,
    }


def test_handover_before_roster_does_not_invent_a_previous_driver_or_lap():
    ctx = RaceContext(connected=True)
    feed(ctx, is_sta(view_plid=1))
    ctx.update(InSimTakeOverCar(1, 8, 9))
    ctx.update(InSimNewConnection(9, "login", "Lee", 0, 2, 4))
    feed(ctx, is_mci(1, lap=9))
    row = _standing(ctx)
    assert row["name"] == "Lee"
    assert row["handover"] == {"count": 1, "previous": None, "lap": None}
    feed(ctx, is_npl(1, req_i=1, ucid=9, ptype=PTYPE_REMOTE, pname=b"Lee"))
    updated = _standing(ctx)
    assert updated["entry_id"] == row["entry_id"] and updated["handover"] == row["handover"]


@pytest.mark.parametrize("roster_first", [False, True])
def test_incoming_public_name_survives_an_empty_npl_in_either_order(roster_first):
    ctx = new_context()
    feed(ctx, is_mci(1))
    ctx.update(InSimTakeOverCar(1, 0, 3))
    roster = is_npl(1, req_i=1, ucid=3, ptype=PTYPE_REMOTE, pname=b"")
    if roster_first:
        feed(ctx, roster)
    ctx.update(InSimNewConnection(3, "private", "Jo", 0, 2, 4, ((2, "Jo"),)))
    if not roster_first:
        feed(ctx, roster)
    row = _standing(ctx)
    assert row["name"] == "Jo" and row["name_runs"] == [[2, "Jo"]]
    assert "private" not in json.dumps(row)


def test_handover_never_uses_an_expired_lap_number(monkeypatch):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    ctx = new_context()
    feed(ctx, is_mci(1, lap=9))
    now += 30.0
    ctx.update(InSimTakeOverCar(1, 0, 7))
    feed(ctx, is_mci(1, lap=10))
    assert _standing(ctx)["handover"]["lap"] is None


def test_unrelated_late_handover_cannot_rename_a_new_occupant_or_authorize_commands():
    ctx = new_context()
    feed(ctx, is_mci(1))
    expected = _standing(ctx)
    ctx.update(InSimTakeOverCar(1, 8, 9))
    assert not _local_driver(ctx)
    feed(ctx, is_npl(1, req_i=1))
    assert _local_driver(ctx) and _standing(ctx) == expected


def test_taking_over_mid_stop_keeps_the_public_work_without_other_drivers_private_data():
    ctx = RaceContext(connected=True)
    feed(ctx, is_sta(view_plid=1), is_npl(1, ucid=5, ptype=PTYPE_REMOTE), is_mci(1, lap=9))
    ctx.update(_stop_start())
    ctx.update(InSimConnectionLeft(5, 0, 0))
    ctx.update(InSimTakeOverCar(1, 5, 0))
    feed(ctx, is_npl(1, req_i=1))
    ctx.update(InSimPitStopFinish(1, 9_000))
    assert _local_driver(ctx)
    assert _last_stop(ctx) is None
    assert _standing(ctx)["events"] == {"repair": "repaired", "zones": ["front"]}
    ctx.update(_stop_start())
    ctx.update(InSimPitStopFinish(1, 12_000))
    assert _last_stop(ctx)["stop_time_ms"] == 12_000


@pytest.mark.parametrize("confirm_first", [False, True])
def test_car_stop_and_race_facts_survive_a_driver_swap_without_private_fuel(confirm_first):
    ctx = new_context()
    feed(ctx, is_mci(1, lap=9), is_lap(1, ltime=91_200))
    ctx.update(InSimPitLane(1, PITLANE_ENTER))
    ctx.update(_stop_start())
    ctx.update(InSimPenalty(1, 0, PENALTY_DT, 4))
    before = _standing(ctx)
    ctx.update(InSimTakeOverCar(1, 0, 8))
    owner = is_npl(1, req_i=1, ucid=8, ptype=PTYPE_REMOTE, pname=b"Lee")
    if confirm_first:
        feed(ctx, owner)
    ctx.update(InSimPitStopFinish(1, 11_443))
    if not confirm_first:
        feed(ctx, owner)
    after = _standing(ctx)
    for key in ("entry_id", "penalty", "last_lap_ms", "best_lap_ms", "in_pit", "pit_stops"):
        assert after[key] == before[key]
    assert after["pit_stops"] == 1 and after["events"]["repair"] == "repaired"
    assert ctx.pit_stops[0].stop_time_ms == 11_443
    assert _last_stop(ctx) is None and "fuel_add" not in after
    ctx.update(InSimTakeOverCar(1, 8, 0))
    feed(ctx, is_npl(1, req_i=1))
    assert _local_driver(ctx) and _last_stop(ctx) is None


@pytest.mark.parametrize("change", ["reuse", "restart", "reconnect", "end", "track", "mode"])
def test_a_new_participation_never_inherits_a_previous_handover(change):
    ctx = new_context()
    feed(ctx, is_mci(1))
    ctx.update(InSimTakeOverCar(1, 0, 9))
    feed(ctx, is_npl(1, req_i=1, ucid=9, ptype=PTYPE_REMOTE))
    original = _standing(ctx)
    assert original["handover"]["count"] == 1
    if change == "reuse":
        ctx.update(InSimPlayerLeaves(1))
        ctx.update(InSimTakeOverCar(1, 9, 8))
        feed(ctx, is_mci(1))
        assert build_snapshot(ctx, armed=True, samples_count=1)["standings"] == []
    elif change == "restart":
        feed(ctx, is_rst())
    elif change == "reconnect":
        ctx.mark_disconnected()
        ctx.reset_session()
        ctx.connected = True
        feed(ctx, is_sta(view_plid=1))
    elif change == "end":
        ctx.update(InSimTiny(0, TINY_REN))
    elif change == "track":
        feed(ctx, is_sta(view_plid=1, track=b"SO4"))
    else:
        feed(ctx, is_sta(view_plid=1, race_in_prog=2))
    feed(ctx, is_npl(1, ucid=9, ptype=PTYPE_REMOTE), is_mci(1))
    new = _standing(ctx)
    assert "handover" not in new
    assert 0 < new["entry_id"] != original["entry_id"]


@pytest.mark.parametrize(
    ("count", "nodes", "expected"),
    [
        (1, (0, 65535, 65535), [0]),
        (2, (94, 254, 65535), [94, 254]),
        (3, (390, 0, 254), [390, 0, 254]),  # raw indices wrap after the first split
    ],
)
def test_standard_split_nodes_keep_their_raw_checkpoint_order(count, nodes, expected):
    ctx = RaceContext()
    feed(ctx, is_rst(timing=0x40 | count, splits=nodes))
    snap = build_snapshot(ctx, armed=False, samples_count=0)
    assert snap["split_nodes"] == expected
    assert snap["num_sectors"] == count + 1
    assert ctx.split_nodes == nodes
    assert json.loads(json.dumps(snap))["split_nodes"] == expected


@pytest.mark.parametrize(
    "changes",
    [
        {"timing": 0x40},
        {"timing": 0x82},  # user checkpoints still have sectors, but no standard map nodes
        {"timing": 0xC2},
        {"timing": 0x02},
        {"num_nodes": 0},
        {"num_nodes": 250},
        {"finish": 65535},
        {"finish": 402},
        {"splits": (120, 65535, 250)},
        {"splits": (120, 402, 65535)},
        {"splits": (120, 120, 65535)},
        {"splits": (364, 250, 65535)},
        {"track": b""},
    ],
)
def test_incomplete_or_nonstandard_split_nodes_are_not_published(changes):
    ctx = RaceContext()
    feed(ctx, is_rst(**changes))
    snap = build_snapshot(ctx, armed=False, samples_count=0)
    assert snap["split_nodes"] is None
    if ctx.timing == 0x82:
        assert snap["num_sectors"] == 3


@pytest.mark.parametrize("missing", ["track", "timing", "num_nodes", "finish_node", "split_nodes"])
def test_split_nodes_require_the_full_timing_context(missing):
    ctx = RaceContext()
    feed(ctx, is_rst(num_nodes=550, finish=0, splits=(150, 490, 65535)))
    assert build_snapshot(ctx, armed=False, samples_count=0)["split_nodes"] == [150, 490]
    setattr(ctx, missing, None)
    assert build_snapshot(ctx, armed=False, samples_count=0)["split_nodes"] is None


@pytest.mark.parametrize("mask", [0, 0x10000800, 0xFFFFFFFF])
def test_show_lights_keep_the_whole_mask_until_the_feed_stops(mask):
    ctx = new_context()
    options = {"armed": True, "samples_count": 1, "last_sample_show_lights": mask}
    for source in (ctx, None):
        lights = build_snapshot(source, **options)["view_show_lights"]
        assert type(lights) is int and lights == mask
        assert build_snapshot(source, ended=True, **options)["view_show_lights"] is None
    ctx.mark_disconnected()
    assert build_snapshot(ctx, **options)["view_show_lights"] is None


def test_the_pedals_of_the_viewed_car_are_published_from_0_to_1() -> None:
    snap = build_snapshot(
        None,
        armed=True,
        samples_count=1,
        last_sample_throttle=0.83456,
        last_sample_brake=0.0,
        last_sample_clutch=1.0,
        last_sample_steer_rad=0.125,
    )
    assert (snap["view_throttle"], snap["view_brake"], snap["view_clutch"]) == (0.835, 0, 1)
    assert snap["view_steer_deg"] == 7.2


def test_invalid_inputs_are_missing_even_when_rounding_would_hide_the_error():
    snap = build_snapshot(
        None,
        armed=True,
        samples_count=1,
        last_sample_throttle=1.0001,
        last_sample_brake=-0.0001,
        last_sample_clutch=float("nan"),
        last_sample_steer_rad=float("inf"),
    )
    assert all(
        snap[k] is None for k in ("view_throttle", "view_brake", "view_clutch", "view_steer_deg")
    )


def test_the_pose_of_the_viewed_car_is_whole_or_missing() -> None:
    pose = {"x": 1.234, "y": -5.678, "heading_rad": 1.23456}
    pose |= {"vx_ms": 40.123, "vy_ms": -0.004, "yaw_rate": 0.33333}
    options = {"armed": True, "samples_count": 1}
    snap = build_snapshot(None, last_sample_pose=pose, **options)
    assert snap["view_pose"] == {
        "x": 1.23,
        "y": -5.68,
        "heading_rad": 1.2346,
        "vx_ms": 40.12,
        "vy_ms": 0.0,
        "yaw_rate": 0.3333,
    }
    assert build_snapshot(None, last_sample_pose=pose, ended=True, **options)["view_pose"] is None
    for key in pose:
        broken = pose | {key: float("nan")}
        assert build_snapshot(None, last_sample_pose=broken, **options)["view_pose"] is None


def test_build_snapshot_with_mci_populates_cars_and_traffic() -> None:
    ctx = RaceContext()
    ctx.track = "BL1"
    ctx.weather = 0
    ctx.race_in_progress = 1
    ctx.view_player_id = 1
    ctx.lap_count = {1: 2}
    ctx.last_lap_ms = {1: 90_500}
    ctx.lap_times_ms = {1: [92_000, 90_500]}
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=0.0, position=2, lap=2)
    behind = _car(plid=2, x=0.0, y=-15.0, position=3, lap=2)
    ctx.last_mci = InSimMCI(cars=[view, behind])

    snap = build_snapshot(
        ctx,
        armed=True,
        samples_count=42,
        current_lap_ms=89_900,
        monotonic_ts=10.0,
    )
    assert snap["track"] == "BL1"
    assert snap["view_position"] == 2
    assert [row["view"] for row in snap["standings"]].count(True) == 1
    assert snap["last_lap_ms"] == 90_500
    assert snap["best_lap_ms"] == 90_500
    # Without a ``delta_to_best_ms`` from the capture's delta tracker
    # the snapshot leaves delta_vs_best_ms unset (None); the crude
    # ``current_lap_ms - best_lap_ms`` fallback was removed because it
    # behaves like "time-to-start/finish-line" rather than a real
    # pace-vs-PB signal.
    assert snap["delta_vs_best_ms"] is None
    cars = snap["cars"]
    assert len(cars) == 2
    # JSON-serialisable.
    json.dumps(snap)
    # Traffic dict has at least the basic shape.
    traffic = snap["traffic"]
    assert traffic is not None
    assert traffic["num_cars"] == 2


# ------------------------------------------- standings at the finish line

TRACK_M = 1000.0
NODE_TO_S_M = [10.0 * node for node in range(100)]  # node 0 is the finish node
SPEED_MS = 50.0


def _race(*cars: tuple[int, int, int, int]) -> RaceContext:
    """A race with cars given as ``(plid, position, node, lap)``; car 2 is viewed."""
    ctx = RaceContext()
    ctx.track = "XX1"
    ctx.race_in_progress = 1
    ctx.view_player_id = 2
    ctx.last_mci = InSimMCI(
        cars=[
            CompCar(
                node=node,
                lap=lap,
                player_id=plid,
                position=position,
                info=0,
                x_m=0.0,
                y_m=float(10 * node),
                z_m=0.0,
                speed_ms=SPEED_MS,
                direction_rad=0.0,
                heading_rad=0.0,
                ang_vel_rads=0.0,
            )
            for plid, position, node, lap in cars
        ]
    )
    return ctx


@pytest.mark.parametrize("view_plid", [None, 2])
def test_standings_keep_each_raw_node_before_the_first_sample(view_plid: int | None) -> None:
    # MCI order differs from classification. The first car is at node zero.
    ctx = _race((7, 2, 358, 0), (2, 1, 0, 1))
    ctx.view_player_id = view_plid
    snap = build_snapshot(ctx, armed=False, samples_count=0)
    rows = json.loads(json.dumps(snap))["standings"]
    assert [(r["pos"], r["plid"], r["node"], r["x"], r["y"]) for r in rows] == [
        (1, 2, 0, 0.0, 0.0),
        (2, 7, 358, 0.0, 3580.0),
    ]
    assert all(type(r["node"]) is int for r in rows)
    assert [r["view"] for r in rows] == [view_plid == 2, False]


def test_standings_keep_absolute_nose_heading_when_stopped_or_off_the_main_path() -> None:
    ctx = _race((7, 2, 358, 0), (2, 1, 0, 1), (3, 3, 5, 1))
    ctx.connected = True
    assert ctx.last_mci is not None
    stopped, viewed, delayed = ctx.last_mci.cars
    stopped.speed_ms = 0.0
    stopped.heading_rad = math.pi / 2
    stopped.info = CCI_OOB
    ctx.pit_lane[7] = 1
    viewed.heading_rad = 3 * math.pi / 2
    delayed.info = CCI_LAG
    rows = build_snapshot(ctx, armed=False, samples_count=0)["standings"]
    assert [r["heading_rad"] for r in rows] == [4.7124, 1.5708, None]
    assert rows[1]["in_pit"] and rows[1]["node"] is None
    assert [r["speed_kmh"] for r in rows] == [180.0, 0.0, None]


def test_standings_speed_is_per_car_and_expires_without_a_new_packet(monkeypatch) -> None:
    ctx = new_context(plid=1)
    now = 10.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    ctx.update(InSimMCI(cars=[_car(plid=1, speed_ms=17.321)]))
    now = 11.0
    ctx.update(InSimMCI(cars=[_car(plid=2, position=2, speed_ms=0)]))

    def speeds(at: float) -> dict:
        shot = build_snapshot(
            ctx, armed=True, samples_count=1, monotonic_ts=at, last_sample_speed_ms=42
        )
        assert shot["view_speed_kmh"] == 151.2
        return {r["plid"]: r["speed_kmh"] for r in shot["standings"]}

    assert speeds(11.5) == {1: 62.4, 2: 0.0}
    assert speeds(12.1) == {1: None, 2: 0.0}
    assert speeds(13.1) == {1: None, 2: None}
    assert ctx.last_mci is not None and len(ctx.last_mci.cars) == 2
    now = 13.2
    ctx.update(InSimMCI(cars=[_car(plid=1, speed_ms=30)]))
    assert speeds(13.2) == {1: 108.0}


@pytest.mark.parametrize("speed", [float("inf"), float("nan"), -1.0])
def test_standings_do_not_publish_an_invalid_speed(speed):
    ctx = new_context(plid=1)
    ctx.last_mci = InSimMCI(cars=[_car(plid=1, speed_ms=speed)])
    snap = build_snapshot(ctx, armed=False, samples_count=0)
    assert snap["standings"][0]["speed_kmh"] is None


@pytest.mark.parametrize("reason", ["silent", "lag", "oob"])
def test_unreliable_mci_cannot_supply_a_live_race_gap(monkeypatch, reason):
    ctx = _race((1, 1, 55, 2), (2, 2, 40, 2), (3, 3, 35, 2))
    ctx.connected = True
    leader, second, third = ctx.last_mci.cars
    now = 10.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    ctx.update(InSimMCI([leader, second, third]))

    def snapshot():
        return build_snapshot(
            ctx,
            armed=True,
            samples_count=1,
            monotonic_ts=now,
            node_to_s_m=NODE_TO_S_M,
            track_length_m=TRACK_M,
        )

    assert snapshot()["standings"][1]["interval_s"] == 3.0
    if reason == "silent":
        now = 11.0
        ctx.update(InSimMCI([second, third]))
        now = 12.5
    else:
        leader.info = CCI_LAG if reason == "lag" else CCI_OOB
    snap = snapshot()
    first, following, last = snap["standings"]
    assert first["node"] is None
    assert first["speed_kmh"] == (180.0 if reason == "oob" else None)
    assert following["interval_s"] is following["gap_to_leader_s"] is None
    assert last["gap_to_leader_s"] is None and last["interval_s"] == 1.0
    assert snap["traffic"]["ahead_gap_s"] is None
    if reason == "oob":
        assert first["y"] == 550.0 and first["heading_rad"] == 0.0
        assert 1 in {c["plid"] for c in snap["cars"]}
    else:
        assert first["x"] is first["y"] is first["heading_rad"] is None
        assert 1 not in {c["plid"] for c in snap["cars"]}
    leader.info = 0
    ctx.update(InSimMCI([leader]))
    assert snapshot()["standings"][1]["interval_s"] == 3.0


@pytest.mark.parametrize(("view", "side"), [(1, "behind"), (3, "ahead")])
def test_delayed_rival_keeps_their_place_without_a_false_gap_or_flag(view, side):
    ctx = _race((1, 1, 55, 2), (2, 2, 40, 2), (3, 3, 35, 2))
    ctx.view_player_id = view
    rival = ctx.last_mci.cars[1]
    rival.info = CCI_LAG | CCI_YELLOW
    snap = build_snapshot(
        ctx, armed=True, samples_count=1, node_to_s_m=NODE_TO_S_M, track_length_m=TRACK_M
    )
    traffic = snap["traffic"]
    assert traffic["num_cars"] == 3 and not traffic["yellow_flag"]
    assert traffic[f"{side}_pos"] == traffic[f"{side}_plid"] == 2
    assert traffic[f"{side}_gap_s"] is traffic[f"{side}_gap_m"] is None
    assert {car["plid"] for car in snap["cars"]} == {1, 3}
    direct = traffic_snapshot(ctx)
    assert getattr(direct, f"closing_speed_to_{side}_ms") is None
    rival.info = 0
    again = build_snapshot(ctx, armed=True, samples_count=2)["traffic"]
    assert again[f"{side}_gap_s"] == (3.0 if view == 1 else 1.0)


def test_unranked_spatial_fallback_ignores_a_delayed_car_and_an_expired_view(monkeypatch):
    ctx = _race((1, 0, 55, 2), (2, 0, 40, 2), (3, 0, 42, 2))
    ctx.last_mci.cars[2].info = CCI_LAG
    assert traffic_snapshot(ctx).car_ahead_plid == 1
    ctx.update(ctx.last_mci)
    monkeypatch.setattr(
        "lfs_telemetry.telemetry.traffic.time", SimpleNamespace(monotonic=lambda: 1e15)
    )
    assert traffic_snapshot(ctx) is None


def test_delayed_view_does_not_pair_the_drivers_around_it_or_freeze_the_radar():
    ctx = _race((1, 1, 55, 2), (2, 2, 40, 2), (3, 3, 35, 2))
    ctx.last_mci.cars[1].info = CCI_LAG
    snap = build_snapshot(
        ctx, armed=True, samples_count=1, node_to_s_m=NODE_TO_S_M, track_length_m=TRACK_M
    )
    assert snap["traffic"] is None and not snap["cars"]
    assert snap["standings"][2]["interval_s"] is None
    assert snap["standings"][2]["gap_to_leader_s"] == 4.0


def test_standings_have_no_current_speed_if_the_capture_or_connection_ended():
    ctx = _race((2, 1, 0, 1))
    assert not ctx.connected
    assert build_snapshot(ctx, armed=False, samples_count=0)["standings"][0]["speed_kmh"] is None
    ctx.connected = True
    ended = build_snapshot(ctx, armed=False, samples_count=0, ended=True)
    assert ended["standings"][0]["speed_kmh"] is None


def _standings(ctx: RaceContext, seam: FinishLineSeam | None) -> dict[int, dict]:
    """The standings rows of ``ctx`` by position."""
    snap = build_snapshot(
        ctx,
        armed=True,
        samples_count=1,
        node_to_s_m=NODE_TO_S_M,
        track_length_m=TRACK_M,
        seam=seam,
    )
    return {row["pos"]: row for row in snap["standings"]}


def test_whole_laps_are_measured_against_the_viewed_car_in_both_directions():
    # The driver is second, one lap behind the leader. Third is just behind
    # across the line. Fourth is another full lap down on the observed car.
    ctx = _race((1, 1, 4, 6), (2, 2, 1, 5), (3, 3, 99, 4), (4, 4, 1, 4))
    rows = _standings(ctx, None)
    assert [rows[i]["laps_vs_view"] for i in range(1, 5)] == [1, 0, 0, -1]
    assert rows[3]["laps_down"] == 1
    ctx.view_player_id = None
    assert all(r["laps_vs_view"] is None for r in _standings(ctx, None).values())


def test_a_car_a_lap_down_is_told_in_laps_though_the_next_one_is_not() -> None:
    rows = _standings(_race((1, 1, 50, 6), (2, 2, 0, 6), (3, 3, 45, 5)), None)
    assert rows[2]["gap_to_leader_s"] == 500.0 / SPEED_MS
    assert rows[3]["interval_s"] == 550.0 / SPEED_MS
    assert (rows[3]["laps_down"], rows[3]["gap_to_leader_s"]) == (1, None)


def test_a_car_between_the_finish_node_and_the_timing_line_is_not_a_lap_down() -> None:
    """ERR-22: for an update or two it has the start of the ruler and the old lap.

    The second car follows the leader by 300 m. When it passes the finish
    node it is at ``s = 0`` and LFS has not counted its lap yet: a whole
    lap less than a moment before.
    """
    seam = FinishLineSeam()
    # (plid, position, node, lap): the leader is on lap 4, 300 m up the road.
    before = _standings(_race((1, 1, 29, 4), (2, 2, 99, 3)), seam)
    assert before[2]["laps_down"] == 0
    assert before[2]["gap_to_leader_s"] == 300.0 / SPEED_MS

    at_the_node = _standings(_race((1, 1, 30, 4), (2, 2, 0, 3)), seam)
    assert at_the_node[2]["laps_down"] == 0
    assert at_the_node[1]["laps_vs_view"] == 0
    assert at_the_node[2]["gap_to_leader_s"] == 300.0 / SPEED_MS

    counted = _standings(_race((1, 1, 30, 4), (2, 2, 0, 4)), seam)  # IS_LAP: lap 4
    assert counted[2]["gap_to_leader_s"] == 300.0 / SPEED_MS
    further = _standings(_race((1, 1, 31, 4), (2, 2, 1, 4)), seam)
    assert further[2]["laps_down"] == 0
    assert further[2]["gap_to_leader_s"] == 300.0 / SPEED_MS


def test_without_the_seam_that_car_shows_a_lap_down() -> None:
    """What one snapshot alone says: this is the fault the seam mends."""
    _standings(_race((1, 1, 29, 4), (2, 2, 99, 3)), None)
    at_the_node = _standings(_race((1, 1, 30, 4), (2, 2, 0, 3)), None)

    assert at_the_node[2]["laps_down"] == 1


def test_the_car_behind_the_leader_keeps_its_gap_while_the_leader_crosses() -> None:
    """The leader at the finish node with its old lap: the car behind read "no gap"."""
    seam = FinishLineSeam()
    _standings(_race((1, 1, 99, 3), (2, 2, 94, 3)), seam)

    crossing = _standings(_race((1, 1, 0, 3), (2, 2, 95, 3)), seam)

    assert crossing[2]["gap_to_leader_s"] == 50.0 / SPEED_MS
    assert crossing[2]["interval_s"] == 50.0 / SPEED_MS


def test_a_car_whose_lap_is_counted_before_the_finish_node_keeps_its_gap() -> None:
    """In a multiplayer race LFS can count the lap some metres before the node.

    The second car had raced a whole lap more for a moment, and 100 m further
    on it was still credited one: two seconds with no gap to the leader.
    """
    seam = FinishLineSeam()
    _standings(_race((1, 1, 27, 4), (2, 2, 97, 3)), seam)
    for node, lap in ((98, 4), (99, 4), (0, 4), (5, 4), (9, 4), (11, 4)):
        leader = (node + 30) % 100
        row = _standings(_race((1, 1, leader, 4), (2, 2, node, lap)), seam)[2]
        assert row["gap_to_leader_s"] == row["interval_s"] == 300.0 / SPEED_MS, node
        assert row["laps_down"] == 0


def test_the_others_are_not_a_lap_down_when_the_lap_of_the_leader_is_counted_early() -> None:
    seam = FinishLineSeam()
    _standings(_race((1, 1, 97, 3), (2, 2, 92, 3)), seam)
    for node in (98, 99, 0, 4):
        rows = _standings(_race((1, 1, node, 4), (2, 2, (node - 5) % 100, 3)), seam)
        assert rows[2]["laps_down"] == rows[1]["laps_vs_view"] == 0
        assert rows[2]["gap_to_leader_s"] == 50.0 / SPEED_MS


def _from_the_grid(*metres: int) -> RaceContext:
    """A race with each car so many metres past the line; LFS says lap 1 before it too."""
    ctx = _race(
        *(
            (plid, plid, raced // 10 % 100, max(1, raced // 1000 + 1))
            for plid, raced in enumerate(metres, 1)
        )
    )
    ctx.grid_positions = {plid: plid for plid in range(1, len(metres) + 1)}
    return ctx


def test_crossing_the_line_after_the_start_is_not_a_lap() -> None:
    """The cars still on the grid read no gap to the ones 100 m past the line."""
    seam = FinishLineSeam()
    for leader in (-20, -10, 0, 50, 120, 200, 500, 800, 950, 990, 1000, 1050, 1150):
        rows = _standings(_from_the_grid(leader, leader - 140), seam)
        assert rows[2]["gap_to_leader_s"] == 140.0 / SPEED_MS, leader
        assert rows[2]["laps_down"] == rows[1]["laps_vs_view"] == 0


def test_a_car_left_on_the_grid_falls_back_until_it_is_lapped() -> None:
    seam = FinishLineSeam()
    for leader in (-20, 50, 200, 500, 800, 950):
        row = _standings(_from_the_grid(leader, -40), seam)[2]
        assert (row["gap_to_leader_s"], row["laps_down"]) == ((leader + 40) / SPEED_MS, 0)
    row = _standings(_from_the_grid(990, -40), seam)[2]
    assert (row["gap_to_leader_s"], row["laps_down"]) == (None, 1)


def test_the_grid_can_be_known_after_the_first_look() -> None:
    """LFS tells a large field in several packets, before the start."""
    seam = FinishLineSeam()
    ctx = _from_the_grid(-20, -160)
    ctx.grid_positions.clear()
    _standings(ctx, seam)
    for leader in (-20, 40, 120):
        row = _standings(_from_the_grid(leader, leader - 140), seam)[2]
        assert (row["gap_to_leader_s"], row["laps_down"]) == (140.0 / SPEED_MS, 0), leader


@pytest.mark.parametrize("info", [CCI_OOB, CCI_LAG])
def test_a_car_without_a_valid_place_for_a_moment_is_not_back_on_the_grid(info) -> None:
    seam = FinishLineSeam()
    for leader in (-20, 200, 600):
        _standings(_from_the_grid(leader, leader - 100), seam)
    ctx = _from_the_grid(700, 590)
    ctx.last_mci.cars[1].info = info
    assert _standings(ctx, seam)[2]["gap_to_leader_s"] is None
    row = _standings(_from_the_grid(800, 680), seam)[2]
    assert (row["gap_to_leader_s"], row["laps_down"]) == (120.0 / SPEED_MS, 0)


def test_joining_in_the_middle_of_the_first_lap_takes_the_cars_as_they_come() -> None:
    """Where they started is not known, so neither is who has yet to start."""
    seam = FinishLineSeam()
    for node in (40, 60):
        row = _standings(_race((1, 1, node + 20, 1), (2, 2, node, 1)), seam)[2]
        assert (row["gap_to_leader_s"], row["laps_down"]) == (200.0 / SPEED_MS, 0)


def test_a_car_first_seen_on_a_later_lap_has_been_over_the_line() -> None:
    """The grid is known from the start, and the capture may have looked away since."""
    ctx = _race((1, 1, 20, 4), (2, 2, 80, 3))
    ctx.grid_positions = {1: 1, 2: 2}
    row = _standings(ctx, FinishLineSeam())[2]
    assert (row["gap_to_leader_s"], row["laps_down"]) == (400.0 / SPEED_MS, 0)


def test_a_lap_missing_at_first_sight_is_not_missing_for_the_rest_of_the_lap() -> None:
    """Seen first past the finish node, before LFS counted the lap."""
    seam = FinishLineSeam()
    assert _standings(_race((1, 1, 10, 4), (2, 2, 1, 3)), seam)[2]["laps_down"] == 1
    for node in (15, 30, 60):
        row = _standings(_race((1, 1, node + 9, 4), (2, 2, node, 4)), seam)[2]
        assert (row["gap_to_leader_s"], row["laps_down"]) == (90.0 / SPEED_MS, 0), node


def test_the_same_update_seen_twice_changes_nothing() -> None:
    """Snapshots are built more often than IS_MCI reports the cars."""
    seam = FinishLineSeam()
    _standings(_race((1, 1, 30, 4), (2, 2, 99, 3)), seam)
    rows = [_standings(_race((1, 1, 30, 4), (2, 2, 0, 3)), seam) for _ in range(3)]

    assert [row[2]["laps_down"] for row in rows] == [0, 0, 0]
    assert [row[2]["gap_to_leader_s"] for row in rows] == [300.0 / SPEED_MS] * 3


def test_the_credit_ends_when_the_car_drives_on_without_a_new_lap() -> None:
    """A car whose lap LFS never counts is where its lap count says after 100 m."""
    seam = FinishLineSeam()
    assert seam.credit_m(7, 3, 990.0, TRACK_M) == 0.0
    assert seam.credit_m(7, 3, 0.0, TRACK_M) == TRACK_M
    assert seam.credit_m(7, 3, 90.0, TRACK_M) == TRACK_M
    assert seam.credit_m(7, 3, 110.0, TRACK_M) == 0.0
    assert seam.credit_m(7, 3, 120.0, TRACK_M) == 0.0


def test_a_car_put_back_at_the_start_of_the_lap_gets_no_credit() -> None:
    """A reset to the pits from the middle of the lap is not a finish crossing."""
    seam = FinishLineSeam()
    assert seam.credit_m(7, 3, 500.0, TRACK_M) == 0.0
    assert seam.credit_m(7, 3, 20.0, TRACK_M) == 0.0


def test_cars_that_left_are_forgotten() -> None:
    """Back with the same number, nothing is known of where one was."""
    seam = FinishLineSeam()
    _standings(_race((1, 1, 30, 4), (2, 2, 99, 3)), seam)
    _standings(_race((1, 1, 30, 4)), seam)
    assert _standings(_race((1, 1, 30, 4), (2, 2, 0, 3)), seam)[2]["laps_down"] == 1

    assert seam.credit_m(7, 1, 300.0, TRACK_M, from_grid=True) == 0.0
    seam.keep_only([8])
    assert seam.credit_m(7, 1, 800.0, TRACK_M, from_grid=True) == -TRACK_M


# ------------------------------------------- the sectors of the last lap


def test_the_sectors_of_a_lap_are_the_times_between_its_splits_and_the_line() -> None:
    # One split line: two sectors. Two: three. Three: four.
    assert lap_sectors(60_000, {1: 25_000}, 1) == [25_000, 35_000]
    assert lap_sectors(90_500, {1: 30_100, 2: 58_300}, 2) == [30_100, 28_200, 32_200]
    assert lap_sectors(120_000, {1: 30_000, 2: 61_000, 3: 93_000}, 3) == [
        30_000,
        31_000,
        32_000,
        27_000,
    ]
    # The order the splits were noted in does not matter, nor a split the track has not.
    assert lap_sectors(90_500, {2: 58_300, 1: 30_100, 3: 70_000}, 2) == [30_100, 28_200, 32_200]


def test_a_lap_whose_splits_are_not_all_there_has_no_sectors() -> None:
    assert lap_sectors(90_500, {}, 2) is None
    assert lap_sectors(90_500, {1: 30_100}, 2) is None
    assert lap_sectors(90_500, {2: 58_300}, 2) is None
    assert lap_sectors(120_000, {1: 30_000, 3: 93_000}, 3) is None


def test_times_that_do_not_grow_along_the_lap_are_not_sectors() -> None:
    assert lap_sectors(90_500, {1: 58_300, 2: 30_100}, 2) is None  # a split before the one before
    assert lap_sectors(50_000, {1: 30_100, 2: 58_300}, 2) is None  # the lap shorter than a split
    assert lap_sectors(58_300, {1: 30_100, 2: 58_300}, 2) is None  # a sector of no time
    assert lap_sectors(90_500, {1: 0, 2: 58_300}, 2) is None
    assert lap_sectors(3_600_000, {1: 30_100}, 1) is None
    assert lap_sectors(3_600_001, {1: 3_600_000}, 1) is None
    assert lap_sectors(3_600_001, {1: 30_100}, 1) == [30_100, 3_569_901]


def _timed(
    num_splits: int | None, laps: dict[int, list[tuple[int, dict[int, int]]]]
) -> RaceContext:
    """A context with the laps of each car given as ``(lap time, its splits)``."""
    ctx = RaceContext()
    ctx.timing = None if num_splits is None else 0x40 | num_splits
    for plid, done in laps.items():
        ctx.lap_times_ms[plid] = [lap_ms for lap_ms, _splits in done]
        ctx.split_times_ms[plid] = [dict(splits) for _lap_ms, splits in done]
    return ctx


def _complete(ctx: RaceContext, plid: int, lap_ms: int, splits: dict[int, int]) -> None:
    """Car ``plid`` completes a lap, as IS_LAP notes it."""
    ctx.lap_times_ms.setdefault(plid, []).append(lap_ms)
    ctx.split_times_ms.setdefault(plid, []).append(dict(splits))


def _book(ctx: RaceContext) -> SectorBook:
    book = SectorBook()
    book.update(ctx)
    return book


def test_a_car_with_a_single_lap_has_its_best_in_every_sector() -> None:
    # Alone, its bests are the bests of the session too.
    alone = _book(_timed(2, {1: [(90_500, {1: 30_100, 2: 58_300})]}))
    assert alone.num_sectors == 3
    assert alone.sectors_ms(1) == [30_100, 28_200, 32_200]
    assert alone.marks(1) == [SECTOR_SESSION_BEST] * 3
    # Beside a faster car they are its own, and no more.
    both = _book(
        _timed(
            2,
            {
                1: [(90_500, {1: 30_100, 2: 58_300})],
                2: [(88_000, {1: 29_000, 2: 57_000}), (89_000, {1: 29_500, 2: 57_800})],
            },
        )
    )
    assert both.marks(1) == [SECTOR_OWN_BEST] * 3
    assert both.marks(2) == [SECTOR_PLAIN, SECTOR_PLAIN, SECTOR_PLAIN]


def test_the_best_of_the_session_and_the_best_of_the_car_are_told_apart() -> None:
    ctx = _timed(
        2,
        {
            # Sectors 30.0 / 30.0 / 30.0, then 29.0 / 31.0 / 29.5.
            1: [(90_000, {1: 30_000, 2: 60_000}), (89_500, {1: 29_000, 2: 60_000})],
            # 29.5 / 29.5 / 31.0, then 29.4 / 30.5 / 29.0.
            2: [(90_000, {1: 29_500, 2: 59_000}), (88_900, {1: 29_400, 2: 59_900})],
        },
    )
    book = _book(ctx)
    assert book.sectors_ms(1) == [29_000, 31_000, 29_500]
    # The best first sector of them all; slower than its own second; its own best third.
    assert book.marks(1) == [SECTOR_SESSION_BEST, SECTOR_PLAIN, SECTOR_OWN_BEST]
    assert book.sectors_ms(2) == [29_400, 30_500, 29_000]
    # Its own best first (car 1 did 29.0); slower than its own second; the best third.
    assert book.marks(2) == [SECTOR_OWN_BEST, SECTOR_PLAIN, SECTOR_SESSION_BEST]


def test_two_cars_with_the_same_time_in_a_sector_both_hold_it() -> None:
    ctx = _timed(
        1,
        {
            1: [(60_000, {1: 25_000})],
            2: [(61_000, {1: 25_000})],
            3: [(59_000, {1: 26_000})],
        },
    )
    book = _book(ctx)
    assert book.marks(1) == [SECTOR_SESSION_BEST, SECTOR_OWN_BEST]
    assert book.marks(2) == [SECTOR_SESSION_BEST, SECTOR_OWN_BEST]
    assert book.marks(3) == [SECTOR_OWN_BEST, SECTOR_SESSION_BEST]
    # A time that equals the car's own best of before is its best again.
    _complete(ctx, 3, 59_500, {1: 26_000})
    book.update(ctx)
    assert book.marks(3) == [SECTOR_OWN_BEST, SECTOR_PLAIN]


def test_a_track_with_three_splits_has_four_sectors() -> None:
    book = _book(_timed(3, {7: [(120_000, {1: 30_000, 2: 61_000, 3: 93_000})]}))
    assert book.num_sectors == 4
    assert book.sectors_ms(7) == [30_000, 31_000, 32_000, 27_000]
    assert book.marks(7) == [SECTOR_SESSION_BEST] * 4


def test_a_last_lap_without_all_its_splits_shows_no_sectors_and_is_no_best() -> None:
    ctx = _timed(
        2,
        {
            1: [(90_000, {1: 30_000, 2: 60_000})],
            2: [(91_000, {1: 30_500, 2: 60_800})],
        },
    )
    book = _book(ctx)
    assert book.marks(2) == [SECTOR_OWN_BEST] * 3
    # Car 1 does a lap that would be the best in everything, but a split is missing.
    _complete(ctx, 1, 80_000, {1: 25_000})
    book.update(ctx)
    assert book.sectors_ms(1) is None and book.marks(1) is None
    # Its lap after that one is compared with the lap that had them all.
    _complete(ctx, 1, 89_000, {1: 29_000, 2: 59_500})
    book.update(ctx)
    assert book.sectors_ms(1) == [29_000, 30_500, 29_500]
    assert book.marks(1) == [SECTOR_SESSION_BEST, SECTOR_PLAIN, SECTOR_SESSION_BEST]
    assert book.marks(2) == [SECTOR_OWN_BEST] * 3


@pytest.mark.parametrize("num_splits", [None, 0])
def test_without_split_lines_there_are_no_sectors(num_splits) -> None:
    book = _book(_timed(num_splits, {1: [(90_000, {1: 30_000, 2: 60_000})]}))
    assert book.num_sectors is None
    assert book.sectors_ms(1) is None and book.marks(1) is None


def test_a_car_without_a_lap_has_no_sectors() -> None:
    book = _book(_timed(2, {1: [(90_000, {1: 30_000, 2: 60_000})], 2: []}))
    assert book.sectors_ms(2) is None and book.marks(2) is None
    assert book.sectors_ms(99) is None and book.marks(99) is None
    # Lap times noted by hand, without the splits of the laps: no sectors either.
    ctx = RaceContext()
    ctx.timing = 0x40 | 2
    ctx.lap_times_ms = {1: [90_000, 89_000]}
    assert _book(ctx).sectors_ms(1) is None


def test_the_book_reads_each_lap_once(monkeypatch) -> None:
    ctx = _timed(2, {1: [(90_000, {1: 30_000, 2: 60_000})], 2: [(91_000, {1: 30_500, 2: 60_500})]})
    read: list[int] = []
    real = live_publisher.lap_sectors

    def noting(lap_ms, splits, num_splits):
        read.append(lap_ms)
        return real(lap_ms, splits, num_splits)

    monkeypatch.setattr(live_publisher, "lap_sectors", noting)
    book = SectorBook()
    for _ in range(3):
        book.update(ctx)
        assert book.best_lap_sectors_ms(1, before_last=True) is None
    assert sorted(read) == [90_000, 91_000]
    _complete(ctx, 2, 89_000, {1: 29_000, 2: 59_000})
    for _ in range(3):
        book.update(ctx)
        assert book.best_lap_sectors_ms(2) == [29_000, 30_000, 30_000]
        assert book.best_lap_sectors_ms(2, before_last=True) == [30_500, 30_000, 30_500]
    assert sorted(read) == [89_000, 90_000, 91_000]
    # And says what a book that reads them all at once says.
    fresh = _book(ctx)
    for plid in (1, 2):
        assert book.sectors_ms(plid) == fresh.sectors_ms(plid)
        assert book.marks(plid) == fresh.marks(plid)


def test_a_restart_of_the_race_starts_the_bests_again() -> None:
    ctx = _timed(2, {1: [(87_500, {1: 29_000, 2: 58_000})], 2: [(90_000, {1: 30_000, 2: 60_000})]})
    book = _book(ctx)
    assert book.marks(2) == [SECTOR_OWN_BEST] * 3
    # IS_RST: the context forgets every lap, as ``RaceContext._reset_race_state`` does.
    ctx.lap_times_ms.clear()
    ctx.split_times_ms.clear()
    book.update(ctx)
    assert book.sectors_ms(1) is None and book.marks(2) is None
    assert book.best_lap_sectors_ms(1) is None
    _complete(ctx, 2, 92_000, {1: 31_000, 2: 61_000})
    book.update(ctx)
    assert book.sectors_ms(2) == [31_000, 30_000, 31_000]
    assert book.marks(2) == [SECTOR_SESSION_BEST] * 3, "the bests of the race before are gone"


def test_a_new_player_under_the_number_of_one_that_left_starts_again() -> None:
    ctx = _timed(1, {1: [(60_000, {1: 25_000})], 2: [(62_000, {1: 26_000})]})
    book = _book(ctx)
    assert book.marks(2) == [SECTOR_OWN_BEST, SECTOR_OWN_BEST]
    # Car 1 leaves and another takes its number: the context drops its laps
    # and starts a new list, here already with as many laps as the old one.
    ctx.lap_times_ms[1] = [70_000]
    ctx.split_times_ms[1] = [{1: 30_000}]
    book.update(ctx)
    assert book.sectors_ms(1) == [30_000, 40_000]
    assert book.best_lap_sectors_ms(1) == [30_000, 40_000]
    assert book.best_lap_sectors_ms(1, before_last=True) is None
    assert book.marks(1) == [SECTOR_OWN_BEST, SECTOR_OWN_BEST]
    assert book.marks(2) == [SECTOR_SESSION_BEST, SECTOR_SESSION_BEST]
    # The same when the track turns out to have another number of splits.
    ctx.timing = 0x40 | 2
    book.update(ctx)
    assert book.num_sectors == 3 and book.sectors_ms(1) is None and book.marks(2) is None
    assert book.best_lap_sectors_ms(1) is None


def test_what_the_book_gives_out_is_not_its_own_list() -> None:
    book = _book(_timed(1, {1: [(60_000, {1: 25_000})]}))
    book.sectors_ms(1).clear()
    book.marks(1).clear()
    book.best_lap_sectors_ms(1).clear()
    assert book.sectors_ms(1) == [25_000, 35_000] and book.marks(1) == [SECTOR_SESSION_BEST] * 2


def _timed_race(num_splits: int | None) -> RaceContext:
    """Two cars racing, car 1 in front; both with two laps and their splits."""
    ctx = _timed(
        num_splits,
        {
            1: [(90_000, {1: 30_000, 2: 60_000}), (89_500, {1: 29_000, 2: 60_000})],
            2: [(90_000, {1: 29_500, 2: 59_000}), (88_900, {1: 29_400, 2: 59_900})],
        },
    )
    ctx.track = "BL1"
    ctx.race_in_progress = 1
    ctx.view_player_id = 2
    ctx.last_lap_ms = {1: 89_500, 2: 88_900}
    ctx.last_mci = InSimMCI(
        cars=[_car(plid=1, position=1, lap=3), _car(plid=2, position=2, lap=3, y=-20.0)]
    )
    return ctx


def test_standings_report_only_the_current_penalty_for_each_driver():
    ctx = _timed_race(2)

    def penalties():
        snap = build_snapshot(ctx, armed=True, samples_count=1)
        return {row["plid"]: row["penalty"] for row in snap["standings"]}

    assert penalties() == {1: 0, 2: 0}
    ctx.update(InSimPenalty(1, PENALTY_NONE, PENALTY_DT, reason=4))
    ctx.update(InSimPenalty(2, PENALTY_NONE, PENALTY_30, reason=4))
    assert penalties() == {1: PENALTY_DT, 2: PENALTY_30}
    ctx.update(InSimPenalty(1, PENALTY_DT, PENALTY_NONE, reason=0))
    assert penalties() == {1: 0, 2: PENALTY_30}
    feed(ctx, is_rst(), is_mci(1, 2))
    assert penalties() == {1: 0, 2: 0}


@pytest.mark.parametrize("mode", [0, 1, 2])
def test_driver_events_and_position_flags_are_independent_in_every_session(mode, monkeypatch):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    ctx = new_context()
    feed(ctx, is_mci(1, 2, 3))
    ctx.race_in_progress = mode
    first, second, third = ctx.last_mci.cars
    first.info = CCI_OOB
    second.info = CCI_RETIRED
    ctx.update(InSimHotLapValid(2, HLVC_WALL, 1000, 20, 0, 0, 0, 0))
    ctx.update(InSimPit(3, 0, 0, 0, 0, 1, (0, 0, 0, 0), PSE_FR_DAM))

    def alerts(**kwargs):
        snap = build_snapshot(ctx, armed=True, samples_count=1, monotonic_ts=now, **kwargs)
        return {
            row["plid"]: (row["off_path"], row["retired"], row["events"])
            for row in snap["standings"]
        }

    clear = (False, False, {})
    assert alerts() == {
        1: (True, False, {}),
        2: (False, True, {"incident": "wall"}),
        3: (False, False, {"repair": "repairing", "zones": ["front"]}),
    }
    ctx.update(InSimPitStopFinish(3, 4000))
    assert alerts()[3] == (False, False, {"repair": "repaired", "zones": ["front"]})
    for car in (first, second, third):
        car.info |= CCI_LAG
    assert alerts() == {1: clear, 2: clear, 3: clear}
    for car in (first, second, third):
        car.info &= ~CCI_LAG
    now += 3.0  # Position expired before the incident and repair timers.
    assert alerts() == {1: clear, 2: clear, 3: clear}
    ctx.update(InSimMCI([first, second, third]))
    assert alerts()[2] == (False, True, {"incident": "wall"})
    assert alerts(ended=True) == {1: clear, 2: clear, 3: clear}
    ctx.connected = False
    assert alerts() == {1: clear, 2: clear, 3: clear}


def test_standings_report_only_the_closing_speed_of_the_current_incident(monkeypatch):
    now = 100.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    ctx = new_context()
    feed(ctx, is_mci(1, 2, 3))

    def events():
        snap = build_snapshot(ctx, armed=True, samples_count=1, monotonic_ts=now)
        return {row["plid"]: row["events"] for row in snap["standings"]}

    a, b = (CarContact.parse(bytes([plid]) + bytes(15), 0) for plid in (1, 2))
    ctx.update(InSimCarContact(2.5, 1000, a, b))
    contact = {"incident": "contact", "closing_kmh": 9.0}
    assert events() == {1: contact, 2: contact, 3: {}}

    # The car's 30 m/s speed at the hit is not its 12.5 m/s closing speed.
    now += 0.2
    ctx.update(InSimObjectHit(2, 12.5, 1200, 0, 0, 30, 0, 0, 0, 0, 0, 0, 0))
    now += 0.1
    ctx.update(InSimHotLapValid(1, HLVC_WALL, 1300, 30, 0, 0, 0, 0))
    hit = {"incident": "object", "closing_kmh": 45.0}
    assert events() == {1: contact, 2: hit, 3: {}}

    # Once the first impact expires, HLV has no closing speed of its own.
    now = 105.1
    feed(ctx, is_mci(1, 2, 3))
    assert events() == {1: {"incident": "wall"}, 2: hit, 3: {}}


def test_the_standings_carry_the_sectors_of_each_car_and_their_marks() -> None:
    snap = build_snapshot(_timed_race(2), armed=True, samples_count=1)
    assert snap["num_sectors"] == 3
    assert snap["view_previous_best_sectors_ms"] is snap["qualifying_ref_sectors_ms"] is None
    rows = {row["plid"]: row for row in snap["standings"]}
    assert rows[1]["best_lap_sectors_ms"] == [29_000, 31_000, 29_500]
    assert rows[2]["best_lap_sectors_ms"] == [29_400, 30_500, 29_000]
    assert rows[1]["sectors_ms"] == [29_000, 31_000, 29_500]
    assert rows[1]["sector_marks"] == [2, 0, 1]
    assert rows[2]["sectors_ms"] == [29_400, 30_500, 29_000]
    assert rows[2]["sector_marks"] == [1, 0, 2]
    json.dumps(snap)


@pytest.mark.parametrize(
    ("count", "splits", "expected"),
    [
        (0, [(1, 21_000)], None),
        (1, [(1, 21_000), (2, 45_000)], [21_000]),
        (2, [(2, 45_000)], None),
        (2, [(1, 0), (2, 45_000)], None),
        (2, [(1, 21_000), (2, 3_600_000)], [21_000]),
        (3, [(1, 21_000), (3, 73_000)], [21_000]),
        (3, [(1, 21_000), (2, 21_000), (3, 73_000)], [21_000]),
        (3, [(1, 21_000), (2, 45_000), (3, 40_000)], [21_000, 24_000]),
        (3, [(1, 21_000), (2, 45_000), (3, 73_000)], [21_000, 24_000, 28_000]),
    ],
)
def test_current_sectors_stop_at_the_first_missing_or_invalid_split(count, splits, expected):
    ctx = RaceContext(connected=True)
    feed(ctx, is_rst(timing=0x40 | count), is_mci(7), *(is_spx(7, n, ms) for n, ms in splits))
    row = build_snapshot(ctx, armed=True, samples_count=1)["standings"][0]
    assert row["current_sectors_ms"] == expected
    assert row["current_sector_marks"] == ([2] * len(expected) if expected else None)
    assert row["sectors_ms"] is row["sector_marks"] is None


def test_provisional_marks_compare_all_current_splits_without_changing_records():
    ctx = _timed_race(2)
    ctx.connected = True
    feed(ctx, is_mci(1, 2, lap=3))
    book = _book(ctx)

    def rows():
        return build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)["standings"]

    original = rows()
    feed(ctx, is_spx(1, 1, 29_000), is_spx(1, 2, 58_500))
    assert rows()[0]["current_sector_marks"] == [2, 2]
    # A faster S1 by the other car demotes car 1 to a personal best.
    feed(ctx, is_spx(2, 1, 28_500), is_spx(2, 2, 60_000))
    first, second = rows()
    assert first["current_sectors_ms"] == [29_000, 29_500]
    assert first["current_sector_marks"] == [1, 2]
    assert second["current_sectors_ms"] == [28_500, 31_500]
    assert second["current_sector_marks"] == [2, 0]
    for old, new in zip(original, (first, second), strict=True):
        assert old["sectors_ms"] == new["sectors_ms"]
        assert old["sector_marks"] == new["sector_marks"]
    # A tie counts for both, and provisional times from an abandoned
    # lap must not become records for later laps.
    feed(ctx, is_spx(2, 2, 58_000))
    assert rows()[1]["current_sector_marks"] == [2, 2]
    assert rows()[0]["current_sector_marks"] == [1, 2]
    ctx.update(InSimPlayerTelepit(2))
    assert rows()[0]["current_sector_marks"] == [2, 2]
    assert book.marks(1) == original[0]["sector_marks"]


def test_current_sectors_are_not_carried_across_the_line_a_finish_or_restart():
    ctx = RaceContext(connected=True, race_in_progress=1)
    book = SectorBook()

    def row(**kwargs):
        return build_snapshot(ctx, armed=True, samples_count=1, sector_book=book, **kwargs)[
            "standings"
        ][0]

    feed(ctx, is_rst(), is_lap(7, laps_done=1), is_mci(7, lap=2), is_spx(7, 1, 28_000))
    assert row()["current_sectors_ms"] == [28_000]
    assert row(ended=True)["current_sectors_ms"] is None
    assert row(monotonic_ts=1e15)["current_sectors_ms"] is None
    assert row(monotonic_ts=1e15)["current_sector_marks"] is None
    # MCI crosses first. The pending S1 belongs to the previous lap.
    feed(ctx, is_mci(7, lap=3))
    assert row()["current_sectors_ms"] is row()["current_sector_marks"] is None
    feed(ctx, is_lap(7, laps_done=2))
    assert ctx.last_split_ms[7][1] == 28_000
    assert row()["current_sectors_ms"] is None
    # IS_LAP crosses first this time. Wait for the matching MCI lap.
    feed(ctx, is_lap(7, laps_done=3), is_spx(7, 1, 27_000))
    assert row()["current_sectors_ms"] is None
    feed(ctx, is_mci(7, lap=4))
    assert row()["current_sectors_ms"] == [27_000]
    ctx.update(InSimFinish(7, 270_000, 90_000, 0, 0, 3, 0))
    assert row()["current_sectors_ms"] is row()["current_sector_marks"] is None
    feed(ctx, is_rst(), is_mci(7))
    assert row()["current_sectors_ms"] is row()["current_sector_marks"] is None


@pytest.mark.parametrize("done", [1, 3])
def test_race_sectors_wait_for_the_lap_and_position_packets_to_agree(done) -> None:
    ctx = _timed_race(2)
    book = SectorBook()
    ctx.race_laps_done = {1: 2, 2: done}
    waiting = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)["standings"]
    assert waiting[1]["sectors_ms"] is waiting[1]["sector_marks"] is None
    ctx.race_laps_done[2] = 2
    ready = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)["standings"]
    assert ready[1]["sectors_ms"] == [29_400, 30_500, 29_000]
    assert ready[1]["sector_marks"] == [1, 0, 2]
    assert waiting[0] == ready[0]
    assert waiting[1] == dict(ready[1], sectors_ms=None, sector_marks=None)


@pytest.mark.parametrize(
    ("in_progress", "laps", "mode", "first"),
    [
        (1, 0, "practice", 2),  # IS_STA in a running local practice session
        (2, 0, "qualifying", 2),
        (1, 5, "race", 1),
        (1, 191, "race", 1),  # one hour
        (1, None, "race", 1),
    ],
)
def test_session_mode_and_standings_follow_the_event_type(in_progress, laps, mode, first):
    ctx = _timed_race(2)  # Car 1 leads on track, car 2 has the faster lap.
    ctx.race_in_progress = in_progress
    ctx.race_laps = laps
    snap = build_snapshot(ctx, armed=True, samples_count=1)
    assert snap["session_mode"] == mode
    assert snap["standings"][0]["plid"] == first
    if mode == "practice":
        assert snap["view_previous_best_sectors_ms"] == [29_500, 29_500, 31_000]
        assert snap["qualifying_ref_sectors_ms"] is None


def test_the_sectors_are_there_in_qualifying_and_in_practice_too() -> None:
    for race_in_progress in (2, 0):
        ctx = _timed_race(2)
        ctx.race_in_progress = race_in_progress
        ctx.race_laps_done[2] = 1  # only races need to align the absolute lap numbers
        snap = build_snapshot(ctx, armed=True, samples_count=1)
        rows = {row["plid"]: row for row in snap["standings"]}
        assert snap["num_sectors"] == 3
        assert rows[2]["sectors_ms"] == [29_400, 30_500, 29_000]
        assert rows[2]["sector_marks"] == [1, 0, 2]
        # Car 2 has just gone faster. Compare with its previous best.
        assert snap["view_previous_best_sectors_ms"] == [29_500, 29_500, 31_000]
        assert rows[2]["best_lap_sectors_ms"] == [29_400, 30_500, 29_000]
        if race_in_progress == 0:
            assert snap["qualifying_ref_sectors_ms"] is None


@pytest.mark.parametrize("mode", [1, 2])
def test_untimed_out_lap_keeps_its_number_but_sets_no_times(mode) -> None:
    ctx = RaceContext(connected=True)
    feed(ctx, is_rst(timing=0x42), is_mci(7), is_spx(7, 1, 3_600_000))
    ctx.race_in_progress = mode
    ctx.race_laps = 0
    ctx.view_player_id = 7
    book = SectorBook()

    def snapshot():
        return build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)

    # FE1 practice and qualifying report exactly one hour on the way out.
    row = snapshot()["standings"][0]
    assert row["current_sectors_ms"] is row["current_sector_marks"] is None
    feed(ctx, is_lap(7, ltime=3_600_000, etime=62_385), is_mci(7, lap=2))
    snap = snapshot()
    row = snap["standings"][0]
    assert snap["last_lap_ms"] is row["last_lap_ms"] is None
    assert snap["best_lap_ms"] is row["best_lap_ms"] is None
    assert row["sectors_ms"] is row["sector_marks"] is row["best_lap_sectors_ms"] is None
    assert all(value is None for value in snap["lap_averages_ms"].values())
    assert ctx.lap_count[7] == ctx.race_laps_done[7] == 1
    assert ctx.lap_times_ms[7] == [3_600_000]
    assert ctx.split_times_ms[7] == [{1: 3_600_000}]

    feed(ctx, is_spx(7, 1, 29_000), is_spx(7, 2, 60_000))
    feed(ctx, is_lap(7, ltime=90_000, etime=152_385, laps_done=2), is_mci(7, lap=3))
    snap = snapshot()
    row = snap["standings"][0]
    assert snap["best_lap_ms"] == row["last_lap_ms"] == 90_000
    assert row["best_lap_sectors_ms"] == [29_000, 31_000, 30_000]
    assert snap["lap_averages_ms"] == {"stint": 90_000, "clean": 90_000, "total": 90_000}


@pytest.mark.parametrize("mode", [0, 2])
@pytest.mark.parametrize("untimed", [0, 3_600_000])
def test_untimed_lap_cannot_take_first_place_or_replace_a_personal_best(mode, untimed) -> None:
    ctx = _timed_race(2)
    ctx.race_in_progress = mode
    ctx.view_player_id = 1
    book = _book(ctx)
    _complete(ctx, 1, untimed, {1: 29_000, 2: 60_000})
    ctx.last_lap_ms[1] = untimed
    snap = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    leader, second = snap["standings"]
    assert [leader["plid"], second["plid"]] == [2, 1]
    assert snap["best_lap_ms"] == second["best_lap_ms"] == 89_500
    assert second["gap_to_leader_ms"] == second["interval_ms"] == 600
    assert second["sectors_ms"] is None

    # A later lap still has the real personal best as its reference.
    _complete(ctx, 1, 91_000, {1: 30_000, 2: 61_000})
    ctx.last_lap_ms[1] = 91_000
    later = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    assert later["view_previous_best_sectors_ms"] == [29_000, 31_000, 29_500]
    assert later["lap_averages_ms"] == {"stint": 90_250, "clean": 90_167, "total": 90_167}
    assert ctx.lap_times_ms[1] == [90_000, 89_500, untimed, 91_000]


def test_qualifying_waits_for_a_timed_lap_before_using_a_car_as_reference() -> None:
    ctx = _timed_race(2)
    ctx.race_in_progress = 2
    ctx.view_player_id = 3
    ctx.last_mci.cars.append(_car(plid=3, position=3, lap=2))
    _complete(ctx, 3, 0, {})
    ctx.last_lap_ms[3] = 0
    book = SectorBook()
    waiting = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    last = waiting["standings"][-1]
    assert last["plid"] == 3
    assert waiting["best_lap_ms"] is last["best_lap_ms"] is None
    assert last["gap_to_leader_ms"] is last["interval_ms"] is None
    assert all(value is None for value in waiting["lap_averages_ms"].values())

    _complete(ctx, 3, 87_000, {1: 28_000, 2: 57_000})
    ctx.last_lap_ms[3] = 87_000
    ctx.view_player_id = 2
    ready = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    assert ready["standings"][0]["plid"] == 3
    assert ready["standings"][0]["best_lap_ms"] == 87_000
    assert ready["qualifying_ref_sectors_ms"] == [28_000, 29_000, 30_000]


@pytest.mark.parametrize("plid", [1, 2, 3])
def test_qualifying_uses_the_fastest_real_lap_of_the_first_other_car(plid) -> None:
    ctx = _timed_race(2)
    ctx.race_in_progress = 2
    ctx.view_player_id = plid
    # Car 3 ranks second on time despite being third on track. The second
    # lap has a faster first sector but cannot supply part of the reference.
    ctx.last_mci.cars.append(_car(plid=3, position=3, lap=3))
    _complete(ctx, 3, 89_100, {1: 28_300, 2: 58_300})
    _complete(ctx, 3, 92_000, {1: 27_800, 2: 61_000})
    ctx.last_lap_ms[3] = 92_000
    snap = build_snapshot(ctx, armed=True, samples_count=1)
    assert [row["plid"] for row in snap["standings"]] == [2, 3, 1]
    assert snap["standings"][1]["best_lap_sectors_ms"] == [28_300, 30_000, 30_800]
    expected = [28_300, 30_000, 30_800] if plid == 2 else [29_400, 30_500, 29_000]
    assert snap["qualifying_ref_sectors_ms"] == expected


def test_missing_splits_of_the_fastest_lap_never_fall_back_to_a_slower_one() -> None:
    ctx = _timed_race(2)
    ctx.race_in_progress = 2
    book = SectorBook()
    for plid in (1, 2):
        _complete(ctx, plid, 85_000, {1: 28_000})
        _complete(ctx, plid, 91_000, {1: 28_500, 2: 60_000})
        ctx.last_lap_ms[plid] = 91_000
    snap = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    assert snap["view_previous_best_sectors_ms"] is snap["qualifying_ref_sectors_ms"] is None
    assert all(row["best_lap_sectors_ms"] is None for row in snap["standings"])
    # Another real lap with the same fastest time can supply its own sectors.
    _complete(ctx, 1, 85_000, {1: 28_000, 2: 57_000})
    ctx.last_lap_ms[1] = 85_000
    snap = build_snapshot(ctx, armed=True, samples_count=2, sector_book=book)
    assert snap["qualifying_ref_sectors_ms"] == [28_000, 29_000, 28_000]


def test_qualifying_alone_does_not_compare_the_viewed_car_to_itself() -> None:
    ctx = _timed_race(2)
    ctx.race_in_progress = 2
    ctx.last_mci = InSimMCI(cars=[_car(plid=2, position=1, lap=3)])
    snap = build_snapshot(ctx, armed=True, samples_count=1)
    assert snap["view_previous_best_sectors_ms"] == [29_500, 29_500, 31_000]
    assert snap["qualifying_ref_sectors_ms"] is None


@pytest.mark.parametrize("num_splits", [None, 0])
def test_the_standings_of_a_track_without_split_lines_have_no_sectors(num_splits) -> None:
    snap = build_snapshot(_timed_race(num_splits), armed=True, samples_count=1)
    assert snap["num_sectors"] is None
    assert [row["sectors_ms"] for row in snap["standings"]] == [None, None]
    assert [row["sector_marks"] for row in snap["standings"]] == [None, None]


def test_the_book_of_the_capture_and_no_book_give_the_same_standings() -> None:
    ctx = _timed_race(2)
    book = SectorBook()
    kept = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    assert kept["standings"] == build_snapshot(ctx, armed=True, samples_count=1)["standings"]
    _complete(ctx, 1, 87_200, {1: 28_900, 2: 58_000})  # 28.9 / 29.1 / 29.2
    kept = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    assert kept["standings"] == build_snapshot(ctx, armed=True, samples_count=1)["standings"]
    assert kept["standings"][0]["sector_marks"] == [2, 2, 1]
    # Before the cars are reported there are no standings, and the sectors are known.
    ctx.last_mci = None
    waiting = build_snapshot(ctx, armed=True, samples_count=1, sector_book=book)
    assert waiting["standings"] == [] and waiting["num_sectors"] == 3


# ---------------------------------------------------------------- I/O


def test_write_snapshot_atomic_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "live.json"
    snap = {"ts": 0.0, "armed": True, "samples": 1, "cars": []}
    write_snapshot_atomic(target, snap)
    assert target.exists()
    assert json.loads(target.read_text(encoding="utf-8")) == snap

    # Overwriting must still work (os.replace handles existing target).
    snap2 = dict(snap, samples=2)
    write_snapshot_atomic(target, snap2)
    assert json.loads(target.read_text(encoding="utf-8")) == snap2


def test_write_snapshot_atomic_creates_parent_dir(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "deeper" / "live.json"
    write_snapshot_atomic(target, {"hello": "world"})
    assert target.exists()
    assert json.loads(target.read_text(encoding="utf-8")) == {"hello": "world"}


def test_module_exposes_expected_public_api() -> None:
    for name in (
        "FinishLineSeam",
        "RadarCar",
        "SectorBook",
        "lap_sectors",
        "project_to_local",
        "build_radar_cars",
        "build_snapshot",
        "write_snapshot_atomic",
    ):
        assert hasattr(live_publisher, name), name


def test_laps_to_go_of_a_race_over_a_number_of_laps():
    ctx = new_context()  # a race of 5 laps, car 1 viewed
    assert live_publisher.race_laps_to_go(ctx, 1) == 5
    ctx.lap_count[1] = 2
    assert live_publisher.race_laps_to_go(ctx, 1) == 3
    assert live_publisher.race_laps_to_go(ctx, 7) == 5  # another car, no lap yet
    ctx.lap_count[1] = 5
    assert live_publisher.race_laps_to_go(ctx, 1) is None  # it has finished
    assert live_publisher.race_laps_to_go(ctx, None) is None
    assert live_publisher.race_laps_to_go(None, 1) is None


def test_a_late_connection_can_see_the_race_lap_before_its_first_lap_packet():
    ctx = new_context()
    ctx.last_mci = InSimMCI(cars=[_car(plid=2, lap=5), _car(plid=1, lap=4)])
    assert live_publisher.race_laps_to_go(ctx, 1) == 2  # laps 4 and 5
    assert live_publisher.race_laps_to_go(ctx, 2) == 1
    assert ctx.lap_count == {}


@pytest.mark.parametrize(
    ("race_in_progress", "race_laps", "to_go"),
    [
        (1, 3, 3),
        (1, 100, 100),  # LFS's code for 100 laps
        (1, 110, 200),  # and for 200
        (1, 191, None),  # a race of one hour: no number of laps to go
        (1, 0, None),  # practice
        (2, 5, None),  # qualifying
        (0, 5, None),  # no race in progress
    ],
)
def test_laps_to_go_only_in_a_race_by_laps(race_in_progress, race_laps, to_go):
    ctx = new_context()
    ctx.race_in_progress = race_in_progress
    ctx.race_laps = race_laps
    assert live_publisher.race_laps_to_go(ctx, 1) == to_go


def test_a_radar_car_says_which_way_it_points_against_the_view_car() -> None:
    """Headings turn anticlockwise: a car turned to our left has a positive one."""
    view = _car(plid=1, heading_rad=math.radians(170.0))
    same = _car(plid=2, x=3.0, heading_rad=math.radians(170.0))
    left = _car(plid=3, x=6.0, heading_rad=math.radians(-160.0))  # 30 degrees on, across ±180
    right = _car(plid=4, x=9.0, heading_rad=math.radians(125.0))

    cars = {car.plid: car for car in build_radar_cars(view, [view, same, left, right])}

    assert cars[1].is_view and cars[1].relative_heading_rad == 0.0
    assert math.degrees(cars[2].relative_heading_rad) == pytest.approx(0.0, abs=1e-9)
    assert math.degrees(cars[3].relative_heading_rad) == pytest.approx(30.0)
    assert math.degrees(cars[4].relative_heading_rad) == pytest.approx(-45.0)


# ---------------------------------------------------------------------------
# The stint average and the laps the pit lane touched
# ---------------------------------------------------------------------------


def _laps_with_a_stop(box: str, *, done_before: int = 0) -> RaceContext:
    """Car 1 drives six laps with a stop; ``done_before`` laps were driven before we joined.

    Laps of 90 s, apart from the first (95 s), the lap into the pits (100 s)
    and the lap out of them (120 s). The finish line runs across the pit lane.
    """
    ctx = RaceContext()
    ctx.race_in_progress = 1
    feed(ctx, is_npl(1))
    ctx.view_player_id = 1

    def lap(number: int, ms: int) -> None:
        feed(ctx, is_lap(1, ltime=ms, etime=ms * number, laps_done=done_before + number))

    def stop(laps_done: int) -> None:
        ctx.update(InSimPit(1, done_before + laps_done, 0, 27, 0, 1, (255, 0, 2, 1), 0))

    lap(1, 95_000)
    lap(2, 90_000)
    if box == "before the line":
        lap(3, 90_000)
        ctx.update(InSimPitLane(1, PITLANE_ENTER))
        stop(3)
        lap(4, 100_000)  # crossed on the way out of the box
        ctx.update(InSimPitLane(1, PITLANE_EXIT))
        lap(5, 120_000)
    else:
        ctx.update(InSimPitLane(1, PITLANE_ENTER))
        lap(3, 100_000)  # crossed on the way to the box
        stop(3)
        ctx.update(InSimPitLane(1, PITLANE_EXIT))
        lap(4, 120_000)
        lap(5, 90_000)
    lap(6, 90_600)
    return ctx


def _stint_average(ctx: RaceContext) -> int | None:
    snap = build_snapshot(ctx, armed=True, samples_count=1)
    return snap["lap_averages_ms"]["stint"]


@pytest.mark.parametrize(
    ("box", "pit_laps", "average"),
    [
        ("before the line", {4, 5}, (90_000 + 90_000 + 90_600) // 3),
        ("after the line", {3, 4}, (90_000 + 90_000 + 90_600) // 3),
    ],
)
def test_the_stint_average_leaves_out_the_laps_the_pit_lane_touched(box, pit_laps, average) -> None:
    """The lap of a stop was LapsDone of IS_PIT, and the lap after it.

    That is right for a box after the finish line. With the box before it,
    the last flying lap was thrown out and the lap out of the pits kept.
    """
    ctx = _laps_with_a_stop(box)

    assert ctx.pit_laps[1] - {1} == pit_laps
    assert _stint_average(ctx) == average


def test_the_laps_of_a_stop_are_found_after_joining_a_race_under_way() -> None:
    """LapsDone counts from the start of the race and the list of laps from when we joined."""
    ctx = _laps_with_a_stop("after the line", done_before=20)

    assert _stint_average(ctx) == (90_000 + 90_000 + 90_600) // 3


def test_a_drive_through_takes_its_laps_out_of_the_stint_average() -> None:
    ctx = RaceContext()
    ctx.race_in_progress = 1
    feed(ctx, is_npl(1))
    ctx.view_player_id = 1
    for number, ms in enumerate((95_000, 90_000, 90_400), start=1):
        feed(ctx, is_lap(1, ltime=ms, etime=ms * number, laps_done=number))
    ctx.update(InSimPitLane(1, PITLANE_DT))
    feed(ctx, is_lap(1, ltime=104_000, etime=400_000, laps_done=4))  # the line, inside the lane
    ctx.update(InSimPitLane(1, PITLANE_EXIT))
    feed(ctx, is_lap(1, ltime=97_000, etime=500_000, laps_done=5))
    feed(ctx, is_lap(1, ltime=90_200, etime=600_000, laps_done=6))

    assert _stint_average(ctx) == (90_000 + 90_400 + 90_200) // 3


def test_the_pit_laps_of_a_car_go_with_its_laps() -> None:
    ctx = _laps_with_a_stop("before the line")
    assert ctx.pit_laps[1]

    feed(ctx, is_rst())  # another race: the laps start again

    assert ctx.lap_times_ms == {} and ctx.pit_laps == {}
