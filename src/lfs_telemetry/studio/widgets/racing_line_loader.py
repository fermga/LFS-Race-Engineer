"""The reference line of a track, as the Track map dock draws it.

Reads the points of one line of ``racing_lines/<TRACK>_racing.csv`` (the
centreline or the driven line) and, when asked, one value per point (the
target speed, say). The file is opened by
:func:`lfs_telemetry.telemetry.track.loader.read_racing_table`, like for
every other reader of the table; that module also describes it. No Qt in
here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from ...telemetry.track.loader import read_racing_table
from ...telemetry.track.pth import TrackProfile
from ...telemetry.track.racing_line import compute_geometric_line
from ...telemetry.track.segments import segment_track


@dataclass
class RacingLine:
    points: list[tuple[float, float]]  # (x_m, y_m), one per row of the file
    # Optional per-row scalar (e.g. target speed) captured when
    # ``value_col`` is requested in :func:`load_racing_line`; empty
    # otherwise. Aligned 1:1 with :attr:`points`.
    values: list[float] = field(default_factory=list)

    @classmethod
    def empty(cls) -> RacingLine:
        return cls(points=[])

    @property
    def is_empty(self) -> bool:
        return not self.points


def _numbers(table: pd.DataFrame, column: str) -> np.ndarray:
    """``column`` as floats; NaN for a cell that is not a number or a missing column."""
    if column not in table.columns:
        return np.full(len(table), np.nan)
    return pd.to_numeric(table[column], errors="coerce").to_numpy(dtype=float)


def load_racing_line(
    path: Path | str,
    *,
    x_col: str = "x_center_m",
    y_col: str = "y_center_m",
    value_col: str | None = None,
) -> RacingLine:
    """Read the points of a line from a racing-line file.

    Returns an empty :class:`RacingLine` if the file is missing or
    cannot be parsed (Studio renders nothing in that case). Rows without
    a position are left out. When ``value_col`` is given, that column is
    captured per row into :attr:`RacingLine.values` (NaN where missing),
    aligned with points.
    """
    p = Path(path)
    if not p.exists():
        return RacingLine.empty()
    wanted = [x_col, y_col] if value_col is None else [x_col, y_col, value_col]
    table = read_racing_table(p, columns=wanted)
    if table is None:
        return RacingLine.empty()
    x = _numbers(table, x_col)
    y = _numbers(table, y_col)
    keep = ~(np.isnan(x) | np.isnan(y))
    if not keep.any():
        return RacingLine.empty()
    values = _numbers(table, value_col)[keep].tolist() if value_col is not None else []
    return RacingLine(
        points=list(zip(x[keep].tolist(), y[keep].tolist(), strict=True)),
        values=values,
    )


def load_theoretical_line(path: Path | str) -> RacingLine:
    """Derive a map polyline from the drivable corridor and curvature alone.

    Track tables can also contain a stored line for one particular car.
    Request only geometry, in driving order, and use the same geometric
    construction as the track tools. Never bridge a missing row or fall
    back to a stored line when the geometry is incomplete.
    """
    columns = (
        "s_m",
        "x_center_m",
        "y_center_m",
        "z_center_m",
        "heading_rad",
        "curvature_1_per_m",
        "radius_m",
        "slope_pct",
        "drive_left_m",
        "drive_right_m",
        "limit_left_m",
        "limit_right_m",
        "lap_length_m",
    )
    if not Path(path).is_file():
        return RacingLine.empty()
    table = read_racing_table(path, columns=columns)
    if table is None or len(table) < 2:
        return RacingLine.empty()
    data = {name: _numbers(table, name) for name in columns}
    if not all(np.isfinite(values).all() for values in data.values()):
        return RacingLine.empty()
    s = data["s_m"]
    lengths = data["lap_length_m"]
    lap_length = float(lengths[0])
    if (
        s[0] != 0
        or np.any(s[1:] <= s[:-1])
        or np.any(lengths != lap_length)
        or lap_length < s[-1]
        or np.any(data["drive_left_m"] >= data["drive_right_m"])
        or np.any(data["radius_m"] <= 0)
    ):
        return RacingLine.empty()
    # The table starts at the finish. Its last station is the end of an
    # open path, or one segment short of a full lap for a closed circuit.
    closed = lap_length > s[-1] + 1e-6
    if closed and len(s) < 3:
        return RacingLine.empty()
    heading = data["heading_rad"]
    # The geometric routine uses horizontal unit normals to the path.
    direction = np.column_stack((np.cos(heading), np.sin(heading), np.zeros_like(heading)))
    profile = TrackProfile(
        name=Path(path).stem.removesuffix("_racing"),
        s=s,
        pos=np.column_stack((data["x_center_m"], data["y_center_m"], data["z_center_m"])),
        direction=direction,
        slope_pct=data["slope_pct"],
        curvature_1_per_m=data["curvature_1_per_m"],
        radius_m=data["radius_m"],
        heading_rad=heading,
        drive_left_m=data["drive_left_m"],
        drive_right_m=data["drive_right_m"],
        limit_left_m=data["limit_left_m"],
        limit_right_m=data["limit_right_m"],
        closed=closed,
        lap_length_m=lap_length,
    )
    xy = compute_geometric_line(profile, segment_track(profile)).line_xy
    if not np.isfinite(xy).all():
        return RacingLine.empty()
    points = list(zip(xy[:, 0].tolist(), xy[:, 1].tolist(), strict=True))
    if closed:
        points.append(points[0])
    return RacingLine(points=points)


__all__ = [
    "RacingLine",
    "load_racing_line",
    "load_theoretical_line",
]
