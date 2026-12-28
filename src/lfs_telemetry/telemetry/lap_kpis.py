"""A lap in a dozen numbers.

The figures a driver or an engineer asks of a lap before looking at any
trace: how fast at the end of the straight, how long at full throttle,
how hard the brakes and the tyres were used, for how long a wheel was
locked, how the car was balanced in the corners. Each function takes a
lap and returns a :class:`Kpi`: the value in the unit shown (km/h, %, g,
seconds, degrees) or nothing when the lap lacks the channels for it.

They are all read off the samples of the lap itself (``lap.axis.body``):
the run from the grid before the line and the metres after the next
crossing do not count. Shares are shares of time, not of samples, so a
capture with an uneven clock gives the same answer.

What "at the limit", "locked", "spinning" and "sliding" mean is decided
elsewhere and only counted here: the flags of the derived channels
(:mod:`.derived`, from :mod:`.tyre_state`).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .constants import WHEEL_ORDER_CANON
from .lap import LapTelemetry, fuel_of_the_lap
from .tyre_state import SATURATED_SLIP_FRACTION

_G = 9.80665
#: Lateral acceleration from which the car is "in a corner", in g.
CORNERING_MIN_G = 0.5
#: Pedal travel from which a pedal counts as pressed / floored.
PEDAL_ON = 0.02
PEDAL_FULL = 0.98
#: A peak is the level reached for the top 1 % of the lap, not one sample.
PEAK_PERCENTILE = 99.0

FRONT = ("FL", "FR")
REAR = ("RL", "RR")


@dataclass(frozen=True, slots=True)
class Kpi:
    """One number about a lap, in the unit it is shown in."""

    value: float | None
    unit: str = ""
    decimals: int = 0
    #: How the value is written when a number and a unit do not say it
    #: (a lap time: ``1:48.756``).
    shown: str = ""

    def text(self, missing: str = "—") -> str:
        """``"182 km/h"``, ``"64.2 %"``, or ``missing`` without a value."""
        if self.value is None or not math.isfinite(self.value):
            return missing
        if self.shown:
            return self.shown
        number = f"{self.value:.{self.decimals}f}"
        return f"{number} {self.unit}" if self.unit else number


_NONE = Kpi(None)


def _body(lap: LapTelemetry) -> pd.DataFrame:
    """The samples of the lap itself (all of them when it has no position)."""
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
    """How long each sample stands for, in seconds.

    The step to the sample before it. A step ten times the usual one or
    longer is a hole in the recording, not driving: it counts as one
    usual step.
    """
    clock = _column(frame, "time_ms")
    if clock is None or clock.size < 2:
        return np.ones(len(frame))
    step = np.diff(clock) / 1000.0
    typical = float(np.nanmedian(step)) if np.isfinite(step).any() else 0.01
    step = np.where(np.isfinite(step) & (step > 0.0) & (step < 10.0 * typical), step, typical)
    return np.concatenate(([typical], step))


def _share(frame: pd.DataFrame, mask: np.ndarray) -> float:
    seconds = _seconds(frame)
    total = float(seconds.sum())
    return float(seconds[mask].sum()) / total if total > 0.0 else math.nan


def _peak(values: np.ndarray) -> float:
    finite = values[np.isfinite(values)]
    return float(np.percentile(finite, PEAK_PERCENTILE)) if finite.size else math.nan


# ---------------------------------------------------------------------------
# The lap
# ---------------------------------------------------------------------------


def lap_time(lap: LapTelemetry) -> Kpi:
    """The time of the lap, written ``m:ss.mmm`` (nothing for a lap that is not whole)."""
    seconds = lap.facts.lap_time_s
    if seconds is None or not math.isfinite(seconds):
        return _NONE
    return Kpi(float(seconds), "s", 3, lap_time_text(seconds))


def lap_time_text(seconds: float) -> str:
    """``m:ss.mmm``, or ``ss.mmm`` under a minute.

    Rounded to the thousandth before the minutes are taken out: a time a hair
    under a whole minute, as a sum of sectors can be, read ``1:60.000``.
    """
    minutes, thousandths = divmod(round(abs(float(seconds)) * 1000.0), 60_000)
    sign = "-" if seconds < 0 else ""
    rest = thousandths / 1000.0
    return f"{sign}{minutes}:{rest:06.3f}" if minutes else f"{sign}{rest:.3f}"


# ---------------------------------------------------------------------------
# Speed, pedals, engine
# ---------------------------------------------------------------------------


def top_speed(lap: LapTelemetry) -> Kpi:
    """Highest speed over the ground (the speedometer when OutSim lacks it)."""
    frame = _body(lap)
    speed = _column(frame, "ground_speed_ms")
    if speed is None or not np.isfinite(speed).any():
        speed = _column(frame, "speed_ms")
    if speed is None or not np.isfinite(speed).any():
        return _NONE
    return Kpi(float(np.nanmax(speed)) * 3.6, "km/h", 0)


def full_throttle_share(lap: LapTelemetry) -> Kpi:
    """Share of the lap with the throttle floored."""
    frame = _body(lap)
    throttle = _column(frame, "throttle")
    if throttle is None:
        return _NONE
    return Kpi(100.0 * _share(frame, throttle >= PEDAL_FULL), "%", 0)


def braking_share(lap: LapTelemetry) -> Kpi:
    """Share of the lap on the brake pedal."""
    frame = _body(lap)
    brake = _column(frame, "brake")
    if brake is None:
        return _NONE
    return Kpi(100.0 * _share(frame, brake > PEDAL_ON), "%", 0)


def coasting_share(lap: LapTelemetry) -> Kpi:
    """Share of the lap on neither pedal."""
    frame = _body(lap)
    throttle, brake = _column(frame, "throttle"), _column(frame, "brake")
    if throttle is None or brake is None:
        return _NONE
    return Kpi(100.0 * _share(frame, (throttle <= PEDAL_ON) & (brake <= PEDAL_ON)), "%", 0)


def max_rpm(lap: LapTelemetry) -> Kpi:
    rpm = _column(_body(lap), "rpm")
    if rpm is None or not np.isfinite(rpm).any():
        return _NONE
    return Kpi(float(np.nanmax(rpm)), "rpm", 0)


def gear_changes(lap: LapTelemetry) -> Kpi:
    """Times the gear engaged changed, neutral between two gears not counted."""
    frame = _body(lap)
    # ``gear_lfs``: -1 reverse, 0 neutral, 1 first. The byte of OutGauge
    # (``gear``): 0 reverse, 1 neutral, 2 first.
    gear, neutral = _column(frame, "gear_lfs"), 0.0
    if gear is None:
        gear, neutral = _column(frame, "gear"), 1.0
    if gear is None:
        return _NONE
    # Passing through neutral on the way from one gear to the next is one
    # change, not two.
    engaged = gear[np.isfinite(gear) & (gear != neutral)]
    if engaged.size == 0:
        return Kpi(0.0, "", 0)
    return Kpi(float(np.count_nonzero(np.diff(engaged))), "", 0)


def fuel_used(lap: LapTelemetry) -> Kpi:
    """Fuel burnt over the lap, in per cent of the tank.

    A lap with a refuel has no figure, as in the Stint tab: the level at
    its end is higher than at its start, and the difference is not fuel
    burnt.
    """
    body = _body(lap)
    fuel = _column(body, "fuel")
    if fuel is None or np.count_nonzero(np.isfinite(fuel)) < 2:
        return _NONE
    used = fuel_of_the_lap(body).get("fuel_used_frac")
    return _NONE if used is None else Kpi(100.0 * float(used), "%", 2)


# ---------------------------------------------------------------------------
# Grip used
# ---------------------------------------------------------------------------


def peak_lateral_g(lap: LapTelemetry) -> Kpi:
    lateral = _column(_body(lap), "accel_lat_mps2")
    if lateral is None:
        return _NONE
    return Kpi(_peak(np.abs(lateral)) / _G, "g", 2)


def peak_braking_g(lap: LapTelemetry) -> Kpi:
    longitudinal = _column(_body(lap), "accel_long_mps2")
    if longitudinal is None:
        return _NONE
    return Kpi(max(_peak(-longitudinal), 0.0) / _G, "g", 2)


def peak_traction_g(lap: LapTelemetry) -> Kpi:
    longitudinal = _column(_body(lap), "accel_long_mps2")
    if longitudinal is None:
        return _NONE
    return Kpi(max(_peak(longitudinal), 0.0) / _G, "g", 2)


# ---------------------------------------------------------------------------
# Tyres
# ---------------------------------------------------------------------------


def _any_wheel(frame: pd.DataFrame, pattern: str, wheels: Sequence[str]) -> np.ndarray | None:
    """Per sample: is the flag ``pattern`` (wheel as ``*``) on for any of ``wheels``."""
    found = [_column(frame, pattern.replace("*", wheel)) for wheel in wheels]
    present = [np.nan_to_num(values) > 0.5 for values in found if values is not None]
    if not present:
        return None
    return np.asarray(np.any(np.vstack(present), axis=0), dtype=bool)


def flag_seconds(lap: LapTelemetry, pattern: str, wheels: Sequence[str] = WHEEL_ORDER_CANON) -> Kpi:
    """Seconds of the lap with the flag ``pattern`` on for any of ``wheels``.

    ``pattern`` is a column with the wheel as ``*``: ``wheel_*_lockup``,
    ``wheel_*_wheelspin``, ``wheel_*_sliding``.
    """
    frame = _body(lap)
    on = _any_wheel(frame, pattern, wheels)
    if on is None:
        return _NONE
    return Kpi(float(_seconds(frame)[on].sum()), "s", 1)


def at_the_limit_share(lap: LapTelemetry) -> Kpi:
    """Share of lap time with any tyre at or above the slip fraction threshold."""
    frame = _body(lap)
    wheels = [_column(frame, f"wheel_{wheel}_slip_fraction") for wheel in WHEEL_ORDER_CANON]
    present = [values for values in wheels if values is not None]
    if not present:
        return _NONE
    worst = np.nanmax(np.vstack(present), axis=0)
    return Kpi(100.0 * _share(frame, np.nan_to_num(worst) >= SATURATED_SLIP_FRACTION), "%", 0)


def tyre_temperature_end(lap: LapTelemetry, wheel: str) -> Kpi:
    """Temperature of the air in a tyre over the last two seconds of the lap."""
    frame = _body(lap)
    temperature = _column(frame, f"wheel_{wheel}_air_temp_c")
    if temperature is None:
        return _NONE
    seconds = _seconds(frame)
    last = np.cumsum(seconds[::-1])[::-1] <= 2.0
    values = temperature[last & np.isfinite(temperature)]
    if values.size == 0:
        return _NONE
    return Kpi(float(values.mean()), "°C", 0)


def hottest_tyre(lap: LapTelemetry) -> tuple[str, Kpi]:
    """``(wheel, temperature)`` of the tyre that ends the lap hottest ("" without data)."""
    best, found = "", _NONE
    for wheel in WHEEL_ORDER_CANON:
        kpi = tyre_temperature_end(lap, wheel)
        if kpi.value is not None and (found.value is None or kpi.value > found.value):
            best, found = wheel, kpi
    return best, found


# ---------------------------------------------------------------------------
# Balance, brakes, suspension
# ---------------------------------------------------------------------------


def _cornering(frame: pd.DataFrame) -> np.ndarray | None:
    lateral = _column(frame, "accel_lat_mps2")
    if lateral is None:
        return None
    return np.abs(np.nan_to_num(lateral)) >= CORNERING_MIN_G * _G


def cornering_balance(lap: LapTelemetry) -> Kpi:
    """How much more the front tyres slip than the rear ones in the corners.

    At or above :data:`CORNERING_MIN_G` in either direction, take the
    median of the front minus rear mean absolute slip-angle tangents.
    Report the small-angle estimate in degrees. Positive values indicate
    more slip at the front. Negative values indicate more at the rear.
    """
    frame = _body(lap)
    balance = _column(frame, "slip_angle_balance_rad")
    turning = _cornering(frame)
    if balance is None or turning is None:
        return _NONE
    values = balance[turning & np.isfinite(balance)]
    if values.size == 0:
        return _NONE
    return Kpi(math.degrees(float(np.median(values))), "°", 1)


def cornering_share(lap: LapTelemetry) -> Kpi:
    """Share of lap time at or above :data:`CORNERING_MIN_G` in either direction."""
    frame = _body(lap)
    turning = _cornering(frame)
    if turning is None:
        return _NONE
    return Kpi(100.0 * _share(frame, turning), "%", 0)


def brake_applications(lap: LapTelemetry) -> Kpi:
    """Times the brake pedal went from released to pressed."""
    brake = _column(_body(lap), "brake")
    if brake is None:
        return _NONE
    pressed = np.nan_to_num(brake) > PEDAL_ON
    return Kpi(float(np.count_nonzero(pressed[1:] & ~pressed[:-1]) + int(pressed[:1].sum())), "", 0)


def brake_bias_front(lap: LapTelemetry) -> Kpi:
    """Share of the braking force the front axle does, while braking hard."""
    frame = _body(lap)
    bias, brake = _column(frame, "brake_bias_front_real"), _column(frame, "brake")
    if bias is None or brake is None:
        return _NONE
    values = bias[(np.nan_to_num(brake) > 0.3) & np.isfinite(bias)]
    if values.size == 0:
        return _NONE
    return Kpi(100.0 * float(np.median(values)), "%", 0)


def suspension_travel(lap: LapTelemetry, wheels: Sequence[str]) -> Kpi:
    """Travel the suspension of ``wheels`` used over the lap, in mm.

    From the 0.5th to the 99.5th percentile of the deflection, the widest
    of the wheels given.
    """
    frame = _body(lap)
    widest = math.nan
    for wheel in wheels:
        deflection = _column(frame, f"wheel_{wheel}_susp_deflect_m")
        if deflection is None:
            continue
        finite = deflection[np.isfinite(deflection)]
        if finite.size == 0:
            continue
        low, high = np.percentile(finite, (0.5, 99.5))
        span = float(high - low) * 1000.0
        widest = span if math.isnan(widest) else max(widest, span)
    return _NONE if math.isnan(widest) else Kpi(widest, "mm", 0)


def roll_per_g(lap: LapTelemetry) -> Kpi:
    """Degrees the body rolls for each g of lateral acceleration, in the corners."""
    frame = _body(lap)
    gradient = _column(frame, "chassis_roll_per_lat_g_rad_per_g")
    turning = _cornering(frame)
    if gradient is None or turning is None:
        return _NONE
    values = np.abs(gradient[turning & np.isfinite(gradient)])
    if values.size == 0:
        return _NONE
    return Kpi(math.degrees(float(np.median(values))), "°/g", 2)


__all__ = [
    "CORNERING_MIN_G",
    "FRONT",
    "PEAK_PERCENTILE",
    "PEDAL_FULL",
    "PEDAL_ON",
    "REAR",
    "Kpi",
    "at_the_limit_share",
    "brake_applications",
    "brake_bias_front",
    "braking_share",
    "coasting_share",
    "cornering_balance",
    "cornering_share",
    "flag_seconds",
    "fuel_used",
    "full_throttle_share",
    "gear_changes",
    "hottest_tyre",
    "lap_time",
    "max_rpm",
    "peak_braking_g",
    "peak_lateral_g",
    "peak_traction_g",
    "roll_per_g",
    "suspension_travel",
    "top_speed",
    "tyre_temperature_end",
]
