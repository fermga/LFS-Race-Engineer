"""The reference line of a track, as the Track map dock draws it.

Reads the points of one line of ``racing_lines/<TRACK>_racing.csv`` (the
centreline or the driven line) and, when asked, one value per point (the
target speed, from which the dock picks the apex markers). The file is
opened by :func:`lfs_telemetry.telemetry.track.loader.read_racing_table`,
like for every other reader of the table; that module also describes it.
No Qt in here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from ...telemetry.track.loader import read_racing_table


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


__all__ = [
    "RacingLine",
    "load_racing_line",
]
