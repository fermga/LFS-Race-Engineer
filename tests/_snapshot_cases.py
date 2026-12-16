"""Inputs for the live snapshot contract tests: three race situations."""

from __future__ import annotations

from typing import Any

from lfs_telemetry.telemetry.protocol.insim import PitStopRecord, RaceContext
from lfs_telemetry.telemetry.protocol.packets import CompCar, InSimMCI
from tests._capture_sim import feed
from tests._fake_insim import is_npl

TRACK_M = 1000.0
NODE_TO_S_M = [10.0 * node for node in range(100)]


def car(plid: int, *, node: int, lap: int, position: int, speed_ms: float, x: float, y: float):
    return CompCar(
        node=node,
        lap=lap,
        player_id=plid,
        position=position,
        info=0,
        x_m=x,
        y_m=y,
        z_m=0.0,
        speed_ms=speed_ms,
        direction_rad=0.0,
        heading_rad=0.5,
        ang_vel_rads=0.0,
    )


def _pit(plid: int, laps_done: int) -> PitStopRecord:
    return PitStopRecord(
        player_id=plid,
        laps_done=laps_done,
        fuel_add=10,
        penalty=0,
        num_stops=1,
        tyres=(2, 2, 2, 2),
        work=0,
        work_labels=(),
        flags=0,
        stop_time_ms=8000,
    )


def context(race_in_progress: int) -> RaceContext:
    """Three cars; car 2 is viewed. Car 3 leads, car 1 is a lap down, car 4 is off the path."""
    ctx = RaceContext()
    ctx.connected = True
    ctx.track = "BL1"
    ctx.weather = 1
    ctx.race_in_progress = race_in_progress
    feed(
        ctx,
        is_npl(1, pname=b"Ann"),
        is_npl(2, pname=b"^1Bo"),
        is_npl(3, pname=b"Cy"),
    )
    ctx.view_player_id = 2
    ctx.lap_count = {1: 3, 2: 4, 3: 4}
    ctx.last_lap_ms = {1: 62_000, 2: 60_500, 3: 60_100}
    ctx.lap_times_ms = {
        1: [63_000, 62_500, 62_000],
        2: [61_000, 60_200, 60_900, 60_500],
        3: [60_800, 60_000, 60_300, 60_100],
    }
    ctx.pit_stops.append(_pit(2, 2))
    ctx.pit_stops.append(_pit(1, 1))
    ctx.pit_lane = {1: 1, 3: 0}
    ctx.last_mci = InSimMCI(
        cars=[
            car(1, node=80, lap=3, position=3, speed_ms=40.0, x=-30.0, y=5.0),
            car(2, node=20, lap=5, position=2, speed_ms=50.0, x=0.0, y=0.0),
            car(3, node=45, lap=5, position=1, speed_ms=55.0, x=12.0, y=40.0),
            car(4, node=500, lap=5, position=0, speed_ms=0.2, x=300.0, y=300.0),
        ]
    )
    return ctx


SAMPLE_FIELDS: dict[str, Any] = {
    "armed": True,
    "samples_count": 1234,
    "current_lap_ms": 23_456,
    "last_sample_speed_ms": 48.123456,
    "last_sample_rpm": 6543.21,
    "last_sample_gear": 4,
    "last_sample_fuel_pct": 43.21987,
    "last_sample_throttle": 0.98765,
    "last_sample_brake": 0.01234,
    "last_sample_clutch": 0.5,
    "last_sample_handbrake": 0.0,
    "last_sample_accel_lat_ms2": 7.123456,
    "last_sample_accel_lon_ms2": -2.5,
    "last_sample_max_slip": 0.61234,
    "last_sample_max_slip_ratio": 0.123456,
    "last_sample_tyres": [
        {
            "corner": "RL",
            "temp_c": 61.26,
            "slip_frac": 0.12345,
            "slip_ratio": 0.03333,
            "load_n": 3001.27,
            "tan_slip": -0.012345,
            "fx_n": 100.55,
            "fy_n": -200.25,
            "touching": True,
        },
        {"corner": None, "temp_c": None},
        {"corner": "FL", "temp_c": "hot"},
    ],
    "monotonic_ts": 987.654321,
    "delta_to_best_ms": -321,
    "predicted_lap_ms": 60_123,
    "spb_ms": 59_876,
    "fuel_laps_remaining": 12.3456,
    "fuel_burn_pct_per_lap": 3.14159,
    "ghost_node": 22,
    "last_sample_pit_limiter": False,
    "speed_delta_ms_vs_best": 1.2345,
    "node_to_s_m": NODE_TO_S_M,
    "track_length_m": TRACK_M,
}
