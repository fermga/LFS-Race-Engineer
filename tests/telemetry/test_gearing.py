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
    factors: dict[int, float] | None = None,
) -> LapTelemetry:
    """A lap of runs at full throttle from 12 m/s to ``top_ms``, with the gears scaled.

    The driver shifts up when the next gear gives more power, or at the
    limit of the engine. ``held_at_limit_s`` seconds are spent flat out
    at the highest speed top gear allows. ``factors`` moves single gears
    (gear number -> multiple of its ratio).
    """
    runs = [np.linspace(12.0, top_ms, 260) for _ in range(4)]
    speed = np.concatenate([np.concatenate((run, np.linspace(top_ms, 12.0, 40))) for run in runs])
    throttle = np.concatenate([np.concatenate((np.ones(260), np.zeros(40))) for _ in runs])
    ratios = np.array(GEARS) * scale
    for number, factor in (factors or {}).items():
        ratios[number - 1] *= factor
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


def test_gears_that_waste_the_engine_are_seen_and_moved_one_by_one():
    review = g.review_gears([engine_lap(0.85)])
    assert review is not None
    assert review.gain_pct > 1.0 and review.best_power_pct > review.power_pct
    assert set(review.factors) == {1, 2, 3, 4}
    assert review.factors[3] > 1.05 and review.factors[4] > 1.05, "the long gears get shorter"
    assert all(abs(f - 1.0) <= g.GEAR_SPAN + 1e-6 for f in review.factors.values())
    assert len({round(f, 3) for f in review.factors.values()}) > 1, "not one multiple for all"


def test_the_gears_it_proposes_are_gears_it_would_leave_alone():
    laps = [engine_lap(0.9, name=f"{n}.csv") for n in range(3)]
    first = g.review_gears(laps)
    assert first is not None and first.gain_pct > 1.0
    moved = [engine_lap(0.9, name=f"{n}.csv", factors=first.factors) for n in range(3)]
    again = g.review_gears(moved)
    assert again is not None
    assert again.gain_pct < 0.5
    assert again.power_pct == pytest.approx(first.best_power_pct, abs=0.6)


def test_the_engine_is_kept_at_its_power_at_the_top_speed_of_the_lap():
    # The most top speed the engine can give: top gear at the peak of the power there.
    review = g.review_gears([engine_lap(0.9)])
    assert review is not None
    assert review.top_power_pct > 99.0, "the lap as built: top gear at the power at 33 m/s"
    assert review.best_top_power_pct >= 100.0 * g.TOP_SPEED_POWER - 1e-6
    # ...and with room above it before the engine runs out.
    top_gear = min(g.gear_ratios([engine_lap(0.9)]).values()) * review.factors[4]
    limit = review.limit_rpm * 2 * np.pi / 60
    assert top_gear * review.top_speed_ms * (1 + g.TOP_SPEED_HEADROOM) <= g.REV_MARGIN * limit


def test_a_top_gear_that_runs_out_is_made_longer():
    # Flat out at the limit of the engine in top gear for ten seconds a lap.
    review = g.review_gears([engine_lap(1.12, top_ms=30.0, held_at_limit_s=10.0)])
    assert review is not None
    assert review.top_power_pct == 0.0, "at the limit the engine gives nothing more"
    assert review.factors[4] < 0.99
    assert review.best_top_power_pct > 95.0
    assert review.best_top_gear_rpm < review.top_gear_rpm
    assert review.gain_pct > 5.0


def test_the_lap_needs_no_more_gear_changes_than_it_did():
    for scale in (0.85, 1.0, 1.1):
        review = g.review_gears([engine_lap(scale, top_ms=30.0)])
        assert review is not None
        assert review.best_upshifts <= review.upshifts + 0.5


def test_several_laps_are_read_together():
    one = g.review_gears([engine_lap(0.9, name="a.csv")])
    three = g.review_gears([engine_lap(0.9, name=f"{n}.csv") for n in range(3)])
    assert one is not None and three is not None
    assert three.factors == pytest.approx(one.factors, abs=0.011)
    assert three.full_throttle_s == pytest.approx(3 * one.full_throttle_s, rel=0.01)
    assert three.upshifts == pytest.approx(one.upshifts)


def test_a_lap_without_the_engine_block_has_no_review():
    raw = pd.DataFrame({"time_ms": np.arange(500) * 100.0, "speed_ms": np.full(500, 30.0)})
    bare = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path("bare.csv"))
    bare._enriched_cache = raw.assign(throttle=np.ones(500), gear_lfs=np.full(500, 3.0))
    assert g.review_gears([bare]) is None
    assert g.power_curve([bare]) is None and g.gear_ratios([bare]) == {}
    assert g.review_gears([]) is None


def test_a_lap_with_hardly_any_full_throttle_or_one_gear_has_no_review():
    lap = engine_lap()
    lap._enriched_cache = lap._enriched_cache.assign(throttle=0.6)
    assert g.review_gears([lap]) is None
    one_gear = engine_lap()
    one_gear._enriched_cache = one_gear._enriched_cache.assign(gear_lfs=3.0)
    assert g.review_gears([one_gear]) is None


def test_where_a_wheel_spins_the_engine_is_not_the_limit():
    lap = engine_lap(0.85)
    n = len(lap._enriched_cache)
    spinning = np.zeros(n)
    spinning[: n // 2] = 1.0
    lap._enriched_cache = lap._enriched_cache.assign(wheel_FR_wheelspin=spinning)
    whole, half = g.review_gears([engine_lap(0.85)]), g.review_gears([lap])
    assert whole is not None and half is not None
    assert half.full_throttle_s < 0.6 * whole.full_throttle_s


def test_laps_tell_whether_they_were_driven_with_the_gears_of_a_set_up():
    laps = [engine_lap()]  # gears of 60, 40, 30 and 24 rad/s for each m/s
    assert g.same_gearbox(laps, (3.0, 2.0, 1.5, 1.2)) is True
    # The spacing is what is compared: another final drive, a gear the laps never used
    # and a gear the car does not have change nothing.
    assert g.same_gearbox(laps, (6.0, 4.0, 3.0, 2.4, 2.0, None)) is True
    assert g.same_gearbox(laps, (3.0, 2.0, 1.56, 1.2)) is False, "third 4 % shorter"
    assert g.same_gearbox([engine_lap(factors={3: 1.04})], (3.0, 2.0, 1.5, 1.2)) is False
    assert g.same_gearbox(laps, (3.0,)) is None and g.same_gearbox(laps, ()) is None
    assert g.same_gearbox([], (3.0, 2.0, 1.5, 1.2)) is None


def _with_thrust(lap: LapTelemetry, cut_from: float | None = None) -> LapTelemetry:
    """``lap`` with the force of its driven tyres: 0.8 of the power of the engine reaches them,
    and 0.3 of it from ``cut_from`` revs up when the engine cuts there."""
    frame = lap._enriched_cache
    revs = frame["engine_ang_vel_rads"].to_numpy(float)
    power = frame["max_torque_at_vel_nm"].to_numpy(float) * revs * frame["throttle"].to_numpy(float)
    share = (
        np.where(revs >= cut_from, 0.3, 0.8) if cut_from is not None else np.full(len(frame), 0.8)
    )
    thrust = share * power / frame["speed_ms"].to_numpy(float)
    nothing = np.zeros(len(frame))
    lap._enriched_cache = frame.assign(
        wheel_FL_tyre_long_force_n=thrust / 2.0,
        wheel_FR_tyre_long_force_n=thrust / 2.0,
        wheel_RL_tyre_long_force_n=nothing,
        wheel_RR_tyre_long_force_n=nothing,
    )
    return lap


def test_the_highest_revs_are_the_limit_only_if_the_engine_cuts_there():
    # An engine that goes through its highest revs still pulling: that is where the driver
    # changed up, not its limit, and it gives its power all the way there.
    pulling = g.power_curve([_with_thrust(engine_lap())])
    assert pulling is not None and not pulling.limit_seen
    assert pulling.usable_rads == pulling.limit_rads
    assert pulling.power(0.995 * pulling.limit_rads) > 0.0
    assert pulling.power(1.01 * pulling.limit_rads) == 0.0, "past what the laps showed: not known"
    # The same laps with less reaching the tyres at the top of the revs: there it cuts.
    top = float(engine_lap().enriched["engine_ang_vel_rads"].max())
    cutting = g.power_curve([_with_thrust(engine_lap(), cut_from=g.REV_MARGIN * top)])
    assert cutting is not None and cutting.limit_seen
    assert cutting.usable_rads == pytest.approx(g.REV_MARGIN * cutting.limit_rads)
    assert cutting.power(0.995 * cutting.limit_rads) == 0.0
    # Laps that do not carry the forces of the wheels cannot say: the careful reading.
    blind = g.power_curve([engine_lap()])
    assert blind is not None and blind.limit_seen
