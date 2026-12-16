"""Tiny helper to read ``racing_lines/<TRACK>_racing.csv`` files.

Parses a track's reference line into a :class:`RacingLine` (points +
bounding box, optional arclength and an optional per-row scalar such as
target speed). Used by the Track map dock to draw the ideal line and
apex markers. Pure logic (CSV parsing + bbox), no Qt dependency.

The rows of the file follow the lap from the finish line, so a row index
is *not* an LFS path node: the file's ``pth_node`` column gives the raw
node id of each row, and ``lap_length_m`` the length of the lap (see
:mod:`lfs_telemetry.telemetry.track.loader`).
"""

from __future__ import annotations

import csv
import logging
import math
from dataclasses import dataclass, field
from pathlib import Path

from ...telemetry.track.loader import node_distance_m

_LOG = logging.getLogger(__name__)


@dataclass
class RacingLine:
    points: list[tuple[float, float]]  # (x_m, y_m), one per CSV row
    bbox: tuple[float, float, float, float]  # (xmin, ymin, xmax, ymax)
    # Distance from the first row in metres, one per CSV row. Empty list
    # when not available.
    s_m: list[float] = field(default_factory=list)
    # Length of one lap: the file's ``lap_length_m`` (which includes the
    # closing segment of a circuit) or, for files without that column,
    # the distance of the last row.
    total_length_m: float = 0.0
    # Optional per-row scalar (e.g. target speed) captured when
    # ``value_col`` is requested in :func:`load_racing_line`; empty
    # otherwise. Aligned 1:1 with :attr:`points`.
    values: list[float] = field(default_factory=list)
    # Distance from the finish line indexed by raw LFS path node
    # (``CompCar.node``); NaN where the file has no such node. Empty
    # when the file has no ``pth_node`` column.
    node_to_s_m: list[float] = field(default_factory=list)

    @classmethod
    def empty(cls) -> RacingLine:
        return cls(points=[], bbox=(0.0, 0.0, 0.0, 0.0))

    @property
    def is_empty(self) -> bool:
        return not self.points

    def arclength_gap_m(self, view_node: int, other_node: int) -> float | None:
        """On-track distance from ``view_node`` to ``other_node`` (forward).

        Both are raw LFS path nodes (``CompCar.node``). Returns ``None``
        if the file carries no node ids or either node is not in it. The
        result is in the ``[0, total_length_m)`` range and wraps around
        the start/finish line so a car one node behind the view appears
        almost a full lap ahead (which is exactly what you want when
        you are about to lap them or be lapped).
        """
        if self.total_length_m <= 0.0:
            return None
        s_view = node_distance_m(self.node_to_s_m, view_node)
        s_other = node_distance_m(self.node_to_s_m, other_node)
        if s_view is None or s_other is None:
            return None
        gap = s_other - s_view
        if gap < 0.0:
            gap += self.total_length_m
        return gap


def _float(row: dict[str, str], col: str) -> float:
    try:
        return float(row[col])
    except (KeyError, TypeError, ValueError):
        return math.nan


def load_racing_line(
    path: Path | str,
    *,
    x_col: str = "x_center_m",
    y_col: str = "y_center_m",
    s_col: str = "s_m",
    value_col: str | None = None,
) -> RacingLine:
    """Read a racing-line CSV and return its points + bbox.

    Returns an empty :class:`RacingLine` if the file is missing or
    cannot be parsed (Studio renders nothing in that case). When
    ``value_col`` is given, that column is captured per row into
    :attr:`RacingLine.values` (NaN where missing), aligned with points.
    """
    p = Path(path)
    if not p.exists():
        return RacingLine.empty()
    pts: list[tuple[float, float]] = []
    s_vals: list[float] = []
    vals: list[float] = []
    nodes: list[float] = []
    lap_length = math.nan
    try:
        with p.open("r", newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                x = _float(row, x_col)
                y = _float(row, y_col)
                if math.isnan(x) or math.isnan(y):
                    continue
                pts.append((x, y))
                # ``s_m`` is optional; if missing we'll synthesise it
                # below from euclidean segment lengths.
                s_vals.append(_float(row, s_col))
                nodes.append(_float(row, "pth_node"))
                if math.isnan(lap_length):
                    lap_length = _float(row, "lap_length_m")
                if value_col is not None:
                    vals.append(_float(row, value_col))
    except OSError:
        return RacingLine.empty()
    if not pts:
        return RacingLine.empty()
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    # Build a usable arclength table. Prefer the CSV's ``s_m`` column
    # when present (already accounts for elevation), otherwise fall
    # back to 2D euclidean segment lengths.
    if any(math.isnan(v) for v in s_vals):
        s_vals = [0.0]
        for i in range(1, len(pts)):
            dx = pts[i][0] - pts[i - 1][0]
            dy = pts[i][1] - pts[i - 1][1]
            s_vals.append(s_vals[-1] + math.hypot(dx, dy))
    # The lap length is a fact of the track (a circuit closes, an
    # autocross path does not): take it from the file, never guess it
    # from the gap between the last row and the first.
    total = lap_length if math.isfinite(lap_length) and lap_length > 0.0 else s_vals[-1]
    # Raw node -> distance from the finish line.
    node_to_s: list[float] = []
    if nodes and all(math.isfinite(v) and v >= 0 and v == int(v) for v in nodes):
        node_to_s = [math.nan] * (int(max(nodes)) + 1)
        for node, s in zip(nodes, s_vals, strict=True):
            node_to_s[int(node)] = s
    return RacingLine(
        points=pts,
        bbox=(min(xs), min(ys), max(xs), max(ys)),
        s_m=s_vals,
        total_length_m=total,
        values=vals,
        node_to_s_m=node_to_s,
    )


def find_racing_line_for_track(racing_lines_dir: Path | str, track: str | None) -> RacingLine:
    """Locate ``<racing_lines_dir>/<TRACK>_racing.csv`` and load it."""
    if not track:
        return RacingLine.empty()
    base = Path(racing_lines_dir)
    candidate = base / f"{track}_racing.csv"
    if not candidate.exists():
        _LOG.debug(
            "racing line missing for track %s (looked at %s); no reference centreline available",
            track,
            candidate,
        )
    return load_racing_line(candidate)


__all__ = [
    "RacingLine",
    "find_racing_line_for_track",
    "load_racing_line",
]
