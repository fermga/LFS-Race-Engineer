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

from .braking import BrakeBalance, BrakeSizing, balance_brakes, size_brakes
from .cornering import loaded_lean
from .gearing import GearReview, review_gears
from .lap import LapTelemetry
from .lap_kpis import CORNERING_MIN_G, FRONT, PEDAL_FULL, PEDAL_ON, REAR
from .setup_file import CAMBER_RANGE_DEG, CarSetup, with_values

_G = 9.80665

# --- what a symptom is called ---------------------------------------------
HARSH_BRAKING = "harsh_braking"
FRONT_LOCKS_FIRST = "front_locks_first"
REAR_LOCKS_FIRST = "rear_locks_first"
BRAKE_BALANCE_OFF = "brake_balance_off"
BRAKES_SHORT_OF_GRIP = "brakes_short_of_grip"
BRAKES_PAST_GRIP = "brakes_past_grip"
STEERING_PAST_GRIP = "steering_past_grip"
UNDERSTEER = "understeer"
OVERSTEER = "oversteer"
ONE_WHEEL_SPIN = "one_wheel_spin"
HARSH_THROTTLE = "harsh_throttle"
GEARING = "gearing"
FRONT_TYRES_LEAN_OUT = "front_tyres_lean_out"
REAR_TYRES_LEAN_OUT = "rear_tyres_lean_out"

# --- what can be changed ----------------------------------------------------
BRAKE_STRENGTH = "brake_strength"
BRAKE_BALANCE = "brake_balance"
STEERING_LOCK = "steering_lock"
FRONT_ANTI_ROLL = "front_anti_roll"
REAR_ANTI_ROLL = "rear_anti_roll"
DIFF_POWER_LOCK = "diff_power_lock"
GEAR_RATIOS = "gear_ratios"
FRONT_CAMBER = "front_camber"
REAR_CAMBER = "rear_camber"

# --- the order of the work ----------------------------------------------------
#: The calibrations a set-up is developed in (see the module).
BASE, BALANCE, FINAL = 1, 2, 3
CALIBRATIONS = (BASE, BALANCE, FINAL)

#: The calibration each symptom is put right in.
_STEP = {
    HARSH_BRAKING: BASE,
    FRONT_LOCKS_FIRST: BASE,
    REAR_LOCKS_FIRST: BASE,
    BRAKE_BALANCE_OFF: BASE,
    BRAKES_SHORT_OF_GRIP: BASE,
    BRAKES_PAST_GRIP: BASE,
    STEERING_PAST_GRIP: BASE,
    GEARING: BASE,
    FRONT_TYRES_LEAN_OUT: BASE,
    REAR_TYRES_LEAN_OUT: BASE,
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
    BRAKES_PAST_GRIP,
    UNDERSTEER,
    ONE_WHEEL_SPIN,
    HARSH_THROTTLE,
    BRAKE_BALANCE_OFF,
    BRAKES_SHORT_OF_GRIP,
    FRONT_TYRES_LEAN_OUT,
    REAR_TYRES_LEAN_OUT,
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
#: A locked wheel counts by the share of the load of its axle it carries: both
#: wheels locked are the axle locked; the inside wheel of a car that is turning,
#: locked with next to no load on it, takes next to nothing from the braking.
LOCK_MIN_SHARE = 0.08
LOCK_MIN_S = 0.5
#: One axle locks "first" when it is locked this many times longer than the other.
LOCK_RATIO = 3.0
# How far the brakes are from what the tyres of LFS allow is worked out from
# the stint as a whole. The brake balance, by :func:`.braking.balance_brakes`:
# the split of the force that leaves both axles as near their limit in the
# hard braking in a straight line, each wheel taken with the load it carries
# there. The brake strength, by :func:`.braking.size_brakes`: the one that
# puts each axle at the peak of the curve of its tyres with the pedal at its
# end. Laps that say neither (no wheel data, or nobody braked hard enough for
# the tyres to show what they hold) are read by the locked wheels alone.
#: Points the brake balance moves when the laps do not say how far it is off.
BRAKE_BALANCE_STEP = 2.0
#: Points the balance must be from the one that evens the axles, and share
#: of it the brake strength must be from its own, to be moved. The even
#: split was measured to come out within a point from one run to the next,
#: and from one brake balance to another (five cars, the LFS AI driving).
BRAKE_BALANCE_MIN_PTS = 1.5
BRAKE_STRENGTH_MIN_SHARE = 0.05
#: Share of the hard braking an axle must spend past its grip (%) for the
#: force its tyres make to be no measure of what its brake asks: a tyre past
#: its grip gives what it holds, whatever the brake asks. The balance of the
#: set-up is then taken for what the brakes ask. Measured in an XFG with its
#: rear tyres past their grip 58 % of the hard braking: its front tyres made
#: 75 % of the force with a balance of 72 %, and the same 75 % with one of 64.
BALANCE_PAST_GRIP_PCT = 25.0
#: How much of what the tyres hold the car must be slowed with in its hard
#: braking (%) for the balance to be moved to the rear. The harder a car
#: slows, the more of its weight is on the front axle: the even split of a
#: driver who brakes far under the limit is further to the rear than the one
#: he will need when he does brake at it, and a rear axle given too much
#: locks first. The LFS AI brakes at 57 to 75 % by this measure.
BALANCE_MIN_USED_PCT = 50.0
#: How much harder the car must be able to slow with the pedal at its end
#: for brakes whose wheels do not lock to be worth changing (%).
BRAKING_MIN_GAIN_PCT = 5.0
#: The furthest the sizing is followed in one go: points of balance, and
#: multiples of the brake strength.
BRAKE_BALANCE_MAX_STEP = 15.0
BRAKE_STRENGTH_FACTORS = (0.6, 1.5)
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
#: throttle for the gearing to be worth changing (see :mod:`.gearing`).
#: Under a point the gain is too small to tell one run from the next.
GEARING_MIN_GAIN_PCT = 1.0
#: Power the engine must have in top gear at the top speed of the lap (%
#: of its peak): under it the gears are changed for the top speed, whatever
#: they gain elsewhere, when others would give at least two points more.
TOP_SPEED_MIN_POWER_PCT = 97.0
#: Degrees the loaded tyre of an axle must lean outwards on the road in the
#: corners for its camber to be moved (see :mod:`.cornering`: every degree
#: was measured to cost a tenth of a second a lap).
LEAN_MIN_DEG = 0.5
#: The camber of an axle is moved only when that axle is the one that works
#: harder in the corners: its tyres slip at least as much as the others,
#: to within this many degrees of front-minus-rear slip angle. Grip given
#: to the other axle does not make the car faster: measured in an FBM that
#: understeers a little (0.4 degrees), bringing the front tyres upright
#: gained 0.096 s a lap and bringing the rear ones upright lost 0.064 s.
LEAN_BALANCE_DEG = 0.25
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


def _locked_seconds(frame: pd.DataFrame, seconds: np.ndarray, wheels: Sequence[str]) -> float:
    """Seconds an axle is locked, each wheel counted by the load it carries.

    What a locked wheel takes from the braking is what its load would have
    let it give: measured in LFS, the inside rear wheel of a front-wheel-drive
    car on its way into a corner carries about 7 % of its load at rest, stops
    turning at the lightest touch of the pedal, and the car loses nothing by
    it. So a wheel counts by its share of the load of its axle at that
    moment: the two wheels locked are the whole axle. Laps without the loads
    of the wheels count the time with either wheel locked.
    """
    flags: list[np.ndarray] = []
    loads: list[np.ndarray | None] = []
    for wheel in wheels:
        flag = _column(frame, f"wheel_{wheel}_lockup")
        still = np.zeros(len(frame), dtype=bool) if flag is None else np.nan_to_num(flag) > 0.5
        flags.append(still)
        loads.append(_column(frame, f"wheel_{wheel}_vertical_load_n"))
    either = np.any(flags, axis=0)
    if any(load is None for load in loads):
        return float(seconds[either].sum())
    carried = [np.clip(np.nan_to_num(load), 0.0, None) for load in loads if load is not None]
    whole = np.sum(carried, axis=0)
    locked = np.sum(
        [np.where(flag, load, 0.0) for flag, load in zip(flags, carried, strict=True)], axis=0
    )
    share = np.divide(locked, whole, out=np.zeros(len(frame)), where=whole > 0.0)
    # Nothing on the axle at all (both wheels in the air): either wheel locked counts.
    share = np.where(whole > 0.0, share, either.astype(float))
    return float((seconds * share).sum())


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
    front_lock = _locked_seconds(frame, seconds, FRONT)
    rear_lock = _locked_seconds(frame, seconds, REAR)
    locks = {
        "front_lock_s": front_lock,
        "rear_lock_s": rear_lock,
        "front_lock_pct": _pct(front_lock, braking_s),
        "rear_lock_pct": _pct(rear_lock, braking_s),
        "lock_pct": _pct(max(front_lock, rear_lock), braking_s),
    }
    front_locks = _enough(front_lock, braking_s, LOCK_MIN_SHARE, LOCK_MIN_S)
    rear_locks = _enough(rear_lock, braking_s, LOCK_MIN_SHARE, LOCK_MIN_S)
    if harsh_brake and (front_locks or rear_locks):
        found[HARSH_BRAKING] = locks
    elif front_locks and front_lock >= LOCK_RATIO * rear_lock:
        found[FRONT_LOCKS_FIRST] = locks
    elif rear_locks and rear_lock >= LOCK_RATIO * front_lock:
        found[REAR_LOCKS_FIRST] = locks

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

    # --- how the loaded tyres stand on the road ------------------------------------
    # Front minus rear slip angle in the corners: which axle works harder (0 when the
    # lap does not say, and then both are read).
    slip = 0.0
    if balance is not None and (turning & np.isfinite(balance)).any():
        slip = math.degrees(float(np.median(balance[turning & np.isfinite(balance)])))
    for key, wheels, harder in (
        (FRONT_TYRES_LEAN_OUT, FRONT, slip >= -LEAN_BALANCE_DEG),
        (REAR_TYRES_LEAN_OUT, REAR, slip <= LEAN_BALANCE_DEG),
    ):
        lean = loaded_lean(frame, wheels)
        if harder and lean is not None and lean >= LEAN_MIN_DEG:
            found[key] = {"lean_deg": lean, "balance_deg": slip}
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
    BRAKE_BALANCE_OFF: (("off_pts", BRAKE_BALANCE_MIN_PTS),),
    BRAKES_SHORT_OF_GRIP: (("gain_pct", BRAKING_MIN_GAIN_PCT),),
    BRAKES_PAST_GRIP: (("past_pct", 100.0 * BRAKE_STRENGTH_MIN_SHARE),),
    STEERING_PAST_GRIP: (("front_slide_pct", 100.0 * SLIDE_MIN_SHARE),),
    UNDERSTEER: (("balance_deg", BALANCE_MIN_DEG), ("front_slide_pct", 100.0 * SLIDE_MIN_SHARE)),
    OVERSTEER: (("balance_deg", BALANCE_MIN_DEG), ("rear_slide_pct", 100.0 * SLIDE_MIN_SHARE)),
    ONE_WHEEL_SPIN: (("spin_pct", 100.0 * SPIN_MIN_SHARE),),
    HARSH_THROTTLE: (("spin_pct", 100.0 * SPIN_MIN_SHARE),),
    GEARING: (("gain_pct", GEARING_MIN_GAIN_PCT),),
    FRONT_TYRES_LEAN_OUT: (("lean_deg", LEAN_MIN_DEG),),
    REAR_TYRES_LEAN_OUT: (("lean_deg", LEAN_MIN_DEG),),
}


def _severity(key: str, figures: dict[str, float]) -> float:
    """From 0 to 1: how far past its threshold a symptom is (1 at three times it)."""
    severity = max(
        (abs(figures.get(name, 0.0)) / (3.0 * threshold) for name, threshold in _MEASURE[key]),
        default=0.5,  # nothing to measure it by: in the middle
    )
    return min(1.0, max(0.0, severity))


def pedal_held(laps: Sequence[LapTelemetry]) -> bool:
    """Does the driver use the brake as a switch in most of ``laps``: stamped on, and held?"""
    held = 0
    for lap in laps:
        frame = _rows(lap)
        held += _harsh(_column(frame, "brake"), frame, _seconds(frame))
    return bool(laps) and held >= MOST_LAPS * len(laps)


def _braked(
    found: list[Symptom],
    sizing: BrakeSizing | None,
    even: BrakeBalance | None,
    setting: float | None,
    laps: int,
) -> list[Symptom]:
    """``found`` with what the stint says of its brakes: figures, and symptoms of its own.

    The brake balance is read from the hard braking in a straight line
    (``even``): how far the split of the force is from the one that
    leaves both axles as near their limit. The brake strength is read
    from the sizing of the brakes against the curve of the tyres
    (``sizing``). ``setting`` is the brake balance of the set-up, when it
    is known.

    The symptoms read from the locked wheels get those figures, so that
    their change is the one worked out. Brakes whose wheels do not lock
    in most laps can still be off: a balance away from the even one, a
    pedal that runs out before the tyres do or after. Those are symptoms
    of the stint, not of a lap.
    """
    figures: dict[str, float] = {}
    off: float | None = None
    if even is not None:
        now = even.front_now_pct
        past = max(even.front_past_pct, even.rear_past_pct)
        if setting is not None and past >= BALANCE_PAST_GRIP_PCT:
            # An axle past its grip makes what its tyres give, not what its brake asks.
            now = setting
            figures["balance_from_setup"] = 1.0
        off = even.even_front_pct - now
        figures.update(
            front_now_pct=now,
            even_front_pct=even.even_front_pct,
            off_pts=off,
            balance_s=even.seconds,
            used_pct=even.used_pct,
            front_past_pct=even.front_past_pct,
            rear_past_pct=even.rear_past_pct,
        )
    strength_off = False
    if sizing is not None:
        figures.update(
            full_pedal_g=sizing.full_pedal_g,
            best_g=sizing.best_g,
            gain_pct=sizing.gain_pct,
            strength_factor=sizing.strength_factor,
            past_pct=100.0 * (1.0 - sizing.strength_factor),
            front_peak=sizing.front_peak,
            rear_peak=sizing.rear_peak,
            front_aim=sizing.front_aim,
            rear_aim=sizing.rear_aim,
            pedal_held=float(sizing.pedal_held),
        )
        strength_off = abs(sizing.strength_factor - 1.0) >= BRAKE_STRENGTH_MIN_SHARE
    out = []
    for symptom in found:
        if sizing is not None and symptom.key == HARSH_BRAKING and not strength_off:
            continue  # the strength is the one the tyres ask for: what locks is the balance
        if symptom.key in (HARSH_BRAKING, FRONT_LOCKS_FIRST, REAR_LOCKS_FIRST):
            symptom = Symptom(
                symptom.key,
                symptom.laps,
                symptom.of,
                symptom.severity,
                {**symptom.figures, **figures},
                symptom.driver,
            )
        out.append(symptom)
    keys = {symptom.key for symptom in out}
    locks_first = keys & {FRONT_LOCKS_FIRST, REAR_LOCKS_FIRST}
    if even is not None and off is not None and not locks_first:
        # To the front whenever the laps ask for it; to the rear only for a driver who
        # brakes near enough the limit for the split to be the one he needs there.
        hard_enough = off > 0.0 or even.used_pct >= BALANCE_MIN_USED_PCT
        if abs(off) >= BRAKE_BALANCE_MIN_PTS and hard_enough:
            key = BRAKE_BALANCE_OFF
            out.append(Symptom(key, laps, laps, _severity(key, figures), figures))
    if sizing is not None and HARSH_BRAKING not in keys and strength_off:
        if sizing.strength_factor > 1.0 and sizing.gain_pct >= BRAKING_MIN_GAIN_PCT:
            key = BRAKES_SHORT_OF_GRIP
            out.append(Symptom(key, laps, laps, _severity(key, figures), figures))
        elif sizing.strength_factor < 1.0 and sizing.past_grip:
            key = BRAKES_PAST_GRIP
            out.append(Symptom(key, laps, laps, _severity(key, figures), figures))
    return out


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
        out.append(
            Symptom(
                key,
                len(shown),
                len(per_lap),
                _severity(key, figures),
                figures,
                key in _DRIVER_SYMPTOMS,
            )
        )
    balance = float(setup.brake_balance_front_pct) if setup is not None else None
    held = pedal_held(laps)
    sizing = size_brakes(laps, balance_front_pct=balance, pedal_held=held) if laps else None
    even = balance_brakes(laps) if laps else None
    if sizing is not None or even is not None:
        out = _braked(out, sizing, even, balance, len(per_lap))
    return sorted(out, key=lambda s: (-s.severity, _ORDER.index(s.key)))


def _stepped(current: float | None, share: float) -> float | None:
    return None if current is None else current * (1.0 + share)


def change_for(symptom: Symptom, setup: CarSetup | None) -> Change | None:
    """The change of the set-up a symptom calls for (``None``: none will do it)."""
    key = symptom.key
    if key in (HARSH_BRAKING, BRAKES_SHORT_OF_GRIP, BRAKES_PAST_GRIP):
        # The strength the tyres ask for, when the laps sized the brakes: the pedal at
        # its end puts each axle at the peak of its curve. Otherwise a step: less for
        # a pedal used as a switch.
        now = setup.brake_strength_nm if setup else None
        low, high = BRAKE_STRENGTH_FACTORS
        fallback = {HARSH_BRAKING: 0.85, BRAKES_SHORT_OF_GRIP: 1.10, BRAKES_PAST_GRIP: 0.90}[key]
        factor = min(high, max(low, symptom.figures.get("strength_factor", fallback)))
        direction = 1 if factor > 1.0 else -1
        target = None if now is None else float(round(now * factor / 5.0) * 5.0)
        return Change(BRAKE_STRENGTH, direction, now, target, "Nm", abs(factor - 1.0))
    if key in (FRONT_LOCKS_FIRST, REAR_LOCKS_FIRST, BRAKE_BALANCE_OFF):
        # How far: to the split that leaves both axles as near their limit, when the
        # laps say it and it lies the way the locked wheels point. Otherwise a step.
        now = float(setup.brake_balance_front_pct) if setup else None
        off = symptom.figures.get("off_pts")
        direction = {FRONT_LOCKS_FIRST: -1, REAR_LOCKS_FIRST: 1}.get(
            key, 1 if (off or 1.0) > 0 else -1
        )
        step = BRAKE_BALANCE_STEP
        if off is not None and off * direction >= 1.0:
            step = min(BRAKE_BALANCE_MAX_STEP, float(round(abs(off))))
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
    if key in (FRONT_TYRES_LEAN_OUT, REAR_TYRES_LEAN_OUT):
        # More negative camber by what the loaded tyre leans outwards, both wheels of the
        # axle alike, as far as the garage goes.
        front = key == FRONT_TYRES_LEAN_OUT
        parameter = FRONT_CAMBER if front else REAR_CAMBER
        lean = round(symptom.figures.get("lean_deg", LEAN_MIN_DEG), 1)
        if setup is None:
            return Change(parameter, -1, None, None, "°", lean)
        tyres = setup.front if front else setup.rear
        left, right = tyres.camber_left_deg, tyres.camber_right_deg
        room = min(left, right) - CAMBER_RANGE_DEG[0]
        less = round(min(lean, room), 1)
        now = round((left + right) / 2.0, 2)
        return Change(parameter, -1, now, round(now - less, 2), "°", lean)
    return None  # HARSH_THROTTLE: the set-up cannot press the pedal more gently


def advise(laps: Sequence[LapTelemetry], setup: CarSetup | None = None) -> list[Advice]:
    """Everything the laps ask of the set-up, what unsettles the car most first.

    One reading of the whole lap, for one set-up: there is no aim to
    choose. With ``setup`` the changes say from what to what; without it,
    which way and by how much.
    """
    out = []
    for found in symptoms(laps, setup):
        change = change_for(found, setup)
        if change is not None and change.target is not None and change.target == change.current:
            continue  # the setting is at the end of its range: nothing the garage can do
        out.append(Advice(found, change))
    return out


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
    if change.parameter in (FRONT_CAMBER, REAR_CAMBER):
        # The two wheels move by the same amount: a set-up that is not the same on
        # both sides stays as different as it was.
        moved = target - float(change.current or 0.0)
        axle = setup.front if change.parameter == FRONT_CAMBER else setup.rear
        sides = (
            round(axle.camber_left_deg + moved, 1),
            round(axle.camber_right_deg + moved, 1),
        )
        if change.parameter == FRONT_CAMBER:
            return with_values(setup, front_camber_deg=sides)
        return with_values(setup, rear_camber_deg=sides)
    raise ValueError(f"unknown set-up parameter {change.parameter!r}")


__all__ = [
    "BALANCE",
    "BASE",
    "BRAKES_PAST_GRIP",
    "BRAKES_SHORT_OF_GRIP",
    "BRAKE_BALANCE",
    "BRAKE_BALANCE_OFF",
    "BRAKE_STRENGTH",
    "CALIBRATIONS",
    "DIFF_POWER_LOCK",
    "FINAL",
    "FRONT_ANTI_ROLL",
    "FRONT_CAMBER",
    "FRONT_LOCKS_FIRST",
    "FRONT_TYRES_LEAN_OUT",
    "GEARING",
    "GEAR_RATIOS",
    "HARSH_BRAKING",
    "HARSH_THROTTLE",
    "ONE_WHEEL_SPIN",
    "OVERSTEER",
    "REAR_ANTI_ROLL",
    "REAR_CAMBER",
    "REAR_LOCKS_FIRST",
    "REAR_TYRES_LEAN_OUT",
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
    "pedal_held",
    "symptoms",
]
