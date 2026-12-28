"""The racing-line table ``racing_lines/<TRACK>_racing.csv``: written and read here.

The table has one row per node of the main path of a track, in the order
of the :class:`~lfs_telemetry.telemetry.track.pth.TrackProfile` it was
made from: on a closed circuit row 0 is the **finish-line node**, not PTH
node 0, and ``s_m`` is the distance from the line. The column
``pth_node`` holds the raw PTH node id of each row, which is what InSim
reports as ``Node``; ``lap_length_m`` (the same on every row) is the
length of one lap, the closing segment included.

Three things read it, all through :func:`read_racing_table`, the one
place the file is opened:

* :func:`load_track_geometry` / :class:`TrackGeometry` projects any
  (pos_x, pos_y) sample onto the path the nodes draw and interpolates
  the per-node values there. :mod:`lfs_telemetry.telemetry.derived`
  uses it to add slope-corrected longitudinal acceleration,
  yaw-misalignment and per-segment columns to the enriched DataFrame.
* :func:`load_node_distances` builds the table "raw node -> distance from
  the finish line" for the live standings and traffic gaps.
* The maps draw the road between its drive edges
  (:meth:`TrackGeometry.drive_edges`) and the theoretical line inside them
  (:meth:`TrackGeometry.theoretical_line`), never the stored one.

:func:`build_racing_table` is the only writer
(``scripts/racing_line_view.py`` calls it).
"""

from __future__ import annotations

import logging
import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from ...app_paths import (
    candidate_racing_lines_dirs as _candidate_racing_lines_dirs,
)
from ..constants import SPEED_MS_TO_KMH
from .projection import PathProjector

if TYPE_CHECKING:
    from .pth import TrackProfile
    from .racing_line import RacingLine
    from .segments import TrackSegment

_LOG = logging.getLogger(__name__)

#: Columns the geometry lookup needs.
GEOMETRY_COLUMNS: tuple[str, ...] = (
    "x_center_m",
    "y_center_m",
    "s_m",
    "z_center_m",
    "heading_rad",
    "curvature_1_per_m",
    "radius_m",
    "slope_pct",
    "width_m",
    "segment_id",
    "segment_kind",
)
#: Columns the live node table needs on top of ``s_m``.
NODE_TABLE_COLUMNS: tuple[str, ...] = ("pth_node", "lap_length_m")
#: Every column a generated file must have for all readers to work.
REQUIRED_COLUMNS: tuple[str, ...] = GEOMETRY_COLUMNS + NODE_TABLE_COLUMNS
#: Column order of a generated file.
RACING_TABLE_COLUMNS: tuple[str, ...] = (
    "s_m",
    "x_center_m",
    "y_center_m",
    "z_center_m",
    "x_line_m",
    "y_line_m",
    "offset_m",
    "heading_rad",
    "curvature_1_per_m",
    "radius_m",
    "slope_pct",
    "width_m",
    "drive_left_m",
    "drive_right_m",
    "limit_left_m",
    "limit_right_m",
    "segment_id",
    "segment_kind",
    "v_target_ms",
    "v_target_kmh",
    "pth_node",
    "lap_length_m",
)


# ---------------------------------------------------------------------------
# Filesystem discovery
# ---------------------------------------------------------------------------


def candidate_racing_lines_dirs() -> list[Path]:
    """Folders searched for ``<TRACK>_racing.csv``, in order.

    The user's ``racing_lines`` folder in the data folder, then the tables
    shipped with the package (see :mod:`lfs_telemetry.app_paths`).
    """
    return _candidate_racing_lines_dirs()


def find_racing_line_csv(track: str) -> Path | None:
    """Locate ``<dir>/<TRACK>_racing.csv`` under any candidate dir."""
    if not track:
        return None
    name = f"{track.upper()}_racing.csv"
    for base in candidate_racing_lines_dirs():
        candidate = base / name
        if candidate.exists():
            return candidate
    return None


def tabled_tracks(environment: str) -> list[str]:
    """The configurations of *environment* (``BL``) there is a table of, sorted.

    From every candidate folder: an environment is its two letters, and a
    configuration of it those letters and a number, with a letter after it
    or without (``BL1``, ``BL1R``).
    """
    prefix = environment.upper()
    if len(prefix) != 2 or not prefix.isalpha():
        return []
    name = re.compile(rf"{prefix}\d+[A-Z]?_racing\.csv", re.IGNORECASE)
    found: set[str] = set()
    for base in candidate_racing_lines_dirs():
        try:
            entries = [path for path in base.iterdir() if name.fullmatch(path.name)]
        except OSError:
            continue
        found.update(
            path.name.upper().removesuffix("_RACING.CSV") for path in entries if path.is_file()
        )
    return sorted(found)


def read_racing_table(
    path: Path | str, *, columns: Iterable[str] | None = None
) -> pd.DataFrame | None:
    """Read a racing-line file: every reader of the table goes through here.

    ``columns`` limits what is parsed to the columns named that the file
    has (a file may predate some of them: the caller checks which it got).
    Returns ``None``, after a warning, when the file cannot be read.
    """
    p = Path(path)
    try:
        if columns is None:
            return pd.read_csv(p)
        wanted = frozenset(columns)
        return pd.read_csv(p, usecols=lambda c: c in wanted)
    except Exception as exc:
        _LOG.warning("could not read %s: %s", p, exc)
        return None


# ---------------------------------------------------------------------------
# TrackGeometry
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class TrackGeometry:
    """All per-node columns of a racing_lines CSV, ready to be looked up.

    Row ``i`` is one node of the track; on a closed circuit row 0 is the
    finish-line node. :meth:`lookup` projects telemetry positions onto the
    path those nodes draw.
    """

    track: str
    s_m: np.ndarray  # (N,)
    xy: np.ndarray  # (N, 2)
    z_m: np.ndarray
    heading_rad: np.ndarray
    curvature_1_per_m: np.ndarray
    radius_m: np.ndarray
    slope_pct: np.ndarray
    width_m: np.ndarray
    segment_id: np.ndarray  # int64
    segment_kind: np.ndarray  # object (strings)
    _projector: PathProjector
    # The last row joins the first one (the file says so through a
    # ``lap_length_m`` longer than its last ``s_m``).
    closed: bool = False
    # Length of one lap; the last ``s_m`` when the file does not say.
    lap_length_m: float = 0.0
    # Raw PTH node id of each row, ``None`` for files without the column.
    pth_node: np.ndarray | None = None
    # Optional signed offsets from the PTH path, positive to the right.
    # Older tables have only a total width. Keep their lookup unchanged.
    drive_limits_m: np.ndarray | None = None

    @property
    def num_nodes(self) -> int:
        return self.s_m.size

    def drive_edges(self) -> np.ndarray | None:
        """Left and right drive edges per node, in world metres (N, 2, 2).

        The reference path is not a centreline. Use the same signed offsets
        as the racing-line generator, without substituting obstacle limits.
        """
        limits = self.drive_limits_m
        if (
            limits is None
            or limits.shape != (self.num_nodes, 2)
            or not np.isfinite(self.heading_rad).all()
            or not np.isfinite(limits).all()
            or np.any(limits[:, 0] > 0)
            or np.any(limits[:, 1] < 0)
            or np.any(self.width_m <= 0)
            or not np.allclose(limits[:, 1] - limits[:, 0], self.width_m, atol=0.01)
        ):
            return None
        right = np.column_stack((np.sin(self.heading_rad), -np.cos(self.heading_rad)))
        return self.xy[:, None, :] + limits[:, :, None] * right[:, None, :]

    def theoretical_line(self) -> np.ndarray | None:
        """The smoothest line between the drive edges, in world metres (M, 2).

        See :mod:`~lfs_telemetry.telemetry.track.smooth_line`. The line of a
        closed circuit ends where it begins. ``None`` without usable edges:
        the line stored in some tables is the one of a particular car.
        """
        edges = self.drive_edges()
        if edges is None:
            return None
        # scipy.linalg waits for a map that shows the line.
        from .smooth_line import smoothest_line

        line = smoothest_line(edges[:, 0], edges[:, 1], closed=self.closed)
        return np.vstack((line, line[:1])) if self.closed else line

    def lookup(self, pos_x, pos_y) -> dict[str, np.ndarray]:
        """Track values at an array-like of (x, y) samples.

        Each sample is projected onto the path segment nearest to it and
        the per-node values are interpolated between the two nodes of that
        segment, so the channels are continuous along the lap instead of
        stepping once per node.

        Output dict keys:

        * ``track_s_m``, ``track_z_m``, ``track_heading_rad``,
          ``track_curvature_1_per_m``, ``track_slope_pct``,
          ``track_width_m``: interpolated. ``track_s_m`` is the distance
          from row 0 (the finish line of a circuit) and runs up to the lap
          length over the closing segment. ``track_radius_m`` is
          ``1/|curvature|`` of the interpolated curvature, capped at 1e6.
        * ``track_offset_m``: **signed** distance from the sample to the
          path, positive when the sample is to the right of the direction
          of travel (the sign of ``drive_left_m`` / ``drive_right_m``).
        * ``track_node``, ``segment_id``, ``segment_kind``: those of the
          nearest node (a row of the file, not a raw PTH node id).

        Samples whose position is not finite get NaN, ``-1`` for the two
        integer keys and ``""`` for ``segment_kind``; they never make the
        whole lookup fail.
        """
        proj = self._projector.project(pos_x, pos_y)
        ok = proj.valid
        node = proj.node
        safe_node = np.where(ok, node, 0)
        s = proj.along(self.s_m, self._segment_lengths())
        if self.closed and self.lap_length_m > 0.0:
            s = np.where(s >= self.lap_length_m, s - self.lap_length_m, s)
        curvature = proj.lerp(self.curvature_1_per_m)
        abs_k = np.abs(curvature)
        with np.errstate(divide="ignore", invalid="ignore"):
            radius = np.where(abs_k > 1e-6, 1.0 / np.maximum(abs_k, 1e-12), 1e6)
        radius = np.where(ok, radius, np.nan)
        return {
            "track_node": node,
            "track_s_m": s,
            "track_z_m": proj.lerp(self.z_m),
            "track_heading_rad": proj.lerp_angle(self.heading_rad),
            "track_curvature_1_per_m": curvature,
            "track_radius_m": radius,
            "track_slope_pct": proj.lerp(self.slope_pct),
            "track_width_m": proj.lerp(self.width_m),
            "segment_id": np.where(ok, self.segment_id[safe_node], -1).astype(np.int64),
            "segment_kind": np.where(ok, self.segment_kind[safe_node], "").astype(object),
            "track_offset_m": proj.offset_m,
        }

    def _segment_lengths(self) -> np.ndarray:
        """Length of the segment leaving each row (the closing one for the last)."""
        closing = max(self.lap_length_m - float(self.s_m[-1]), 0.0) if self.closed else 0.0
        return np.append(np.diff(self.s_m), closing)


def load_track_geometry(track: str, *, path: Path | str | None = None) -> TrackGeometry | None:
    """Load ``<TRACK>_racing.csv`` and return a :class:`TrackGeometry`.

    Returns ``None`` if no CSV is found, the file is empty or any
    required column is missing (callers treat that as "no geometry
    available — skip track-derived columns").
    """
    if path is None:
        path = find_racing_line_csv(track)
        if path is None:
            return None
    p = Path(path)
    df = read_racing_table(p)
    if df is None:
        return None
    missing = [c for c in GEOMETRY_COLUMNS if c not in df.columns]
    if missing:
        _LOG.info(
            "racing line %s lacks columns %s; regenerate with scripts/racing_line_view.py --all",
            p.name,
            missing,
        )
        return None
    if len(df) < 2:
        return None

    def numbers(column: str) -> np.ndarray:
        # A cell that is not a number (a table edited by hand, a file cut
        # short) is a missing value, not a reason to fail.
        return pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)

    xy = np.column_stack((numbers("x_center_m"), numbers("y_center_m")))
    s_m = numbers("s_m")
    if not np.isfinite(xy).all() or not np.isfinite(s_m).all():
        _LOG.warning("racing line %s has non-finite positions; ignoring it", p.name)
        return None
    # Files written before ``lap_length_m`` existed do not say whether the
    # path is a lap: treat them as open rather than guess.
    lap_length = float(s_m[-1])
    if "lap_length_m" in df.columns:
        declared = float(pd.to_numeric(df["lap_length_m"], errors="coerce").iloc[0])
        if math.isfinite(declared) and declared >= lap_length:
            lap_length = declared
    closed = lap_length > float(s_m[-1]) + 1e-6
    pth_node = None
    if "pth_node" in df.columns:
        raw = pd.to_numeric(df["pth_node"], errors="coerce").to_numpy(dtype=float)
        if np.isfinite(raw).all():
            pth_node = raw.astype(np.int64)
    return TrackGeometry(
        track=(track or p.stem.replace("_racing", "")).upper(),
        s_m=s_m,
        xy=xy,
        z_m=numbers("z_center_m"),
        heading_rad=numbers("heading_rad"),
        curvature_1_per_m=numbers("curvature_1_per_m"),
        radius_m=numbers("radius_m"),
        slope_pct=numbers("slope_pct"),
        width_m=numbers("width_m"),
        # -1 is "no segment", as for a sample that is off the table.
        segment_id=np.nan_to_num(numbers("segment_id"), nan=-1.0).astype(np.int64),
        segment_kind=df["segment_kind"].fillna("").astype(str).to_numpy(),
        _projector=PathProjector(xy, closed=closed),
        closed=closed,
        lap_length_m=lap_length,
        pth_node=pth_node,
        drive_limits_m=(
            np.column_stack((numbers("drive_left_m"), numbers("drive_right_m")))
            if {"drive_left_m", "drive_right_m"}.issubset(df.columns)
            else None
        ),
    )


# Module-level cache so that repeated calls (lap reloads, comparisons) don't
# re-read and re-tree the same file. The stamp (date and size) makes an entry
# stale as soon as the table changes: the lap cache signs what it keeps with
# the same stamp, so a geometry older than its file would pass for the new one.
_CACHE: dict[Path, tuple[tuple[int, int], TrackGeometry | None]] = {}


def cached_track_geometry(track: str) -> TrackGeometry | None:
    """:func:`load_track_geometry` by track code, reusing the result while the file is the same.

    The same object is returned until the table is replaced, so whoever
    keeps something worked out from it can compare identities (see
    :mod:`.table_cache`, which also spares the look at the file).
    """
    if not track:
        return None
    csv = find_racing_line_csv(track)
    if csv is None:
        return None
    try:
        st = csv.stat()
    except OSError:
        return None  # it was there a moment ago
    stamp = (st.st_mtime_ns, st.st_size)
    known = _CACHE.get(csv)
    if known is None or known[0] != stamp:
        try:
            geometry = load_track_geometry(track, path=csv)
        except Exception:
            # Whatever is wrong with the table, a lap must still load: it
            # only goes without its track channels.
            _LOG.exception("racing line %s could not be used", csv.name)
            geometry = None
        known = _CACHE[csv] = stamp, geometry
    return known[1]


# The line of each circuit, with the geometry it was made from: some take a
# good part of a tenth of a second.
_LINES: dict[str, tuple[TrackGeometry, np.ndarray | None]] = {}


def cached_theoretical_line(track: str) -> np.ndarray | None:
    """The theoretical line of a closed circuit, worked out once.

    Read-only, and it ends where it begins. ``None`` for an open area, which
    has no line to follow, and for a track without usable edges.
    """
    geometry = cached_track_geometry(track)
    if geometry is None or not geometry.closed:
        return None
    known = _LINES.get(geometry.track)
    if known is None or known[0] is not geometry:
        line = geometry.theoretical_line()
        if line is not None:
            line.flags.writeable = False
        known = _LINES[geometry.track] = geometry, line
    return known[1]


# ---------------------------------------------------------------------------
# Writing the table
# ---------------------------------------------------------------------------


def build_racing_table(
    profile: TrackProfile,
    segments: list[TrackSegment],
    line: RacingLine,
    v_target_ms: np.ndarray,
) -> pd.DataFrame:
    """The per-node table of a track, ready for ``to_csv(index=False)``.

    Columns are :data:`RACING_TABLE_COLUMNS`. Lateral quantities
    (``offset_m``, ``drive_*``, ``limit_*``) are positive to the right of
    the direction of travel.
    """
    from .segments import segment_labels

    n = int(profile.s.size)
    seg_id, seg_kind = segment_labels(segments, n)
    v = np.asarray(v_target_ms, dtype=float)
    table = pd.DataFrame(
        {
            "s_m": profile.s,
            "x_center_m": profile.pos[:, 0],
            "y_center_m": profile.pos[:, 1],
            "z_center_m": profile.pos[:, 2],
            "x_line_m": line.line_xy[:, 0],
            "y_line_m": line.line_xy[:, 1],
            "offset_m": line.offset_m,
            "heading_rad": profile.heading_rad,
            "curvature_1_per_m": profile.curvature_1_per_m,
            "radius_m": profile.radius_m,
            "slope_pct": profile.slope_pct,
            "width_m": profile.width,
            "drive_left_m": profile.drive_left_m,
            "drive_right_m": profile.drive_right_m,
            "limit_left_m": profile.limit_left_m,
            "limit_right_m": profile.limit_right_m,
            "segment_id": seg_id,
            "segment_kind": seg_kind,
            "v_target_ms": v,
            "v_target_kmh": v * SPEED_MS_TO_KMH,
            "pth_node": np.asarray(profile.node_index, dtype=np.int64),
            "lap_length_m": np.full(n, float(profile.lap_length_m)),
        }
    )
    return table[list(RACING_TABLE_COLUMNS)]


# ---------------------------------------------------------------------------
# Raw node -> distance from the finish line (live standings, traffic gaps)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class NodeDistanceTable:
    """Distance from the finish line of every raw PTH node of one track.

    ``s_m[node]`` is indexed by the raw node id InSim reports
    (``CompCar.Node``, ``IS_RST.Finish``), **not** by the row of the
    racing-line file: the file starts at the finish node. ``NaN`` marks a
    node the file does not have.
    """

    track: str
    s_m: tuple[float, ...]
    lap_length_m: float
    closed: bool

    @property
    def num_nodes(self) -> int:
        return len(self.s_m)

    def distance_m(self, node: int) -> float | None:
        """Distance from the finish line of ``node``, ``None`` when unknown."""
        return node_distance_m(self.s_m, node)


def node_distance_m(node_to_s_m: Sequence[float] | None, node: int) -> float | None:
    """Look ``node`` up in a table indexed by raw PTH node id.

    Returns ``None`` instead of a made-up distance when there is no table,
    when the node is outside it (a car on a path the table does not
    describe) or when the table has a hole there.
    """
    if not node_to_s_m:
        return None
    try:
        i = int(node)
    except (TypeError, ValueError):
        return None
    if not 0 <= i < len(node_to_s_m):
        return None
    s = float(node_to_s_m[i])
    return s if math.isfinite(s) else None


def load_node_distances(track: str, *, path: Path | str | None = None) -> NodeDistanceTable | None:
    """Build the :class:`NodeDistanceTable` of ``track`` from its racing-line file.

    Returns ``None`` when there is no file, or when the file predates the
    ``pth_node`` / ``lap_length_m`` columns: its rows start at the finish
    node, so without the node ids they cannot be matched to InSim nodes
    (callers then fall back to straight-line gaps).
    """
    if path is None:
        path = find_racing_line_csv(track)
        if path is None:
            return None
    p = Path(path)
    wanted = ("s_m", *NODE_TABLE_COLUMNS)
    df = read_racing_table(p, columns=wanted)
    if df is None:
        return None
    missing = [c for c in wanted if c not in df.columns]
    if missing:
        _LOG.info(
            "racing line %s lacks columns %s; regenerate with scripts/racing_line_view.py --all",
            p.name,
            missing,
        )
        return None
    try:
        s = df["s_m"].to_numpy(dtype=float)
        nodes = df["pth_node"].to_numpy(dtype=np.int64)
        lap_length = float(df["lap_length_m"].iloc[0]) if len(df) else float("nan")
    except (TypeError, ValueError) as exc:
        _LOG.warning("racing line %s has unusable node columns: %s", p.name, exc)
        return None
    if (
        nodes.size < 2
        or nodes.min() < 0
        or np.unique(nodes).size != nodes.size
        or not np.isfinite(s).all()
        or not math.isfinite(lap_length)
        or lap_length <= 0.0
    ):
        _LOG.warning("racing line %s has inconsistent node columns; ignoring it", p.name)
        return None
    by_node = np.full(int(nodes.max()) + 1, np.nan)
    by_node[nodes] = s
    return NodeDistanceTable(
        track=(track or p.stem.replace("_racing", "")).upper(),
        s_m=tuple(float(v) for v in by_node),
        lap_length_m=lap_length,
        closed=bool(lap_length > float(s.max()) + 1e-6),
    )


__all__ = [
    "GEOMETRY_COLUMNS",
    "NODE_TABLE_COLUMNS",
    "RACING_TABLE_COLUMNS",
    "REQUIRED_COLUMNS",
    "NodeDistanceTable",
    "TrackGeometry",
    "build_racing_table",
    "cached_theoretical_line",
    "cached_track_geometry",
    "candidate_racing_lines_dirs",
    "find_racing_line_csv",
    "load_node_distances",
    "load_track_geometry",
    "node_distance_m",
    "read_racing_table",
    "tabled_tracks",
]
