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


def _timed_lap(seconds: float, *, pit_stop: bool = False, stop_at: float = 0.95) -> LapTelemetry:
    """A lap of ``seconds`` at constant speed; ``pit_stop`` has a stop ``stop_at`` of the way."""
    n = round(seconds * 100)
    df = _synthetic_lap_df(n=n)
    # The same 600 m of track every lap, however long it takes.
    df["indexed_distance_m"] = np.linspace(0.0, 600.0, n)
    df["current_lap_dist_m"] = df["indexed_distance_m"]
    stops = np.zeros(n, dtype=int)
    if pit_stop:
        stops[round(n * stop_at) :] = 1  # the stop is counted during this lap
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


def test_a_box_after_the_finish_line_makes_the_lap_before_the_stop_the_lap_into_the_pits() -> None:
    """Every stop was taken for the end of a lap.

    With the box after the line the car crosses it on its way in: the lap
    into the pits stayed in the averages, and the first flying lap after the
    stop was thrown out as the lap out of them.
    """
    stint = StintTelemetry.from_laps(
        [
            _timed_lap(20.0),
            _timed_lap(20.2),
            _timed_lap(22.0),  # ends in the pit lane
            _timed_lap(26.0, pit_stop=True, stop_at=0.04),  # starts in it: the stop, then out
            _timed_lap(20.4),
        ]
    )
    assert stint.laps[3].summary["pit_stop_at"] == pytest.approx(0.04, abs=0.005)
    assert stint.stint_lap_indices == [1, 2, 5]
    assert stint.trends["excluded_lap_indices"] == [3, 4]
    assert stint.average_lap_time("stint") == pytest.approx((20.0 + 20.2 + 20.4) / 3, abs=0.02)


def test_the_lap_out_of_the_pits_is_the_next_of_the_session_not_the_next_that_is_ticked() -> None:
    """Laps 3, 7 and 8 ticked: the stop of lap 3 threw lap 7 out with it."""
    from tests.lap_builders import as_lap

    def numbered(number: int, seconds: float, **stop: object) -> LapTelemetry:
        return as_lap(_timed_lap(seconds, **stop).raw, name=f"stint_XFG_lap{number:02d}.csv")

    stint = StintTelemetry.from_laps(
        [numbered(3, 25.0, pit_stop=True), numbered(7, 20.0), numbered(8, 20.2)]
    )

    assert stint.lap_indices == [3, 7, 8]
    assert stint.stint_lap_indices == [7, 8]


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


# ---------------------------------------------------------------------------
# What the Stint and Sectors tabs read from the core (ERR-21)
# ---------------------------------------------------------------------------


def _lap_with_tyres(*, end_temp_c: float, slip_ratio: float = 0.05) -> LapTelemetry:
    df = _synthetic_lap_df(n=600)
    for c in WHEEL_ORDER:
        df[f"wheel_{c}_air_temp_c"] = np.linspace(80.0, end_temp_c, len(df))
        df[f"wheel_{c}_slip_ratio"] = slip_ratio
    return LapTelemetry.from_dataframe(df, car="FBM")


def _lap_at_the_limit(share: float, *, wheel: str = "FL") -> LapTelemetry:
    """A lap in which the tyre of ``wheel`` gives all it has for ``share`` of the time."""
    df = _synthetic_lap_df(n=600)
    for c in WHEEL_ORDER:
        df[f"wheel_{c}_slip_fraction"] = 0.20
    df.loc[: round(600 * share) - 1, f"wheel_{wheel}_slip_fraction"] = 1.0
    return LapTelemetry.from_dataframe(df, car="FBM")


def test_the_grip_index_is_the_grip_a_tyre_had_in_hand_over_the_lap() -> None:
    """It was made of 95th percentiles, and on a real lap three of its five terms were full.

    The slip fraction of any lap driven at pace is 1 for more than a
    twentieth of it, so its percentile was always 1. The friction use was
    past its scale too and, on the front tyres of an XFG, so was the slip
    angle: they read 34.0 lap after lap. A tyre at its limit for a tenth of
    a lap and one there for four tenths of it must not read the same.
    """
    brief = StintTelemetry.from_laps([_lap_at_the_limit(0.10)]).per_lap.iloc[0]
    long = StintTelemetry.from_laps([_lap_at_the_limit(0.40)]).per_lap.iloc[0]

    # The slip fraction is the share of the patch that slides: the rest is in hand.
    assert brief["grip_idx_FL"] == pytest.approx(100.0 * (0.10 * 0.0 + 0.90 * 0.80))
    assert long["grip_idx_FL"] == pytest.approx(100.0 * (0.40 * 0.0 + 0.60 * 0.80))
    # The other wheels did the same in both laps.
    for c in ("FR", "RL", "RR"):
        assert brief[f"grip_idx_{c}"] == long[f"grip_idx_{c}"] == pytest.approx(80.0)


def test_the_grip_index_counts_a_wheel_only_while_it_carries_load() -> None:
    df = _synthetic_lap_df(n=600)
    df["wheel_FL_slip_fraction"] = 0.5
    # In the air for half the lap, where LFS reports no slip at all.
    df.loc[:299, ["wheel_FL_slip_fraction", "wheel_FL_touching"]] = 0
    df["wheel_FR_slip_fraction"] = 0.5
    df.loc[:299, ["wheel_FR_slip_fraction", "wheel_FR_vertical_load_n"]] = [0.0, 10.0]
    df["wheel_RL_slip_fraction"] = np.nan
    df["wheel_RR_touching"] = 0
    row = StintTelemetry.from_laps([LapTelemetry.from_dataframe(df, car="FBM")]).per_lap.iloc[0]

    assert row["grip_idx_FL"] == row["grip_idx_FR"] == pytest.approx(50.0)
    assert "grip_idx_RL" not in row.index or np.isnan(row["grip_idx_RL"])
    assert "grip_idx_RR" not in row.index or np.isnan(row["grip_idx_RR"])


def test_the_grip_index_is_the_mean_of_the_figure_of_the_overlay() -> None:
    """One meaning for the grip in hand, live and in the Stint tab."""
    from lfs_telemetry.telemetry.tyre_state import grip_in_hand

    lap = _lap_at_the_limit(0.25)
    row = StintTelemetry.from_laps([lap]).per_lap.iloc[0]
    live = [
        grip_in_hand({"slip_frac": fraction, "load_n": 1500.0, "touching": True})
        for fraction in lap.raw["wheel_FL_slip_fraction"]
    ]

    assert row["grip_idx_FL"] == pytest.approx(100.0 * sum(live) / len(live))


def test_lap_index_is_the_laps_own_number(tmp_path: Path) -> None:
    from tests.lap_builders import flying_lap, write_capture

    paths = []
    for number, speed, t0 in ((3, 42.0, 100_000), (4, 41.6, 200_000), (7, 41.2, 300_000)):
        lap = flying_lap(speed=lambda s, v=speed: v, t0_ms=t0)
        paths.append(write_capture(tmp_path / f"s_XFG_BL1_lap{number:02d}.csv", lap))
    laps = [LapTelemetry.from_csv(p) for p in paths]
    assert [lap.summary["lap_index"] for lap in laps] == [3, 4, 7]

    stint = StintTelemetry.from_laps(laps)
    assert stint.lap_indices == [3, 4, 7]
    assert stint.per_lap["lap_index"].tolist() == [3, 4, 7]
    assert stint.stint_lap_indices == [3, 4, 7]
    assert stint.sector_times_per_lap().index.tolist() == [3, 4, 7]
    stint.mark_lap_invalid(4)
    assert stint.clean_lap_indices == [3, 7]
    assert stint.theoretical_best_lap()["best_sector_lap"] == [3, 3, 3]


def test_lap_index_falls_back_to_the_place_in_the_stint() -> None:
    # Built in memory: no file name, no preamble, no number.
    laps = [_make_lap() for _ in range(3)]
    assert all("lap_index" not in lap.summary for lap in laps)
    assert StintTelemetry.from_laps(laps).lap_indices == [1, 2, 3]

    # Numbers that repeat (laps of two sessions) cannot be used either.
    from tests.lap_builders import as_lap, flying_lap

    frame = flying_lap(speed=lambda s: 40.0)
    two_sessions = [
        as_lap(frame, name="a/s_lap01.csv"),
        as_lap(frame.assign(time_ms=frame["time_ms"] + 60_000), name="a/s_lap02.csv"),
        as_lap(frame, name="b/t_lap01.csv"),
    ]
    stint = StintTelemetry.from_laps(two_sessions)
    assert [lap.summary["lap_index"] for lap in stint.laps] == [1, 2, 1]
    assert stint.lap_indices == [1, 2, 3]


def test_theoretical_best_trace_is_position_and_time_on_the_lap_axis() -> None:
    from tests.lap_builders import LENGTH, as_lap, drive, flying_lap

    def fast_in(third: int):
        return lambda s: 36.0 if (s % LENGTH) // (LENGTH / 3) == third else 30.0

    laps = [as_lap(flying_lap(speed=fast_in(k), t0_ms=k * 100_000)) for k in range(3)]
    stint = StintTelemetry.from_laps(laps)

    position_m, time_s = stint.theoretical_best_trace()

    np.testing.assert_allclose(position_m, [0.0, LENGTH / 3, 2 * LENGTH / 3, LENGTH], atol=0.05)
    assert time_s[0] == 0.0
    assert time_s[-1] == pytest.approx(stint.theoretical_best_lap()["theoretical_best_s"])
    np.testing.assert_allclose(np.diff(time_s), [LENGTH / 3 / 36.0] * 3, atol=0.02)
    # With boundaries of the caller's choice (the split lines, say).
    position_m, time_s = stint.theoretical_best_trace(boundaries_m=[500.0])
    np.testing.assert_allclose(position_m, [0.0, 500.0, LENGTH], atol=0.05)
    assert time_s.shape == position_m.shape

    # Nothing to draw without a flying lap.
    only_a_launch = StintTelemetry.from_laps(
        [as_lap(drive(start_m=-70.0, end_m=LENGTH + 8.0, travelled="zero"))]
    )
    position_m, time_s = only_a_launch.theoretical_best_trace()
    assert position_m.size == 0 and time_s.size == 0


def test_fuel_per_lap_is_a_fraction_of_the_tank() -> None:
    laps = [
        _make_lap(fuel_start=0.50, fuel_end=0.475),
        _make_lap(fuel_start=0.475, fuel_end=0.45),
    ]
    assert laps[0].summary["fuel_used_frac"] == pytest.approx(0.025)
    assert laps[0].summary["fuel_start_frac"] == pytest.approx(0.50)
    assert laps[0].summary["fuel_end_frac"] == pytest.approx(0.475)

    stint = StintTelemetry.from_laps(laps)
    df = stint.per_lap
    assert df["fuel_used_frac"].tolist() == pytest.approx([0.025, 0.025])
    assert df["fuel_end_frac"].tolist() == pytest.approx([0.475, 0.45])
    # The percent columns are the same numbers times 100, once.
    assert df["fuel_pct_used"].tolist() == pytest.approx([2.5, 2.5])
    assert stint.trends["fuel_used_frac_mean"] == pytest.approx(0.025)
    assert stint.trends["fuel_pct_per_lap_mean"] == pytest.approx(2.5)
    assert stint.trends["fuel_laps_remaining"] == pytest.approx(18.0)
    assert stint.fuel_usage["mean_frac"] == pytest.approx(0.025)
    assert stint.fuel_usage["per_lap_frac"] == pytest.approx([0.025, 0.025])


def test_a_lap_with_a_refuel_does_not_count_as_a_lap_that_used_nothing() -> None:
    def lap(levels: np.ndarray) -> LapTelemetry:
        df = _synthetic_lap_df(n=len(levels))
        df["fuel"] = levels
        return LapTelemetry.from_dataframe(df, car="FBM")

    burn = [lap(np.linspace(start, start - 0.04, 600)) for start in (0.30, 0.26, 0.22)]
    # Fourth lap: 0.18 -> 0.16, a stop that adds fuel, then down to 0.56.
    refuel_levels = np.concatenate((np.linspace(0.18, 0.16, 300), np.linspace(0.60, 0.56, 300)))
    stint = StintTelemetry.from_laps([*burn, lap(refuel_levels)])

    df = stint.per_lap
    assert df["refuel"].tolist() == [False, False, False, True]
    assert np.isnan(df["fuel_used_frac"].iloc[3]) and np.isnan(df["fuel_pct_used"].iloc[3])
    assert "fuel_used_frac" not in stint.laps[3].summary and stint.laps[3].summary["refuel"]
    # The mean is that of the three laps that only burnt fuel (4 %), not
    # 3 % with the refuel lap counted as zero.
    assert stint.trends["fuel_pct_per_lap_mean"] == pytest.approx(4.0)
    assert stint.trends["fuel_laps_remaining"] == pytest.approx(0.56 / 0.04)
    assert stint.fuel_usage["mean_pct"] == pytest.approx(4.0)


def test_per_lap_row_keeps_every_group_of_columns() -> None:
    row = StintTelemetry.from_laps([_lap_with_tyres(end_temp_c=100.0)]).per_lap.iloc[0]
    expected = {
        "lap_index", "car", "track", "lap_time_s", "distance_m", "top_speed_kmh",
        "peak_long_g", "peak_lat_g", "is_race_start", "kind", "complete", "is_flying",
        "pit_in_lap", "fuel_start_frac", "fuel_end_frac", "fuel_used_frac", "refuel",
        "fuel_pct_start", "fuel_pct_end", "fuel_pct_used", "ffb_reference_nm",
        "ffb_clip_fraction", "eng_temp_max_c", "eng_temp_end_c", "oil_temp_max_c",
        "oil_temp_end_c", "tc_active_fraction", "abs_active_fraction",
    }  # fmt: skip
    for c in WHEEL_ORDER:
        expected |= {
            f"tyre_work_kj_{c}", f"friction_use_p95_{c}", f"friction_use_max_{c}",
            f"slip_ratio_p95_{c}", f"slip_fraction_p95_{c}", f"tan_slip_p95_{c}",
            f"grip_idx_{c}", f"tyre_temp_mean_c_{c}", f"tyre_temp_max_c_{c}",
            f"tyre_temp_end_c_{c}", f"vert_load_max_n_{c}",
        }  # fmt: skip
    assert expected <= set(row.index)
    assert row["eng_temp_max_c"] == 85.0 and row["oil_temp_end_c"] == 92.0
    assert row["vert_load_max_n_FL"] == 1500.0
