"""How each channel is shown: its unit on screen and the range of its axis.

The capture and the enrichment keep every channel in the unit LFS or the
physics gives it (m/s, rad, a fraction of 1, N). A chart is read by a
driver: km/h, degrees, per cent, kN. And the range of an axis decides
what can be seen on it. Left to the data alone, one sample of wheelspin
(a slip ratio of 5.7) made the slip chart run from -1 to 3 and flattened
the part that matters (15 % either side of zero); and four wheels drawn
on four scales of their own could not be compared with each other.

So every channel has a :class:`Display`:

* the unit shown and how to get there from the stored value;
* what kind of mark it is: a line, a step (a gear, a counter) or a flag
  (a boolean, drawn as a strip);
* the rule of its axis: a fixed range where the quantity has one (a
  pedal is 0 to 100 %), centred on zero where it has a sign, from zero
  where zero means something (a speed, a load), never zoomed in further
  than a least span (so that noise is not drawn as a mountain range);
* a share key: channels with the same key (the four wheels of a
  quantity) are always given the same scale.

:func:`axis_range` applies the rule to the series that share an axis. The
range comes from the bulk of the samples (the 0.5th to 99.5th
percentile), not from the single highest one.

A figure that has one value per lap (a lap time, the time lost in a
sector) is a series of a handful of values, and those percentiles keep
every one of them: one lap with a pit stop or a spin, seconds off the
others, would flatten the tenths that are read. Such a rule has a fence:
a value far beyond the quartiles of the rest is left off the axis (it is
for the view to show it at the edge), never one within the least span.

:func:`colour_limits` gives the two ends of a colour scale that paints a
channel (the line of the track map). A colour scale does not cut off what
lies beyond its ends, it paints it in its last colour: so it can leave
more out (the 5th to 95th percentile) and spend its colours on the part
of the lap where the values differ, and it does not have to reach zero.

Nothing here knows Qt: the charts of Studio, the reports and any other
view ask this module, so that a channel looks the same wherever it is
drawn.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np

from .constants import GRAVITY, SPEED_MS_TO_KMH

LINE = "line"
STEP = "step"
FLAG = "flag"

_DEG = 180.0 / math.pi
_RPM = 60.0 / (2.0 * math.pi)

#: Share of the samples left out at each end when an axis is fitted.
ROBUST_PERCENTILES = (0.5, 99.5)
#: The same for a colour scale, which saturates instead of clipping.
COLOUR_PERCENTILES = (5.0, 95.0)


@dataclass(frozen=True, slots=True)
class Display:
    """How one channel is shown."""

    #: Unit written on the axis ("" for a number without one).
    unit: str = ""
    #: ``shown = transform(stored) * factor``.
    factor: float = 1.0
    #: "" or "atan": the stored value is the tangent of the angle shown.
    transform: str = ""
    kind: str = LINE
    #: Range of the axis, in the unit shown, whatever the data.
    fixed: tuple[float, float] | None = None
    #: The axis is centred on zero.
    symmetric: bool = False
    #: The axis includes zero.
    from_zero: bool = False
    #: The axis never spans less than this (unit shown).
    min_span: float = 0.0
    #: Channels with the same key share one scale ("" for none).
    share: str = ""
    #: For a series of a few values (one per lap): a value further than this
    #: many interquartile ranges from the quartiles of them all does not
    #: stretch the axis. 0: every value counts.
    fence: float = 0.0

    def shown(self, values: Any) -> np.ndarray:
        """``values`` (stored unit) in the unit shown."""
        data = np.asarray(values, dtype=float)
        if self.transform == "atan":
            data = np.arctan(data)
        return data * self.factor if self.factor != 1.0 else data


_WHEEL = re.compile(r"(?<![A-Za-z])(RL|RR|FL|FR)(?![A-Za-z])")

# Tukey's "far out": three interquartile ranges beyond the quartiles.
_LAP_FENCE = 3.0
# A fence needs quartiles: at least this many values.
_FENCE_MIN_VALUES = 5

_PERCENT = Display("%", 100.0, fixed=(0.0, 100.0))
_KMH = Display("km/h", SPEED_MS_TO_KMH, from_zero=True, min_span=50.0)
_G_SIGNED = Display("g", 1.0 / GRAVITY, symmetric=True, min_span=2.0)
_DEG_SIGNED = Display("°", _DEG, symmetric=True, min_span=4.0)
_DEG_PER_S = Display("°/s", _DEG, symmetric=True, min_span=20.0)

# By family: the column with the wheel written as "*".
_BY_FAMILY: dict[str, Display] = {
    # --- speed -------------------------------------------------------------
    "speed_ms": _KMH,
    "ground_speed_ms": _KMH,
    "vel_long_mps": _KMH,
    "ctx_view_last_hlv_speed_ms": _KMH,
    "vel_lat_mps": Display("m/s", symmetric=True, min_span=4.0),
    # --- the driver --------------------------------------------------------
    "throttle": _PERCENT,
    "brake": _PERCENT,
    "clutch": _PERCENT,
    "input_throttle": _PERCENT,
    "input_brake": _PERCENT,
    "input_clutch": _PERCENT,
    "input_handbrake": _PERCENT,
    "input_steer": Display("°", _DEG, symmetric=True, min_span=20.0),
    "steer_torque_nm": Display("Nm", symmetric=True, min_span=4.0),
    "steer_rate_rads": Display("°/s", _DEG, symmetric=True, min_span=100.0),
    "trail_brake_intensity": Display("", from_zero=True, min_span=0.2),
    # --- engine ------------------------------------------------------------
    "rpm": Display("rpm", from_zero=True, min_span=2000.0),
    "engine_ang_vel_rads": Display("rpm", _RPM, from_zero=True, min_span=2000.0),
    "gear": Display(kind=STEP, from_zero=True, min_span=4.0),
    "gear_lfs": Display(kind=STEP, from_zero=True, min_span=4.0),
    "fuel": Display("%", 100.0, min_span=1.0),
    "max_torque_at_vel_nm": Display("Nm", from_zero=True, min_span=50.0),
    "turbo_bar": Display("bar", min_span=0.5),
    # --- chassis -----------------------------------------------------------
    "accel_long_mps2": _G_SIGNED,
    "accel_lat_mps2": _G_SIGNED,
    "accel_x": _G_SIGNED,
    "accel_y": _G_SIGNED,
    "accel_x_road_mps2": _G_SIGNED,
    "accel_z": Display("g", 1.0 / GRAVITY, min_span=1.0),
    "g_total_g": Display("g", from_zero=True, min_span=1.5),
    "beta_deg": Display("°", symmetric=True, min_span=4.0),
    "roll": Display("°", _DEG, symmetric=True, min_span=2.0),
    "pitch": Display("°", _DEG, symmetric=True, min_span=2.0),
    "understeer_index": Display("", symmetric=True, min_span=1.0),
    "chassis_roll_per_lat_g_rad_per_g": Display("°/g", _DEG, symmetric=True, min_span=2.0),
    "chassis_pitch_per_long_g_rad_per_g": Display("°/g", _DEG, symmetric=True, min_span=2.0),
    # Shares of the car's weight: 50 % in the middle of the axis.
    "load_front_frac": _PERCENT,
    "load_left_frac": _PERCENT,
    "load_diag_fl_rr_frac": _PERCENT,
    "brake_bias_front_real": Display("%", 100.0, fixed=(0.0, 100.0)),
    "load_total_n": Display("kN", 0.001, from_zero=True, min_span=5.0),
    "transfer_lat_n_real": Display("kN", 0.001, symmetric=True, min_span=2.0, share="transfer"),
    "transfer_lat_n_theoretical": Display(
        "kN", 0.001, symmetric=True, min_span=2.0, share="transfer"
    ),
    "transfer_long_n_real": Display("kN", 0.001, symmetric=True, min_span=2.0, share="transfer"),
    "transfer_long_n_theoretical": Display(
        "kN", 0.001, symmetric=True, min_span=2.0, share="transfer"
    ),
    "brake_power_w": Display("kW", 0.001, from_zero=True, min_span=50.0),
    "ffb_load_ratio": Display("", from_zero=True, min_span=1.0),
    # --- suspension --------------------------------------------------------
    "wheel_*_susp_deflect_m": Display("mm", 1000.0, min_span=20.0, share="susp_deflect"),
    "wheel_*_susp_speed_mps": Display(
        "mm/s", 1000.0, symmetric=True, min_span=200.0, share="susp_speed"
    ),
    "susp_compression_front_avg_m": Display("mm", 1000.0, min_span=20.0, share="susp_avg"),
    "susp_compression_rear_avg_m": Display("mm", 1000.0, min_span=20.0, share="susp_avg"),
    "rake_compression_m": Display("mm", 1000.0, symmetric=True, min_span=10.0),
    "wheel_*_lean_rel_road_rad": Display("°", _DEG, symmetric=True, min_span=6.0, share="lean"),
    "wheel_*_steer_rad": Display("°", _DEG, symmetric=True, min_span=20.0, share="wheel_steer"),
    # --- tyres -------------------------------------------------------------
    "wheel_*_vertical_load_n": Display("kN", 0.001, from_zero=True, min_span=4.0, share="load"),
    "wheel_*_x_force_n": Display("kN", 0.001, symmetric=True, min_span=4.0, share="force"),
    "wheel_*_y_force_n": Display("kN", 0.001, symmetric=True, min_span=4.0, share="force"),
    "wheel_*_tyre_lat_force_n": Display("kN", 0.001, symmetric=True, min_span=4.0, share="force"),
    "wheel_*_tyre_long_force_n": Display("kN", 0.001, symmetric=True, min_span=4.0, share="force"),
    # A locked wheel is -100 % and a spinning one can be +500 %: what is
    # read on this axis is the 15 % either side of the tyre's peak.
    "wheel_*_slip_ratio": Display("%", 100.0, fixed=(-30.0, 30.0), share="slip_ratio"),
    "wheel_*_tan_slip_angle": Display(
        "°", _DEG, transform="atan", fixed=(-20.0, 20.0), share="slip_angle"
    ),
    "wheel_*_slip_fraction": Display("%", 100.0, fixed=(0.0, 100.0), share="slip_fraction"),
    "friction_use_*": Display("", fixed=(0.0, 1.5), share="friction_use"),
    "tyre_work_w_*": Display("kW", 0.001, from_zero=True, min_span=5.0, share="tyre_work"),
    "wheel_*_air_temp_c": Display("°C", min_span=20.0, share="tyre_temp"),
    "wheel_*_ang_vel_rads": Display("rpm", _RPM, from_zero=True, min_span=500.0, share="wheel_rpm"),
    # --- track -------------------------------------------------------------
    "track_z_m": Display("m", min_span=5.0),
    "track_slope_pct": Display("%", symmetric=True, min_span=4.0),
    "track_offset_m": Display("m", symmetric=True, min_span=6.0),
    "track_width_m": Display("m", from_zero=True, min_span=10.0),
    "track_radius_m": Display("m", from_zero=True, min_span=100.0),
    "track_curvature_1_per_m": Display("1/m", symmetric=True, min_span=0.02),
    # --- two laps compared ---------------------------------------------------
    # Time lost (gained, when negative) per metre against the reference
    # lap, read per hundred metres: a tenth of a second there is a corner
    # taken clearly worse.
    "delta_t_slope_s_per_m": Display("s/100 m", 100.0, symmetric=True, min_span=0.1),
    # --- times -------------------------------------------------------------
    "time_ms": Display("s", 0.001),
    "ctx_view_last_lap_ms": Display("s", 0.001),
    "ctx_view_last_split1_ms": Display("s", 0.001),
    "ctx_view_last_split2_ms": Display("s", 0.001),
    "ctx_view_last_split3_ms": Display("s", 0.001),
    # --- one figure per lap (the stint table) ------------------------------
    # A lap time is read in its tenths: its axis never starts at zero, and
    # two laps a tenth apart are not drawn as a cliff.
    "lap_time_s": Display("s", min_span=2.0, fence=_LAP_FENCE),
    # Time lost to the best sector: zero is the best, so zero is on the axis.
    "sector_time_lost_s": Display("s", from_zero=True, min_span=0.5, fence=_LAP_FENCE),
    # What is left in the tank is read against an empty one; what a lap
    # used (about 1 %) needs a scale of its own.
    "fuel_pct_end": Display("%", from_zero=True, min_span=10.0),
    "fuel_pct_used": Display("%", from_zero=True, min_span=1.0),
    "tyre_temp_end_c_*": Display("°C", min_span=20.0, share="lap_tyre_temp"),
    "vert_load_max_n_*": Display("kN", 0.001, from_zero=True, min_span=4.0, share="lap_load"),
    # 1.0 is the whole friction circle: half a unit of axis around the laps.
    "friction_use_p95_*": Display("", min_span=0.5, share="lap_friction_use"),
    "grip_idx_*": Display("%", fixed=(0.0, 100.0), share="lap_grip"),
    "damper_speed_rms_mps_*": Display(
        "mm/s", 1000.0, from_zero=True, min_span=50.0, share="lap_damper_speed"
    ),
    # --- damper histogram --------------------------------------------------
    # Share of the samples in one speed bin.
    "damper_speed_share_pct": Display("%", from_zero=True, min_span=2.0),
}

# For what has no entry above: by the unit of the registry.
_BY_UNIT: dict[str, Display] = {
    "bool": Display(kind=FLAG, fixed=(0.0, 1.0)),
    "enum": Display(kind=STEP),
    "bits": Display(kind=STEP),
    "frac": _PERCENT,
    "rad": _DEG_SIGNED,
    "rad/s": _DEG_PER_S,
    "m/s": Display("m/s", symmetric=True, min_span=4.0),
    "m/s²": _G_SIGNED,
    "N": Display("kN", 0.001, symmetric=True, min_span=2.0),
    "W": Display("kW", 0.001, from_zero=True, min_span=5.0),
    "°C": Display("°C", min_span=20.0),
    "Hz": Display("Hz", from_zero=True, min_span=1.0),
    "1/s": Display("1/s", symmetric=True, min_span=2.0),
}


def family_of(column: str) -> str:
    """``column`` with its wheel written as ``*``: ``wheel_*_slip_ratio``."""
    return _WHEEL.sub("*", column)


@lru_cache(maxsize=4096)
def display_for(column: str, units: str | None = None) -> Display:
    """How ``column`` is shown.

    ``units`` is the unit of the channel registry, used for a column this
    module has no rule for; without it the registry is asked. A column
    nobody knows is a plain line in its own unit.
    """
    known = _BY_FAMILY.get(family_of(column))
    if known is not None:
        return known
    if units is None:
        from .channels import CHANNELS

        info = CHANNELS.get(column)
        units = info.units if info is not None else ""
    by_unit = _BY_UNIT.get(units)
    if by_unit is not None:
        return by_unit
    # Counters and identifiers of the race context have no unit: steps.
    if not units and column.startswith(("ctx_", "og_", "segment_", "track_node")):
        return Display(kind=STEP)
    return Display(units or "")


def share_key(column: str) -> str:
    """The key of the scale ``column`` shares, or the column itself."""
    return display_for(column).share or column


def _step(span: float) -> float:
    """A round step (1, 2, 2.5 or 5 times a power of ten) that cuts ``span`` in about eight."""
    if span <= 0.0 or not math.isfinite(span):
        return 1.0
    raw = span / 8.0
    power = 10.0 ** math.floor(math.log10(raw))
    for mantissa in (1.0, 2.0, 2.5, 5.0, 10.0):
        if mantissa * power >= raw * (1.0 - 1e-9):
            return mantissa * power
    return 10.0 * power  # pragma: no cover - the loop always returns


def _floor(value: float, step: float) -> float:
    return math.floor(value / step + 1e-9) * step


def _ceil(value: float, step: float) -> float:
    return math.ceil(value / step - 1e-9) * step


def _within_fence(data: np.ndarray, rule: Display) -> np.ndarray:
    """``data`` without the values far beyond the quartiles of them all.

    Far is ``rule.fence`` interquartile ranges, and never less than the
    least span of the axis: what an axis of that span would show anyway
    is not an outlier, however alike the other values are.
    """
    if data.size < _FENCE_MIN_VALUES:
        return data
    first, third = np.percentile(data, (25.0, 75.0))
    reach = max(rule.fence * float(third - first), rule.min_span)
    return data[(data >= first - reach) & (data <= third + reach)]


def axis_range(series: Iterable[tuple[str, Any]]) -> tuple[float, float] | None:
    """The range of an axis that shows ``series``: ``(column, stored values)`` pairs.

    Every series is taken in the unit shown. The rule is that of the first
    column (series that share an axis are of one kind). The limits are
    round numbers, a whole number of steps of the axis. ``None`` when
    there is nothing to show (no series, or no finite sample).

    With a rule that has a fence (one value per lap), the range is that
    of the values within it, taken together: see :attr:`Display.fence`.
    """
    rule: Display | None = None
    lows: list[float] = []
    highs: list[float] = []
    pooled: list[np.ndarray] = []
    for column, values in series:
        display = display_for(column)
        if rule is None:
            rule = display
        if rule.fixed is not None:
            continue
        data = display.shown(values)
        data = data[np.isfinite(data)]
        if data.size == 0:
            continue
        if rule.fence > 0.0:
            pooled.append(np.ravel(data))
            continue
        low, high = np.percentile(data, ROBUST_PERCENTILES)
        lows.append(float(low))
        highs.append(float(high))
    if rule is None:
        return None
    if rule.fixed is not None:
        return rule.fixed
    if pooled:
        kept = _within_fence(np.concatenate(pooled), rule)
        lows.append(float(kept.min()))
        highs.append(float(kept.max()))
    if not lows:
        return None
    low, high = min(lows), max(highs)
    if rule.from_zero:
        low, high = min(low, 0.0), max(high, 0.0)
        # A quantity that starts at zero and dips a hair below it (the load
        # of a wheel in the air reads -30 N) still starts at zero.
        if low < 0.0 and -low < 0.05 * high:
            low = 0.0
        elif high > 0.0 and high < 0.05 * -low:
            high = 0.0
    if rule.symmetric:
        reach = max(max(abs(low), abs(high)) * 1.05, rule.min_span / 2.0)
        reach = _ceil(reach, _step(2.0 * reach))
        return (-reach, reach)
    span = high - low
    if span < rule.min_span:
        middle = (low + high) / 2.0
        low, high = middle - rule.min_span / 2.0, middle + rule.min_span / 2.0
        if rule.from_zero and low < 0.0 <= middle:
            low, high = 0.0, rule.min_span
        span = rule.min_span
    else:
        pad = span * 0.05
        low, high = low - pad, high + pad
    step = _step(span)
    if rule.from_zero and low >= -0.05 * span:
        return (0.0, _ceil(high, step))
    if rule.from_zero and high <= 0.05 * span:
        return (_floor(low, step), 0.0)
    return (_floor(low, step), _ceil(high, step))


def colour_limits(column: str, values: Any) -> tuple[float, float] | None:
    """The two ends of a colour scale that paints ``values`` (stored) of ``column``.

    In the unit shown. The fixed range of the channel when it has one;
    else the bulk of the values (:data:`COLOUR_PERCENTILES`), centred on
    zero for a signed quantity, never narrower than the least span of the
    channel, and rounded to whole steps. ``None`` when no value is finite.
    """
    rule = display_for(column)
    if rule.fixed is not None:
        return rule.fixed
    data = rule.shown(values)
    data = data[np.isfinite(data)]
    if data.size == 0:
        return None
    low, high = (float(v) for v in np.percentile(data, COLOUR_PERCENTILES))
    if rule.symmetric:
        reach = max(abs(low), abs(high), rule.min_span / 2.0)
        reach = _ceil(reach, _step(2.0 * reach))
        return (-reach, reach)
    if high - low < rule.min_span:
        middle = (low + high) / 2.0
        low, high = middle - rule.min_span / 2.0, middle + rule.min_span / 2.0
    step = _step(high - low)
    return (_floor(low, step), _ceil(high, step))


__all__ = [
    "COLOUR_PERCENTILES",
    "FLAG",
    "LINE",
    "ROBUST_PERCENTILES",
    "STEP",
    "Display",
    "axis_range",
    "colour_limits",
    "display_for",
    "family_of",
    "share_key",
]
