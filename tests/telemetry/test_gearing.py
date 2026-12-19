"""How well the gears use the engine, read from the laps (``telemetry.gearing``)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry import gearing as g
from lfs_telemetry.telemetry.calibrate import CarSpec

#: The engine of the tests: its torque by revs (rad/s) and where it stops.
_REVS = np.array([250.0, 400.0, 550.0, 700.0, 800.0, 840.0])
_TORQUE = np.array([110.0, 128.0, 130.0, 118.0, 100.0, 90.0])
LIMIT = 840.0
#: Its gears: engine rad/s for each m/s of the car, first gear first.
GEARS = (60.0, 40.0, 30.0, 24.0)


def torque(revs: np.ndarray) -> np.ndarray:
    return np.interp(revs, _REVS, _TORQUE)


def peak_revs() -> float:
    revs = np.linspace(_REVS[0], LIMIT, 2000)
    return float(revs[np.argmax(revs * torque(revs))])


def engine_lap(
    scale: float = 1.0,
    *,
    top_ms: float = 33.0,
    name: str = "lap.csv",
    held_at_limit_s: float = 0.0,
) -> LapTelemetry:
    """A lap of runs at full throttle from 12 m/s to ``top_ms``, with the gears scaled.

    The driver shifts up when the next gear gives more power, or at the
    limit of the engine. ``held_at_limit_s`` seconds are spent flat out
    at the highest speed top gear allows.
    """
    runs = [np.linspace(12.0, top_ms, 260) for _ in range(4)]
    speed = np.concatenate([np.concatenate((run, np.linspace(top_ms, 12.0, 40))) for run in runs])
    throttle = np.concatenate([np.concatenate((np.ones(260), np.zeros(40))) for _ in runs])
    ratios = np.array(GEARS) * scale
    if held_at_limit_s:
        capped = 0.999 * LIMIT / ratios[-1]
        count = round(held_at_limit_s * 10)
        speed = np.concatenate((speed, np.full(count, capped)))
        throttle = np.concatenate((throttle, np.ones(count)))
    revs_by_gear = speed[:, None] * ratios[None, :]
    power = np.where(revs_by_gear <= LIMIT, revs_by_gear * torque(revs_by_gear), -1.0)
    gear = np.argmax(power, axis=1) + 1
    revs = revs_by_gear[np.arange(speed.size), gear - 1]
    n = speed.size
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(n) * 100.0,
            "current_lap_dist_m": np.cumsum(speed) * 0.1,
            "speed_ms": speed,
        }
    )
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path(name))
    lap._enriched_cache = raw.assign(
        engine_ang_vel_rads=revs,
        max_torque_at_vel_nm=torque(revs),
        gear_lfs=gear.astype(float),
        throttle=throttle,
    )
    return lap


def test_the_power_curve_is_the_one_the_engine_reported():
    curve = g.power_curve([engine_lap()])
    assert curve is not None
    assert curve.peak_rads == pytest.approx(peak_revs(), rel=0.03)
    assert curve.peak_w == pytest.approx(
        peak_revs() * float(torque(np.array(peak_revs()))), rel=0.02
    )
    assert curve.limit_rads <= LIMIT
    # Nothing under the revs the laps reached, nothing at the limit.
    assert curve.power(np.array([50.0, curve.limit_rads]))[0] == 0.0
    assert curve.power(np.array([curve.limit_rads]))[0] == 0.0
    assert curve.power(np.array([600.0]))[0] == pytest.approx(600.0 * 126.0, rel=0.02)


def test_each_gear_is_measured_as_revs_per_speed():
    ratios = g.gear_ratios([engine_lap()])
    for number, expected in enumerate(GEARS, start=1):
        if number in ratios:
            assert ratios[number] == pytest.approx(expected, rel=1e-3)
    assert len(ratios) >= 3, "the gears the lap was driven in"
    assert g.gear_ratios([engine_lap(1.1)])[3] == pytest.approx(33.0, rel=1e-3)


def test_gears_that_are_too_long_are_seen_and_by_how_much():
    review = g.review_gearing([engine_lap(0.85)])
    assert review is not None
    assert review.best_scale > 1.05, "a shorter final drive keeps more of the engine on tap"
    assert review.gain_pct > 0.5
    assert review.best_power_pct > review.power_pct
    assert review.top_gear_rpm < review.peak_power_rpm, "top gear never gets to the power"


def test_the_final_drive_it_proposes_is_one_it_would_not_change_again():
    long = g.review_gearing([engine_lap(0.85)])
    assert long is not None
    again = g.review_gearing([engine_lap(0.85 * long.best_scale)])
    assert again is not None
    assert abs(again.best_scale - 1.0) <= 0.03
    assert again.gain_pct < 0.5
    assert again.power_pct == pytest.approx(long.best_power_pct, abs=1.0)


def test_a_top_gear_that_runs_out_asks_for_a_longer_final_drive():
    # Flat out at the limit of the engine in top gear for ten seconds a lap.
    review = g.review_gearing([engine_lap(1.12, top_ms=30.0, held_at_limit_s=10.0)])
    assert review is not None
    assert review.best_scale < 0.99
    assert review.gain_pct > 0.5
    assert review.top_gear_rpm == pytest.approx(review.limit_rpm, rel=0.01)


def test_the_top_speed_of_the_lap_stays_within_reach():
    review = g.review_gearing([engine_lap(0.85)])
    assert review is not None
    top_gear = min(g.gear_ratios([engine_lap(0.85)]).values())
    revs_at_top = top_gear * review.best_scale * review.top_speed_ms
    assert revs_at_top <= g.REV_MARGIN * review.limit_rpm * 2 * np.pi / 60 + 1e-6


def test_several_laps_are_read_together():
    one = g.review_gearing([engine_lap(0.9, name="a.csv")])
    three = g.review_gearing([engine_lap(0.9, name=f"{n}.csv") for n in range(3)])
    assert one is not None and three is not None
    assert three.best_scale == pytest.approx(one.best_scale, abs=0.006)
    assert three.full_throttle_s == pytest.approx(3 * one.full_throttle_s, rel=0.01)


def test_a_lap_without_the_engine_block_has_no_review():
    raw = pd.DataFrame({"time_ms": np.arange(500) * 100.0, "speed_ms": np.full(500, 30.0)})
    bare = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path("bare.csv"))
    bare._enriched_cache = raw.assign(throttle=np.ones(500), gear_lfs=np.full(500, 3.0))
    assert g.review_gearing([bare]) is None
    assert g.power_curve([bare]) is None and g.gear_ratios([bare]) == {}
    assert g.review_gearing([]) is None


def test_a_lap_with_hardly_any_full_throttle_or_one_gear_has_no_review():
    lap = engine_lap()
    lap._enriched_cache = lap._enriched_cache.assign(throttle=0.6)
    assert g.review_gearing([lap]) is None
    one_gear = engine_lap()
    one_gear._enriched_cache = one_gear._enriched_cache.assign(gear_lfs=3.0)
    assert g.review_gearing([one_gear]) is None


def test_where_a_wheel_spins_the_engine_is_not_the_limit():
    lap = engine_lap(0.85)
    n = len(lap._enriched_cache)
    spinning = np.zeros(n)
    spinning[: n // 2] = 1.0
    lap._enriched_cache = lap._enriched_cache.assign(wheel_FR_wheelspin=spinning)
    whole, half = g.review_gearing([engine_lap(0.85)]), g.review_gearing([lap])
    assert whole is not None and half is not None
    assert half.full_throttle_s < 0.6 * whole.full_throttle_s
