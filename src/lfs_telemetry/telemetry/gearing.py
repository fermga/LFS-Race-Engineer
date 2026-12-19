"""How well the gears use the engine, read from the laps themselves.

A set-up cannot make the engine stronger; what it decides is how much of
the engine is on tap at each speed. This module measures that from a
lap, with nothing known of the car beforehand:

* the **power curve** of the engine. OutSim sends, with every sample,
  the most torque the engine can give at the revs it is turning
  (``max_torque_at_vel_nm``); gathered over a lap that is the torque
  curve, and torque times revs is the power.
* the **gears**. In each gear the revs of the engine are a fixed multiple
  of the speed of the car; that multiple (radians per second of engine
  for each metre per second of car) is measured gear by gear. It holds
  the gear ratio, the final drive and the size of the wheel together,
  which is all that matters here.
* the **power on tap**. At every moment of the lap spent at full
  throttle, the power the engine would give in the best gear for that
  speed, as a share of its peak. A gearbox that keeps the engine near
  its peak wherever the driver is flat out is near 100 %; long gears
  that let the revs fall out of the corners, or a top gear that never
  gets there, lose it.

With the curve and the gears, the same lap can be run through another
final drive on paper: :func:`review_gearing` tries the final drives
around the one fitted and says which keeps the most power on tap, and
how much that is. Changing the final drive moves every gear together; it
is the one gearing change a driver makes between tracks.

What this is not: a lap time simulation. The speeds are those of the lap
as driven; a car that accelerates harder arrives sooner and faster, and
that is not followed. For the small changes it proposes the error is
small, and the lap driven with the new set-up says the rest.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .lap import LapTelemetry

#: The throttle from which the driver is asking for all the engine.
FULL_THROTTLE = 0.95
#: Under this speed a car is leaving a standstill: the clutch slips (m/s).
MIN_SPEED_MS = 8.0
#: Width of the steps the torque curve is gathered in (radians per second).
_REV_STEP = 10.0
#: Samples a step of the curve, or a gear, needs to be believed.
_MIN_SAMPLES = 5
_MIN_GEAR_SAMPLES = 50
#: Final drives tried around the one fitted (1.0), and the step between them.
SCALE_SPAN = 0.15
_SCALE_STEP = 0.005
#: Room left under the highest revs in top gear at the top speed of the lap.
REV_MARGIN = 0.985


@dataclass(frozen=True, slots=True)
class PowerCurve:
    """The power of the engine by revs, as the laps showed it."""

    #: Engine speed, radians per second, ascending.
    revs_rads: np.ndarray
    power_w: np.ndarray
    #: The highest revs the engine turned in the laps: its limit, as far as they show.
    limit_rads: float

    @property
    def peak_w(self) -> float:
        return float(self.power_w.max())

    @property
    def peak_rads(self) -> float:
        """The revs at which the power peaks."""
        return float(self.revs_rads[int(np.argmax(self.power_w))])

    def power(self, revs_rads: np.ndarray) -> np.ndarray:
        """Power at ``revs_rads``; none under the revs the laps reached, none at the limit.

        The limit is taken a little under the highest revs seen
        (:data:`REV_MARGIN`): there the engine cuts, and a gear held
        there gives nothing more.
        """
        revs = np.asarray(revs_rads, dtype=float)
        inside = (revs >= self.revs_rads[0]) & (revs <= REV_MARGIN * self.limit_rads)
        return np.where(inside, np.interp(revs, self.revs_rads, self.power_w), 0.0)


@dataclass(frozen=True, slots=True)
class GearingReview:
    """What the gears make of the engine over the laps, and what another final drive would."""

    #: Power on tap at full throttle with the best gear at each speed, % of the peak.
    power_pct: float
    #: The final drive that keeps the most on tap, as a multiple of the one
    #: fitted (1.08: 8 % shorter, more revs at every speed), and what it gives.
    best_scale: float
    best_power_pct: float
    #: The top speed of the laps, and the revs of top gear there against
    #: the revs of peak power and against the limit.
    top_speed_ms: float
    top_gear_rpm: float
    peak_power_rpm: float
    limit_rpm: float
    #: Seconds of full throttle the figures come from.
    full_throttle_s: float

    @property
    def gain_pct(self) -> float:
        """Points of peak power another final drive would put on tap."""
        return self.best_power_pct - self.power_pct


def _frames(laps: Sequence[LapTelemetry]) -> pd.DataFrame | None:
    wanted = ("engine_ang_vel_rads", "max_torque_at_vel_nm", "speed_ms")
    frames = [lap.enriched for lap in laps]
    frames = [frame for frame in frames if all(name in frame.columns for name in wanted)]
    return pd.concat(frames, ignore_index=True) if frames else None


def _column(frame: pd.DataFrame, *names: str) -> np.ndarray | None:
    for name in names:
        if name in frame.columns:
            try:
                return frame[name].to_numpy(dtype=float, na_value=np.nan)
            except (TypeError, ValueError):
                return None
    return None


def _gear_numbers(frame: pd.DataFrame) -> np.ndarray | None:
    """The gear of each sample, 1 for first (NaN out of gear)."""
    gear = _column(frame, "gear_lfs")
    if gear is None:
        raw = _column(frame, "gear")  # OutGauge: 0 reverse, 1 neutral, 2 first
        gear = raw - 1.0 if raw is not None else None
    if gear is None:
        return None
    return np.where(gear >= 1.0, gear, np.nan)


def _curve(frame: pd.DataFrame) -> PowerCurve | None:
    revs = _column(frame, "engine_ang_vel_rads")
    torque = _column(frame, "max_torque_at_vel_nm")
    if revs is None or torque is None:
        return None
    good = np.isfinite(revs) & np.isfinite(torque) & (revs > 0.0) & (torque > 0.0)
    if int(good.sum()) < 10 * _MIN_SAMPLES:
        return None
    revs, torque = revs[good], torque[good]
    step = np.floor(revs / _REV_STEP).astype(int)
    centres, powers = [], []
    for value in np.unique(step):
        here = step == value
        if int(here.sum()) >= _MIN_SAMPLES:
            centre = float(np.median(revs[here]))
            centres.append(centre)
            powers.append(centre * float(np.median(torque[here])))
    if len(centres) < 5:
        return None
    return PowerCurve(np.array(centres), np.array(powers), float(revs.max()))


def power_curve(laps: Sequence[LapTelemetry]) -> PowerCurve | None:
    """The power curve the engine showed over ``laps`` (``None``: they do not say)."""
    frame = _frames(laps)
    return _curve(frame) if frame is not None else None


def _ratios(frame: pd.DataFrame) -> dict[int, float]:
    revs, speed = _column(frame, "engine_ang_vel_rads"), _column(frame, "speed_ms")
    gear = _gear_numbers(frame)
    if revs is None or speed is None or gear is None:
        return {}
    throttle = _column(frame, "throttle", "input_throttle")
    clutch = _column(frame, "input_clutch", "clutch")
    driving = np.isfinite(revs) & np.isfinite(speed) & (speed > MIN_SPEED_MS)
    if throttle is not None:
        driving &= np.nan_to_num(throttle) > 0.5
    if clutch is not None:
        driving &= np.nan_to_num(clutch) < 0.05
    found: dict[int, float] = {}
    for number in np.unique(gear[np.isfinite(gear)]):
        here = driving & (gear == number)
        if int(here.sum()) >= _MIN_GEAR_SAMPLES:
            found[int(number)] = float(np.median(revs[here] / speed[here]))
    return found


def gear_ratios(laps: Sequence[LapTelemetry]) -> dict[int, float]:
    """Engine radians per second for each metre per second, by gear (1 = first).

    Only the gears the laps were driven in for long enough to tell.
    """
    frame = _frames(laps)
    return _ratios(frame) if frame is not None else {}


def _seconds(frame: pd.DataFrame) -> np.ndarray:
    clock = _column(frame, "time_ms")
    if clock is None or clock.size < 2:
        return np.full(len(frame), 0.01)
    step = np.diff(clock) / 1000.0
    typical = float(np.nanmedian(step[(step > 0.0) & np.isfinite(step)])) if step.size else 0.01
    step = np.where(np.isfinite(step) & (step > 0.0) & (step < 10.0 * typical), step, typical)
    return np.concatenate(([typical], step))


def review_gearing(laps: Sequence[LapTelemetry]) -> GearingReview | None:
    """How much of the engine the gears keep on tap, and the final drive that keeps the most.

    ``None`` when the laps do not carry what it takes: the engine block
    of OutSim, two gears at least and some time at full throttle.
    """
    frame = _frames(laps)
    if frame is None:
        return None
    curve = _curve(frame)
    ratios = _ratios(frame)
    speed = _column(frame, "speed_ms")
    throttle = _column(frame, "throttle", "input_throttle")
    if curve is None or len(ratios) < 2 or speed is None or throttle is None:
        return None
    flat = (np.nan_to_num(throttle) >= FULL_THROTTLE) & np.isfinite(speed) & (speed > MIN_SPEED_MS)
    # Where a driven wheel spins the tyres are the limit, not the engine.
    for wheel in ("FL", "FR", "RL", "RR"):
        spinning = _column(frame, f"wheel_{wheel}_wheelspin")
        if spinning is not None:
            flat &= ~(np.nan_to_num(spinning) > 0.5)
    seconds = _seconds(frame)
    flat_s = float(seconds[flat].sum())
    if flat_s < 5.0:
        return None
    speeds, weights = speed[flat], seconds[flat]
    gears = np.array(sorted(ratios.values()))  # top gear first: the fewest revs per speed
    top_speed = float(np.nanmax(speed))

    def on_tap(scale: float) -> float:
        best = np.zeros(speeds.size)
        for ratio in gears:
            best = np.maximum(best, curve.power(ratio * scale * speeds))
        return 100.0 * float(np.average(best, weights=weights)) / curve.peak_w

    now = on_tap(1.0)
    best_scale, best = 1.0, now
    steps = round(SCALE_SPAN / _SCALE_STEP)
    for index in range(-steps, steps + 1):
        scale = 1.0 + index * _SCALE_STEP
        # The top speed of the lap must still be there, under the limit, in top gear.
        if gears[0] * scale * top_speed > REV_MARGIN * curve.limit_rads:
            continue
        value = on_tap(scale)
        if value > best + 1e-9:
            best_scale, best = scale, value
    to_rpm = 60.0 / (2.0 * np.pi)
    return GearingReview(
        power_pct=now,
        best_scale=best_scale,
        best_power_pct=best,
        top_speed_ms=top_speed,
        top_gear_rpm=gears[0] * top_speed * to_rpm,
        peak_power_rpm=curve.peak_rads * to_rpm,
        limit_rpm=curve.limit_rads * to_rpm,
        full_throttle_s=flat_s,
    )


__all__ = [
    "FULL_THROTTLE",
    "REV_MARGIN",
    "SCALE_SPAN",
    "GearingReview",
    "PowerCurve",
    "gear_ratios",
    "power_curve",
    "review_gearing",
]
