"""Shared formatting helpers for studio widgets.

These helpers format values for the sectors and stint tabs, the race
dashboard and the live modules. Each returns the display string used by
the in-game UI (em-dash ``—`` or ``--:--.---`` for "no data", signed
floats for deltas, etc.).

The second half of the module is the vocabulary of the *live* views: the
overlay modules and the race dashboard show the same snapshot, so every
quantity has one function here and both call it. What they agree on:

* speed in km/h without decimals; a difference of speed with its sign;
* the delta to the best lap in seconds with three decimals and always a
  sign, ``+0.024`` or ``−0.024`` (a real minus sign, as wide as the plus,
  so the digits do not move when the sign changes);
* a gap to another car with one decimal under ten seconds and none from
  there on; in metres without decimals;
* fuel as a percentage without decimals from 10 % up and with one below;
  laps of fuel with one decimal;
* a pedal in whole per cent of its travel; the angle of the front wheels in
  degrees with one decimal and no sign, for an arrow says to which side;
* engine speed in whole hundreds of rpm; acceleration in g, one decimal.

The functions give the number without its unit: a view writes the unit
small beside it (:func:`with_unit` for a line of text). A live value
that is not available is :data:`NO_VALUE` (or the dashed clock for lap
times) everywhere.

Functions are tiny and side-effect free; importing the module is cheap
and safe for all widget code paths.
"""

from __future__ import annotations

import math
from typing import SupportsFloat, TypeGuard

from ...signs import (
    FUEL_LAPS_CRITICAL,
    FUEL_LAPS_LOW,
    FUEL_MARGIN_LOW,
    FUEL_PCT_CRITICAL,
    FUEL_PCT_LOW,
)

__all__ = [
    "DELTA_DECIMALS",
    "EMDASH",
    "FUEL_LAPS_CRITICAL",
    "FUEL_LAPS_LOW",
    "FUEL_MARGIN_LOW",
    "FUEL_PCT_CRITICAL",
    "FUEL_PCT_LOW",
    "LEVEL_CRITICAL",
    "LEVEL_LOW",
    "LEVEL_OK",
    "MINUS",
    "NO_VALUE",
    "delta_gain",
    "format_clock_ms",
    "format_delta_ms",
    "format_finite",
    "format_fuel_laps",
    "format_fuel_margin",
    "format_fuel_pct",
    "format_g",
    "format_gap_meters",
    "format_gap_seconds",
    "format_gear",
    "format_lap_number",
    "format_lap_tenths",
    "format_lap_time_ms",
    "format_lap_time_s",
    "format_pedal",
    "format_position",
    "format_rpm",
    "format_signed_delta_s",
    "format_signed_finite",
    "format_speed_delta_kmh",
    "format_speed_kmh",
    "format_steer",
    "format_trend",
    "fuel_laps_level",
    "fuel_pct_level",
    "with_unit",
]


EMDASH = "—"

#: What the overlay and the dashboard show for a live value that is not
#: available (no capture, no InSim, or data that stopped arriving).
NO_VALUE = "--"


def _is_finite(v: float | int | None) -> TypeGuard[float | int]:
    if v is None:
        return False
    try:
        return math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def format_finite(
    v: float | None,
    digits: int = 2,
    suffix: str = "",
    fallback: str = EMDASH,
) -> str:
    """Plain non-signed float with N decimals; ``fallback`` if not finite."""
    if not _is_finite(v):
        return fallback
    return f"{float(v):.{digits}f}{suffix}"


def format_signed_finite(
    v: float | None,
    digits: int = 1,
    suffix: str = "",
    fallback: str = EMDASH,
) -> str:
    """LFS-style signed value (e.g. camber/toe): ``+1.5°`` / ``-2.3°``."""
    if not _is_finite(v):
        return fallback
    return f"{float(v):+.{digits}f}{suffix}"


def format_lap_time_s(s: float | None, fallback: str = EMDASH) -> str:
    """``M:SS.mmm`` from seconds, ``SS.mmm`` for sub-minute laps."""
    if not _is_finite(s):
        return fallback
    # To the thousandth first, then the minutes: taken out before rounding,
    # 119.9996 s read 1:60.000 (a sum of sectors is not whole milliseconds).
    m, ms = divmod(round(abs(float(s)) * 1000.0), 60_000)
    sign = "-" if float(s) < 0 else ""
    return f"{sign}{m:d}:{ms / 1000.0:06.3f}" if m else f"{sign}{ms / 1000.0:.3f}"


def format_lap_time_ms(ms: int | None, fallback: str = EMDASH) -> str:
    """Same as :func:`format_lap_time_s` but the input is milliseconds."""
    if ms is None or ms <= 0:
        return fallback
    return format_lap_time_s(float(ms) / 1000.0, fallback=fallback)


def format_clock_ms(ms: int | None) -> str:
    """Always-padded ``M:SS.mmm`` clock; ``--:--.---`` when missing."""
    if ms is None or ms < 0:
        return "--:--.---"
    minutes, rem = divmod(int(ms), 60_000)
    seconds, millis = divmod(rem, 1000)
    return f"{minutes:01d}:{seconds:02d}.{millis:03d}"


def format_signed_delta_s(s: float | None, fallback: str = EMDASH) -> str:
    """Signed seconds delta, 3-decimal: ``+0.123`` / ``-1.456``."""
    if not _is_finite(s):
        return fallback
    return f"{float(s):+.3f}"


# ---------------------------------------------------------------------------
# Live values (overlay modules and race dashboard)
# ---------------------------------------------------------------------------

LEVEL_OK = "ok"
LEVEL_LOW = "low"
LEVEL_CRITICAL = "critical"


def _as_float(v: object) -> float | None:
    """*v* as a finite float; ``None`` for anything else (text, bool, NaN)."""
    if isinstance(v, bool) or not isinstance(v, SupportsFloat):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return f if math.isfinite(f) else None


def _as_int(v: object) -> int | None:
    """*v* as an integer (truncated), or ``None`` when it is not a number."""
    f = _as_float(v)
    return None if f is None else int(f)


def format_gear(raw_gear: object, fallback: str = NO_VALUE) -> str:
    """Gear label from the raw LFS gear byte: ``R``, ``N``, ``1``, ``2``...

    OutGauge and OutSim send the gear as *0 = reverse, 1 = neutral,
    2 = first gear* (InSim.txt, ``OutGaugePack.Gear``), and that is what
    the live snapshot publishes in ``view_gear``.
    """
    gear = _as_int(raw_gear)
    if gear is None or gear < 0:
        return fallback
    if gear == 0:
        return "R"
    if gear == 1:
        return "N"
    return str(gear - 1)


def format_position(
    position: object,
    total: object = None,
    *,
    prefix: str = "P",
    fallback: str = NO_VALUE,
) -> str:
    """Race position: ``P3`` or, with the number of cars, ``P3/12``.

    LFS reports position 0 while it is not known (before the first
    timing line, or for a car that is not classified): that is *fallback*,
    never ``P0``.
    """
    pos = _as_int(position)
    if pos is None or pos <= 0:
        return fallback
    n = _as_int(total)
    if n is not None and n > 0:
        return f"{prefix}{pos}/{n}"
    return f"{prefix}{pos}"


def format_lap_number(lap: object, fallback: str = NO_VALUE) -> str:
    """Number of the lap a car is on (``CompCar.Lap``); 0 or less is unknown."""
    n = _as_int(lap)
    if n is None or n <= 0:
        return fallback
    return str(n)


#: The minus sign of a live value: U+2212, as wide as "+" in the fonts of
#: the overlay (the hyphen is narrower, and the digits would jump).
MINUS = "\u2212"


def _signed(value: float, digits: int) -> str:
    """*value* with *digits* decimals and always a sign; zero is ``+0``."""
    text = f"{value:+.{digits}f}"
    if not text.startswith("-"):
        return text
    if float(text) == 0.0:  # -0.004 rounds to no difference at all
        return "+" + text[1:]
    return MINUS + text[1:]


def with_unit(text: str, unit: str) -> str:
    """*text* followed by its unit, for a line of text: ``183 km/h``, ``31%``.

    A value that is not available stays the bare :data:`NO_VALUE`.
    """
    if text == NO_VALUE or not unit:
        return text
    return f"{text}{unit}" if unit == "%" else f"{text} {unit}"


def format_speed_kmh(kmh: object, fallback: str = NO_VALUE) -> str:
    """Speed in whole km/h, without the unit: ``143``."""
    v = _as_float(kmh)
    if v is None:
        return fallback
    return f"{round(v):d}"


def format_speed_delta_kmh(kmh: object, digits: int = 0, fallback: str = NO_VALUE) -> str:
    """A difference of speed in km/h with its sign: ``+3``, ``−7``.

    Whole km/h against the best lap; the pit limiter asks for one decimal,
    because LFS counts a kilometre per hour over the limit.
    """
    v = _as_float(kmh)
    if v is None:
        return fallback
    return _signed(v, digits)


#: The live feed measures the difference in milliseconds. Rounding to
#: tenths can hide the entire gap between two closely matched laps.
DELTA_DECIMALS = 3


def format_delta_ms(ms: object, fallback: str = NO_VALUE) -> str:
    """Signed seconds against the best lap, retaining the millisecond part."""
    v = _as_float(ms)
    if v is None:
        return fallback
    return _signed(v / 1000.0, DELTA_DECIMALS)


def delta_gain(ms: object) -> bool | None:
    """Is a delta to the best lap a gain (negative: ahead of it)?

    ``None`` without a delta, and for one that is shown as ``+0.000``: the
    colour of a delta goes by the number that is read, in every view.
    """
    v = _as_float(ms)
    if v is None or round(v / 1000.0, DELTA_DECIMALS) == 0.0:
        return None
    return v < 0.0


def format_gap_seconds(s: object, fallback: str = NO_VALUE) -> str:
    """Gap to another car in seconds, without the unit: ``0.4``, ``6.5``, ``62``."""
    v = _as_float(s)
    if v is None:
        return fallback
    return f"{v:.1f}" if abs(v) < 9.95 else f"{round(v):d}"


def format_gap_meters(m: object, fallback: str = NO_VALUE) -> str:
    """Gap to another car as a distance, with its unit: ``11 m``, ``2.9 km``."""
    v = _as_float(m)
    if v is None:
        return fallback
    if abs(v) >= 999.5:
        return f"{v / 1000.0:.1f} km"
    return f"{round(v):d} m"


def format_lap_tenths(ms: int) -> str:
    """A lap time to the nearest tenth, to compare it with others: ``1:42.8``."""
    minutes, tenths = divmod((ms + 50) // 100, 600)
    return f"{minutes}:{tenths // 10:02d}.{tenths % 10}"


def format_trend(s: object, fallback: str = EMDASH) -> str:
    """Seconds that a lap takes over the one before, without the unit: ``+0.2``."""
    v = _as_float(s)
    return fallback if v is None else _signed(v, 1)


def format_rpm(rpm: object, fallback: str = NO_VALUE) -> str:
    """Engine speed in whole hundreds of rpm: ``4100``."""
    v = _as_float(rpm)
    if v is None:
        return fallback
    return f"{round(v / 100.0) * 100:d}"


def format_g(g: object, fallback: str = NO_VALUE) -> str:
    """An acceleration in g, without the unit: ``0.9``."""
    v = _as_float(g)
    if v is None:
        return fallback
    return f"{v:.1f}"


def format_pedal(travel: object, fallback: str = NO_VALUE) -> str:
    """How far a pedal is down, from 0 to 1, in per cent without the sign: ``82``."""
    v = _as_float(travel)
    if v is None or not 0.0 <= v <= 1.0:
        return fallback
    return f"{round(v * 100.0):d}"


def format_steer(deg: object, fallback: str = NO_VALUE) -> str:
    """The angle of the front wheels to either side, without its degree sign: ``6.4``."""
    v = _as_float(deg)
    if v is None or abs(v) > 180.0:
        return fallback
    return f"{abs(v):.1f}"


def format_fuel_pct(pct: object, fallback: str = NO_VALUE) -> str:
    """Fuel left as a percentage of the tank, without the sign: ``47``, ``3.6``.

    Whole per cent while there is plenty; below 10 % each tenth is a
    good part of a lap, and it is shown.
    """
    v = _as_float(pct)
    if v is None:
        return fallback
    return f"{round(v):d}" if v >= 9.95 else f"{v:.1f}"


def format_fuel_laps(laps: object, fallback: str = NO_VALUE) -> str:
    """Laps of fuel left: ``38.3``."""
    v = _as_float(laps)
    if v is None:
        return fallback
    return f"{v:.1f}"


def _level(value: object, low: float, critical: float) -> str | None:
    v = _as_float(value)
    if v is None:
        return None
    if v < critical:
        return LEVEL_CRITICAL
    if v < low:
        return LEVEL_LOW
    return LEVEL_OK


def fuel_pct_level(pct: object) -> str | None:
    """:data:`LEVEL_OK` / :data:`LEVEL_LOW` / :data:`LEVEL_CRITICAL` for a tank percentage."""
    return _level(pct, FUEL_PCT_LOW, FUEL_PCT_CRITICAL)


def fuel_laps_level(laps: object, margin: object = None) -> str | None:
    """The same three levels for the laps of fuel left.

    With ``margin`` (laps of fuel over at the end of the race, negative when
    short) the level goes by it: a tank that reaches the flag is no cause
    for alarm, however few laps it holds, and one that does not is, however
    many.
    """
    over = _as_float(margin)
    if over is None or _as_float(laps) is None:
        return _level(laps, FUEL_LAPS_LOW, FUEL_LAPS_CRITICAL)
    if over < 0.0:
        return LEVEL_CRITICAL
    return LEVEL_LOW if over < FUEL_MARGIN_LOW else LEVEL_OK


def format_fuel_margin(margin: object, fallback: str = "") -> str:
    """Laps of fuel over at the flag, with its sign: ``+0.9``, ``−0.4``."""
    over = _as_float(margin)
    if over is None:
        return fallback
    # A small deficit must never become a positive zero beside a red warning.
    return _signed(over, 2 if 0 < abs(over) < 0.1 else 1)
