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

The line painted by a datum
---------------------------
Three laps drawn on a circuit in three colours are one line: at that
scale they differ by a pixel. What a map can show is *where on the track*
something happens, so one lap is painted by one datum
(:func:`line_paint`): the time it gains or loses against the reference
lap, its speed, the pedals, or what the tyres are doing. The lap is cut
in stretches of a couple of metres, each with one value, and
:meth:`LinePaint.paths` gathers the stretches of each colour into one
polyline, so a few dozen items draw the whole lap.

:class:`TrackAxis` says where the reference path is at a lap
position, which way it runs and how far its edges are: what a mark beside
the track (a corner number, the finish line) is placed with.

Only :mod:`numpy` and :mod:`pandas` are imported.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path as _FsPath
from typing import TYPE_CHECKING, NamedTuple

import numpy as np
import pandas as pd

from .comparison import LapComparison
from .constants import WHEEL_ORDER_CANON
from .display import colour_limits, display_for
from .lap import LapTelemetry
from .lap_position import LapAxis
from .map_style import (
    MAP_DIVERGING_LEVELS,
    MAP_GAIN_COLOR,
    MAP_LEVEL_COLOR,
    MAP_LOSS_COLOR,
    MAP_SPEED_COLORS,
    MAP_SPEED_LEVELS,
    MAP_TYRE_BAND_COLORS,
    colour_ramp,
)
from .tyre_state import FAR_PAST_PEAK, MIN_LOAD_N, NEAR_LIMIT_SLIP_FRACTION, slip_in_peaks

if TYPE_CHECKING:
    from .track.loader import TrackGeometry
    from .track.pth import TrackProfile

PthLike = str | _FsPath

#: The two kinds of cursor axis the Studio charts use.
AXIS_DISTANCE = "distance"
AXIS_TIME = "time"

#: What the line of the map can be painted by.
PAINT_LAP = "lap"  # nothing: every lap in its own colour
PAINT_DELTA = "delta"  # time gained or lost against the reference lap
PAINT_SPEED = "speed"
PAINT_PEDALS = "pedals"  # throttle and brake
PAINT_TYRES = "tyres"  # what the worst tyre is doing
PAINT_KINDS: tuple[str, ...] = (PAINT_LAP, PAINT_DELTA, PAINT_SPEED, PAINT_PEDALS, PAINT_TYRES)

#: Why a lap cannot be painted by a datum (:func:`paint_problem`).
NEEDS_TWO_LAPS = "needs_two_laps"
NO_POSITION = "no_position"
NO_CHANNEL = "no_channel"

#: The column the time lost per metre is shown as: its unit and the rule
#: of its colour scale are in :mod:`lfs_telemetry.telemetry.display`.
DELTA_SLOPE_COLUMN = "delta_t_slope_s_per_m"
#: Length the time lost per metre is averaged over. Time is not gained in
#: one metre, and two laps are never sampled at the same places.
DELTA_SMOOTH_M = 40.0

#: Bands of the tyre state, the ones of the live grip panel: grip in
#: hand, near the limit, past it and far past it.
TYRE_GOOD, TYRE_NEAR, TYRE_PAST, TYRE_FAR = 1.0, 2.0, 3.0, 4.0


def _lap_axis(lap: LapTelemetry) -> LapAxis:
    """The continuous lap position of ``lap``: the lap's own cached axis.

    The one place the map and elevation code takes it from, so charts,
    map and elevation place a sample at the same point of the lap.
    """
    return lap.axis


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

    def stretches(self, step_m: float = 2.0) -> np.ndarray:
        """First sample of every stretch of about ``step_m`` of the path driven.

        Indices into the arrays of the trace, increasing; every one has a
        world position. Stretch ``j`` is the samples from ``result[j]`` up
        to ``result[j + 1]`` (to the end of the lap for the last one).
        Empty when the file has no world position.
        """
        rows = np.flatnonzero(np.isfinite(self.x_m) & np.isfinite(self.y_m))
        if rows.size < 2:
            return rows
        x, y = self.x_m[rows], self.y_m[rows]
        run = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
        stretch = np.floor(run / max(float(step_m), 1e-6)).astype(np.int64)
        first = np.concatenate(([True], stretch[1:] != stretch[:-1]))
        return rows[first]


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
            Optional folder containing the track files for this analysis.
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
# One lap as a line painted by a datum
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LinePaint:
    """One lap cut in stretches, each with the value that colours it.

    ``x_m`` / ``y_m`` are the ends of the stretches (one point more than
    there are stretches); ``value`` has one entry per stretch, in the unit
    shown, NaN where the lap has none. ``low`` and ``high`` are the two
    ends of the colour scale.
    """

    kind: str
    x_m: np.ndarray
    y_m: np.ndarray
    value: np.ndarray
    low: float
    high: float
    unit: str = ""

    def levels(self, count: int) -> np.ndarray:
        """Which of ``count`` colours each stretch takes.

        0 at ``low`` (and below it), ``count - 1`` at ``high`` (and above):
        a scale saturates, it does not leave a hole. -1 for a stretch
        without a value.
        """
        level = np.full(self.value.shape, -1, dtype=np.int64)
        span = self.high - self.low
        if count < 1 or not span > 0.0:
            return level
        known = np.isfinite(self.value)
        scaled = np.floor((self.value[known] - self.low) / span * count)
        level[known] = np.clip(scaled, 0, count - 1).astype(np.int64)
        return level

    def paths(self, count: int) -> dict[int, tuple[np.ndarray, np.ndarray]]:
        """The stretches of each colour as one polyline: ``{level: (x, y)}``.

        Stretches of one colour that are not neighbours are separated by a
        NaN point (draw with ``connect="finite"``). Colours no stretch
        takes are left out, and so are the stretches without a value.
        """
        level = self.levels(count)
        gap = np.array([np.nan])
        out: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        for value in np.unique(level[level >= 0]).tolist():
            mine = np.concatenate(([False], level == value, [False])).astype(np.int8)
            edges = np.flatnonzero(np.diff(mine))
            xs: list[np.ndarray] = []
            ys: list[np.ndarray] = []
            for first, stop in zip(edges[0::2].tolist(), edges[1::2].tolist(), strict=True):
                # Stretches ``first`` to ``stop - 1``: points ``first`` to ``stop``.
                xs += [self.x_m[first : stop + 1], gap]
                ys += [self.y_m[first : stop + 1], gap]
            out[int(value)] = (np.concatenate(xs[:-1]), np.concatenate(ys[:-1]))
        return out

    def painted_path(self) -> tuple[np.ndarray, np.ndarray] | None:
        """Every stretch that has a value, as one polyline (see :meth:`paths`).

        What a rim is drawn under, so that the painted line stands out on
        any ground. ``None`` when no stretch has a value.
        """
        known = replace(
            self, value=np.where(np.isfinite(self.value), 0.5, np.nan), low=0.0, high=1.0
        )
        return known.paths(1).get(0)


def _numbers(table: pd.DataFrame, column: str) -> np.ndarray:
    return pd.to_numeric(table[column], errors="coerce").to_numpy(dtype=float)


def _speed_column(table: pd.DataFrame) -> str | None:
    """The speed of the car over the ground, else the one of the speedometer."""
    return next((c for c in ("ground_speed_ms", "speed_ms") if c in table.columns), None)


def _pedal_columns(table: pd.DataFrame) -> tuple[str, str] | None:
    """``(throttle, brake)`` as the dashboard reports them, else as OutSim does."""
    for pair in (("throttle", "brake"), ("input_throttle", "input_brake")):
        if pair[0] in table.columns and pair[1] in table.columns:
            return pair
    return None


_TYRE_COLUMNS = (
    "slip_fraction",
    "slip_ratio",
    "tan_slip_angle",
    "vertical_load_n",
    "touching",
    "lockup",
    "wheelspin",
    "sliding",
)


def _tyre_wheels(table: pd.DataFrame) -> list[str]:
    """The wheels whose state the table holds."""
    return [
        wheel
        for wheel in WHEEL_ORDER_CANON
        if all(f"wheel_{wheel}_{name}" in table.columns for name in _TYRE_COLUMNS)
    ]


def worst_tyre_band(table: pd.DataFrame) -> np.ndarray | None:
    """The band of the tyre that is worst off, at every row of an enriched lap.

    :data:`TYRE_GOOD`, :data:`TYRE_NEAR`, :data:`TYRE_PAST` or
    :data:`TYRE_FAR`, by the definitions of
    :mod:`lfs_telemetry.telemetry.tyre_state` (what the live grip panel
    shows for one wheel); NaN while no wheel is on the ground. ``None``
    when the capture has no tyre data.
    """
    wheels = _tyre_wheels(table)
    if not wheels:
        return None
    worst = np.zeros(len(table))
    for wheel in wheels:
        fraction, ratio, tan_slip, load = (
            _numbers(table, f"wheel_{wheel}_{name}") for name in _TYRE_COLUMNS[:4]
        )
        touching, lock, spin, slide = (
            table[f"wheel_{wheel}_{name}"].fillna(0).astype(bool).to_numpy()
            for name in _TYRE_COLUMNS[4:]
        )
        with np.errstate(invalid="ignore"):
            on_ground = touching & (load >= MIN_LOAD_N)
            band = np.where(on_ground, TYRE_GOOD, 0.0)
            band = np.where(on_ground & (fraction >= NEAR_LIMIT_SLIP_FRACTION), TYRE_NEAR, band)
            past = on_ground & (lock | spin | slide)
            band = np.where(past, TYRE_PAST, band)
            far = past & (slip_in_peaks(ratio, tan_slip) >= FAR_PAST_PEAK)
            band = np.where(far, TYRE_FAR, band)
        worst = np.maximum(worst, band)
    return np.where(worst > 0.0, worst, np.nan)


def delta_slope(
    reference: LapTelemetry, lap: LapTelemetry, *, step_m: float = 2.0
) -> tuple[np.ndarray, np.ndarray]:
    """Where ``lap`` gains and loses time against ``reference``.

    Returns ``(position_m, seconds_per_metre)``: the slope of the delta
    time of :class:`~lfs_telemetry.telemetry.comparison.LapComparison`
    over lap position, averaged over :data:`DELTA_SMOOTH_M`. Positive
    where ``lap`` is losing time, negative where it is gaining. Empty
    arrays when the two laps share no stretch of the track.
    """
    span = lap.lap_span
    empty = np.empty(0)
    if span is None:
        return empty, empty
    points = int(np.clip(round((span[1] - span[0]) / step_m) + 1, 50, 6000))
    comparison = LapComparison.from_laps(reference, lap, n_points=points)
    position = comparison.distance_grid_m
    if position.size < 3:
        return empty, empty
    slope = np.gradient(comparison.delta_time_s, position)
    width = max(round(DELTA_SMOOTH_M / float(position[1] - position[0])), 1) | 1  # odd: centred
    if width > 1 and slope.size >= width:
        padded = np.pad(slope, width // 2, mode="edge")
        slope = np.convolve(padded, np.full(width, 1.0 / width), mode="valid")
    return position, slope


def paint_problem(kind: str, lap: LapTelemetry, reference: LapTelemetry | None = None) -> str:
    """Why ``lap`` cannot be painted by ``kind``; ``""`` when it can.

    :data:`NEEDS_TWO_LAPS` (the time gained needs a reference lap that is
    another lap), :data:`NO_POSITION` (one of the two has no place on the
    lap ruler) or :data:`NO_CHANNEL` (the capture lacks the data).
    """
    if kind == PAINT_LAP:
        return ""
    if kind == PAINT_DELTA:
        if reference is None or reference is lap:
            return NEEDS_TWO_LAPS
        return "" if lap.progress.available and reference.progress.available else NO_POSITION
    table = lap.enriched
    if kind == PAINT_SPEED:
        return "" if _speed_column(table) else NO_CHANNEL
    if kind == PAINT_PEDALS:
        return "" if _pedal_columns(table) else NO_CHANNEL
    return "" if kind == PAINT_TYRES and _tyre_wheels(table) else NO_CHANNEL


def paint_colours(kind: str) -> list[str]:
    """The colours of the scale of ``kind``, from its low end to its high end (``#rrggbb``).

    Of every kind of :data:`PAINT_KINDS` but the first, which paints
    nothing. A scale is quantised: the painted line is drawn with one
    path per colour.
    """
    if kind == PAINT_SPEED:
        return colour_ramp(MAP_SPEED_COLORS, MAP_SPEED_LEVELS)
    if kind == PAINT_TYRES:
        return list(MAP_TYRE_BAND_COLORS)
    if kind == PAINT_PEDALS:
        # Brake below zero, throttle above.
        stops = (MAP_LOSS_COLOR, MAP_LEVEL_COLOR, MAP_GAIN_COLOR)
    else:
        # Time gained below zero, time lost above.
        stops = (MAP_GAIN_COLOR, MAP_LEVEL_COLOR, MAP_LOSS_COLOR)
    return colour_ramp(stops, MAP_DIVERGING_LEVELS)


def _mean_by(values: np.ndarray, starts: np.ndarray) -> np.ndarray:
    """Mean of ``values`` over each stretch that begins at ``starts`` (NaN left out)."""
    known = np.isfinite(values)
    total = np.add.reduceat(np.where(known, values, 0.0), starts)
    count = np.add.reduceat(known.astype(float), starts)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0.0, total / count, np.nan)


def line_paint(
    kind: str,
    lap: LapTelemetry,
    trace: LapTrace,
    reference: LapTelemetry | None = None,
    *,
    step_m: float = 2.0,
) -> LinePaint | None:
    """``lap`` as a line painted by ``kind`` (one of :data:`PAINT_KINDS` but the first).

    ``trace`` is the :class:`LapTrace` of ``lap``. The path is the one
    driven, sample by sample, so a spin is drawn where it happened; each
    stretch of ``step_m`` takes the mean of its samples (the worst of
    them for the tyres: a lock-up of a tenth of a second must not fall
    between two points).

    * :data:`PAINT_DELTA`: seconds lost per 100 m against ``reference``
      (:func:`delta_slope`), on a scale centred on zero;
    * :data:`PAINT_SPEED`: km/h;
    * :data:`PAINT_PEDALS`: the throttle as a positive percentage, the
      brake as a negative one, whichever is pressed harder;
    * :data:`PAINT_TYRES`: :func:`worst_tyre_band`.

    ``None`` when the lap cannot be painted that way (:func:`paint_problem`
    says why) or has no path.
    """
    if kind == PAINT_LAP or paint_problem(kind, lap, reference):
        return None
    starts = trace.stretches(step_m)
    if starts.size < 2:
        return None
    last = int(np.flatnonzero(np.isfinite(trace.x_m) & np.isfinite(trace.y_m))[-1])
    x = np.append(trace.x_m[starts], trace.x_m[last])
    y = np.append(trace.y_m[starts], trace.y_m[last])
    table = lap.enriched

    def per_sample(column: str) -> np.ndarray:
        return _numbers(table, column)[trace.index]

    unit = ""
    if kind == PAINT_DELTA:
        assert reference is not None  # paint_problem said so
        position, slope = delta_slope(reference, lap, step_m=step_m)
        limits = colour_limits(DELTA_SLOPE_COLUMN, slope)
        if limits is None:
            return None
        shown = display_for(DELTA_SLOPE_COLUMN)
        where = _mean_by(trace.position_m, starts)
        value = shown.shown(np.interp(where, position, slope, left=np.nan, right=np.nan))
        unit = shown.unit
    elif kind == PAINT_SPEED:
        column = _speed_column(table)
        assert column is not None
        speed = per_sample(column)
        limits = colour_limits(column, speed)
        if limits is None:
            return None
        shown = display_for(column)
        value, unit = shown.shown(_mean_by(speed, starts)), shown.unit
    elif kind == PAINT_PEDALS:
        pedals = _pedal_columns(table)
        assert pedals is not None
        shown = display_for(pedals[0])
        throttle = shown.shown(_mean_by(per_sample(pedals[0]), starts))
        brake = display_for(pedals[1]).shown(_mean_by(per_sample(pedals[1]), starts))
        with np.errstate(invalid="ignore"):
            value = np.where(brake > throttle, -brake, throttle)
        full = (shown.fixed or (0.0, 100.0))[1]
        limits, unit = (-full, full), shown.unit
    else:
        band = worst_tyre_band(table)
        assert band is not None
        worst = np.maximum.reduceat(np.nan_to_num(band[trace.index], nan=0.0), starts)
        value = np.where(worst > 0.0, worst, np.nan)
        limits = (TYRE_GOOD - 0.5, TYRE_FAR + 0.5)
    return LinePaint(kind, x, y, value, limits[0], limits[1], unit)


# ---------------------------------------------------------------------------
# The reference path, to place marks beside the road
# ---------------------------------------------------------------------------


class AxisPoint(NamedTuple):
    """The road at one lap position."""

    x_m: float
    y_m: float
    #: Unit vector across the road, pointing to the right of the direction of travel.
    right_x: float
    right_y: float
    #: Distance from the reference path to each edge (0 when not known).
    left_m: float
    right_m: float


@dataclass(frozen=True)
class TrackAxis:
    """The reference path against lap position.

    The path in a PTH or a track table need not lie halfway between the
    two edges. Without a path, marks follow the line a lap drove and the
    edges are unknown.
    """

    s_m: np.ndarray  # increasing
    x_m: np.ndarray
    y_m: np.ndarray
    left_m: np.ndarray
    right_m: np.ndarray
    #: Length of the lap on a circuit: positions wrap there. ``None`` for
    #: a path that is not a ring, and for the line of a lap.
    lap_length_m: float | None = None

    #: Half the length the direction of the road is measured over.
    _REACH_M = 4.0

    @classmethod
    def from_profile(cls, profile: TrackProfile) -> TrackAxis:
        """The axis of a track: its path and its drivable edges."""
        return cls._from_path(
            profile.s,
            profile.pos,
            profile.drive_left_m,
            profile.drive_right_m,
            profile.lap_length_m if profile.closed else None,
        )

    @classmethod
    def from_geometry(cls, geometry: TrackGeometry) -> TrackAxis:
        """Use the same signed limits as the track table's drive edges."""
        limits = geometry.drive_limits_m
        if limits is None:
            raise ValueError("Track table has no drive limits")
        return cls._from_path(
            geometry.s_m,
            geometry.xy,
            limits[:, 0],
            limits[:, 1],
            geometry.lap_length_m if geometry.closed else None,
        )

    @classmethod
    def _from_path(
        cls,
        s_m: np.ndarray,
        pos: np.ndarray,
        drive_left: np.ndarray,
        drive_right: np.ndarray,
        length: float | None,
    ) -> TrackAxis:
        s = np.asarray(s_m, dtype=float)
        x = np.asarray(pos[:, 0], dtype=float)
        y = np.asarray(pos[:, 1], dtype=float)
        left = -np.asarray(drive_left, dtype=float)
        right = np.asarray(drive_right, dtype=float)
        if length is not None and s.size >= 2:
            s = np.append(s, length)
            x, y = np.append(x, x[0]), np.append(y, y[0])
            left, right = np.append(left, left[0]), np.append(right, right[0])
        else:
            length = None
        return cls(s, x, y, left, right, length)

    @classmethod
    def from_trace(cls, trace: LapTrace) -> TrackAxis | None:
        """The line a lap drove as the axis; ``None`` when it has no position or no path."""
        position, x, y = trace.path_by_position()
        if position.size < 2:
            return None
        nothing = np.zeros(position.size)
        return cls(position, x, y, nothing, nothing, None)

    @property
    def centre(self) -> tuple[float, float]:
        """The middle of everything the axis runs through."""
        return float(np.mean(self.x_m)), float(np.mean(self.y_m))

    def _where(self, position_m: float) -> float | None:
        if self.lap_length_m:
            return float(position_m) % self.lap_length_m
        inside = float(self.s_m[0]) <= position_m <= float(self.s_m[-1])
        return float(position_m) if inside else None

    def _xy(self, position_m: float) -> tuple[float, float]:
        if self.lap_length_m:
            position_m %= self.lap_length_m
        return (
            float(np.interp(position_m, self.s_m, self.x_m)),
            float(np.interp(position_m, self.s_m, self.y_m)),
        )

    def at(self, position_m: float) -> AxisPoint | None:
        """The road at ``position_m``; ``None`` where the axis does not reach."""
        if self.s_m.size < 2 or not np.isfinite(position_m):
            return None
        where = self._where(position_m)
        if where is None:
            return None
        x, y = self._xy(where)
        ahead, behind = self._xy(where + self._REACH_M), self._xy(where - self._REACH_M)
        along_x, along_y = ahead[0] - behind[0], ahead[1] - behind[1]
        norm = float(np.hypot(along_x, along_y))
        if norm <= 0.0:
            return None
        return AxisPoint(
            x,
            y,
            along_y / norm,
            -along_x / norm,
            float(np.interp(where, self.s_m, self.left_m)),
            float(np.interp(where, self.s_m, self.right_m)),
        )

    def outside(self, position_m: float, kind: str) -> tuple[float, float, float, float] | None:
        """Where the number of a bend goes: ``(x, y, away_x, away_y)``.

        The point of the edge of the road at ``position_m``, on the outside
        of a bend of ``kind`` ("left" or "right"), and the direction (east,
        north) that leaves the road there: a number is pushed along it so
        that it never sits on the line. ``None`` where the axis does not reach.
        """
        at = self.at(position_m)
        if at is None:
            return None
        # A left-hand bend has its outside on the right of the car.
        sign, edge = (1.0, at.right_m) if kind == "left" else (-1.0, at.left_m)
        away_x, away_y = sign * at.right_x, sign * at.right_y
        return at.x_m + away_x * edge, at.y_m + away_y * edge, away_x, away_y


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
