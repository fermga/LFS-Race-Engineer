"""What goes on which axis of a lap plot, written down once.

The stand-alone viewers under ``scripts/`` and ``tools/`` each had their
own idea of which channel is longitudinal and which is lateral, and they
disagreed with each other and with the capture. The functions here turn
an enriched lap table (``LapTelemetry.enriched``) into the arrays those
plots draw, together with a label that says what they are, so a plot
cannot swap two axes without this module (and its tests) changing.

Nothing here imports a plotting library.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .channels import channel_info
from .constants import GRAVITY, SPEED_MS_TO_KMH
from .lap_position import RULER_COLUMN, lap_axis_from_frame
from .protocol.packets import WHEEL_ORDER_CANON

__all__ = [
    "WHEELS",
    "WHEEL_COLORS",
    "Axis",
    "elapsed_s",
    "g_g",
    "label",
    "lap_position",
    "speed_kmh",
    "tyre_grip_use",
    "wheel_label",
]

#: Order in which plots show the wheels (the capture has them RL, RR, FL, FR).
WHEELS: tuple[str, ...] = WHEEL_ORDER_CANON

#: One colour per wheel, the same in every plot. On a white background the
#: four stay apart for colour-blind readers too; a legend names them.
WHEEL_COLORS: dict[str, str] = {
    "FL": "#257de0",  # blue
    "FR": "#f47230",  # orange
    "RL": "#00b894",  # aqua
    "RR": "#f2a600",  # yellow
}

# A wheel that carries less than this cannot be said to use its grip.
_MIN_LOAD_N = 50.0


@dataclass(frozen=True)
class Axis:
    """The values of one plot axis and the text that goes next to it."""

    values: np.ndarray
    label: str


def _numbers(df: pd.DataFrame, column: str) -> np.ndarray:
    return pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)


def _require(df: pd.DataFrame, *columns: str) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise KeyError(
            f"the lap has no {', '.join(missing)}: pass the enriched table "
            "(LapTelemetry.enriched) of a capture with OutSim data"
        )


def label(column: str) -> str:
    """Axis text of a channel, from the channel registry: ``Speed [m/s]``."""
    info = channel_info(column)
    return f"{info.label} [{info.units}]" if info.units else info.label


def wheel_label(suffix: str) -> str:
    """Axis text shared by the four ``wheel_<c>_<suffix>`` channels."""
    info = channel_info(f"wheel_{WHEELS[0]}_{suffix}")
    name = info.label.removesuffix(f" {WHEELS[0]}")
    return f"{name} [{info.units}]" if info.units else name


def elapsed_s(df: pd.DataFrame) -> Axis:
    """Time since the first sample of the table."""
    time_ms = _numbers(df, "time_ms")
    start = time_ms[0] if time_ms.size else 0.0
    return Axis((time_ms - start) / 1000.0, "Time [s]")


def lap_position(df: pd.DataFrame) -> Axis:
    """Where each sample is on the lap, for plots against distance.

    The position on the track ruler, continued past the finish line
    instead of jumping back to zero there; the distance driven for a
    capture without the ruler; the time for one without any distance.
    """
    axis = lap_axis_from_frame(df)
    if not axis.available:
        return elapsed_s(df)
    if axis.source == RULER_COLUMN:
        return Axis(axis.position_m, "Track position [m]")
    return Axis(axis.position_m, "Distance driven [m]")


def speed_kmh(df: pd.DataFrame) -> Axis:
    """Speed of the car over the ground; the speedometer if that is all there is."""
    if "ground_speed_ms" in df.columns and df["ground_speed_ms"].notna().any():
        return Axis(_numbers(df, "ground_speed_ms") * SPEED_MS_TO_KMH, "Ground speed [km/h]")
    _require(df, "speed_ms")
    return Axis(_numbers(df, "speed_ms") * SPEED_MS_TO_KMH, "Speedometer [km/h]")


def g_g(df: pd.DataFrame, g: float = GRAVITY) -> tuple[Axis, Axis]:
    """The two axes of a g-g diagram, in the car frame: (lateral, longitudinal).

    Lateral goes on the horizontal axis, positive to the car's right (a
    right-hand corner); longitudinal on the vertical one, positive
    forwards (braking is at the bottom). The raw ``accel_x`` / ``accel_y``
    are world axes and say neither.
    """
    _require(df, "accel_lat_mps2", "accel_long_mps2")
    return (
        Axis(_numbers(df, "accel_lat_mps2") / g, "Lateral acceleration [g]  (+ = right)"),
        Axis(
            _numbers(df, "accel_long_mps2") / g,
            "Longitudinal acceleration [g]  (+ = forwards, − = braking)",
        ),
    )


def tyre_grip_use(df: pd.DataFrame, wheel: str) -> tuple[Axis, Axis]:
    """The two axes of a wheel's friction circle: (lateral, longitudinal).

    Force across and along the tyre divided by the load it carries. They
    come from the tyre-frame forces of the enrichment: the capture's
    ``x_force_n`` / ``y_force_n`` are in car axes (right / forwards), which
    on a steered wheel are not the tyre's own. Samples where the wheel is
    almost unloaded are NaN.
    """
    lat, long_, load = (
        f"wheel_{wheel}_tyre_lat_force_n",
        f"wheel_{wheel}_tyre_long_force_n",
        f"wheel_{wheel}_vertical_load_n",
    )
    _require(df, lat, long_, load)
    carried = _numbers(df, load)
    carried = np.where(carried >= _MIN_LOAD_N, carried, np.nan)
    return (
        Axis(_numbers(df, lat) / carried, "Lateral force / load  (+ = to the tyre's right)"),
        Axis(
            _numbers(df, long_) / carried, "Longitudinal force / load  (+ = driving, − = braking)"
        ),
    )
