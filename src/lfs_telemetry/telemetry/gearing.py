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
* the **top speed**. At the highest speed of the lap, the end of its
  longest straight, the power the engine has on tap in top gear. At its
  peak there, the car reaches the highest speed that engine can give it.

With the curve and the gears, the same lap can be run through other
gears on paper. :func:`review_gears` moves the gears the lap was driven
in, one by one, and keeps the set that leaves the most power on tap
while three things hold: the engine is at its power at the top speed of
the lap, with a little room above it before the limit; the lap needs no
more gear changes than it did; and no gear moves far from where it was.

What this is not: a lap time simulation. The speeds are those of the lap
as driven; a car that accelerates harder arrives sooner and faster, and
that is not followed. For the changes it proposes the error is small,
and the lap driven with the new set-up says the rest.
"""

from __future__ import annotations

import itertools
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
#: The usable revs stop this share of the way to the highest the engine
#: turned, when it was held there: at the limit it cuts, and a gear held
#: there gives nothing more.
REV_MARGIN = 0.985
#: The engine is at its limit in that top band of its revs when it cuts:
#: flat out, the power that reaches the tyres there is under this share of
#: what it is just below the band, for the same power of the curve. An
#: engine that goes through its highest revs still pulling was not at its
#: limit: that is only where the driver changed up. Measured with the LFS
#: AI in an FBM: the tyres got 0.74 of the power of the curve at every
#: rev, the top band included, with the car still gaining 0.2 g; reading
#: those revs as the limit made top gear look spent at the end of the
#: straight, and gears were proposed that gained nothing.
LIMIT_CUT_SHARE = 0.85
#: The band just below, that the top one is compared with (shares of the highest revs).
_BELOW_LIMIT = (0.90, REV_MARGIN)
#: How far a gear may be moved from where it is, as a share of its ratio.
GEAR_SPAN = 0.15
#: The least a gear must be shorter than the next one.
_MIN_GAP = 1.05
#: Power the engine must have on tap in top gear at the top speed of the
#: lap, as a share of its peak: the most top speed the engine can give.
TOP_SPEED_POWER = 0.99
#: Room kept in top gear above the top speed of the lap (a better exit, a tow).
TOP_SPEED_HEADROOM = 0.02
#: How far the spacing of two gears read from the laps may be from the one
#: a set-up gives for it to be the same gearbox. Measured with an XFG at
#: Blackwood: 0.2 % with the set-up the laps were driven with, 3.4 % or
#: more with any of the others tried.
GEARBOX_MATCH = 0.02


@dataclass(frozen=True, slots=True)
class PowerCurve:
    """The power of the engine by revs, as the laps showed it."""

    #: Engine speed, radians per second, ascending.
    revs_rads: np.ndarray
    power_w: np.ndarray
    #: The highest revs the engine turned in the laps: its limit, as far as they show.
    limit_rads: float
    #: The engine was seen cutting there (see :data:`LIMIT_CUT_SHARE`): it is
    #: the limit. ``False``: only the highest revs the driver took it to.
    limit_seen: bool = True

    @property
    def usable_rads(self) -> float:
        """The revs up to which the engine gives its power.

        A little under the limit when the engine was seen cutting at it;
        all the way to the highest revs seen when it was not, since it
        pulled there.
        """
        return (REV_MARGIN if self.limit_seen else 1.0) * self.limit_rads

    @property
    def peak_w(self) -> float:
        return float(self.power_w.max())

    @property
    def peak_rads(self) -> float:
        """The revs at which the power peaks."""
        return float(self.revs_rads[int(np.argmax(self.power_w))])

    def power(self, revs_rads: np.ndarray | float) -> np.ndarray:
        """Power at ``revs_rads``; none under the revs the laps reached, none past the usable ones.

        See :attr:`usable_rads`: past the highest revs seen nothing is
        known of the engine, and at its limit it cuts.
        """
        revs = np.asarray(revs_rads, dtype=float)
        inside = (revs >= self.revs_rads[0]) & (revs <= self.usable_rads)
        return np.where(inside, np.interp(revs, self.revs_rads, self.power_w), 0.0)


@dataclass(frozen=True, slots=True)
class GearReview:
    """What the gears make of the engine over the laps, and the gears that would make more."""

    #: Gear number (1 = first) -> the multiple that gear's ratio should be
    #: given (1.05: 5 % shorter, more revs at every speed). Only the gears
    #: the laps were driven in; all 1.0 when nothing is to be gained.
    factors: dict[int, float]
    #: Power on tap at full throttle with the best gear at each speed, as
    #: a share of the peak: with the gears fitted, and with those proposed.
    power_pct: float
    best_power_pct: float
    #: The top speed of the laps, and what top gear does there: the revs
    #: and the power on tap (% of the peak), fitted and proposed.
    top_speed_ms: float
    top_gear_rpm: float
    best_top_gear_rpm: float
    top_power_pct: float
    best_top_power_pct: float
    #: Up-shifts a lap needs at full throttle, fitted and proposed.
    upshifts: float
    best_upshifts: float
    peak_power_rpm: float
    limit_rpm: float
    #: Seconds of full throttle the figures come from.
    full_throttle_s: float

    @property
    def gain_pct(self) -> float:
        """Points of peak power the gears proposed would put on tap."""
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
    limit = float(revs.max())
    return PowerCurve(np.array(centres), np.array(powers), limit, _cuts_at(frame, limit))


def _cuts_at(frame: pd.DataFrame, limit: float) -> bool:
    """Does the engine cut at ``limit``, the highest revs of the laps?

    Flat out, the power that reaches the tyres (their force along the
    road times the speed of the car) is a steady share of the power of
    the curve; where the engine cuts, less arrives. ``True`` too when the
    laps cannot say (no forces of the wheels, no throttle): the highest
    revs are then taken for the limit, as the careful reading.
    """
    revs = _column(frame, "engine_ang_vel_rads")
    torque = _column(frame, "max_torque_at_vel_nm")
    throttle = _column(frame, "throttle", "input_throttle")
    speed = _column(frame, "ground_speed_ms", "speed_ms")
    forces = [
        _column(frame, f"wheel_{wheel}_tyre_long_force_n") for wheel in ("FL", "FR", "RL", "RR")
    ]
    if revs is None or torque is None or throttle is None or speed is None:
        return True
    thrust = np.zeros(len(frame))
    for force in forces:
        if force is None:
            return True
        thrust = thrust + force
    with np.errstate(divide="ignore", invalid="ignore"):
        arrives = thrust * speed / (torque * revs)
    flat_out = (
        np.isfinite(arrives)
        & (np.nan_to_num(throttle) >= FULL_THROTTLE)
        & (np.nan_to_num(speed) > MIN_SPEED_MS)
        & (torque > 0.0)
    )
    top = flat_out & (revs >= REV_MARGIN * limit)
    below = flat_out & (revs >= _BELOW_LIMIT[0] * limit) & (revs < _BELOW_LIMIT[1] * limit)
    if int(top.sum()) < _MIN_SAMPLES or int(below.sum()) < _MIN_SAMPLES:
        return True
    return float(np.median(arrives[top])) < LIMIT_CUT_SHARE * float(np.median(arrives[below]))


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


def same_gearbox(laps: Sequence[LapTelemetry], ratios: Sequence[float | None]) -> bool | None:
    """Whether ``laps`` were driven with gears spaced like ``ratios`` (first gear first).

    The laps give, for each gear, its ratio times the final drive and the
    size of the wheel. The wheel is not known, so each gear is compared
    with the highest one the laps show: the spacing of the gearbox, which
    neither the final drive nor the wheel changes (so another final drive
    alone is not told apart). ``None`` when the laps show fewer than two
    of the gears.
    """
    seen = {
        gear: revs
        for gear, revs in gear_ratios(laps).items()
        if 1 <= gear <= len(ratios) and ratios[gear - 1]
    }
    if len(seen) < 2:
        return None
    top = max(seen)
    for gear, revs in seen.items():
        told = float(ratios[gear - 1] or 0.0) / float(ratios[top - 1] or 1.0)
        if abs((revs / seen[top]) / told - 1.0) > GEARBOX_MATCH:
            return False
    return True


def _seconds(frame: pd.DataFrame) -> np.ndarray:
    clock = _column(frame, "time_ms")
    if clock is None or clock.size < 2:
        return np.full(len(frame), 0.01)
    step = np.diff(clock) / 1000.0
    real = step[(step > 0.0) & np.isfinite(step)]
    typical = float(np.median(real)) if real.size else 0.01
    step = np.where(np.isfinite(step) & (step > 0.0) & (step < 10.0 * typical), step, typical)
    return np.concatenate(([typical], step))


def _change_up_speed(curve: PowerCurve, lower: float, higher: float) -> float:
    """The speed at which the higher gear starts to give more than the lower one."""
    speeds = np.linspace(curve.revs_rads[0] / lower, curve.usable_rads / lower, 300)
    better = curve.power(higher * speeds) >= curve.power(lower * speeds)
    return float(speeds[int(np.argmax(better))]) if better.any() else float(speeds[-1])


def review_gears(laps: Sequence[LapTelemetry]) -> GearReview | None:
    """How much of the engine the gears keep on tap, and the gears that would keep the most.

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
    numbers = sorted(ratios)  # first gear first: the most revs per speed
    fitted = np.array([ratios[number] for number in numbers])
    top_speed = float(np.nanmax(speed))
    accelerating = flat[1:]
    count = max(1, len(laps))

    def on_tap(gears: np.ndarray) -> float:
        best = np.zeros(speeds.size)
        for ratio in gears:
            best = np.maximum(best, curve.power(ratio * speeds))
        return 100.0 * float(np.average(best, weights=weights)) / curve.peak_w

    def at_top(gears: np.ndarray) -> float:
        """Power on tap in top gear at the top speed of the lap, % of the peak."""
        return 100.0 * float(curve.power(gears[-1] * top_speed)) / curve.peak_w

    def upshifts(gears: np.ndarray) -> float:
        changes = 0
        for lower, higher in itertools.pairwise(gears):
            at = _change_up_speed(curve, float(lower), float(higher))
            changes += int(((speed[1:] >= at) & (speed[:-1] < at) & accelerating).sum())
        return changes / count

    power_now, top_now, shifts_now = on_tap(fitted), at_top(fitted), upshifts(fitted)
    # The engine at its power at the top speed of the lap: as good as it is
    # now at the least, and at its peak if the gears can take it there.
    top_wanted = min(100.0 * TOP_SPEED_POWER, top_now)

    def allowed(gears: np.ndarray) -> bool:
        if np.any(gears[:-1] < _MIN_GAP * gears[1:]):
            return False
        if np.any(np.abs(gears / fitted - 1.0) > GEAR_SPAN + 1e-9):
            return False
        # Room is kept above the top speed before the limit of the engine; when the laps
        # did not show that limit, top gear only has to stay within the revs they did show.
        room = TOP_SPEED_HEADROOM if curve.limit_seen else 0.0
        if gears[-1] * top_speed * (1.0 + room) > curve.usable_rads * (1.0 + 1e-9):
            return False
        return at_top(gears) >= top_wanted - 1e-9 and upshifts(gears) <= shifts_now + 0.5

    best, best_power = fitted.copy(), power_now
    if not allowed(fitted):
        # The gears fitted break a rule themselves (a top gear at the limit):
        # start from the nearest set that does not, if moving top gear gives one.
        for index in range(1, 31):
            trial = fitted.copy()
            trial[-1] *= 1.0 - 0.005 * index
            if allowed(trial):
                best, best_power = trial, on_tap(trial)
                break
    for _sweep in range(60):
        improved = False
        for index in range(best.size):
            for step in (0.98, 1.02, 0.995, 1.005):
                trial = best.copy()
                trial[index] *= step
                if not allowed(trial):
                    continue
                value = on_tap(trial)
                if value > best_power + 1e-6:
                    best, best_power, improved = trial, value, True
        if not improved:
            break
    to_rpm = 60.0 / (2.0 * np.pi)
    return GearReview(
        factors={
            number: float(new / old) for number, new, old in zip(numbers, best, fitted, strict=True)
        },
        power_pct=power_now,
        best_power_pct=best_power,
        top_speed_ms=top_speed,
        top_gear_rpm=float(fitted[-1]) * top_speed * to_rpm,
        best_top_gear_rpm=float(best[-1]) * top_speed * to_rpm,
        top_power_pct=top_now,
        best_top_power_pct=at_top(best),
        upshifts=shifts_now,
        best_upshifts=upshifts(best),
        peak_power_rpm=curve.peak_rads * to_rpm,
        limit_rpm=curve.limit_rads * to_rpm,
        full_throttle_s=flat_s,
    )


__all__ = [
    "FULL_THROTTLE",
    "GEARBOX_MATCH",
    "GEAR_SPAN",
    "REV_MARGIN",
    "TOP_SPEED_HEADROOM",
    "TOP_SPEED_POWER",
    "GearReview",
    "PowerCurve",
    "gear_ratios",
    "power_curve",
    "review_gears",
    "same_gearbox",
]
