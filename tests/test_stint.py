"""Tests for StintTelemetry multi-lap aggregator."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry, StintTelemetry
from lfs_telemetry.telemetry.protocol.packets import WHEEL_ORDER
from tests.synth import HEADING_EAST, world_motion


def _synthetic_lap_df(
    *,
    n: int = 600,
    fuel_start: float = 0.50,
    fuel_end: float = 0.45,
    speed_ms: float = 30.0,
) -> pd.DataFrame:
    """Build a minimal but enrich-compatible lap DataFrame at 100 Hz."""
    t_ms = np.arange(n, dtype=np.int64) * 10
    fuel = np.linspace(fuel_start, fuel_end, n)
    cols: dict[str, np.ndarray] = {
        "time_ms": t_ms,
        "ang_vel_x": np.zeros(n),
        "ang_vel_y": np.zeros(n),
        "ang_vel_z": np.full(n, 0.05),
        "pitch": np.zeros(n),
        "roll": np.zeros(n),
        # Driving east (world +X): OutSim reports velocity and acceleration
        # in world axes, with a little acceleration forwards and to the left.
        **world_motion(n, heading=HEADING_EAST, v_long=speed_ms, a_long=0.5, a_lat=-0.3),
        "accel_z": np.zeros(n),
        "vel_z": np.zeros(n),
        "pos_x": np.arange(n, dtype=float),
        "pos_y": np.zeros(n),
        "pos_z": np.zeros(n),
        "car": np.array(["FBM"] * n, dtype=object),
        "gear": np.full(n, 4),
        "speed_ms": np.full(n, speed_ms),
        "rpm": np.full(n, 8000.0),
        "throttle": np.full(n, 0.7),
        "brake": np.zeros(n),
        "clutch": np.zeros(n),
        "fuel": fuel,
        "eng_temp_c": np.full(n, 85.0),
        "oil_temp_c": np.full(n, 92.0),
        "oil_pressure_bar": np.full(n, 4.5),
        "turbo_bar": np.zeros(n),
        "og_flags": np.zeros(n, dtype=int),
        "dash_lights": np.zeros(n, dtype=int),
        "show_lights": np.zeros(n, dtype=int),
        "og_player_id": np.ones(n, dtype=int),
        "current_lap_dist_m": np.arange(n, dtype=float),
        "indexed_distance_m": np.arange(n, dtype=float),
        "steer_torque_nm": np.full(n, 5.0),
        "engine_ang_vel_rads": np.full(n, 800.0),
        "max_torque_at_vel_nm": np.full(n, 200.0),
        "input_throttle": np.full(n, 0.7),
        "input_brake": np.zeros(n),
        "input_steer": np.full(n, 0.05),
        "input_clutch": np.zeros(n),
        "input_handbrake": np.zeros(n),
    }
    for c in WHEEL_ORDER:
        cols[f"wheel_{c}_susp_deflect_m"] = np.full(n, 0.02)
        cols[f"wheel_{c}_vertical_load_n"] = np.full(n, 1500.0)
        cols[f"wheel_{c}_slip_ratio"] = np.zeros(n)
        cols[f"wheel_{c}_tan_slip_angle"] = np.zeros(n)
        cols[f"wheel_{c}_x_force_n"] = np.zeros(n)
        cols[f"wheel_{c}_y_force_n"] = np.zeros(n)
        cols[f"wheel_{c}_ang_vel_rads"] = np.full(n, 20.0)
        cols[f"wheel_{c}_lean_rel_road_rad"] = np.zeros(n)
        cols[f"wheel_{c}_air_temp_c"] = np.full(n, 25)
        cols[f"wheel_{c}_slip_fraction"] = np.zeros(n)
        cols[f"wheel_{c}_touching"] = np.ones(n, dtype=int)
        cols[f"wheel_{c}_steer_rad"] = np.zeros(n)
    return pd.DataFrame(cols)


def _make_lap(**kwargs) -> LapTelemetry:
    return LapTelemetry.from_dataframe(_synthetic_lap_df(**kwargs), car="FBM")


def test_stint_from_laps_aggregates_and_trends() -> None:
    laps = [
        _make_lap(fuel_start=0.50, fuel_end=0.45),
        _make_lap(fuel_start=0.45, fuel_end=0.40),
        _make_lap(fuel_start=0.40, fuel_end=0.35),
    ]
    stint = StintTelemetry.from_laps(laps)
    assert len(stint) == 3

    df = stint.per_lap
    assert list(df["lap_index"]) == [1, 2, 3]
    assert (df["car"] == "FBM").all()
    assert df["fuel_pct_used"].between(4.9, 5.1).all()

    trends = stint.trends
    assert trends["num_laps"] == 3
    assert trends["car"] == "FBM"
    assert trends["fuel_pct_per_lap_mean"] == pytest.approx(5.0, abs=0.1)
    assert trends["fuel_laps_remaining"] == pytest.approx(7.0, abs=0.1)
    assert abs(trends["pace_dropoff_s_per_lap"]) < 0.05


def test_stint_to_csv_round_trip(tmp_path: Path) -> None:
    laps = [_make_lap(), _make_lap(fuel_start=0.45, fuel_end=0.40)]
    stint = StintTelemetry.from_laps(laps)
    out = stint.to_csv(tmp_path / "stint_summary.csv")
    df = pd.read_csv(out)
    assert len(df) == 2
    assert "fuel_pct_used" in df.columns


def test_stint_empty_returns_empty_structures() -> None:
    stint = StintTelemetry(laps=[])
    assert len(stint) == 0
    assert stint.per_lap.empty
    assert stint.trends == {}


# ---------------------------------------------------------------------------
# Which laps count (one definition, shared with the live overlay: RED-05)
# ---------------------------------------------------------------------------


def _timed_lap(seconds: float, *, pit_stop: bool = False) -> LapTelemetry:
    """A lap of ``seconds`` at constant speed; ``pit_stop`` ends it in the pits."""
    n = round(seconds * 100)
    df = _synthetic_lap_df(n=n)
    # The same 600 m of track every lap, however long it takes.
    df["indexed_distance_m"] = np.linspace(0.0, 600.0, n)
    df["current_lap_dist_m"] = df["indexed_distance_m"]
    stops = np.zeros(n, dtype=int)
    if pit_stop:
        stops[n // 2 :] = 1  # the stop is counted during this lap
    df["ctx_pit_stop_count"] = stops
    return LapTelemetry.from_dataframe(df, car="FBM")


def test_stint_laps_leave_out_the_laps_into_and_out_of_the_pits() -> None:
    stint = StintTelemetry.from_laps(
        [
            _timed_lap(20.0),
            _timed_lap(20.2),
            _timed_lap(25.0, pit_stop=True),  # in-lap
            _timed_lap(23.0),  # out-lap
            _timed_lap(20.4),
        ]
    )
    assert stint.stint_lap_indices == [1, 2, 5]
    assert stint.clean_lap_indices == [1, 2, 5]
    assert stint.average_lap_time("stint") == pytest.approx((20.0 + 20.2 + 20.4) / 3, abs=0.02)
    assert stint.average_lap_time("total") == pytest.approx(108.6 / 5, abs=0.02)
    assert stint.average_lap_time("rolling", rolling=2) == pytest.approx(20.3, abs=0.02)
    # Trends and the fuel average are about the same laps.
    assert stint.trends["num_laps"] == 3 and stint.trends["num_laps_total"] == 5
    assert stint.trends["excluded_lap_indices"] == [3, 4]
    assert stint.trends["lap_time_mean_s"] == pytest.approx(20.2, abs=0.02)


def test_clean_laps_are_the_valid_stint_laps_within_103_percent_of_the_best() -> None:
    stint = StintTelemetry.from_laps(
        [_timed_lap(20.0), _timed_lap(21.0), _timed_lap(20.1), _timed_lap(20.3)]
    )
    assert stint.clean_lap_indices == [1, 3, 4]  # 21.0 s is 5 % off the best
    stint.mark_lap_invalid(1)
    # Without lap 1 the best is 20.1 s; 21.0 s is still more than 3 % off.
    assert stint.clean_lap_indices == [3, 4]
    assert stint.average_lap_time("clean") == pytest.approx(20.2, abs=0.02)
    assert stint.average_lap_time("stint") == pytest.approx(81.4 / 4, abs=0.02)


# ---------------------------------------------------------------------------
# Order of the laps and what is not a lap (ERR-24)
# ---------------------------------------------------------------------------


def _session_on_disk(folder: Path, speeds: tuple[float, ...]) -> list[Path]:
    """One drive of ``len(speeds)`` laps, each at its own speed, cut into lap files."""
    from tests.lap_builders import LENGTH, drive, row_at, write_capture

    def speed(position_m: float) -> float:
        lap_number = min(max(int(position_m // LENGTH), 0), len(speeds) - 1)
        return speeds[lap_number]

    run = drive(start_m=-30.0, end_m=len(speeds) * LENGTH + 30.0, speed=speed)
    paths = []
    for k in range(len(speeds)):
        rows = run.iloc[row_at(run, k * LENGTH - 20.0) : row_at(run, (k + 1) * LENGTH + 20.0)]
        paths.append(write_capture(folder / f"stint_XFG_lap{k:02d}.csv", rows))
    return paths


def test_laps_are_put_in_the_order_they_were_driven(tmp_path: Path) -> None:
    # Each lap slower than the one before: 20.0 s, 20.8 s, 21.7 s, 22.7 s.
    paths = _session_on_disk(tmp_path, (50.0, 48.0, 46.0, 44.0))
    # The Studio hands over the table selection; here sorted by lap time,
    # slowest first, which is the session backwards.
    stint = StintTelemetry.from_csvs(reversed(paths))

    assert [lap.source_path for lap in stint.laps] == paths
    times = stint.per_lap["lap_time_s"].tolist()
    assert times == sorted(times)
    # The pace falls off by about 0.9 s per lap; read backwards it "improved".
    assert stint.trends["pace_dropoff_s_per_lap"] == pytest.approx(0.9, abs=0.1)


def test_sessions_and_partial_laps_are_shown_but_not_averaged(tmp_path: Path) -> None:
    from tests.lap_builders import LENGTH, as_lap, drive, flying_lap, row_at

    whole_fast = as_lap(flying_lap(speed=lambda s: 50.0, t0_ms=100_000))
    whole_slow = as_lap(flying_lap(speed=lambda s: 40.0, t0_ms=200_000))
    session = as_lap(drive(start_m=-30.0, end_m=3 * LENGTH + 30.0, speed=lambda s: 60.0, t0_ms=0))
    run = flying_lap(speed=lambda s: 80.0, t0_ms=300_000)
    cut_short = as_lap(run.iloc[: row_at(run, 700.0)])
    assert session.facts.is_session and not cut_short.facts.complete

    stint = StintTelemetry.from_laps([whole_fast, whole_slow, session, cut_short])

    # Chronological: the session file started first.
    assert stint.laps == [session, whole_fast, whole_slow, cut_short]
    assert len(stint.per_lap) == 4
    assert stint.per_lap["kind"].tolist() == ["session", "lap", "lap", "lap"]
    assert stint.per_lap["is_flying"].tolist() == [False, True, True, False]
    assert stint.stint_lap_indices == [2, 3]
    assert stint.trends["num_laps"] == 2 and stint.trends["excluded_lap_indices"] == [1, 4]
    assert stint.trends["lap_time_best_s"] == pytest.approx(LENGTH / 50.0, abs=0.02)
    assert stint.average_lap_time("stint") == pytest.approx((20.0 + 25.0) / 2, abs=0.02)
    # Neither has a lap time at all: even the mean of "every lap" is of the two laps.
    assert stint.average_lap_time("total") == pytest.approx((20.0 + 25.0) / 2, abs=0.02)
    best = stint.theoretical_best_lap()
    assert best["n_laps_used"] == 2 and best["excluded_lap_indices"] == [1, 4]
    # The quick partial lap and the quick session do not set any sector.
    assert set(best["best_sector_lap"]) == {2}


def test_a_lap_much_shorter_than_the_others_is_not_a_lap_of_the_stint() -> None:
    # No track code and no crossing of the line in the files: none of them
    # can tell how long the track is. Together they can.
    whole = [_make_lap(n=600) for _ in range(3)]  # 600 m each
    stopped = _make_lap(n=450)  # the capture was stopped at 450 m
    assert stopped.facts.complete, "on its own it looks like a lap"

    stint = StintTelemetry.from_laps([*whole, stopped])
    assert stint.stint_lap_indices == [1, 2, 3]
    assert stint.trends["excluded_lap_indices"] == [4]
    assert stint.average_lap_time("stint") == pytest.approx(6.0, abs=0.02)
