"""What to change in the set-up, from what the laps show.

The laps of a stint are read for *symptoms*: a wheel that locks before
the others, a front axle that slides through the corners, a driven wheel
that spins on the way out, an engine on its limiter before the braking
point. Each symptom is a measurement (seconds, degrees, shares of the
lap), taken lap by lap and kept only if most of the laps show it. A rule
turns a symptom into one change of the set-up, in the units of the LFS
garage, with what it should give and what it costs. All the changes
together are one set-up for the whole lap: a stable base, the set-up
given with what the laps show going wrong put right, for the driver to
take further to his own driving.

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

Nothing here knows a car or a track. A symptom is a share of the part of
the lap it belongs to, not a number of seconds: locked wheels against the
time on the brakes, sliding against the time in the corners, wheelspin
against the time on the throttle, the limiter against the lap. So a lap
of forty seconds and one of three minutes are read alike. What depends on
the car is taken from the set-up file when there is one: the steering
lock, the differential each axle has.

The thresholds were set on real laps of 19 December 2026: the LFS AI in a
front-wheel-drive road car at Blackwood and in a single-seater at Aston
(it brakes without ever reaching 90 % of the pedal, and shows none of
these symptoms in either), and a driver on a gamepad, who shows the
driver's ones in every lap. They are few cars: the advice is a reading of
the laps, not a verdict.

The order of the work
---------------------
A set-up is not developed all at once: a change moves what the next one
is read from. So the work is done in three *calibrations*, each read
from a stint driven with the set-up of the one before
(:func:`calibrate`):

1. **Base** (:data:`BASE`): the brakes, the steering lock and the gearbox
   for the track. What every later reading depends on: wheels that lock
   on the way in, front tyres turned past their grip or an engine on its
   limiter falsify what the laps say of the balance.
2. **Balance** (:data:`BALANCE`): the grip of each axle in the corners,
   with the anti-roll bars.
3. **Final trim** (:data:`FINAL`): what happens on the way out of the
   corners (the differential), and everything again with all the changes
   in, because each of them moves the others a little.

It is the order of the set-up guides of the LFS manual (brakes first; the
anti-roll bars for the overall balance and what acts in the transitions
after them; the gearbox fitted to what the car then does; and the list
gone through more than once) and of race engineering practice: first what
the rest is measured through, then the steady balance, then the
transitions. A calibration proposes what belongs to its step and to the
ones before it; what belongs to a later step is seen and left for it.

The Set-up tab of Studio shows the advice (``studio.widgets.setup_page``);
:func:`apply_change` makes the set-up a change asks for.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .gearing import GearReview, review_gears
from .lap import LapTelemetry
from .lap_kpis import CORNERING_MIN_G, FRONT, PEDAL_FULL, PEDAL_ON, REAR
from .setup_file import CarSetup, with_values

_G = 9.80665

# --- what a symptom is called ---------------------------------------------
HARSH_BRAKING = "harsh_braking"
FRONT_LOCKS_FIRST = "front_locks_first"
REAR_LOCKS_FIRST = "rear_locks_first"
BRAKES_SHORT_OF_GRIP = "brakes_short_of_grip"
STEERING_PAST_GRIP = "steering_past_grip"
UNDERSTEER = "understeer"
OVERSTEER = "oversteer"
ONE_WHEEL_SPIN = "one_wheel_spin"
HARSH_THROTTLE = "harsh_throttle"
GEARING = "gearing"

# --- what can be changed ----------------------------------------------------
BRAKE_STRENGTH = "brake_strength"
BRAKE_BALANCE = "brake_balance"
STEERING_LOCK = "steering_lock"
FRONT_ANTI_ROLL = "front_anti_roll"
REAR_ANTI_ROLL = "rear_anti_roll"
DIFF_POWER_LOCK = "diff_power_lock"
GEAR_RATIOS = "gear_ratios"

# --- the order of the work ----------------------------------------------------
#: The calibrations a set-up is developed in (see the module).
BASE, BALANCE, FINAL = 1, 2, 3
CALIBRATIONS = (BASE, BALANCE, FINAL)

#: The calibration each symptom is put right in.
_STEP = {
    HARSH_BRAKING: BASE,
    FRONT_LOCKS_FIRST: BASE,
    REAR_LOCKS_FIRST: BASE,
    BRAKES_SHORT_OF_GRIP: BASE,
    STEERING_PAST_GRIP: BASE,
    GEARING: BASE,
    UNDERSTEER: BALANCE,
    OVERSTEER: BALANCE,
    ONE_WHEEL_SPIN: FINAL,
    HARSH_THROTTLE: FINAL,
}

#: What unsettles a car most, first: the order of two symptoms as far past
#: their thresholds as each other. The set-up proposed is meant as a stable
#: base, so what makes the car turn round comes before what makes it slow.
_ORDER = (
    REAR_LOCKS_FIRST,
    OVERSTEER,
    HARSH_BRAKING,
    STEERING_PAST_GRIP,
    FRONT_LOCKS_FIRST,
    UNDERSTEER,
    ONE_WHEEL_SPIN,
    HARSH_THROTTLE,
    BRAKES_SHORT_OF_GRIP,
    GEARING,
)

# --- thresholds ----------------------------------------------------------------
# A symptom needs a share of the part of the lap it belongs to (so that the
# length of the lap does not matter) and a least number of seconds (so that
# a lap that hardly brakes, or hardly turns, says nothing).
#: A pedal pressed from 5 % to 90 % in less than this is on or off (seconds).
HARSH_RISE_S = 0.15
#: ...and held near its end for at least this share of the time it is pressed.
HARSH_HELD_SHARE = 0.5
#: Share of the time on the brakes with an axle locked from which it is a symptom.
LOCK_MIN_SHARE = 0.08
LOCK_MIN_S = 0.5
#: One axle locks "first" when it is locked this many times longer than the other.
LOCK_RATIO = 3.0
# How far to move the brake balance is read from the loads: braking as hard
# as the tyres allow, both axles reach their grip together when each makes
# the share of the braking force that it carries of the weight. That is read
# where nothing else loads the tyres: hard braking in a straight line.
#: Lateral acceleration under which the car brakes in a straight line (g).
STRAIGHT_MAX_G = 0.25
#: Braking is hard from this share of the hardest deceleration of the lap.
HARD_BRAKING_SHARE = 0.6
#: Seconds of hard braking in a straight line a lap needs for its loads to be read.
BRAKE_READ_MIN_S = 1.0
#: Points the brake balance moves when the loads do not say how far, and
#: the most it moves in one calibration when they do.
BRAKE_BALANCE_STEP = 2.0
BRAKE_BALANCE_MAX_STEP = 6.0
# The brake strength is right when the pedal at its end puts the tyres at
# the edge of their grip. A driver who holds the pedal there with no wheel
# locked, and tyres short of the grip they showed elsewhere in the lap, has
# brakes that run out before the tyres do.
#: Seconds a lap, and share of its braking, with the pedal at its end in a
#: straight line for that to be read.
FULL_PEDAL_MIN_S = 0.5
FULL_PEDAL_MIN_SHARE = 0.05
#: The grip a tyre showed: this percentile of its force over its load, all the lap.
GRIP_SHOWN_PERCENTILE = 98.0
#: The axle nearer its grip must be under this share of it for the brakes
#: to be short; and the share the stronger brakes aim at.
GRIP_USED_SHORT = 0.90
GRIP_USED_AIM = 0.95
#: The most the brake strength is raised in one calibration, as a share of it.
BRAKE_STRENGTH_MAX_RISE = 0.15
#: Share of the time in the corners with the steering near its end from
#: which it is a symptom.
STEER_AT_LOCK_SHARE = 0.15
#: "Near its end": above this share of the steering lock. The lock is the
#: one of the set-up; without a set-up, the largest angle of the lap when
#: that is a lock at all (degrees).
STEER_NEAR_LOCK = 0.9
STEER_LOCK_MIN_DEG = 15.0
#: Share of the time in the corners with an axle sliding from which it is a symptom.
SLIDE_MIN_SHARE = 0.08
SLIDE_MIN_S = 1.0
#: Front-minus-rear slip angle in the corners from which the car is not
#: neutral (degrees), and from which it is not whatever else the laps show.
BALANCE_MIN_DEG = 1.5
BALANCE_CLEAR_DEG = 3.0
#: Share of the time on the throttle with a driven wheel spinning from
#: which it is a symptom.
SPIN_MIN_SHARE = 0.04
SPIN_MIN_S = 0.5
#: One wheel spins "alone" when it spins this many times longer than its pair.
SPIN_RATIO = 2.0
#: Points of the engine's peak power other gears must put on tap at full
#: throttle for the gearing to be worth changing (see :mod:`.gearing`). Set
#: with the LFS AI as a test driver, an XFG at Blackwood, three flying laps
#: a run: the gears proposed for a set with about a point to gain lapped
#: 0.05 s faster at the highest AI level, against a control run (and 0.12 s
#: at AI level 2, without one). Under a point there is nothing to measure.
GEARING_MIN_GAIN_PCT = 1.0
#: Power the engine must have in top gear at the top speed of the lap (%
#: of its peak): under it the gears are changed for the top speed, whatever
#: they gain elsewhere, when others would give at least two points more.
TOP_SPEED_MIN_POWER_PCT = 97.0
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
class GearChange:
    """One gear to move: by how much, and from what to what when the set-up is known."""

    #: 1 for first.
    gear: int
    #: The multiple to give its ratio (1.05: 5 % shorter).
    factor: float
    current: float | None = None
    target: float | None = None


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
    #: For the gear ratios, which are several values: each gear to move.
    gears: tuple[GearChange, ...] = ()

    @property
    def has_value(self) -> bool:
        """It says what to set, not only which way: it can be made on the set-up."""
        if self.gears:
            return all(gear.target is not None for gear in self.gears)
        return self.target is not None


@dataclass(frozen=True, slots=True)
class Advice:
    """A symptom, and what to do about it."""

    symptom: Symptom
    #: ``None``: nothing in the set-up will do it; it is for the driver.
    change: Change | None

    @property
    def step(self) -> int:
        """The calibration it belongs to: :data:`BASE`, :data:`BALANCE` or :data:`FINAL`."""
        return _STEP[self.symptom.key]


@dataclass(frozen=True, slots=True)
class Calibration:
    """What one stint asks of the set-up, at the step of the work it has reached."""

    #: The step the laps are read for: :data:`BASE`, :data:`BALANCE` or :data:`FINAL`.
    step: int
    #: What it changes: what belongs to the step and to the ones before it,
    #: the earliest step first.
    advice: tuple[Advice, ...]
    #: What the laps also show and is left for a later step.
    later: tuple[Advice, ...]
    #: The steps gone past on these same laps: they had nothing to change.
    passed: tuple[int, ...]

    @property
    def finished(self) -> bool:
        """Nothing left to change at any step: the set-up is the base."""
        return not self.later and not any(item.change is not None for item in self.advice)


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


def _brake_shares(
    frame: pd.DataFrame, seconds: np.ndarray, brake: np.ndarray | None
) -> dict[str, float]:
    """What the front axle makes of its load in hard braking in a straight line.

    ``front_force_pct``: the share of the braking force its tyres make.
    ``front_load_pct``: the share of the weight they carry meanwhile.
    Empty when the lap does not say: no wheel loads, or too little hard
    braking in a straight line.
    """
    force = _column(frame, "brake_bias_front_real")
    load = _column(frame, "load_front_frac")
    lateral = _column(frame, "accel_lat_mps2")
    forward = _column(frame, "accel_long_mps2")
    if brake is None or force is None or load is None or lateral is None or forward is None:
        return {}
    on = np.nan_to_num(brake) > PEDAL_ON
    if not on.any():
        return {}
    slowing = -np.nan_to_num(forward)
    hardest = float(np.percentile(slowing[on], 98))
    hard = (
        on
        & (np.abs(np.nan_to_num(lateral)) < STRAIGHT_MAX_G * _G)
        & (slowing >= HARD_BRAKING_SHARE * hardest)
        & np.isfinite(force)
        & np.isfinite(load)
    )
    if hardest <= 0.0 or float(seconds[hard].sum()) < BRAKE_READ_MIN_S:
        return {}
    return {
        "front_force_pct": 100.0 * min(1.0, max(0.0, float(np.median(force[hard])))),
        "front_load_pct": 100.0 * min(1.0, max(0.0, float(np.median(load[hard])))),
    }


def _grip_shown(frame: pd.DataFrame, wheels: Sequence[str]) -> float | None:
    """The grip the tyres of an axle showed over the lap: force over load, at its highest.

    A high percentile of each wheel while it carries at least half its
    usual load (an unloaded wheel says nothing), and the mean of the two.
    """
    shown = []
    for wheel in wheels:
        load = _column(frame, f"wheel_{wheel}_vertical_load_n")
        along = _column(frame, f"wheel_{wheel}_tyre_long_force_n")
        across = _column(frame, f"wheel_{wheel}_tyre_lat_force_n")
        if load is None or along is None or across is None:
            return None
        good = np.isfinite(load) & np.isfinite(along) & np.isfinite(across)
        if not good.any():
            return None
        loaded = good & (load >= 0.5 * float(np.median(load[good]))) & (load > 0.0)
        if int(loaded.sum()) < 50:
            return None
        use = np.hypot(along[loaded], across[loaded]) / load[loaded]
        shown.append(float(np.percentile(use, GRIP_SHOWN_PERCENTILE)))
    return float(np.mean(shown)) if shown else None


def _axle_braking(frame: pd.DataFrame, wheels: Sequence[str], rows: np.ndarray) -> float | None:
    """Braking force over load of an axle, over ``rows`` (the median)."""
    force = load = None
    for wheel in wheels:
        along = _column(frame, f"wheel_{wheel}_tyre_long_force_n")
        weight = _column(frame, f"wheel_{wheel}_vertical_load_n")
        if along is None or weight is None:
            return None
        force = along if force is None else force + along
        load = weight if load is None else load + weight
    if force is None or load is None:
        return None
    good = rows & np.isfinite(force) & np.isfinite(load) & (load > 0.0)
    return float(np.median(np.abs(force[good]) / load[good])) if good.any() else None


def _short_of_grip(
    frame: pd.DataFrame, seconds: np.ndarray, brake: np.ndarray | None, braking_s: float
) -> dict[str, float]:
    """The figures of brakes that run out before the tyres do; empty when they do not.

    Read with the pedal at its end in a straight line: no axle locked,
    and the axle nearer its grip still short of what its tyres showed in
    the lap (:data:`GRIP_USED_SHORT`).
    """
    lateral = _column(frame, "accel_lat_mps2")
    if brake is None or lateral is None or braking_s <= 0.0:
        return {}
    full = (np.nan_to_num(brake) >= PEDAL_FULL) & (
        np.abs(np.nan_to_num(lateral)) < STRAIGHT_MAX_G * _G
    )
    full_s = float(seconds[full].sum())
    if not _enough(full_s, braking_s, FULL_PEDAL_MIN_SHARE, FULL_PEDAL_MIN_S):
        return {}
    for axle in (FRONT, REAR):
        locked = float(seconds[full & _flag(frame, "wheel_*_lockup", axle)].sum())
        if locked >= LOCK_MIN_SHARE * full_s:
            return {}  # that axle is at its grip: it is the balance, not the strength
    used = []
    for axle in (FRONT, REAR):
        grip, braking = _grip_shown(frame, axle), _axle_braking(frame, axle, full)
        if not grip or braking is None:
            return {}
        used.append(braking / grip)
    if max(used) >= GRIP_USED_SHORT:
        return {}
    return {
        "full_pedal_s": full_s,
        "full_pedal_pct": _pct(full_s, braking_s),
        "front_used_pct": 100.0 * used[0],
        "rear_used_pct": 100.0 * used[1],
        "used_pct": 100.0 * max(used),
        "headroom_pct": 100.0 * (1.0 - max(used)),
    }


def gearing_worth_changing(gears: GearReview) -> bool:
    """Do other gears give enough to be changed for: power on tap, or top speed?"""
    short_of_top_speed = (
        gears.top_power_pct < TOP_SPEED_MIN_POWER_PCT
        and gears.best_top_power_pct >= gears.top_power_pct + 2.0
    )
    return gears.gain_pct >= GEARING_MIN_GAIN_PCT or short_of_top_speed


def _enough(flagged_s: float, phase_s: float, min_share: float, min_s: float) -> bool:
    """Is ``flagged_s`` a symptom: long enough, and enough of its part of the lap?"""
    return flagged_s >= min_s and phase_s > 0.0 and flagged_s / phase_s >= min_share


def _pct(part_s: float, whole_s: float) -> float:
    return 100.0 * min(1.0, part_s / whole_s) if whole_s > 0.0 else 0.0


def has_wheel_data(lap: LapTelemetry) -> bool:
    """Does ``lap`` say what its tyres did (it was recorded with OutSim's wheels)?"""
    frame = lap.enriched
    for kind in ("lockup", "sliding", "wheelspin"):
        for wheel in (*FRONT, *REAR):
            values = _column(frame, f"wheel_{wheel}_{kind}")
            if values is not None and np.isfinite(values).any():
                return True
    return False


def lap_symptoms(
    lap: LapTelemetry, steering_lock_deg: float | None = None
) -> dict[str, dict[str, float]]:
    """The symptoms one lap shows: ``{key: figures}``.

    ``steering_lock_deg`` is the lock of the set-up the lap was driven
    with, when it is known. A lap without the wheel channels of OutSim
    shows none of the tyre symptoms; a lap without a channel a symptom
    needs does not show it.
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
    braking_s = float(seconds[np.nan_to_num(brake) > PEDAL_ON].sum()) if brake is not None else 0.0
    power_s = (
        float(seconds[np.nan_to_num(throttle) > PEDAL_ON].sum()) if throttle is not None else 0.0
    )
    lateral = _column(frame, "accel_lat_mps2")
    turning = (
        np.abs(np.nan_to_num(lateral)) >= CORNERING_MIN_G * _G
        if lateral is not None
        else np.zeros(len(frame), dtype=bool)
    )
    turning_s = float(seconds[turning].sum())

    # --- brakes -------------------------------------------------------------
    front_lock = float(seconds[_flag(frame, "wheel_*_lockup", FRONT)].sum())
    rear_lock = float(seconds[_flag(frame, "wheel_*_lockup", REAR)].sum())
    locks = {
        "front_lock_s": front_lock,
        "rear_lock_s": rear_lock,
        "front_lock_pct": _pct(front_lock, braking_s),
        "rear_lock_pct": _pct(rear_lock, braking_s),
        "lock_pct": _pct(max(front_lock, rear_lock), braking_s),
        **_brake_shares(frame, seconds, brake),
    }
    front_locks = _enough(front_lock, braking_s, LOCK_MIN_SHARE, LOCK_MIN_S)
    rear_locks = _enough(rear_lock, braking_s, LOCK_MIN_SHARE, LOCK_MIN_S)
    if harsh_brake and (front_locks or rear_locks):
        found[HARSH_BRAKING] = locks
    elif front_locks and front_lock >= LOCK_RATIO * rear_lock:
        found[FRONT_LOCKS_FIRST] = locks
    elif rear_locks and rear_lock >= LOCK_RATIO * front_lock:
        found[REAR_LOCKS_FIRST] = locks
    elif not (front_locks or rear_locks):
        short = _short_of_grip(frame, seconds, brake, braking_s)
        if short:
            found[BRAKES_SHORT_OF_GRIP] = short

    # --- balance -------------------------------------------------------------
    front_slide = float(seconds[_flag(frame, "wheel_*_sliding", FRONT)].sum())
    rear_slide = float(seconds[_flag(frame, "wheel_*_sliding", REAR)].sum())
    front_slides = _enough(front_slide, turning_s, SLIDE_MIN_SHARE, SLIDE_MIN_S)
    rear_slides = _enough(rear_slide, turning_s, SLIDE_MIN_SHARE, SLIDE_MIN_S)
    steer = _column(frame, "input_steer")
    at_lock_share = 0.0
    lock_deg = 0.0
    if steer is not None and np.isfinite(steer).any():
        angle = np.abs(np.degrees(np.nan_to_num(steer)))
        if steering_lock_deg is not None and steering_lock_deg > 0.0:
            lock_deg = float(steering_lock_deg)
        elif float(angle.max()) >= STEER_LOCK_MIN_DEG:
            lock_deg = float(angle.max())
        if lock_deg > 0.0 and turning_s > 0.0:
            at_lock = float(seconds[angle >= STEER_NEAR_LOCK * lock_deg].sum())
            at_lock_share = min(1.0, at_lock / turning_s)
    slides = {
        "front_slide_s": front_slide,
        "rear_slide_s": rear_slide,
        "front_slide_pct": _pct(front_slide, turning_s),
        "rear_slide_pct": _pct(rear_slide, turning_s),
    }
    past_grip = at_lock_share >= STEER_AT_LOCK_SHARE and front_slides
    if past_grip:
        found[STEERING_PAST_GRIP] = {
            **slides,
            "at_lock_pct": 100.0 * at_lock_share,
            "lock_deg": lock_deg,
        }
    balance = _column(frame, "slip_angle_balance_rad")
    if balance is not None:
        cornering = turning & np.isfinite(balance)
        if cornering.any():
            median = math.degrees(float(np.median(balance[cornering])))
            figures = {**slides, "balance_deg": median}
            # A front axle slid by the steering says nothing of the balance of the car.
            front_led = median >= BALANCE_MIN_DEG and front_slides and front_slide >= rear_slide
            rear_led = rear_slides and rear_slide > front_slide
            if not past_grip and (front_led or median >= BALANCE_CLEAR_DEG):
                found[UNDERSTEER] = figures
            elif median <= -BALANCE_MIN_DEG or rear_led:
                found[OVERSTEER] = figures

    # --- traction -------------------------------------------------------------
    for axle in (FRONT, REAR):
        left = float(seconds[_flag(frame, "wheel_*_wheelspin", axle[:1])].sum())
        right = float(seconds[_flag(frame, "wheel_*_wheelspin", axle[1:])].sum())
        more, less = max(left, right), min(left, right)
        if not _enough(more, power_s, SPIN_MIN_SHARE, SPIN_MIN_S):
            continue
        figures = {
            "spin_left_s": left,
            "spin_right_s": right,
            "spin_pct": _pct(more, power_s),
            "front_axle": 1.0 if axle is FRONT else 0.0,
        }
        if harsh_throttle:
            found[HARSH_THROTTLE] = figures
        if more >= SPIN_RATIO * max(less, 0.05):
            found[ONE_WHEEL_SPIN] = figures

    # --- gearing ---------------------------------------------------------------
    # From the power curve the engine reported over the lap: how much of its
    # peak the gears keep on tap at full throttle, the power it has at the
    # top speed of the lap, and the gears that would do better at both.
    gears = review_gears([lap])
    if gears is not None and gearing_worth_changing(gears):
        figures = {
            "power_pct": gears.power_pct,
            "power_best_pct": gears.best_power_pct,
            "gain_pct": gears.gain_pct,
            "top_kmh": 3.6 * gears.top_speed_ms,
            "top_gear_rpm": gears.top_gear_rpm,
            "top_gear_best_rpm": gears.best_top_gear_rpm,
            "top_power_pct": gears.top_power_pct,
            "top_power_best_pct": gears.best_top_power_pct,
            "peak_power_rpm": gears.peak_power_rpm,
        }
        figures.update({f"gear_{number}": factor for number, factor in gears.factors.items()})
        found[GEARING] = figures
    return found


# ---------------------------------------------------------------------------
# From the laps to the advice
# ---------------------------------------------------------------------------

#: The gear ratios a set-up file can hold.
GEAR_RATIO_RANGE = (0.5, 7.5)

_DRIVER_SYMPTOMS = frozenset({HARSH_BRAKING, STEERING_PAST_GRIP, HARSH_THROTTLE})

#: How far past its threshold a symptom is: ``(figure, threshold)`` pairs,
#: the furthest counts; the severity is 1 at three times the threshold.
_MEASURE: dict[str, tuple[tuple[str, float], ...]] = {
    HARSH_BRAKING: (("lock_pct", 100.0 * LOCK_MIN_SHARE),),
    FRONT_LOCKS_FIRST: (("front_lock_pct", 100.0 * LOCK_MIN_SHARE),),
    REAR_LOCKS_FIRST: (("rear_lock_pct", 100.0 * LOCK_MIN_SHARE),),
    BRAKES_SHORT_OF_GRIP: (("headroom_pct", 100.0 * (1.0 - GRIP_USED_SHORT)),),
    STEERING_PAST_GRIP: (("front_slide_pct", 100.0 * SLIDE_MIN_SHARE),),
    UNDERSTEER: (("balance_deg", BALANCE_MIN_DEG), ("front_slide_pct", 100.0 * SLIDE_MIN_SHARE)),
    OVERSTEER: (("balance_deg", BALANCE_MIN_DEG), ("rear_slide_pct", 100.0 * SLIDE_MIN_SHARE)),
    ONE_WHEEL_SPIN: (("spin_pct", 100.0 * SPIN_MIN_SHARE),),
    HARSH_THROTTLE: (("spin_pct", 100.0 * SPIN_MIN_SHARE),),
    GEARING: (("gain_pct", GEARING_MIN_GAIN_PCT),),
}


def symptoms(laps: Sequence[LapTelemetry], setup: CarSetup | None = None) -> list[Symptom]:
    """What most of ``laps`` show, the worst first.

    ``setup`` is the set-up they were driven with, when it is known: its
    steering lock is what "the steering at its end" is measured against.
    """
    lock = float(setup.steering_lock_deg) if setup is not None else None
    per_lap = [lap_symptoms(lap, lock) for lap in laps]
    out: list[Symptom] = []
    for key in sorted({key for found in per_lap for key in found}):
        shown = [found[key] for found in per_lap if key in found]
        if len(shown) < MOST_LAPS * len(per_lap):
            continue
        names = sorted({name for figures in shown for name in figures})
        figures = {name: float(np.median([f[name] for f in shown if name in f])) for name in names}
        severity = max(
            (abs(figures.get(name, 0.0)) / (3.0 * threshold) for name, threshold in _MEASURE[key]),
            default=0.5,  # nothing to measure it by: in the middle
        )
        out.append(
            Symptom(
                key,
                len(shown),
                len(per_lap),
                min(1.0, max(0.0, severity)),
                figures,
                key in _DRIVER_SYMPTOMS,
            )
        )
    return sorted(out, key=lambda s: (-s.severity, _ORDER.index(s.key)))


def _stepped(current: float | None, share: float) -> float | None:
    return None if current is None else current * (1.0 + share)


def change_for(symptom: Symptom, setup: CarSetup | None) -> Change | None:
    """The change of the set-up a symptom calls for (``None``: none will do it)."""
    key = symptom.key
    if key == HARSH_BRAKING:
        now = setup.brake_strength_nm if setup else None
        target = None if now is None else float(round(now * 0.85 / 5.0) * 5.0)
        return Change(BRAKE_STRENGTH, -1, now, target, "Nm", 0.15)
    if key == BRAKES_SHORT_OF_GRIP:
        # Stronger by what the tyres have left, a little short of all of it.
        now = setup.brake_strength_nm if setup else None
        used = symptom.figures.get("used_pct", 100.0 * GRIP_USED_SHORT) / 100.0
        rise = min(BRAKE_STRENGTH_MAX_RISE, max(0.0, GRIP_USED_AIM / max(used, 0.01) - 1.0))
        target = None if now is None else float(round(now * (1.0 + rise) / 5.0) * 5.0)
        return Change(BRAKE_STRENGTH, 1, now, target, "Nm", rise)
    if key in (FRONT_LOCKS_FIRST, REAR_LOCKS_FIRST):
        direction = -1 if key == FRONT_LOCKS_FIRST else 1
        now = float(setup.brake_balance_front_pct) if setup else None
        # How far: until the front axle makes the share of the braking force
        # that it carries of the weight, when the loads were read and point
        # the way the locked wheels do. Otherwise a step.
        step = BRAKE_BALANCE_STEP
        figures = symptom.figures
        if "front_load_pct" in figures and "front_force_pct" in figures:
            short = (figures["front_load_pct"] - figures["front_force_pct"]) * direction
            if short >= 1.0:
                step = min(BRAKE_BALANCE_MAX_STEP, float(round(short)))
        target = None if now is None else min(95.0, max(5.0, now + step * direction))
        return Change(BRAKE_BALANCE, direction, now, target, "%", step)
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
    if key == GEARING:
        # Each gear by the multiple the power curve asks for. A higher ratio
        # is a shorter gear: more revs at the same speed.
        moved = []
        for name in sorted(symptom.figures):
            if not name.startswith("gear_"):
                continue
            number, factor = int(name[5:]), float(symptom.figures[name])
            fitted = setup.gear_ratios[number - 1] if setup and 0 < number <= 7 else None
            target = None if fitted is None else round(fitted * factor, 3)
            if target is not None and not GEAR_RATIO_RANGE[0] <= target <= GEAR_RATIO_RANGE[1]:
                target = None  # past what the garage holds
            moved.append(GearChange(number, factor, fitted, target))
        step = max((abs(gear.factor - 1.0) for gear in moved), default=0.0)
        return Change(GEAR_RATIOS, 0, None, None, "", step, "", tuple(moved))
    return None  # HARSH_THROTTLE: the set-up cannot press the pedal more gently


def advise(laps: Sequence[LapTelemetry], setup: CarSetup | None = None) -> list[Advice]:
    """Everything the laps ask of the set-up, what unsettles the car most first.

    One reading of the whole lap, for one set-up: there is no aim to
    choose. With ``setup`` the changes say from what to what; without it,
    which way and by how much.
    """
    return [Advice(found, change_for(found, setup)) for found in symptoms(laps, setup)]


def calibrate(
    laps: Sequence[LapTelemetry], setup: CarSetup | None = None, done: int = 0
) -> Calibration:
    """What ``laps`` ask of the set-up at the next step of the work.

    ``done`` is how many calibrations ``setup`` has been through already
    (0 for a set-up the work starts from). The laps are read for the step
    after it. A step with nothing to change needs no stint of its own:
    it is gone past, and the same laps are read for the next one. The
    last step is read as often as it is asked for.
    """
    found = advise(laps, setup)

    def asks(step: int) -> bool:
        return any(item.change is not None and item.step <= step for item in found)

    first = min(max(int(done), 0) + 1, FINAL)
    step = first
    while step < FINAL and not asks(step):
        step += 1
    now = sorted((item for item in found if item.step <= step), key=lambda item: item.step)
    later = tuple(item for item in found if item.step > step)
    return Calibration(step, tuple(now), later, tuple(range(first, step)))


def apply_change(setup: CarSetup, change: Change) -> CarSetup:
    """``setup`` with ``change`` made: one value moved, the rest as it was.

    Raises ``ValueError`` for a change without a target (the set-up it
    was worked out for was not known, or it has no such setting).
    """
    if not change.has_value:
        raise ValueError(f"the change of {change.parameter} has no value to set")
    if change.parameter == GEAR_RATIOS:
        ratios = {gear.gear: float(gear.target or 0.0) for gear in change.gears}
        return with_values(setup, gear_ratios=ratios)
    target = float(change.target or 0.0)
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
    raise ValueError(f"unknown set-up parameter {change.parameter!r}")


__all__ = [
    "BALANCE",
    "BASE",
    "BRAKES_SHORT_OF_GRIP",
    "BRAKE_BALANCE",
    "BRAKE_STRENGTH",
    "CALIBRATIONS",
    "DIFF_POWER_LOCK",
    "FINAL",
    "FRONT_ANTI_ROLL",
    "FRONT_LOCKS_FIRST",
    "GEARING",
    "GEAR_RATIOS",
    "HARSH_BRAKING",
    "HARSH_THROTTLE",
    "ONE_WHEEL_SPIN",
    "OVERSTEER",
    "REAR_ANTI_ROLL",
    "REAR_LOCKS_FIRST",
    "STEERING_LOCK",
    "STEERING_PAST_GRIP",
    "UNDERSTEER",
    "Advice",
    "Calibration",
    "Change",
    "GearChange",
    "Symptom",
    "advise",
    "apply_change",
    "calibrate",
    "change_for",
    "gearing_worth_changing",
    "has_wheel_data",
    "lap_symptoms",
    "symptoms",
]
