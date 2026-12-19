"""What to change in the set-up, from what the laps show.

The laps of a stint are read for *symptoms*: a wheel that locks before
the others, a front axle that slides through the corners, a driven wheel
that spins on the way out, an engine on its limiter before the braking
point. Each symptom is a measurement (seconds, degrees, shares of the
lap), taken lap by lap and kept only if most of the laps show it. A rule
turns a symptom into one change of the set-up, in the units of the LFS
garage, with what it should give and what it costs.

Two things keep the advice honest:

* **The driver is told apart from the car.** A pedal that goes from
  nothing to everything in six hundredths of a second locks the wheels of
  any set-up; a steering held at full lock slides the front tyres of any
  set-up. Such symptoms are marked as the driver's, and what is proposed
  for them is what makes the car forgive those inputs (less brake force,
  less steering lock), said as such.
* **Nothing is advised without its evidence.** An :class:`Advice` carries
  the figures it was drawn from, so that whoever shows it can say "the
  front wheels were locked for 7.2 s of the lap, the rear ones for 0.4".

The thresholds are the ones measured on real laps of 19 December 2026
(an XFG at Blackwood: the LFS AI, which brakes without ever reaching 90 %
of the pedal and shows none of these symptoms, and a driver on a gamepad,
who shows the two driver ones in every lap).

The Set-up tab of Studio shows the advice (``studio.widgets.setup_page``);
:func:`apply_change` makes the set-up a change asks for.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .lap import LapTelemetry
from .lap_kpis import CORNERING_MIN_G, FRONT, PEDAL_FULL, PEDAL_ON, REAR
from .setup_file import CarSetup, with_values

_G = 9.80665

# --- what a symptom is called ---------------------------------------------
HARSH_BRAKING = "harsh_braking"
FRONT_LOCKS_FIRST = "front_locks_first"
REAR_LOCKS_FIRST = "rear_locks_first"
STEERING_PAST_GRIP = "steering_past_grip"
UNDERSTEER = "understeer"
OVERSTEER = "oversteer"
ONE_WHEEL_SPIN = "one_wheel_spin"
HARSH_THROTTLE = "harsh_throttle"
ON_THE_LIMITER = "on_the_limiter"
SHORT_OF_REVS = "short_of_revs"

# --- what can be changed ----------------------------------------------------
BRAKE_STRENGTH = "brake_strength"
BRAKE_BALANCE = "brake_balance"
STEERING_LOCK = "steering_lock"
FRONT_ANTI_ROLL = "front_anti_roll"
REAR_ANTI_ROLL = "rear_anti_roll"
DIFF_POWER_LOCK = "diff_power_lock"
FINAL_DRIVE = "final_drive"

# --- what the driver wants ---------------------------------------------------
STABILITY = "stability"
BRAKING = "braking"
CORNERING = "cornering"
TRACTION = "traction"
TOP_SPEED = "top_speed"
OBJECTIVES = (STABILITY, BRAKING, CORNERING, TRACTION, TOP_SPEED)

#: How much each symptom weighs for each objective (0: not its business).
_WEIGHTS: dict[str, dict[str, float]] = {
    STABILITY: {
        HARSH_BRAKING: 1.0,
        REAR_LOCKS_FIRST: 1.0,
        OVERSTEER: 1.0,
        STEERING_PAST_GRIP: 0.8,
        FRONT_LOCKS_FIRST: 0.6,
        HARSH_THROTTLE: 0.6,
        ONE_WHEEL_SPIN: 0.4,
        UNDERSTEER: 0.3,
    },
    BRAKING: {
        HARSH_BRAKING: 1.0,
        FRONT_LOCKS_FIRST: 1.0,
        REAR_LOCKS_FIRST: 1.0,
    },
    CORNERING: {
        UNDERSTEER: 1.0,
        OVERSTEER: 1.0,
        STEERING_PAST_GRIP: 1.0,
        ONE_WHEEL_SPIN: 0.4,
    },
    TRACTION: {
        ONE_WHEEL_SPIN: 1.0,
        HARSH_THROTTLE: 1.0,
        OVERSTEER: 0.4,
    },
    TOP_SPEED: {
        ON_THE_LIMITER: 1.0,
        SHORT_OF_REVS: 1.0,
    },
}

# --- thresholds ----------------------------------------------------------------
#: A pedal pressed from 5 % to 90 % in less than this is on or off (seconds).
HARSH_RISE_S = 0.15
#: ...and held near its end for at least this share of the time it is pressed.
HARSH_HELD_SHARE = 0.5
#: Seconds of a lap with an axle locked from which it is a symptom.
LOCK_MIN_S = 1.0
#: One axle locks "first" when it is locked this many times longer than the other.
LOCK_RATIO = 3.0
#: Share of the lap with the steering near its end from which it is a symptom.
STEER_AT_LOCK_SHARE = 0.05
#: "Near its end": above this share of the largest steering angle of the lap,
#: when that angle is a lock at all (degrees).
STEER_NEAR_LOCK = 0.9
STEER_LOCK_MIN_DEG = 15.0
#: Seconds of a lap with an axle sliding from which it is a symptom.
SLIDE_MIN_S = 2.0
#: Front-minus-rear slip angle in the corners from which the car is not neutral (degrees).
BALANCE_MIN_DEG = 1.5
#: Seconds of a lap with a driven wheel spinning from which it is a symptom.
SPIN_MIN_S = 1.0
#: One wheel spins "alone" when it spins this many times longer than its pair.
SPIN_RATIO = 2.0
#: Revs from which the engine is on its limiter, as a share of the highest of the lap.
LIMITER_SHARE = 0.99
#: Seconds on the limiter in top gear from which the gearing is too short.
LIMITER_MIN_S = 1.0
#: Top-gear revs under this share of the highest of the lap: the gearing is too long.
SHORT_OF_REVS_SHARE = 0.88
#: Share of the laps that must show a symptom for it to count.
MOST_LAPS = 0.6


@dataclass(frozen=True, slots=True)
class Symptom:
    """Something the laps show, with its figures."""

    key: str
    #: Laps that show it, out of the laps looked at.
    laps: int
    of: int
    #: From 0 to 1: how far past its threshold, for ordering.
    severity: float
    #: The numbers it was read from (medians over the laps that show it).
    figures: dict[str, float] = field(default_factory=dict)
    #: It comes from the inputs rather than from the car.
    driver: bool = False


@dataclass(frozen=True, slots=True)
class Change:
    """One change of the set-up, in the units of the LFS garage."""

    parameter: str
    #: +1 more, -1 less.
    direction: int
    #: What it is now, when the set-up file was given.
    current: float | None
    #: What to set it to, when it is known what it is now.
    target: float | None
    unit: str
    #: The size of the step when there is no ``target``: a share of what it
    #: is now (0.15: 15 % of it), or points for the settings given in "%"
    #: or as an angle... see :func:`change_for`.
    step: float
    #: The axle of the differential to change: "front" or "rear".
    axle: str = ""


@dataclass(frozen=True, slots=True)
class Advice:
    """A symptom, and what to do about it."""

    symptom: Symptom
    #: ``None``: nothing in the set-up will do it; it is for the driver.
    change: Change | None
    #: How much it matters for the objective asked for (0 to 1).
    weight: float


# ---------------------------------------------------------------------------
# Reading one lap
# ---------------------------------------------------------------------------


def _rows(lap: LapTelemetry) -> pd.DataFrame:
    frame = lap.enriched
    part = frame.iloc[lap.axis.body]
    return part if len(part) else frame


def _column(frame: pd.DataFrame, name: str) -> np.ndarray | None:
    if name not in frame.columns:
        return None
    try:
        return frame[name].to_numpy(dtype=float, na_value=np.nan)
    except (TypeError, ValueError):
        return None


def _seconds(frame: pd.DataFrame) -> np.ndarray:
    clock = _column(frame, "time_ms")
    if clock is None or clock.size < 2:
        return np.ones(len(frame))
    step = np.diff(clock) / 1000.0
    typical = float(np.nanmedian(step)) if np.isfinite(step).any() else 0.01
    step = np.where(np.isfinite(step) & (step > 0.0) & (step < 10.0 * typical), step, typical)
    return np.concatenate(([typical], step))


def _flag(frame: pd.DataFrame, pattern: str, wheels: Sequence[str]) -> np.ndarray:
    on = np.zeros(len(frame), dtype=bool)
    for wheel in wheels:
        values = _column(frame, pattern.replace("*", wheel))
        if values is not None:
            on |= np.nan_to_num(values) > 0.5
    return on


def _rise_seconds(pedal: np.ndarray, clock_s: np.ndarray) -> list[float]:
    """How long each press of a pedal took to go from 5 % to 90 %."""
    out: list[float] = []
    pressed = np.nan_to_num(pedal)
    starts = np.flatnonzero((pressed[1:] > 0.05) & (pressed[:-1] <= 0.05)) + 1
    for start in starts.tolist():
        index = int(start)
        while index < pressed.size and 0.05 < pressed[index] < 0.9:
            index += 1
        if index < pressed.size and pressed[index] >= 0.9:
            out.append(float(clock_s[index] - clock_s[int(start) - 1]))
    return out


def _harsh(pedal: np.ndarray | None, frame: pd.DataFrame, seconds: np.ndarray) -> bool:
    """Is the pedal used as a switch: pressed at once, and held at its end?"""
    if pedal is None:
        return False
    clock = _column(frame, "time_ms")
    if clock is None:
        return False
    rises = _rise_seconds(pedal, clock / 1000.0)
    if not rises or float(np.median(rises)) >= HARSH_RISE_S:
        return False
    pressed = np.nan_to_num(pedal) > PEDAL_ON
    held = np.nan_to_num(pedal) >= PEDAL_FULL - 0.03
    total = float(seconds[pressed].sum())
    return total > 0.0 and float(seconds[held].sum()) / total >= HARSH_HELD_SHARE


def lap_symptoms(lap: LapTelemetry) -> dict[str, dict[str, float]]:
    """The symptoms one lap shows: ``{key: figures}``.

    A lap without the wheel channels of OutSim shows none of the tyre
    ones; a lap without a channel a symptom needs does not show it.
    """
    frame = _rows(lap)
    seconds = _seconds(frame)
    total = float(seconds.sum())
    found: dict[str, dict[str, float]] = {}
    if total <= 0.0:
        return found

    brake, throttle = _column(frame, "brake"), _column(frame, "throttle")
    harsh_brake = _harsh(brake, frame, seconds)
    harsh_throttle = _harsh(throttle, frame, seconds)

    # --- brakes -------------------------------------------------------------
    front_lock = float(seconds[_flag(frame, "wheel_*_lockup", FRONT)].sum())
    rear_lock = float(seconds[_flag(frame, "wheel_*_lockup", REAR)].sum())
    locks = {"front_lock_s": front_lock, "rear_lock_s": rear_lock}
    if harsh_brake and max(front_lock, rear_lock) >= LOCK_MIN_S:
        found[HARSH_BRAKING] = locks
    elif front_lock >= LOCK_MIN_S and front_lock >= LOCK_RATIO * rear_lock:
        found[FRONT_LOCKS_FIRST] = locks
    elif rear_lock >= LOCK_MIN_S and rear_lock >= LOCK_RATIO * front_lock:
        found[REAR_LOCKS_FIRST] = locks

    # --- balance -------------------------------------------------------------
    front_slide = float(seconds[_flag(frame, "wheel_*_sliding", FRONT)].sum())
    rear_slide = float(seconds[_flag(frame, "wheel_*_sliding", REAR)].sum())
    steer = _column(frame, "input_steer")
    at_lock_share = 0.0
    lock_deg = 0.0
    if steer is not None and np.isfinite(steer).any():
        angle = np.abs(np.degrees(np.nan_to_num(steer)))
        lock_deg = float(angle.max())
        if lock_deg >= STEER_LOCK_MIN_DEG:
            at_lock_share = float(seconds[angle >= STEER_NEAR_LOCK * lock_deg].sum()) / total
    slides = {"front_slide_s": front_slide, "rear_slide_s": rear_slide}
    past_grip = at_lock_share >= STEER_AT_LOCK_SHARE and front_slide >= SLIDE_MIN_S
    if past_grip:
        found[STEERING_PAST_GRIP] = {
            **slides,
            "at_lock_pct": 100.0 * at_lock_share,
            "lock_deg": lock_deg,
        }
    lateral, balance = _column(frame, "accel_lat_mps2"), _column(frame, "slip_angle_balance_rad")
    if lateral is not None and balance is not None:
        turning = (np.abs(np.nan_to_num(lateral)) >= CORNERING_MIN_G * _G) & np.isfinite(balance)
        if turning.any():
            median = math.degrees(float(np.median(balance[turning])))
            figures = {**slides, "balance_deg": median}
            # A front axle slid by the steering says nothing of the balance of the car.
            if not past_grip and median >= BALANCE_MIN_DEG and front_slide >= rear_slide:
                found[UNDERSTEER] = figures
            elif median <= -BALANCE_MIN_DEG or (
                rear_slide >= SLIDE_MIN_S and rear_slide > front_slide
            ):
                found[OVERSTEER] = figures

    # --- traction -------------------------------------------------------------
    for axle in (FRONT, REAR):
        left = float(seconds[_flag(frame, "wheel_*_wheelspin", axle[:1])].sum())
        right = float(seconds[_flag(frame, "wheel_*_wheelspin", axle[1:])].sum())
        more, less = max(left, right), min(left, right)
        if more < SPIN_MIN_S:
            continue
        figures = {
            "spin_left_s": left,
            "spin_right_s": right,
            "front_axle": 1.0 if axle is FRONT else 0.0,
        }
        if harsh_throttle:
            found[HARSH_THROTTLE] = figures
        if more >= SPIN_RATIO * max(less, 0.05):
            found[ONE_WHEEL_SPIN] = figures

    # --- gearing ---------------------------------------------------------------
    rpm, gear = _column(frame, "rpm"), _column(frame, "gear_lfs")
    if rpm is not None and gear is not None and np.isfinite(rpm).any() and np.isfinite(gear).any():
        highest = float(np.nanmax(rpm))
        top = gear == np.nanmax(gear)
        if highest > 0.0 and top.any():
            limited = float(seconds[top & (rpm >= LIMITER_SHARE * highest)].sum())
            top_revs = float(np.nanmax(rpm[top]))
            figures = {"limiter_s": limited, "top_gear_rpm": top_revs, "max_rpm": highest}
            if limited >= LIMITER_MIN_S:
                found[ON_THE_LIMITER] = figures
            elif top_revs < SHORT_OF_REVS_SHARE * highest:
                found[SHORT_OF_REVS] = figures
    return found


# ---------------------------------------------------------------------------
# From the laps to the advice
# ---------------------------------------------------------------------------

_DRIVER_SYMPTOMS = frozenset({HARSH_BRAKING, STEERING_PAST_GRIP, HARSH_THROTTLE})

#: How far past its threshold a symptom is: ``(figure, threshold)``; the
#: severity is 1 at three times the threshold.
_MEASURE: dict[str, tuple[str, float]] = {
    HARSH_BRAKING: ("front_lock_s", LOCK_MIN_S),
    FRONT_LOCKS_FIRST: ("front_lock_s", LOCK_MIN_S),
    REAR_LOCKS_FIRST: ("rear_lock_s", LOCK_MIN_S),
    STEERING_PAST_GRIP: ("front_slide_s", SLIDE_MIN_S),
    UNDERSTEER: ("balance_deg", BALANCE_MIN_DEG),
    OVERSTEER: ("rear_slide_s", SLIDE_MIN_S),
    ONE_WHEEL_SPIN: ("spin_right_s", SPIN_MIN_S),
    HARSH_THROTTLE: ("spin_right_s", SPIN_MIN_S),
    ON_THE_LIMITER: ("limiter_s", LIMITER_MIN_S),
    SHORT_OF_REVS: ("limiter_s", LIMITER_MIN_S),
}


def symptoms(laps: Sequence[LapTelemetry]) -> list[Symptom]:
    """What most of ``laps`` show, the worst first."""
    per_lap = [lap_symptoms(lap) for lap in laps]
    out: list[Symptom] = []
    for key in sorted({key for found in per_lap for key in found}):
        shown = [found[key] for found in per_lap if key in found]
        if len(shown) < MOST_LAPS * len(per_lap):
            continue
        names = sorted({name for figures in shown for name in figures})
        figures = {name: float(np.median([f[name] for f in shown if name in f])) for name in names}
        measure, threshold = _MEASURE[key]
        value = max(abs(figures.get(measure, 0.0)), abs(figures.get("spin_left_s", 0.0)))
        severity = min(1.0, max(0.0, value / (3.0 * threshold))) if threshold else 0.0
        if key == SHORT_OF_REVS:
            severity = 0.5
        out.append(
            Symptom(key, len(shown), len(per_lap), severity, figures, key in _DRIVER_SYMPTOMS)
        )
    return sorted(out, key=lambda s: s.severity, reverse=True)


def _stepped(current: float | None, share: float) -> float | None:
    return None if current is None else current * (1.0 + share)


def change_for(symptom: Symptom, setup: CarSetup | None) -> Change | None:
    """The change of the set-up a symptom calls for (``None``: none will do it)."""
    key = symptom.key
    if key == HARSH_BRAKING:
        now = setup.brake_strength_nm if setup else None
        target = None if now is None else float(round(now * 0.85 / 5.0) * 5.0)
        return Change(BRAKE_STRENGTH, -1, now, target, "Nm", 0.15)
    if key in (FRONT_LOCKS_FIRST, REAR_LOCKS_FIRST):
        direction = -1 if key == FRONT_LOCKS_FIRST else 1
        now = float(setup.brake_balance_front_pct) if setup else None
        target = None if now is None else now + 2.0 * direction
        return Change(BRAKE_BALANCE, direction, now, target, "%", 2.0)
    if key == STEERING_PAST_GRIP:
        now = float(setup.steering_lock_deg) if setup else None
        target = None if now is None else float(max(12, round(now * 0.8)))
        return Change(STEERING_LOCK, -1, now, target, "°", 0.2)
    if key == UNDERSTEER:
        now = setup.front.anti_roll_n_per_m / 1000.0 if setup else None
        target = _stepped(now, -0.10)
        return Change(FRONT_ANTI_ROLL, -1, now, target, "kN/m", 0.10)
    if key == OVERSTEER:
        now = setup.rear.anti_roll_n_per_m / 1000.0 if setup else None
        target = _stepped(now, -0.10)
        return Change(REAR_ANTI_ROLL, -1, now, target, "kN/m", 0.10)
    if key == ONE_WHEEL_SPIN:
        # Only a clutch-pack differential has a locking to raise: with any
        # other the advice is the direction, and the garage the place.
        front = symptom.figures.get("front_axle", 0.0) > 0.5
        axle = "front" if front else "rear"
        diff = (setup.front if front else setup.rear) if setup else None
        if diff is None or diff.diff_type != "clutch pack":
            return Change(DIFF_POWER_LOCK, 1, None, None, "%", 10.0, axle)
        now = float(diff.diff_power_lock_pct)
        return Change(DIFF_POWER_LOCK, 1, now, min(100.0, now + 10.0), "%", 10.0, axle)
    if key in (ON_THE_LIMITER, SHORT_OF_REVS):
        # A lower ratio is a longer gear: less revs at the same speed.
        direction = -1 if key == ON_THE_LIMITER else 1
        now = setup.final_drive if setup else None
        target = _stepped(now, 0.03 * direction)
        return Change(FINAL_DRIVE, direction, now, target, "", 0.03)
    return None  # HARSH_THROTTLE: the set-up cannot press the pedal more gently


def rank(
    found: Sequence[Symptom], setup: CarSetup | None = None, objective: str = STABILITY
) -> list[Advice]:
    """The advice for ``objective`` from symptoms already read, the most useful first.

    Only what bears on the objective is returned. With ``setup`` the
    changes say from what to what; without it, which way and by how much.
    """
    if objective not in _WEIGHTS:
        raise ValueError(f"unknown objective {objective!r}: one of {OBJECTIVES}")
    weights = _WEIGHTS[objective]
    advice = [
        Advice(symptom, change_for(symptom, setup), weights[symptom.key])
        for symptom in found
        if weights.get(symptom.key, 0.0) > 0.0
    ]
    return sorted(advice, key=lambda a: a.weight * (0.5 + 0.5 * a.symptom.severity), reverse=True)


def advise(
    laps: Sequence[LapTelemetry],
    setup: CarSetup | None = None,
    objective: str = STABILITY,
) -> list[Advice]:
    """What to change for ``objective``, the most useful first (see :func:`rank`)."""
    if objective not in _WEIGHTS:
        raise ValueError(f"unknown objective {objective!r}: one of {OBJECTIVES}")
    return rank(symptoms(laps), setup, objective)


def apply_change(setup: CarSetup, change: Change) -> CarSetup:
    """``setup`` with ``change`` made: one value moved, the rest as it was.

    Raises ``ValueError`` for a change without a target (the set-up it
    was worked out for was not known, or it has no such setting).
    """
    if change.target is None:
        raise ValueError(f"the change of {change.parameter} has no value to set")
    target = float(change.target)
    if change.parameter == BRAKE_STRENGTH:
        return with_values(setup, brake_strength_nm=target)
    if change.parameter == BRAKE_BALANCE:
        return with_values(setup, brake_balance_front_pct=target)
    if change.parameter == STEERING_LOCK:
        return with_values(setup, steering_lock_deg=target)
    if change.parameter == FRONT_ANTI_ROLL:
        return with_values(setup, front_anti_roll_n_per_m=target * 1000.0)
    if change.parameter == REAR_ANTI_ROLL:
        return with_values(setup, rear_anti_roll_n_per_m=target * 1000.0)
    if change.parameter == DIFF_POWER_LOCK:
        if change.axle == "front":
            return with_values(setup, front_diff_power_lock_pct=target)
        return with_values(setup, rear_diff_power_lock_pct=target)
    if change.parameter == FINAL_DRIVE:
        return with_values(setup, final_drive=target)
    raise ValueError(f"unknown set-up parameter {change.parameter!r}")


__all__ = [
    "BRAKE_BALANCE",
    "BRAKE_STRENGTH",
    "BRAKING",
    "CORNERING",
    "DIFF_POWER_LOCK",
    "FINAL_DRIVE",
    "FRONT_ANTI_ROLL",
    "FRONT_LOCKS_FIRST",
    "HARSH_BRAKING",
    "HARSH_THROTTLE",
    "OBJECTIVES",
    "ONE_WHEEL_SPIN",
    "ON_THE_LIMITER",
    "OVERSTEER",
    "REAR_ANTI_ROLL",
    "REAR_LOCKS_FIRST",
    "SHORT_OF_REVS",
    "STABILITY",
    "STEERING_LOCK",
    "STEERING_PAST_GRIP",
    "TOP_SPEED",
    "TRACTION",
    "UNDERSTEER",
    "Advice",
    "Change",
    "Symptom",
    "advise",
    "apply_change",
    "change_for",
    "lap_symptoms",
    "rank",
    "symptoms",
]
