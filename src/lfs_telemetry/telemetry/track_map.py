"""Track map: canonical X/Y geometry derived from one or more laps.

Used by MoTeC-style apps to draw the track outline, paint a coloured
racing-line plot (one colour per channel value), and place sector
markers on the plan view. The geometry is built from the OutSim
``pos_x`` / ``pos_y`` channels, resampled along the lap so that two laps
captured with different sample counts share a common axis.

"Along the lap" means the continuous lap position of
:mod:`lfs_telemetry.telemetry.lap_position`: the track ruler, 0 at the
finish line, negative for a file that starts before the line (the run
from the grid) and above the track length after the next crossing.
:class:`LapTrace` holds that position, the elapsed time and the world
position of every sample of one lap; it is what the Studio map and
elevation docks draw and place their cursors with.

Only :mod:`numpy` and :mod:`pandas` are imported.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path as _FsPath

import numpy as np
import pandas as pd

from .lap import LapTelemetry
from .lap_position import LapAxis, lap_axis_from_frame

PthLike = str | _FsPath

#: The two kinds of cursor axis the Studio charts use.
AXIS_DISTANCE = "distance"
AXIS_TIME = "time"


def _lap_axis(lap: LapTelemetry) -> LapAxis:
    """The continuous lap position of ``lap``.

    The one place the map and elevation code takes it from.
    ``LapTelemetry`` is to get a cached accessor for this same axis: when
    it has one, return it here and nothing else changes.
    """
    return lap_axis_from_frame(lap.raw)


def _column(df: pd.DataFrame, name: str, rows: np.ndarray) -> np.ndarray:
    """Column ``name`` at ``rows`` as floats; NaN when the file lacks it."""
    if name not in df.columns:
        return np.full(rows.size, np.nan)
    values = pd.to_numeric(df[name], errors="coerce").to_numpy(dtype=float)
    return values[rows]


def _interp(x: float, xp: np.ndarray, fp: np.ndarray) -> float:
    """``np.interp`` clamped to the ends; NaN when there is nothing to read."""
    if xp.size == 0:
        return float("nan")
    return float(np.interp(x, xp, fp))


@dataclass(slots=True)
class LapTrace:
    """Where the car was at every sample of one lap.

    Build it with :func:`lap_trace`. The arrays are aligned and ordered by
    time; ``time_s`` is strictly increasing.

    Two axes say "where in the lap" and both are the axes of the Studio
    charts, so a cursor value read on a chart means the same sample here:

    * ``"time"``: :attr:`time_s`, seconds since the first sample of the
      file;
    * ``"distance"``: :attr:`position_m`, the continuous lap position (see
      the module docstring). A file without any position (a basic OutSim
      capture) has NaN here and can only be followed by time.
    """

    index: np.ndarray  # row of ``lap.raw`` of every sample kept
    time_s: np.ndarray
    position_m: np.ndarray  # NaN where the file has no position
    x_m: np.ndarray  # world position; NaN where missing
    y_m: np.ndarray
    z_m: np.ndarray
    track_length_m: float | None = None
    # Lookup tables derived from the arrays above (see ``__post_init__``).
    _pos_t: np.ndarray = field(init=False, repr=False)
    _pos_p: np.ndarray = field(init=False, repr=False)
    _reach_p: np.ndarray = field(init=False, repr=False)
    _reach_t: np.ndarray = field(init=False, repr=False)
    _xy_t: np.ndarray = field(init=False, repr=False)
    _xy_x: np.ndarray = field(init=False, repr=False)
    _xy_y: np.ndarray = field(init=False, repr=False)
    _z_t: np.ndarray = field(init=False, repr=False)
    _z_z: np.ndarray = field(init=False, repr=False)

    def __post_init__(self) -> None:
        t = self.time_s
        has_pos = np.isfinite(self.position_m)
        self._pos_t = t[has_pos]
        self._pos_p = self.position_m[has_pos]
        # First time each position is reached: the car may stand still or
        # roll back, and a position must map to one moment.
        if self._pos_p.size:
            furthest = np.maximum.accumulate(self._pos_p)
            new_ground = np.concatenate(([True], furthest[1:] > furthest[:-1]))
            self._reach_p = furthest[new_ground]
            self._reach_t = self._pos_t[new_ground]
        else:
            self._reach_p = np.empty(0)
            self._reach_t = np.empty(0)
        has_xy = np.isfinite(self.x_m) & np.isfinite(self.y_m)
        self._xy_t = t[has_xy]
        self._xy_x = self.x_m[has_xy]
        self._xy_y = self.y_m[has_xy]
        has_z = np.isfinite(self.z_m)
        self._z_t = t[has_z]
        self._z_z = self.z_m[has_z]

    # ----- what the lap offers ----------------------------------------

    @property
    def n_samples(self) -> int:
        return int(self.time_s.size)

    @property
    def duration_s(self) -> float:
        """Time from the first to the last sample (0 when there are fewer than two)."""
        return float(self.time_s[-1] - self.time_s[0]) if self.time_s.size >= 2 else 0.0

    @property
    def has_position(self) -> bool:
        """The file says where on the lap the car was (at least two places)."""
        return self._reach_p.size >= 2

    @property
    def has_xy(self) -> bool:
        return self._xy_t.size >= 2

    @property
    def has_z(self) -> bool:
        return self._z_t.size >= 2

    @property
    def position_range(self) -> tuple[float, float] | None:
        """Lowest and highest lap position, or ``None`` without positions."""
        if self._pos_p.size == 0:
            return None
        return float(self._pos_p.min()), float(self._pos_p.max())

    def supports(self, axis_kind: str) -> bool:
        """Can a cursor on the ``axis_kind`` axis be followed on this lap?"""
        if axis_kind == AXIS_DISTANCE:
            return self.has_position
        return self.time_s.size >= 2

    # ----- from one axis to the other -----------------------------------

    def time_at_position(self, position_m: float) -> float:
        """Elapsed time when the car first reached ``position_m``.

        Clamped to the lap: a position before its start gives the first
        sample, one after its end the last. NaN without positions.
        """
        return _interp(position_m, self._reach_p, self._reach_t)

    def position_at_time(self, time_s: float) -> float:
        """Lap position at elapsed time ``time_s`` (clamped; NaN without positions)."""
        return _interp(time_s, self._pos_t, self._pos_p)

    def time_at(self, axis_kind: str, value: float) -> float:
        """Elapsed time of the sample a cursor at ``value`` points at.

        ``value`` is in the units of ``axis_kind``: metres of lap position
        for ``"distance"``, seconds for ``"time"``. NaN when the lap
        cannot be followed on that axis.
        """
        if not np.isfinite(value) or self.time_s.size == 0:
            return float("nan")
        if axis_kind == AXIS_DISTANCE:
            return self.time_at_position(float(value))
        t0, t1 = float(self.time_s[0]), float(self.time_s[-1])
        return min(max(float(value), t0), t1)

    def value_at(self, axis_kind: str, time_s: float) -> float:
        """Cursor value on the ``axis_kind`` axis at elapsed time ``time_s``."""
        if axis_kind == AXIS_DISTANCE:
            return self.position_at_time(time_s)
        return float(time_s)

    # ----- where the car was -------------------------------------------

    def xy_at_time(self, time_s: float) -> tuple[float, float]:
        """World ``(x, y)`` at elapsed time ``time_s`` (NaN without positions)."""
        return _interp(time_s, self._xy_t, self._xy_x), _interp(time_s, self._xy_t, self._xy_y)

    def z_at_time(self, time_s: float) -> float:
        """World height at elapsed time ``time_s`` (NaN when the file has none)."""
        return _interp(time_s, self._z_t, self._z_z)

    def outline(self, n_points: int = 1000) -> tuple[np.ndarray, np.ndarray]:
        """The path driven as ``(x, y)`` with at most about ``n_points`` points.

        The points are taken at even steps of distance driven, which keeps
        the corners as sharp as the straights with far fewer points than
        samples. Empty arrays when the file has no world position.
        """
        x, y = self._xy_x, self._xy_y
        if x.size <= max(int(n_points), 2):
            return x.copy(), y.copy()
        run = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
        if run[-1] <= 0.0:
            return x[:1].copy(), y[:1].copy()
        grid = np.linspace(0.0, run[-1], int(n_points))
        return np.interp(grid, run, x), np.interp(grid, run, y)

    def path_by_position(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The path driven against lap position: ``(position_m, x_m, y_m)``.

        Position is strictly increasing (the samples that break new
        ground). Empty arrays without position or without world position.
        """
        if self._reach_p.size == 0 or self._xy_t.size == 0:
            return np.empty(0), np.empty(0), np.empty(0)
        return (
            self._reach_p.copy(),
            np.interp(self._reach_t, self._xy_t, self._xy_x),
            np.interp(self._reach_t, self._xy_t, self._xy_y),
        )

    def profile(self) -> tuple[np.ndarray, np.ndarray]:
        """Height against lap position: ``(position_m, z_m)``, position increasing.

        Only the samples that break new ground and have a height are kept,
        so the curve never doubles back. Empty without position or height.
        """
        if self._reach_p.size == 0:
            return np.empty(0), np.empty(0)
        z = np.interp(self._reach_t, self._z_t, self._z_z) if self._z_t.size else None
        if z is None:
            return np.empty(0), np.empty(0)
        return self._reach_p.copy(), z


def lap_trace(lap: LapTelemetry) -> LapTrace:
    """Build the :class:`LapTrace` of ``lap``.

    Rows without a time stamp, and rows whose time does not advance, are
    dropped; everything else is kept, with NaN where a value is missing,
    so a lap without distance can still be drawn and followed by time.
    A file without a ``time_ms`` column gives an empty trace.
    """
    df = lap.raw
    n = len(df)
    if "time_ms" not in df.columns or n == 0:
        empty = np.empty(0)
        return LapTrace(np.empty(0, dtype=np.intp), empty, empty, empty, empty, empty, None)
    t_ms = pd.to_numeric(df["time_ms"], errors="coerce").to_numpy(dtype=float)
    rows = np.flatnonzero(np.isfinite(t_ms))
    if rows.size:
        # Keep the rows where time moves forward (a strictly increasing axis).
        t = t_ms[rows]
        latest = np.maximum.accumulate(t)
        forward = np.concatenate(([True], t[1:] > latest[:-1]))
        rows = rows[forward]
    if rows.size == 0:
        empty = np.empty(0)
        return LapTrace(rows, empty, empty, empty, empty, empty, None)
    axis = _lap_axis(lap)
    position = np.asarray(axis.position_m, dtype=float)
    position = position[rows] if position.size == n else np.full(rows.size, np.nan)
    return LapTrace(
        index=rows,
        time_s=(t_ms[rows] - t_ms[rows[0]]) / 1000.0,
        position_m=position,
        x_m=_column(df, "pos_x", rows),
        y_m=_column(df, "pos_y", rows),
        z_m=_column(df, "pos_z", rows),
        track_length_m=axis.track_length_m,
    )


@dataclass(frozen=True)
class TrackBounds:
    """Axis-aligned bounding box of a :class:`TrackMap` (m)."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float

    @property
    def width_m(self) -> float:
        return float(self.x_max - self.x_min)

    @property
    def height_m(self) -> float:
        return float(self.y_max - self.y_min)


@dataclass
class TrackMap:
    """An X/Y curve of the racing line, parameterised by lap position.

    Build with :meth:`from_lap` or :meth:`from_laps` (the latter
    averages multiple laps for a smoother canonical line), or from the
    track files with :meth:`from_pth`.
    """

    # Lap position of every point (m), increasing. For a map built from a
    # lap it is the continuous lap position (0 at the finish line): it
    # starts below zero when the file begins before the line.
    distance_m: np.ndarray  # shape (n,)
    x_m: np.ndarray  # shape (n,)
    y_m: np.ndarray  # shape (n,)
    track: str | None = None

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    @classmethod
    def from_lap(
        cls,
        lap: LapTelemetry,
        *,
        n_points: int = 1000,
    ) -> TrackMap:
        """Build from one lap (resampled to ``n_points`` along the lap).

        Raises :class:`ValueError` when the lap has no lap position or no
        world position to draw.
        """
        d_grid, x, y = _xy_along_distance(lap, n_points)
        track = lap.summary.get("track")
        return cls(distance_m=d_grid, x_m=x, y_m=y, track=track)

    @classmethod
    def from_laps(
        cls,
        laps: Iterable[LapTelemetry],
        *,
        n_points: int = 1000,
    ) -> TrackMap:
        """Average X/Y across multiple laps on the same lap-position grid.

        The laps are clipped to the stretch of lap position they all
        cover, so the average is well-defined. Laps with no usable
        position data are skipped.
        """
        laps = list(laps)
        if not laps:
            raise ValueError("from_laps requires at least one lap")
        # Common window across all laps. It may extend below zero when the
        # files start before the finish line: that is valid geometry and
        # is kept so the full circuit is drawn.
        paths: list[tuple[LapTelemetry, np.ndarray, np.ndarray, np.ndarray]] = []
        for lap in laps:
            d, x, y = lap_trace(lap).path_by_position()
            if d.size >= 2:
                paths.append((lap, d, x, y))
        if not paths:
            raise ValueError("no laps have usable distance + pos_x/pos_y data")
        d_lo = max(float(d[0]) for _, d, _, _ in paths)
        d_hi = min(float(d[-1]) for _, d, _, _ in paths)
        if d_hi <= d_lo:
            raise ValueError("laps share no common stretch of lap position")
        grid = np.linspace(d_lo, d_hi, n_points)
        xs = [np.interp(grid, d, x) for _, d, x, _ in paths]
        ys = [np.interp(grid, d, y) for _, d, _, y in paths]
        track = paths[0][0].summary.get("track")
        x_mean = np.mean(np.vstack(xs), axis=0)
        y_mean = np.mean(np.vstack(ys), axis=0)
        return cls(distance_m=grid, x_m=x_mean, y_m=y_mean, track=track)

    @classmethod
    def from_pth(
        cls,
        track: str | PthLike,
        *,
        smx_dir: PthLike | None = None,
        n_points: int | None = None,
    ) -> TrackMap:
        """Build the canonical centreline from an LFS PTH file.

        This is the **ground truth** geometry shipped with LFS. Use it
        instead of :meth:`from_laps` when you want a stable track
        outline that is independent of how the player drove or how the
        capture window was clipped.

        On a closed circuit the map starts at the finish line and ends
        back on it: the first node is repeated at the lap length, so
        :attr:`length_m` is the length of one lap and the outline is
        drawn closed.

        Parameters
        ----------
        track
            Either a track id (``"BL1"``, ``"FE2R"``, …), a path to a
            ``.pth`` file, or a parsed :class:`PthPath` /
            :class:`TrackProfile`.
        smx_dir
            Override LFS smx directory. Defaults to ``C:\\LFS\\data\\smx``.
        n_points
            Resample the centreline to this many uniformly-spaced
            distance steps. ``None`` (default) keeps native PTH nodes.
        """
        # Local import so the telemetry sub-package keeps no hard
        # runtime dependency on the LFS install.
        from .track.pth import DEFAULT_SMX_DIR, PthPath, TrackProfile, compute_profile, load_profile

        profile: TrackProfile
        if isinstance(track, TrackProfile):
            profile = track
        elif isinstance(track, PthPath):
            profile = compute_profile(track)
        elif isinstance(track, (str, _FsPath)):
            base = _FsPath(smx_dir) if smx_dir else DEFAULT_SMX_DIR
            candidate = _FsPath(track)
            if candidate.suffix.lower() == ".pth" and candidate.exists():
                pth_path = candidate
            else:
                pth_path = base / f"{str(track).upper()}.pth"
            if not pth_path.exists():
                raise FileNotFoundError(f"PTH file not found: {pth_path}")
            # Parsed once per file and reused until the file changes.
            profile = load_profile(pth_path)
        else:
            raise TypeError(f"unsupported track argument: {type(track)!r}")

        d = np.asarray(profile.s, dtype=float)
        x = np.asarray(profile.pos[:, 0], dtype=float)
        y = np.asarray(profile.pos[:, 1], dtype=float)
        if profile.closed and d.size >= 2:
            # The lap ends where it started: add the closing segment.
            d = np.append(d, profile.lap_length_m)
            x = np.append(x, x[0])
            y = np.append(y, y[0])
        if n_points is not None and n_points >= 2 and d.size >= 2:
            grid = np.linspace(float(d[0]), float(d[-1]), int(n_points))
            x = np.interp(grid, d, x)
            y = np.interp(grid, d, y)
            d = grid
        return cls(distance_m=d, x_m=x, y_m=y, track=profile.name)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def length_m(self) -> float:
        if self.distance_m.size == 0:
            return 0.0
        return float(self.distance_m[-1] - self.distance_m[0])

    @property
    def n_points(self) -> int:
        return int(self.distance_m.size)

    def bounds(self) -> TrackBounds:
        return TrackBounds(
            x_min=float(np.min(self.x_m)) if self.x_m.size else 0.0,
            x_max=float(np.max(self.x_m)) if self.x_m.size else 0.0,
            y_min=float(np.min(self.y_m)) if self.y_m.size else 0.0,
            y_max=float(np.max(self.y_m)) if self.y_m.size else 0.0,
        )

    def xy_at_distance(self, d_m: float) -> tuple[float, float]:
        """Interpolate the (x, y) position at distance ``d_m`` (m)."""
        if self.distance_m.size < 2:
            return (float("nan"), float("nan"))
        x = float(np.interp(d_m, self.distance_m, self.x_m))
        y = float(np.interp(d_m, self.distance_m, self.y_m))
        return (x, y)

    def xy_at_distances(self, d_m: Sequence[float]) -> pd.DataFrame:
        """Interpolate ``[(x, y)]`` at multiple distances; returns DataFrame."""
        d_arr = np.asarray(list(d_m), dtype=float)
        if self.distance_m.size < 2:
            return pd.DataFrame(
                {
                    "distance_m": d_arr,
                    "x_m": np.full(d_arr.size, np.nan),
                    "y_m": np.full(d_arr.size, np.nan),
                }
            )
        x = np.interp(d_arr, self.distance_m, self.x_m)
        y = np.interp(d_arr, self.distance_m, self.y_m)
        return pd.DataFrame({"distance_m": d_arr, "x_m": x, "y_m": y})

    def to_dataframe(self) -> pd.DataFrame:
        """Return ``(distance_m, x_m, y_m)`` as a DataFrame for plotting."""
        return pd.DataFrame(
            {
                "distance_m": self.distance_m,
                "x_m": self.x_m,
                "y_m": self.y_m,
            }
        )


# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------


def _xy_along_distance(
    lap: LapTelemetry,
    n_points: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(position, x, y)`` of ``lap`` at ``n_points`` even steps of lap position."""
    if not {"pos_x", "pos_y"}.issubset(lap.raw.columns):
        raise ValueError("lap is missing pos_x / pos_y columns")
    d, x, y = lap_trace(lap).path_by_position()
    if d.size < 2:
        raise ValueError("lap has no usable distance data")
    # Use the FULL window (including the stretch before the finish line) so
    # the whole circuit is drawn, not just the part after the line.
    grid = np.linspace(float(d[0]), float(d[-1]), n_points)
    return grid, np.interp(grid, d, x), np.interp(grid, d, y)
