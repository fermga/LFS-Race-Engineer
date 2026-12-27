"""Physical constants shared across the telemetry pipeline.

Centralising these avoids subtle drift (e.g. ``9.81`` vs the NIST
standard ``9.80665``) that would otherwise creep in across calibrate,
observables, derived metrics, racing-line and Studio renderers.
"""

from __future__ import annotations

# Standard gravity (NIST, exact). All g-force, weight transfer, and
# tyre-load computations should multiply / divide by this single value.
GRAVITY: float = 9.80665

# LFS fixed point. Every position LFS sends or stores (InSim, OutSim,
# replays, PTH paths, SMX meshes, PIN bounds, CAR_info.bin) is an integer of
# 1/65536 m, and the angles of IS_MCI are 1/65536 of a turn. This is the one
# definition of that scale.
FIXED_POINT_SCALE: float = 65536.0

# Wheel order used by every per-wheel LFS data structure.
#
# LFS wire format orders wheels as (RL, RR, FL, FR). UI / engineering code
# expects the "front-to-back" canonical order (FL, FR, RL, RR). Always remap
# between the two using these names: never assume one matches the other.
WHEEL_ORDER_WIRE: tuple[str, ...] = ("RL", "RR", "FL", "FR")
WHEEL_ORDER_CANON: tuple[str, ...] = ("FL", "FR", "RL", "RR")
# The order of the capture's columns and of every packet: the wire order.
WHEEL_ORDER: tuple[str, ...] = WHEEL_ORDER_WIRE
# One colour per wheel on a dark ground: the charts of Studio and the pictures
# of the tyres that the overlay and the engineer's page draw. (A plot on white
# has its own: ``plot_axes.WHEEL_COLORS``.)
WHEEL_DARK_COLORS: dict[str, str] = {
    "FL": "#4ea3ff",  # blue
    "FR": "#ffa040",  # orange
    "RL": "#7ed957",  # green
    "RR": "#ff5d6c",  # red
}

# Default LFS networking ports. Canonical defaults documented in
# ``docs/InSim.txt`` and the LFS ``cfg.txt`` template:
#   * InSim   = 29999 (TCP, runtime-enabled via ``/insim 29999``)
#   * OutSim  = 30000 (UDP, configured in ``cfg.txt`` ``OutSim Port``)
#   * OutGauge = 30001 (UDP, configured in ``cfg.txt`` ``OutGauge Port``)
# All CLI / GUI / library defaults import these so there is exactly one
# source of truth.
INSIM_DEFAULT_PORT: int = 29999
OUTSIM_DEFAULT_PORT: int = 30000
OUTGAUGE_DEFAULT_PORT: int = 30001

# ---------------------------------------------------------------------------
# Unit conversions.
# Use these instead of inlining magic factors (``* 3.6``).
# ---------------------------------------------------------------------------
SPEED_MS_TO_KMH: float = 3.6


def timed_ms(value: int | None) -> int | None:
    """Return a usable InSim lap or split time in milliseconds.

    LFS sends exactly one hour for untimed out-laps and splits. Apply this
    only to LTime and STime. ETime is the session clock and may reach an hour.
    """
    return value if value is not None and value > 0 and value != 3_600_000 else None


__all__ = [
    "FIXED_POINT_SCALE",
    "GRAVITY",
    "INSIM_DEFAULT_PORT",
    "OUTGAUGE_DEFAULT_PORT",
    "OUTSIM_DEFAULT_PORT",
    "SPEED_MS_TO_KMH",
    "WHEEL_ORDER",
    "WHEEL_ORDER_CANON",
    "WHEEL_ORDER_WIRE",
    "timed_ms",
]
