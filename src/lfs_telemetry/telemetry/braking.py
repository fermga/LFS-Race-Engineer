"""The braking of a car, read wheel by wheel from what LFS reports.

A set-up cannot make the tyres grip more; what it decides is how near
their grip each axle works when the driver brakes. This module measures
that from the laps themselves, with nothing known of the car or of its
tyres beforehand:

* the **braking curve of the tyres** of each axle (:func:`tyre_curve`).
  OutSim sends, for every wheel, its load, the force its tyre makes along
  the road and its slip ratio. Gathered over the braking in a straight
  line, force over load by slip ratio is the curve of that tyre as LFS
  models it: it rises to a peak and falls past it, down to what a locked
  wheel gives. The peak, and the slip it comes at, are read from the
  laps; nothing is taken from a book. A curve that is still rising at the
  highest slip seen says the tyres were never taken to their peak.
* the **phases of the braking** (:func:`braking_phases`). Braking hard in
  a straight line, where the deceleration is what counts; and braking on
  the way into the corner, where a tyre shares its grip between slowing
  and turning and the rear axle has to stay under its grip for the car to
  be steady.
* **where each axle works on its curve** in each phase
  (:class:`AxleWork`): under the peak, at it, past it, locked.
* the **combined grip** (:func:`side_grip_by_brake_slip`): what a tyre
  that is braking still gives sideways, by its brake slip, from the
  moments the car brakes and turns at once.

:func:`review_braking` puts them together for a stint. Braking as well as
the tyres of LFS allow is both axles at the peak of their curves at once
in a straight line, with the rear one still under its grip on the way in.

:func:`size_brakes` says how far the brakes of the stint are from that,
and what would put them there. Three things are measured for it, and all
three turned out to be straight lines in LFS (an XFG at Blackwood, the
LFS AI driving, five set-ups):

* the **load that moves forward** with the deceleration: the share of
  the weight on the front axle is its share at rest plus so many points
  for each g (60.7 % and 20.3 points a g in that car, whatever the
  set-up);
* the **force the brakes make** on each axle, in proportion to the pedal
  while the tyres are under their peak; at full pedal the two add up to
  a figure that follows the brake strength of the set-up, and the front
  share of it is the brake balance of the set-up to within a point;
* the **deceleration the tyres do not make** (the air, the slope).

With those and the peaks of the two curves, the deceleration with the
pedal at its end follows (it came out within 1 % of the measured one),
and so does the best the tyres allow: each axle at its peak with the
load it carries then. The brake balance is the front share of the force
at that point, and the brake strength what makes the pedal at its end
reach it. The rear axle is aimed a little under its peak
(:data:`REAR_AIM`), so that it is the front one that gets there first: a
car whose rear wheels lock first turns round.

That sizing is for a driver who feeds the pedal in and eases it at the
limit. One who holds it at its end (a gamepad, a keyboard) needs another:
a brake that asks a tyre for its peak is steady only as long as nothing
disturbs the wheel, because past the peak the tyre gives less, the wheel
slows further and locks. Measured in LFS with a pedal stamped to its end
and brakes sized for the peak: the front tyres stayed at their peak for
0.2 s, slid past it over the next second and locked, and the car slowed
at 0.75 to 0.97 g where the brakes it had before gave 0.91. For a pedal
held at its end each axle is sized for what its tyres still give once
past the peak (:attr:`TyreCurve.past_grip`): a wheel that slips then
comes back by itself.

:func:`balance_brakes` reads the brake balance another way, which does
not need the tyres taken past their peak (the LFS AI never takes the
front ones there). In LFS a tyre holds more for its load the less it
carries, and the corners show each wheel from a fraction of its load to
twice it: :func:`grip_by_load` reads that line for each axle. With it,
what each axle could hold in the hard braking in a straight line follows
from the load on each of its wheels there, and the split of the force
that leaves both axles as near their limit is what the front one holds
over what the two hold together. Measured with the LFS AI in five cars:
that split comes out within a point from one run to the next and
whatever the brake balance the laps were driven with, and it is the
balance at which the tyres of the two axles are seen to slip alike. It
is the balance the Set-up tab proposes; the sizing above gives the brake
strength.

What this is not: a model of the tyre. It is what the laps showed, at the
loads and the temperatures they were driven with.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
import pandas as pd

from .lap import LapTelemetry
from .lap_kpis import FRONT, PEDAL_ON, REAR

_G = 9.80665

#: The steps of slip ratio a tyre curve is gathered in.
SLIP_EDGES = (
    0.0,
    0.01,
    0.02,
    0.03,
    0.04,
    0.05,
    0.06,
    0.07,
    0.08,
    0.10,
    0.12,
    0.15,
    0.20,
    0.30,
    0.50,
    0.80,
    1.01,
)
#: Samples a step of a curve needs to be believed.
CURVE_MIN_SAMPLES = 30
#: A wheel is locked from this slip ratio.
LOCKED_SLIP = 0.80
#: Lateral acceleration under which the car is in a straight line: for the
#: curve of the tyres (g), where nothing else must load them, and for the
#: phases (g).
CURVE_MAX_LATERAL_G = 0.15
STRAIGHT_MAX_G = 0.25
#: Under this speed the slip ratio of a wheel says little (m/s).
CURVE_MIN_SPEED_MS = 15.0
#: A wheel carrying less than this share of its usual load says nothing of
#: its tyre: force over load runs away as the load goes.
MIN_LOAD_SHARE = 0.25
#: Braking is hard from this share of the hardest deceleration of the lap.
HARD_BRAKING_SHARE = 0.6
#: A curve falls past its peak when a later step gives this much less of it.
PEAK_FALL = 0.03
#: "At the peak": within this share of the slip the peak comes at.
PEAK_BAND = 0.30
#: The loaded tyre of an axle in a corner, for the combined grip: this much
#: lateral acceleration (g), this share over its usual load, this slip angle (degrees).
CORNER_MIN_G = 0.5
LOADED_SHARE = 1.10
SIDE_MIN_ANGLE_DEG = 2.0
#: The steps of brake slip the combined grip is gathered in.
SIDE_SLIP_EDGES = (0.0, 0.01, 0.02, 0.04, 0.07, 0.12, 0.30, 1.01)
#: The force of the brakes follows the pedal while the tyre is under this
#: share of the slip its peak comes at.
LINEAR_SLIP_SHARE = 0.85
#: Samples each straight line needs to be believed.
SIZING_MIN_SAMPLES = 100
#: The lines are drawn where the pedal has not just jumped: it has moved
#: less than this over this many seconds. The force of the brakes and the
#: load on the front axle take a moment to follow a pedal that is stamped
#: on, and a driver who uses it as a switch would otherwise show brakes
#: weaker than they are (measured: 0.57 of the weight at full pedal in
#: front, against 0.67 with the same set-up under a pedal pressed evenly).
PEDAL_SETTLED_SPAN = 0.30
PEDAL_SETTLE_S = 0.3
#: The share of its peak the rear axle is aimed at, so that the front one
#: reaches its own first.
REAR_AIM = 0.95
#: For a pedal held at its end: the share of what the tyres give past
#: their peak that each axle is aimed at, and where "past the peak" starts
#: (multiples of the slip the peak comes at).
HELD_AIM = 0.95
PAST_PEAK_FROM = 2.0
#: What the tyres give past their peak when the laps did not show it, as a
#: share of the peak. Measured on the road tyres of an XFG: 0.81 behind
#: and 0.89 in front.
PAST_PEAK_SHARE = 0.85
#: A curve whose peak was not seen is believed up to what it showed only if
#: that is this share of the peak of the other axle: the tyres of a car are
#: of a kind, and a curve that stopped far short says the driver never
#: braked hard enough for the laps to size the brakes.
UNSEEN_PEAK_SHARE = 0.85

HARD_STRAIGHT = "hard_straight"
LIGHT_STRAIGHT = "light_straight"
ENTRY = "entry"


@dataclass(frozen=True, slots=True)
class TyreCurve:
    """Grip of the tyres of an axle under braking, by slip ratio, as the laps showed it."""

    #: Middle of each step of slip ratio, ascending; the grip there (the
    #: median of braking force over load) and the samples it comes from.
    slip: tuple[float, ...]
    grip: tuple[float, ...]
    samples: tuple[int, ...]
    #: What a locked wheel gives (``None``: none was seen locked).
    locked_grip: float | None

    @property
    def _best(self) -> int:
        return int(np.argmax(self.grip))

    @property
    def peak_grip(self) -> float:
        """The most grip the laps showed."""
        return self.grip[self._best]

    @property
    def peak_slip(self) -> float:
        """The slip ratio it came at."""
        return self.slip[self._best]

    @property
    def past_grip(self) -> float:
        """What the tyres give once past their peak, before the wheel locks.

        The median of the steps of the curve from :data:`PAST_PEAK_FROM`
        times the slip of the peak up to a locked wheel. When the laps
        showed none of them, :data:`PAST_PEAK_SHARE` of the peak.
        """
        beyond = [
            grip
            for slip, grip in zip(self.slip, self.grip, strict=True)
            if PAST_PEAK_FROM * self.peak_slip <= slip < LOCKED_SLIP
        ]
        return float(np.median(beyond)) if beyond else PAST_PEAK_SHARE * self.peak_grip

    @property
    def peak_seen(self) -> bool:
        """The tyres were taken past the peak: the curve falls after its highest point.

        ``False`` says the curve was still rising at the highest slip the
        laps reached: the peak is at least what was seen, and further on.
        """
        after = self.grip[self._best + 1 :]
        return any(value <= (1.0 - PEAK_FALL) * self.peak_grip for value in after)


@dataclass(frozen=True, slots=True)
class AxleWork:
    """Where an axle works on its curve in a phase of the braking: shares of the time (%)."""

    under_pct: float
    at_peak_pct: float
    past_pct: float
    locked_pct: float
    #: Force over load of its tyres, braking and cornering together (the median).
    grip_used: float


@dataclass(frozen=True, slots=True)
class PhaseReview:
    """One phase of the braking over a stint."""

    #: Seconds a lap.
    seconds: float
    #: Deceleration (g, the median).
    decel_g: float
    #: Share of the braking force the front tyres make, and of the weight
    #: they carry meanwhile (%).
    front_force_pct: float
    front_load_pct: float
    front: AxleWork
    rear: AxleWork
    #: Seconds a lap with the rear axle locked.
    rear_locked_s: float


@dataclass(frozen=True, slots=True)
class SideGrip:
    """What the loaded tyre of an axle gives sideways in a corner, by its brake slip."""

    #: Middle of each step of brake slip; the lateral force over load there
    #: (its 90th percentile: what the tyre can give) and the samples.
    slip: tuple[float, ...]
    grip: tuple[float, ...]
    samples: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class BrakingReview:
    """The braking of a stint: the curves of the tyres and where each axle works on them."""

    front_curve: TyreCurve
    rear_curve: TyreCurve
    hard: PhaseReview | None
    entry: PhaseReview | None
    front_side: SideGrip | None
    rear_side: SideGrip | None
    #: The hardest deceleration of the laps (g).
    peak_decel_g: float
    laps: int


# ---------------------------------------------------------------------------
# Reading the frame
# ---------------------------------------------------------------------------


def _column(frame: pd.DataFrame, name: str) -> np.ndarray | None:
    if name not in frame.columns:
        return None
    try:
        return frame[name].to_numpy(dtype=float, na_value=np.nan)
    except (TypeError, ValueError):
        return None


def _speed(frame: pd.DataFrame) -> np.ndarray | None:
    """The speed of the car over the ground (m/s).

    Not the one of the speedometer when there is another: that one reads
    the driven wheels, and drops to nothing when they lock.
    """
    ground = _column(frame, "ground_speed_ms")
    return ground if ground is not None else _column(frame, "speed_ms")


def _seconds(frame: pd.DataFrame) -> np.ndarray:
    clock = _column(frame, "time_ms")
    if clock is None or clock.size < 2:
        return np.full(len(frame), 0.01)
    step = np.diff(clock) / 1000.0
    real = step[(step > 0.0) & np.isfinite(step)]
    typical = float(np.median(real)) if real.size else 0.01
    step = np.where(np.isfinite(step) & (step > 0.0) & (step < 10.0 * typical), step, typical)
    return np.concatenate(([typical], step))


@dataclass(slots=True)
class _Wheel:
    load: np.ndarray
    along: np.ndarray
    across: np.ndarray
    slip: np.ndarray
    angle_deg: np.ndarray
    usual_load: float

    @property
    def loaded(self) -> np.ndarray:
        """It carries enough for force over load to mean something."""
        return np.isfinite(self.load) & (self.load >= MIN_LOAD_SHARE * self.usual_load)


def _wheel(frame: pd.DataFrame, name: str) -> _Wheel | None:
    load = _column(frame, f"wheel_{name}_vertical_load_n")
    along = _column(frame, f"wheel_{name}_tyre_long_force_n")
    slip = _column(frame, f"wheel_{name}_slip_ratio")
    if load is None or along is None or slip is None or not np.isfinite(load).any():
        return None
    across = _column(frame, f"wheel_{name}_tyre_lat_force_n")
    tangent = _column(frame, f"wheel_{name}_tan_slip_angle")
    usual = float(np.nanmedian(load))
    if not usual > 0.0:
        return None
    return _Wheel(
        load,
        along,
        across if across is not None else np.zeros(len(frame)),
        np.abs(slip),
        np.degrees(np.arctan(np.abs(tangent))) if tangent is not None else np.zeros(len(frame)),
        usual,
    )


def _wheels(frame: pd.DataFrame, names: Sequence[str]) -> list[_Wheel] | None:
    found = [_wheel(frame, name) for name in names]
    return None if any(wheel is None for wheel in found) else [w for w in found if w is not None]


def braking_phases(frame: pd.DataFrame) -> dict[str, np.ndarray] | None:
    """The rows of each phase of the braking of a lap (``None``: it does not say).

    :data:`HARD_STRAIGHT` and :data:`LIGHT_STRAIGHT`: on the brakes in a
    straight line, at or under :data:`HARD_BRAKING_SHARE` of the hardest
    deceleration of the lap. :data:`ENTRY`: on the brakes and turning.
    """
    brake = _column(frame, "brake")
    lateral = _column(frame, "accel_lat_mps2")
    forward = _column(frame, "accel_long_mps2")
    if brake is None or lateral is None or forward is None:
        return None
    on = np.nan_to_num(brake) > PEDAL_ON
    if not on.any():
        return None
    slowing = -np.nan_to_num(forward)
    hardest = float(np.percentile(slowing[on], 98))
    turning = np.abs(np.nan_to_num(lateral)) >= STRAIGHT_MAX_G * _G
    hard = slowing >= HARD_BRAKING_SHARE * hardest
    return {
        HARD_STRAIGHT: on & ~turning & hard,
        LIGHT_STRAIGHT: on & ~turning & ~hard,
        ENTRY: on & turning,
    }


# ---------------------------------------------------------------------------
# The curve of the tyres
# ---------------------------------------------------------------------------


def tyre_curve(laps: Sequence[LapTelemetry], wheels: Sequence[str]) -> TyreCurve | None:
    """The braking curve of the tyres of ``wheels`` over ``laps`` (``None``: they do not say).

    Braking force over load by slip ratio, from the braking in a straight
    line (so that nothing else loads the tyre), above walking pace, while
    the wheel carries a load worth dividing by.
    """
    slips, grips = [], []
    for lap in laps:
        frame = lap.enriched
        brake = _column(frame, "brake")
        lateral = _column(frame, "accel_lat_mps2")
        speed = _speed(frame)
        found = _wheels(frame, wheels)
        if brake is None or lateral is None or speed is None or found is None:
            continue
        rows = (
            (np.nan_to_num(brake) > PEDAL_ON)
            & (np.abs(np.nan_to_num(lateral)) < CURVE_MAX_LATERAL_G * _G)
            & (np.nan_to_num(speed) > CURVE_MIN_SPEED_MS)
        )
        for wheel in found:
            good = rows & wheel.loaded & np.isfinite(wheel.slip) & np.isfinite(wheel.along)
            slips.append(wheel.slip[good])
            grips.append(-wheel.along[good] / wheel.load[good])
    if not slips:
        return None
    slip, grip = np.concatenate(slips), np.concatenate(grips)
    centres, medians, counts = [], [], []
    for low, high in pairwise(SLIP_EDGES):
        here = (slip >= low) & (slip < high)
        if int(here.sum()) >= CURVE_MIN_SAMPLES:
            centres.append((low + high) / 2.0)
            medians.append(float(np.median(grip[here])))
            counts.append(int(here.sum()))
    if len(centres) < 3:
        return None
    locked = slip >= LOCKED_SLIP
    locked_grip = float(np.median(grip[locked])) if int(locked.sum()) >= CURVE_MIN_SAMPLES else None
    return TyreCurve(tuple(centres), tuple(medians), tuple(counts), locked_grip)


def side_grip_by_brake_slip(laps: Sequence[LapTelemetry], wheels: Sequence[str]) -> SideGrip | None:
    """What the loaded tyre of an axle gives sideways in the corners, by its brake slip.

    The tyre that carries the corner (over its usual load, at a real slip
    angle) is looked at whether the car brakes or not: with no brake slip
    it shows what it grips sideways, and with more of it what is left.
    ``None`` when the laps do not say.
    """
    slips, sides = [], []
    for lap in laps:
        frame = lap.enriched
        lateral = _column(frame, "accel_lat_mps2")
        found = _wheels(frame, wheels)
        if lateral is None or found is None:
            continue
        cornering = np.abs(np.nan_to_num(lateral)) >= CORNER_MIN_G * _G
        for wheel in found:
            rows = (
                cornering
                & np.isfinite(wheel.load)
                & (wheel.load >= LOADED_SHARE * wheel.usual_load)
                & (wheel.angle_deg >= SIDE_MIN_ANGLE_DEG)
                & np.isfinite(wheel.slip)
            )
            slips.append(wheel.slip[rows])
            sides.append(np.abs(wheel.across[rows]) / wheel.load[rows])
    if not slips:
        return None
    slip, side = np.concatenate(slips), np.concatenate(sides)
    centres, grips, counts = [], [], []
    for low, high in pairwise(SIDE_SLIP_EDGES):
        here = (slip >= low) & (slip < high)
        if int(here.sum()) >= CURVE_MIN_SAMPLES:
            centres.append((low + high) / 2.0)
            grips.append(float(np.percentile(side[here], 90)))
            counts.append(int(here.sum()))
    return SideGrip(tuple(centres), tuple(grips), tuple(counts)) if centres else None


# ---------------------------------------------------------------------------
# Where each axle works
# ---------------------------------------------------------------------------


def _axle_work(
    found: list[_Wheel], rows: np.ndarray, seconds: np.ndarray, curve: TyreCurve
) -> tuple[np.ndarray, list[float]]:
    """Seconds ``(under, at the peak, past, locked)`` of an axle over ``rows``, and its grip used."""
    low, high = (1.0 - PEAK_BAND) * curve.peak_slip, (1.0 + PEAK_BAND) * curve.peak_slip
    spent = np.zeros(4)
    used = []
    for wheel in found:
        slip, time = wheel.slip[rows], seconds[rows]
        known = np.isfinite(slip)
        locked = known & (slip >= LOCKED_SLIP)
        spent += (
            float(time[known & (slip < low)].sum()),
            float(time[known & (slip >= low) & (slip <= high)].sum()),
            float(time[known & (slip > high) & ~locked].sum()),
            float(time[locked].sum()),
        )
        good = rows & wheel.loaded
        if good.any():
            used.append(
                float(np.median(np.hypot(wheel.along[good], wheel.across[good]) / wheel.load[good]))
            )
    return spent, used


def _phase(
    laps: Sequence[LapTelemetry], name: str, front_curve: TyreCurve, rear_curve: TyreCurve
) -> PhaseReview | None:
    spent = {"front": np.zeros(4), "rear": np.zeros(4)}
    used: dict[str, list[float]] = {"front": [], "rear": []}
    seconds_all, decel, force, load, rear_locked = [], [], [], [], []
    for lap in laps:
        frame = lap.enriched
        phases = braking_phases(frame)
        front, rear = _wheels(frame, FRONT), _wheels(frame, REAR)
        forward = _column(frame, "accel_long_mps2")
        if phases is None or front is None or rear is None or forward is None:
            continue
        rows, seconds = phases[name], _seconds(frame)
        seconds_all.append(float(seconds[rows].sum()))
        if not rows.any():
            continue
        for key, found, curve in (("front", front, front_curve), ("rear", rear, rear_curve)):
            time, grip = _axle_work(found, rows, seconds, curve)
            spent[key] += time
            used[key].extend(grip)
        front_force = -(front[0].along + front[1].along)[rows]
        rear_force = -(rear[0].along + rear[1].along)[rows]
        front_load = (front[0].load + front[1].load)[rows]
        rear_load = (rear[0].load + rear[1].load)[rows]
        with np.errstate(divide="ignore", invalid="ignore"):
            force.append(float(np.nanmedian(front_force / (front_force + rear_force))))
            load.append(float(np.nanmedian(front_load / (front_load + rear_load))))
        decel.append(float(-np.nanmedian(forward[rows]) / _G))
        either = (rear[0].slip >= LOCKED_SLIP) | (rear[1].slip >= LOCKED_SLIP)
        rear_locked.append(float(seconds[rows & either].sum()))
    if not decel or not used["front"] or not used["rear"]:
        return None

    def work(key: str) -> AxleWork:
        total = float(spent[key].sum()) or 1.0
        shares = 100.0 * spent[key] / total
        return AxleWork(
            float(shares[0]),
            float(shares[1]),
            float(shares[2]),
            float(shares[3]),
            float(np.mean(used[key])),
        )

    return PhaseReview(
        seconds=float(np.mean(seconds_all)),
        decel_g=float(np.mean(decel)),
        front_force_pct=100.0 * float(np.mean(force)),
        front_load_pct=100.0 * float(np.mean(load)),
        front=work("front"),
        rear=work("rear"),
        rear_locked_s=float(np.mean(rear_locked)),
    )


@dataclass(frozen=True, slots=True)
class BrakeSizing:
    """How the brakes of a stint are sized against its tyres, and the sizing that uses them whole."""

    #: Share of the weight on the front axle at rest (%), and the points
    #: that move forward for each g of deceleration.
    front_static_pct: float
    transfer_pct_per_g: float
    #: Braking force over weight each axle makes at full pedal, while its
    #: tyres are under their peak.
    front_gain: float
    rear_gain: float
    #: Deceleration the tyres do not make: the air, the slope (g).
    other_g: float
    #: The peak of the curve of each axle.
    front_peak: float
    rear_peak: float
    #: The grip each axle is sized for: its peak, or what its tyres give past
    #: it for a pedal held at its end (the rear one a little under either).
    front_aim: float
    rear_aim: float
    #: The sizing is for a pedal held at its end.
    pedal_held: bool
    #: Deceleration with the pedal at its end as the brakes are (g): each
    #: axle makes what its brake asks, or what its tyres hold if that is less.
    full_pedal_g: float
    #: The axle whose tyres are asked for more than they hold at full
    #: pedal: "front", "rear", "both" or "" (neither: the brakes run out first).
    past_grip: str
    #: Deceleration with each axle at its grip (g), the share of the braking
    #: force the front axle makes then (%), and the multiple of the brake
    #: strength that puts the pedal at its end there.
    best_g: float
    best_front_pct: float
    strength_factor: float

    @property
    def front_now_pct(self) -> float:
        """Share of the braking force the front brakes make now (%): the brake balance, measured."""
        return 100.0 * self.front_gain / (self.front_gain + self.rear_gain)

    @property
    def gain_pct(self) -> float:
        """How much harder the car would slow with the pedal at its end (%)."""
        return 100.0 * (self.best_g / self.full_pedal_g - 1.0) if self.full_pedal_g > 0.0 else 0.0


def _sizing_grip(curve: TyreCurve, other: TyreCurve) -> float | None:
    """The grip to size an axle for: its peak, if the laps showed enough of the curve."""
    if curve.peak_seen or curve.peak_grip >= UNSEEN_PEAK_SHARE * other.peak_grip:
        return curve.peak_grip
    return None


def _settled(pedal: np.ndarray, seconds: np.ndarray) -> np.ndarray:
    """The rows at which the pedal has been still for :data:`PEDAL_SETTLE_S`."""
    step = float(np.median(seconds)) if seconds.size else 0.01
    window = max(2, round(PEDAL_SETTLE_S / step) + 1) if step > 0.0 else 2
    recent = pd.Series(pedal).rolling(window, min_periods=1)
    return ((recent.max() - recent.min()) < PEDAL_SETTLED_SPAN).to_numpy()


def _through_origin(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.sum(x * y) / np.sum(x * x))


def size_brakes(
    laps: Sequence[LapTelemetry],
    review: BrakingReview | None = None,
    *,
    balance_front_pct: float | None = None,
    pedal_held: bool = False,
) -> BrakeSizing | None:
    """How the brakes of ``laps`` are sized against their tyres (``None``: they do not say).

    They do not say when the wheels of OutSim are missing, when there is
    too little braking in a straight line to draw the lines from, or when
    neither curve shows a peak (nobody braked hard enough for the tyres
    to show what they hold).

    ``balance_front_pct`` is the brake balance of the set-up the laps
    were driven with, when it is known. A pedal used as a switch keeps
    one axle past its peak whenever it is pressed, and the force its
    brake makes cannot be read from the laps: it is then taken from the
    other axle and the balance, which is how LFS splits it.

    ``pedal_held`` says the driver holds the pedal at its end: each axle
    is then sized for what its tyres give past their peak instead of for
    the peak (see the module).
    """
    review = review if review is not None else review_braking(laps)
    if review is None:
        return None
    front_curve, rear_curve = review.front_curve, review.rear_curve
    if not (front_curve.peak_seen or rear_curve.peak_seen):
        return None
    front_peak = _sizing_grip(front_curve, rear_curve)
    rear_peak = _sizing_grip(rear_curve, front_curve)
    if front_peak is None or rear_peak is None:
        return None

    pedals, slowing, shares, forces, slips = [], [], [], [], []
    for lap in laps:
        frame = lap.enriched
        brake, lateral = _column(frame, "brake"), _column(frame, "accel_lat_mps2")
        forward, speed = _column(frame, "accel_long_mps2"), _speed(frame)
        front, rear = _wheels(frame, FRONT), _wheels(frame, REAR)
        if brake is None or lateral is None or forward is None or speed is None:
            continue
        if front is None or rear is None:
            continue
        front_load, rear_load = front[0].load + front[1].load, rear[0].load + rear[1].load
        weight = front_load + rear_load
        rows = (
            (np.abs(np.nan_to_num(lateral)) < CURVE_MAX_LATERAL_G * _G)
            & (np.nan_to_num(speed) > CURVE_MIN_SPEED_MS)
            & np.isfinite(weight)
            & (weight > 0.0)
            & np.isfinite(forward)
            & _settled(np.nan_to_num(brake), _seconds(frame))
        )
        pedals.append(np.nan_to_num(brake)[rows])
        slowing.append(-forward[rows] / _G)
        shares.append((front_load / weight)[rows])
        forces.append(
            np.stack(
                (
                    (-(front[0].along + front[1].along) / weight)[rows],
                    (-(rear[0].along + rear[1].along) / weight)[rows],
                )
            )
        )
        slips.append(
            np.stack(
                (
                    np.fmax(front[0].slip, front[1].slip)[rows],
                    np.fmax(rear[0].slip, rear[1].slip)[rows],
                )
            )
        )
    if not pedals:
        return None
    pedal, decel, share = np.concatenate(pedals), np.concatenate(slowing), np.concatenate(shares)
    force, slip = np.concatenate(forces, axis=1), np.concatenate(slips, axis=1)
    if pedal.size < SIZING_MIN_SAMPLES or float(np.ptp(decel)) < 0.3:
        return None

    # The load that moves forward with the deceleration.
    transfer, static = np.polyfit(decel, share, 1)
    # The force each axle makes for the pedal, while its tyres are under their peak.
    on = pedal > PEDAL_ON
    gains: list[float | None] = []
    for axle, curve in ((0, front_curve), (1, rear_curve)):
        linear = on & np.isfinite(force[axle]) & (slip[axle] < LINEAR_SLIP_SHARE * curve.peak_slip)
        enough = int(linear.sum()) >= SIZING_MIN_SAMPLES // 2
        gains.append(_through_origin(pedal[linear], force[axle][linear]) if enough else None)
    front_read, rear_read = gains
    if balance_front_pct is not None and 0.0 < balance_front_pct < 100.0:
        split = balance_front_pct / (100.0 - balance_front_pct)
        if rear_read is None and front_read is not None:
            rear_read = front_read / split
        elif front_read is None and rear_read is not None:
            front_read = rear_read * split
    if front_read is None or rear_read is None or front_read <= 0.0 or rear_read <= 0.0:
        return None
    front_gain, rear_gain = front_read, rear_read
    hard = on & (pedal > 0.3) & np.isfinite(force[0]) & np.isfinite(force[1])
    other = float(np.median((decel - force[0] - force[1])[hard])) if hard.any() else 0.0

    def loads(deceleration: float) -> tuple[float, float]:
        front_share = min(1.0, max(0.0, static + transfer * deceleration))
        return front_share, 1.0 - front_share

    # With the pedal at its end, as the brakes are: an axle asked for more than its tyres
    # hold gives what they hold past the peak (a locked wheel, when one was seen).
    rear_past = (
        rear_curve.locked_grip if rear_curve.locked_grip is not None else rear_curve.grip[-1]
    )
    front_past = (
        front_curve.locked_grip if front_curve.locked_grip is not None else front_curve.grip[-1]
    )
    now, past = front_gain + rear_gain + other, ""
    for _ in range(20):
        front_share, rear_share = loads(now)
        front_over = front_gain > front_peak * front_share
        rear_over = rear_gain > rear_peak * rear_share
        front_force = front_past * front_share if front_over else front_gain
        rear_force = rear_past * rear_share if rear_over else rear_gain
        now = front_force + rear_force + other
        past = (
            "both"
            if front_over and rear_over
            else "front"
            if front_over
            else "rear"
            if rear_over
            else ""
        )

    # The best the tyres allow: each axle at its grip with the load it carries then.
    front_aim = HELD_AIM * front_curve.past_grip if pedal_held else front_peak
    rear_aim = REAR_AIM * (HELD_AIM * rear_curve.past_grip if pedal_held else rear_peak)
    best = (front_aim * static + rear_aim * (1.0 - static) + other) / (
        1.0 - transfer * (front_aim - rear_aim)
    )
    front_share, rear_share = loads(best)
    front_force, rear_force = front_aim * front_share, rear_aim * rear_share
    return BrakeSizing(
        front_static_pct=100.0 * float(static),
        transfer_pct_per_g=100.0 * float(transfer),
        front_gain=front_gain,
        rear_gain=rear_gain,
        other_g=other,
        front_peak=front_peak,
        rear_peak=rear_peak,
        front_aim=front_aim,
        rear_aim=rear_aim,
        pedal_held=pedal_held,
        full_pedal_g=float(now),
        past_grip=past,
        best_g=float(best),
        best_front_pct=100.0 * front_force / (front_force + rear_force),
        strength_factor=(front_force + rear_force) / (front_gain + rear_gain),
    )


def review_braking(laps: Sequence[LapTelemetry]) -> BrakingReview | None:
    """The braking of ``laps`` (``None``: they do not carry the wheels of OutSim, or do not brake)."""
    front_curve, rear_curve = tyre_curve(laps, FRONT), tyre_curve(laps, REAR)
    if front_curve is None or rear_curve is None:
        return None
    hardest = []
    for lap in laps:
        frame = lap.enriched
        brake, forward = _column(frame, "brake"), _column(frame, "accel_long_mps2")
        if brake is None or forward is None:
            continue
        on = np.nan_to_num(brake) > PEDAL_ON
        if on.any():
            hardest.append(float(np.percentile(-np.nan_to_num(forward)[on], 98)) / _G)
    if not hardest:
        return None
    return BrakingReview(
        front_curve=front_curve,
        rear_curve=rear_curve,
        hard=_phase(laps, HARD_STRAIGHT, front_curve, rear_curve),
        entry=_phase(laps, ENTRY, front_curve, rear_curve),
        front_side=side_grip_by_brake_slip(laps, FRONT),
        rear_side=side_grip_by_brake_slip(laps, REAR),
        peak_decel_g=float(np.mean(hardest)),
        laps=len(laps),
    )


# ---------------------------------------------------------------------------
# Grip by load, and the split that evens the axles
# ---------------------------------------------------------------------------

#: Steps of load the grip of an axle is read in, and the samples a step needs.
LOAD_STEPS = 14
LOAD_STEP_MIN_SAMPLES = 100
#: A step shows the limit of the tyre when it is within this of the line
#: through the steps that do (the others are loads at which the wheel was
#: not asked for all it holds: rolling down a straight).
LOAD_LINE_BAND = 0.02
#: Steps the line needs, and the least grip a wheel is given whatever its load.
LOAD_LINE_MIN_STEPS = 4
LOAD_MIN_GRIP = 0.2
#: Samples of hard braking in a straight line the split is worked out from.
BALANCE_MIN_SAMPLES = 100
#: A tyre is past its grip under braking from this slip ratio: the peak of the
#: braking curves of six cars was measured between 3 and 7 % of slip.
PAST_GRIP_SLIP = 0.10


@dataclass(frozen=True, slots=True)
class GripByLoad:
    """The grip of the tyres of an axle as a straight line of the load on a wheel.

    A tyre of LFS holds more for its load the less it carries: measured
    on four cars, a wheel at a quarter of its load at rest gives 10 to
    20 % more force over load than a heavily loaded one. ``at_no_load``
    is where the line starts and ``per_kn`` what it loses for every
    kilonewton on the wheel; ``steps`` are the steps of load it was read
    from.
    """

    at_no_load: float
    per_kn: float
    steps: int

    def grip(self, load_n: np.ndarray) -> np.ndarray:
        """Force over load a wheel can give under ``load_n``."""
        return np.clip(self.at_no_load - self.per_kn * load_n / 1000.0, LOAD_MIN_GRIP, None)


@dataclass(frozen=True, slots=True)
class BrakeBalance:
    """The split of the braking force that leaves both axles as near their limit.

    Read in the hard braking in a straight line of the laps, at the
    deceleration their driver brakes at. ``front_now_pct`` is the share
    of the force the front tyres make there (the brake balance of the
    set-up plus what the engine holds back on the driven axle), and
    ``even_front_pct`` the share at which each axle would use the same
    part of what its tyres hold under the load they carry at that
    moment. ``seconds`` a lap were read.

    ``used_pct`` is how much of what the four tyres hold the car was
    slowed with there: a driver who brakes far under the limit shows the
    even split of a deceleration at which the load has moved forward
    less than it will when he does brake at it. ``front_past_pct`` and
    ``rear_past_pct`` are the shares of that braking each axle spent past
    its grip (from :data:`PAST_GRIP_SLIP`, each wheel by the load it
    carries): an axle past its grip makes what its tyres give, not what
    its brake asks, so ``front_now_pct`` is the brake balance only while
    both are under it.
    """

    front_now_pct: float
    even_front_pct: float
    seconds: float
    front: GripByLoad
    rear: GripByLoad
    used_pct: float = 0.0
    front_past_pct: float = 0.0
    rear_past_pct: float = 0.0


def grip_by_load(laps: Sequence[LapTelemetry], wheels: Sequence[str]) -> GripByLoad | None:
    """The line of grip by load of the axle of ``wheels`` (``None``: the laps do not say).

    The wheels of a car at its limit in the corners carry very different
    loads: the inside one a fraction of its load at rest, the outside one
    twice it. In steps of load, the most force over load a wheel gave
    (its 95th percentile) is the grip of the tyre at that load wherever
    the wheel was at its limit, and less wherever it was not. The line
    goes through the steps that stand above the rest.
    """
    loads: list[np.ndarray] = []
    grips: list[np.ndarray] = []
    for lap in laps:
        frame = lap.enriched
        speed = _speed(frame)
        for name in wheels:
            wheel = _wheel(frame, name)
            if wheel is None:
                return None
            good = wheel.loaded & np.isfinite(wheel.along) & np.isfinite(wheel.across)
            if speed is not None:
                good &= np.nan_to_num(speed) >= CURVE_MIN_SPEED_MS
            loads.append(wheel.load[good] / 1000.0)
            grips.append(np.hypot(wheel.along[good], wheel.across[good]) / wheel.load[good])
    if not loads:
        return None
    load, grip = np.concatenate(loads), np.concatenate(grips)
    if load.size < LOAD_LINE_MIN_STEPS * LOAD_STEP_MIN_SAMPLES:
        return None
    edges = np.quantile(load, np.linspace(0.0, 1.0, LOAD_STEPS + 1))
    middles, tops = [], []
    for low, high in pairwise(edges.tolist()):
        inside = (load >= low) & (load <= high)
        if int(inside.sum()) >= LOAD_STEP_MIN_SAMPLES and high > low:
            middles.append(float(np.median(load[inside])))
            tops.append(float(np.percentile(grip[inside], 95)))
    x, y = np.array(middles), np.array(tops)
    if x.size < LOAD_LINE_MIN_STEPS or float(np.ptp(x)) <= 0.0:
        return None
    keep = np.ones(x.size, dtype=bool)
    for _ in range(4):
        slope, offset = np.polyfit(x[keep], y[keep], 1)
        above = y >= slope * x + offset - LOAD_LINE_BAND
        if int(above.sum()) < LOAD_LINE_MIN_STEPS or float(np.ptp(x[above])) <= 0.0:
            break
        keep = above
    slope, offset = np.polyfit(x[keep], y[keep], 1)
    if not np.isfinite(slope) or not np.isfinite(offset) or offset <= 0.0:
        return None
    # A tyre does not hold more for its load the more it carries: a line that
    # says so was read from too narrow a range of loads, and is taken flat.
    if slope > 0.0:
        return GripByLoad(float(np.median(y[keep])), 0.0, int(keep.sum()))
    return GripByLoad(float(offset), float(-slope), int(keep.sum()))


def _past_grip(frame: pd.DataFrame, wheels: Sequence[str]) -> np.ndarray:
    """The share of the load of the axle of ``wheels`` on tyres past their grip, at each row."""
    past, carried = np.zeros(len(frame)), np.zeros(len(frame))
    for name in wheels:
        wheel = _wheel(frame, name)
        if wheel is None:
            return np.zeros(len(frame))  # the laps do not say: not known to be past it
        on_it = np.clip(np.nan_to_num(wheel.load), 0.0, None)
        past += on_it * (np.nan_to_num(wheel.slip) >= PAST_GRIP_SLIP)
        carried += on_it
    return np.divide(past, carried, out=np.zeros(len(frame)), where=carried > 0.0)


def _holds(frame: pd.DataFrame, wheels: Sequence[str], line: GripByLoad) -> np.ndarray | None:
    """The force the axle of ``wheels`` can make at each row, by the load on each wheel."""
    total = np.zeros(len(frame))
    for name in wheels:
        load = _column(frame, f"wheel_{name}_vertical_load_n")
        if load is None:
            return None
        carried = np.clip(np.nan_to_num(load), 0.0, None)
        total += line.grip(carried) * carried
    return total


def balance_brakes(laps: Sequence[LapTelemetry]) -> BrakeBalance | None:
    """The split of the braking that evens the axles (``None``: the laps do not say).

    Over the hard braking in a straight line: there the tyres only brake,
    so the split that leaves both axles at the same share of what they
    hold is what the front axle holds over what the two hold together,
    each wheel taken at its own load. Measured against sweeps of the
    brake balance with the LFS AI: the split worked out this way is the
    one where the front and the rear tyres slip alike (FBM: 5.9 and
    6.2 % at 61 % of balance). The AI itself laps a little faster further
    to the rear, with the rear tyres past their peak: it feeds the pedal
    by the front tyres alone.
    """
    front = grip_by_load(laps, FRONT)
    rear = grip_by_load(laps, REAR)
    if front is None or rear is None:
        return None
    now_sum = even_sum = weight_sum = seconds_sum = 0.0
    held_sum = front_past_sum = rear_past_sum = 0.0
    samples = 0
    for lap in laps:
        frame = lap.enriched
        phases = braking_phases(frame)
        if phases is None:
            continue
        along = {
            axle: [_column(frame, f"wheel_{name}_tyre_long_force_n") for name in names]
            for axle, names in (("front", FRONT), ("rear", REAR))
        }
        hold_front, hold_rear = _holds(frame, FRONT, front), _holds(frame, REAR, rear)
        if hold_front is None or hold_rear is None:
            return None
        if any(force is None for forces in along.values() for force in forces):
            return None
        force_front = np.sum([np.nan_to_num(f) for f in along["front"] if f is not None], axis=0)
        force_rear = np.sum([np.nan_to_num(f) for f in along["rear"] if f is not None], axis=0)
        both = np.abs(force_front + force_rear)
        rows = (
            phases[HARD_STRAIGHT]
            & (force_front < 0.0)
            & (force_rear < 0.0)
            & (hold_front + hold_rear > 0.0)
        )
        if not rows.any():
            continue
        seconds = _seconds(frame)
        weight = both[rows] * seconds[rows]
        now_sum += float((np.abs(force_front[rows]) / both[rows] * weight).sum())
        even_sum += float((hold_front[rows] / (hold_front[rows] + hold_rear[rows]) * weight).sum())
        weight_sum += float(weight.sum())
        held_sum += float(((hold_front + hold_rear)[rows] * seconds[rows]).sum())
        front_past_sum += float((_past_grip(frame, FRONT)[rows] * seconds[rows]).sum())
        rear_past_sum += float((_past_grip(frame, REAR)[rows] * seconds[rows]).sum())
        seconds_sum += float(seconds[rows].sum())
        samples += int(rows.sum())
    if samples < BALANCE_MIN_SAMPLES or weight_sum <= 0.0:
        return None
    return BrakeBalance(
        front_now_pct=100.0 * now_sum / weight_sum,
        even_front_pct=100.0 * even_sum / weight_sum,
        seconds=seconds_sum / max(len(laps), 1),
        front=front,
        rear=rear,
        used_pct=100.0 * weight_sum / held_sum if held_sum > 0.0 else 0.0,
        front_past_pct=100.0 * front_past_sum / seconds_sum if seconds_sum > 0.0 else 0.0,
        rear_past_pct=100.0 * rear_past_sum / seconds_sum if seconds_sum > 0.0 else 0.0,
    )


__all__ = [
    "ENTRY",
    "HARD_STRAIGHT",
    "LIGHT_STRAIGHT",
    "AxleWork",
    "BrakeBalance",
    "BrakeSizing",
    "BrakingReview",
    "GripByLoad",
    "PhaseReview",
    "SideGrip",
    "TyreCurve",
    "balance_brakes",
    "braking_phases",
    "grip_by_load",
    "review_braking",
    "side_grip_by_brake_slip",
    "size_brakes",
    "tyre_curve",
]
