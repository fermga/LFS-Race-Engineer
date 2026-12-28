"""What each tyre is doing: gripping, locking, spinning or sliding sideways.

One definition for the live overlay (the grip panel) and for the channels
of Studio, so that a lock-up is the same thing in both.

LFS reports, for every wheel, the share of the contact patch that slides
(``SlipFraction``). Measured on LFS 0.8D (XFG on road tyres at Blackwood:
one lap driven past the limit and one by the AI, 22 000 samples per axle):

* cornering, by slip angle: ``|Fy| / load`` is 0.44 at 2 to 3 degrees,
  0.73 at 4 to 5, 0.92 at 7 to 8, 0.96 at 8 to 10, and stays between 1.0
  and 1.05 from there to 35 degrees. The slip fraction is 0.34, 0.59,
  0.80, 0.97 and then 1.00;
* braking, by slip ratio: ``|Fx| / load`` is 0.58 at 2 to 4 %, 0.93 at 4
  to 6 %, 1.16 at 6 to 8 % (the peak) and 1.0 from 10 % to a locked wheel.
  The slip fraction is 0.35, 0.64, 0.79 and then 1.00;
* traction has the same shape: the slip fraction is 1.00 from 8 %.

So the slip fraction reaches 1 where the tyre gives all it has, whichever
way it is loaded. Below that it says how near the tyre is; past it the
slip ratio and the slip angle say how far the driver has gone, and in
which direction:

* **lock**: the wheel turns slower than the road passes under it;
* **spin**: a driven wheel turns faster than the road;
* **slide**: the wheel moves sideways, not where it points.

A tyre at its peak is not an event. A fast lap is driven there, and a
light that is on in every corner says nothing: the first version of the
grip panel lit its "sliding" light at 5.7 degrees of slip angle, and it
was on for 27 % of a lap in which no wheel ever slid. An event is a tyre
whose whole patch slides *and* whose slip is half as much again as the
slip of the peak.

How far past the limit matters too. The slip of an event, counted in
peaks, is its *excess*: 1.5 where an event begins, 3 with the wheel
turning 21 % off the road speed or sliding at 23 degrees, 14 with the
wheel locked. A driver with on-off controls (a gamepad: full throttle 80 %
of the time, the steering at its stop in every corner) spent a quarter of
a session past 3 and almost none between 1.5 and 3: with one colour for
both, the panel went from green to red with nothing in between and gave
nothing to learn from. So past the limit is told from far past it.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, NamedTuple

import numpy as np

from .constants import SPEED_MS_TO_KMH

#: Tyre load below which a wheel counts as in the air, N.
MIN_LOAD_N = 50.0

#: Slip fraction from which the tyre is near its limit, and from which
#: the whole contact patch slides.
NEAR_LIMIT_SLIP_FRACTION = 0.70
SATURATED_SLIP_FRACTION = 0.95

#: Slip ratio and slip angle (tangent; 0.14 is 8 degrees) at which the
#: tyre gives its peak force.
PEAK_SLIP_RATIO = 0.07
PEAK_TAN_SLIP = 0.14
#: Slip, in peaks, from which a saturated tyre is past its limit and not
#: at it: 10.5 % of slip ratio, 12 degrees of slip angle, or both together.
PAST_PEAK = 1.5
#: And from which it is far past it: 21 % of slip ratio, 23 degrees.
FAR_PAST_PEAK = 3.0

#: A wheel that stops with the car is not a lock-up, and a slip angle
#: means nothing at walking pace.
LOCK_MIN_SPEED_MS = 25.0 / SPEED_MS_TO_KMH
SLIDE_MIN_SPEED_MS = 3.0


def classify(
    slip_fraction: Any,
    slip_ratio: Any,
    tan_slip: Any,
    load_n: Any,
    touching: Any,
    speed_ms: Any,
) -> tuple[Any, Any, Any]:
    """``(lock, spin, slide)`` for one wheel: booleans, or arrays of them.

    Each argument is a number or an array of the samples of a lap. A wheel
    in the air, or a value that is not known (NaN), is no event. A wheel
    can both spin and slide (full throttle with the steering turned).
    """
    fraction = np.asarray(slip_fraction, dtype=float)
    ratio = np.asarray(slip_ratio, dtype=float)
    speed = np.asarray(speed_ms, dtype=float)
    with np.errstate(invalid="ignore"):
        on_ground = np.asarray(touching, dtype=bool) & (
            np.asarray(load_n, dtype=float) >= MIN_LOAD_N
        )
        along = np.abs(ratio) / PEAK_SLIP_RATIO
        across = np.abs(np.asarray(tan_slip, dtype=float)) / PEAK_TAN_SLIP
        past = (
            on_ground
            & (fraction >= SATURATED_SLIP_FRACTION)
            & (np.hypot(along, across) >= PAST_PEAK)
        )
        lengthwise = past & ((along >= PAST_PEAK) | (along >= across))
        lock = lengthwise & (ratio < 0.0) & (speed >= LOCK_MIN_SPEED_MS)
        spin = lengthwise & (ratio > 0.0)
        slide = past & ((across >= PAST_PEAK) | (across > along)) & (speed >= SLIDE_MIN_SPEED_MS)
    return lock, spin, slide


def slip_in_peaks(slip_ratio: Any, tan_slip: Any) -> Any:
    """The slip of a tyre counted in peaks: 1 is the slip of its best grip.

    The slip ratio and the slip angle together, each over the one at which
    the tyre gives its peak force. For a tyre past its limit (an event of
    :func:`classify`) this is its excess.
    """
    with np.errstate(invalid="ignore"):
        return np.hypot(
            np.abs(np.asarray(slip_ratio, dtype=float)) / PEAK_SLIP_RATIO,
            np.abs(np.asarray(tan_slip, dtype=float)) / PEAK_TAN_SLIP,
        )


class TyreState(NamedTuple):
    """One wheel at one instant."""

    #: The wheel is on the ground and carries load.
    on_ground: bool
    #: Share of the contact patch that still grips, 0 to 1 (1 in the air).
    reserve: float
    lock: bool
    spin: bool
    slide: bool
    #: Slip in peaks while past the limit (1.5 and more); 0 otherwise.
    excess: float = 0.0

    @property
    def past_limit(self) -> bool:
        return self.lock or self.spin or self.slide

    @property
    def far_past_limit(self) -> bool:
        return self.past_limit and self.excess >= FAR_PAST_PEAK

    @property
    def near_limit(self) -> bool:
        return self.on_ground and self.reserve <= 1.0 - NEAR_LIMIT_SLIP_FRACTION


def _number(row: Mapping[str, Any], key: str) -> float:
    value = row.get(key)
    try:
        number = float(value) if value is not None else 0.0
    except (TypeError, ValueError):
        return 0.0
    return number if math.isfinite(number) else 0.0


def _loaded(row: Mapping[str, Any]) -> bool:
    return bool(row.get("touching", False)) and _number(row, "load_n") >= MIN_LOAD_N


def _reserve(row: Mapping[str, Any]) -> float:
    worst = max(_number(row, "slip_frac"), _number(row, "slip_frac_peak"))
    return max(0.0, min(1.0, 1.0 - worst))


def grip_in_hand(row: Mapping[str, Any]) -> float | None:
    """Share of the contact patch of a tyre row that still grips, to show it: 0 to 1.

    ``None`` without a reading, and in the air: :func:`state_of` gives such a
    wheel a nominal reserve of 1, which would read as all the grip there is.
    """
    fraction = row.get("slip_frac")
    if isinstance(fraction, bool) or not isinstance(fraction, (int, float)):
        return None
    return _reserve(row) if 0.0 <= fraction <= 1.0 and _loaded(row) else None


def state_of(row: Mapping[str, Any], speed_ms: float) -> TyreState:
    """State of the wheel of a tyre row of the live snapshot.

    The row has ``slip_frac``, ``slip_ratio``, ``tan_slip``, ``load_n`` and
    ``touching``. With ``slip_frac_peak`` (the highest slip fraction since
    the snapshot before) the reserve is the lowest of that time, and the
    events the row already carries (``lock``, ``spin``, ``slide``: any
    sample since the snapshot before, with ``slip_excess``, the highest
    excess among them) are added to those of this instant.
    """
    if not _loaded(row):
        return TyreState(False, 1.0, False, False, False)
    ratio, tan_slip = _number(row, "slip_ratio"), _number(row, "tan_slip")
    lock, spin, slide = classify(
        _number(row, "slip_frac"), ratio, tan_slip, _number(row, "load_n"), True, speed_ms
    )
    excess = _number(row, "slip_excess")
    if lock or spin or slide:
        excess = max(excess, float(slip_in_peaks(ratio, tan_slip)))
    lock, spin, slide = (
        bool(lock) or bool(row.get("lock", False)),
        bool(spin) or bool(row.get("spin", False)),
        bool(slide) or bool(row.get("slide", False)),
    )
    if (lock or spin or slide) and excess < PAST_PEAK:
        excess = PAST_PEAK  # an event reported without its size: the least it can be
    return TyreState(True, _reserve(row), lock, spin, slide, excess)


__all__ = [
    "FAR_PAST_PEAK",
    "LOCK_MIN_SPEED_MS",
    "MIN_LOAD_N",
    "NEAR_LIMIT_SLIP_FRACTION",
    "PAST_PEAK",
    "PEAK_SLIP_RATIO",
    "PEAK_TAN_SLIP",
    "SATURATED_SLIP_FRACTION",
    "SLIDE_MIN_SPEED_MS",
    "TyreState",
    "classify",
    "grip_in_hand",
    "slip_in_peaks",
    "state_of",
]
