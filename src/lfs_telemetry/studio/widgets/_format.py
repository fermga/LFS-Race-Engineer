"""Shared formatting helpers for studio widgets.

Centralises the small ``_fmt*`` functions that used to live (duplicated)
in setup_tab, sectors_tab, stint_tab, race_dashboard_dock and
live_modules. Each helper returns the LFS-style display string used by
the in-game UI (em-dash ``—`` or ``--:--.---`` for "no data", signed
floats for deltas, etc.).

The second half of the module is the vocabulary of the *live* views: the
overlay modules and the race dashboard show the same snapshot, so gear,
position, lap, speed, fuel, times and gaps are formatted here once and
both call the same function. A live value that is not available is
:data:`NO_VALUE` (or the dashed clock for times) in both.

Functions are tiny and side-effect free; importing the module is cheap
and safe for all widget code paths.
"""

from __future__ import annotations

import math
from typing import SupportsFloat, TypeGuard

__all__ = [
    "EMDASH",
    "FUEL_LAPS_CRITICAL",
    "FUEL_LAPS_LOW",
    "FUEL_MARGIN_LOW",
    "FUEL_PCT_CRITICAL",
    "FUEL_PCT_LOW",
    "LEVEL_CRITICAL",
    "LEVEL_LOW",
    "LEVEL_OK",
    "NO_VALUE",
    "format_clock_ms",
    "format_finite",
    "format_fuel_laps",
    "format_fuel_margin",
    "format_fuel_pct",
    "format_gap_meters",
    "format_gap_seconds",
    "format_gear",
    "format_lap_number",
    "format_lap_time_ms",
    "format_lap_time_s",
    "format_position",
    "format_rpm",
    "format_signed_delta_ms",
    "format_signed_delta_s",
    "format_signed_finite",
    "format_speed_kmh",
    "fuel_laps_level",
    "fuel_pct_level",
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
    m, r = divmod(float(s), 60.0)
    return f"{int(m):d}:{r:06.3f}" if m else f"{r:.3f}"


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


def format_signed_delta_ms(ms: int | None, fallback: str = "--.---") -> str:
    """Signed seconds-from-ms delta: ``+0.123`` / ``-1.456``."""
    if ms is None:
        return fallback
    sign = "+" if ms >= 0 else "-"
    abs_ms = abs(int(ms))
    seconds, millis = divmod(abs_ms, 1000)
    return f"{sign}{seconds:01d}.{millis:03d}"


def format_gap_seconds(s: float | None, fallback: str = "--.---") -> str:
    """Right-aligned seconds gap with ``s`` suffix: ``  1.23s``."""
    if s is None:
        return fallback
    return f"{s:5.2f}s"


def format_gap_meters(m: float | None, fallback: str = EMDASH) -> str:
    """Meters below 1 km, km above. ``123.4 m`` / ``1.23 km``."""
    if m is None:
        return fallback
    if abs(m) >= 1000.0:
        return f"{m / 1000.0:.2f} km"
    return f"{m:.1f} m"


# ---------------------------------------------------------------------------
# Live values (overlay modules and race dashboard)
# ---------------------------------------------------------------------------

#: Fuel warnings, shared by the overlay and the dashboard. "Low" is the
#: last lap on which a stop can still be planned; "critical" means the
#: tank does not reach the end of the lap in progress.
FUEL_LAPS_LOW = 2.0
FUEL_LAPS_CRITICAL = 1.0
#: In a race over a number of laps the warning goes by the laps of fuel
#: left over at the flag: "low" below this margin, "critical" below none.
FUEL_MARGIN_LOW = 0.5
#: The same warnings when no consumption is known yet (percent of the tank).
FUEL_PCT_LOW = 15.0
FUEL_PCT_CRITICAL = 5.0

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


def format_speed_kmh(kmh: object, fallback: str = NO_VALUE) -> str:
    """Speed in km/h with one decimal, without the unit: ``142.7``."""
    v = _as_float(kmh)
    if v is None:
        return fallback
    return f"{v:.1f}"


def format_rpm(rpm: object, fallback: str = NO_VALUE) -> str:
    """Engine speed as a whole number of rpm: ``4129``."""
    v = _as_float(rpm)
    if v is None:
        return fallback
    return f"{round(v):d}"


def format_fuel_pct(pct: object, fallback: str = NO_VALUE) -> str:
    """Fuel left as a percentage of the tank: ``47.3%``."""
    v = _as_float(pct)
    if v is None:
        return fallback
    return f"{v:.1f}%"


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
    """Laps of fuel over at the flag, with its sign: ``+0.9``, ``-0.4``."""
    over = _as_float(margin)
    if over is None:
        return fallback
    return f"{over:+.1f}"
