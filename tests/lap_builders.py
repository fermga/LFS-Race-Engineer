"""Synthetic laps on a track ruler, as an LFS capture would contain them.

A car is driven along a ruler of a given length with a speed that depends
on where it is, and sampled at a fixed rate. The table has the columns
the lap analysis reads:

* ``time_ms``: the session clock,
* ``indexed_distance_m``: the track ruler, wrapping to 0 at the finish
  line (what LFS calls ``IndexedDistance``),
* ``current_lap_dist_m``: distance travelled in the lap, which grows a
  little faster than the ruler (the car does not follow the centre line)
  and which LFS leaves at 0 during the first lap of a race,
* ``speed_ms`` and the OutSim velocity (``vel_x`` / ``vel_y``).

Nothing here needs a capture file or an LFS install.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.lap import LapTelemetry
from lfs_telemetry.telemetry.lap_position import lap_axis_from_frame
from lfs_telemetry.telemetry.replay import _SCHEMA_HEADER

#: Ruler length of the made-up track the builders use by default.
LENGTH = 1000.0


def wavy_speed(position_m: float, *, length_m: float = LENGTH, scale: float = 1.0) -> float:
    """A lap with three slow and three fast places, the same every lap."""
    return scale * (30.0 + 14.0 * math.sin(6.0 * math.pi * position_m / length_m))


def drive(
    *,
    start_m: float,
    end_m: float,
    length_m: float = LENGTH,
    speed: Callable[[float], float] | None = None,
    dt_s: float = 0.01,
    t0_ms: int = 5_000,
    travelled: str | None = "reset",
    line_factor: float = 1.01,
    track: str | None = None,
    car: str = "XFG",
    extra: dict[str, object] | None = None,
) -> pd.DataFrame:
    """Samples of a car driven from ``start_m`` to ``end_m`` of the lap axis.

    Positions are those of the continuous lap axis: 0 is a crossing of the
    finish line, negative is before it, ``length_m`` is the next crossing.
    ``speed`` gives the speed at a position (m/s); by default
    :func:`wavy_speed`. ``travelled`` chooses the ``current_lap_dist_m``
    column: ``"reset"`` (restarts at each crossing, ``line_factor`` times
    the ruler distance), ``"zero"`` (all zeros, the first lap of a race)
    or ``None`` (no such column).
    """
    if speed is None:

        def speed(position_m: float) -> float:
            return wavy_speed(position_m, length_m=length_m)

    positions = [float(start_m)]
    speeds = [float(speed(start_m))]
    while positions[-1] < end_m:
        positions.append(positions[-1] + speeds[-1] * dt_s)
        speeds.append(float(speed(positions[-1])))
    pos = np.array(positions)
    vel = np.array(speeds)
    n = pos.size
    data: dict[str, object] = {
        "time_ms": t0_ms + np.round(np.arange(n) * dt_s * 1000.0).astype(np.int64),
        "indexed_distance_m": np.mod(pos, length_m),
        "speed_ms": vel,
        # Driving north: the OutSim velocity is a world-frame vector.
        "vel_x": np.zeros(n),
        "vel_y": vel,
        "vel_z": np.zeros(n),
        "car": np.array([car] * n, dtype=object),
    }
    if travelled == "reset":
        data["current_lap_dist_m"] = np.mod(pos, length_m) * line_factor
    elif travelled == "zero":
        data["current_lap_dist_m"] = np.zeros(n)
    if track is not None:
        data["ctx_track"] = np.array([track] * n, dtype=object)
    data.update(extra or {})
    return pd.DataFrame(data)


def as_lap(frame: pd.DataFrame, *, name: str | None = None) -> LapTelemetry:
    """Wrap a table as a lap (generic car, nothing enriched)."""
    return LapTelemetry(
        raw=frame.reset_index(drop=True),
        car=CarSpec(),
        source_path=Path(name) if name else None,
    )


def row_at(frame: pd.DataFrame, position_m: float) -> int:
    """First row of ``frame`` at or beyond ``position_m``.

    Positions are counted as in :func:`drive`: 0 is the first crossing of
    the finish line in ``frame`` (in a file of several laps the lap axis
    may take a later lap as its origin).
    """
    axis = lap_axis_from_frame(frame)
    position = axis.position_m
    if axis.crossings.size and axis.track_length_m:
        first = int(axis.crossings[0])
        position = position - round(position[first] / axis.track_length_m) * axis.track_length_m
    return int(np.flatnonzero(position >= position_m)[0])


def flying_lap(*, margin_m: float = 30.0, **kwargs) -> pd.DataFrame:
    """One lap with ``margin_m`` of track before the line and after the next."""
    length = float(kwargs.get("length_m", LENGTH))
    return drive(start_m=-margin_m, end_m=length + margin_m, **kwargs)


def write_capture(path: Path, frame: pd.DataFrame, *, meta_line: str | None = None) -> Path:
    """Write ``frame`` as a capture file: schema line, optional meta line, table."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fp:
        fp.write(_SCHEMA_HEADER + "\n")
        if meta_line:
            fp.write(meta_line + "\n")
        frame.to_csv(fp, index=False, lineterminator="\n")
    return path
