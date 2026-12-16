"""High-level :class:`LapTelemetry` facade for downstream apps.

This is the *single object* a MoTeC-style visualization app needs to
plot a captured CSV. It bundles:

* the raw schema DataFrame (pandas),
* the enriched DataFrame (raw plus the derived channels; computed lazily),
* the resolved :class:`CarSpec`,
* where every sample is on the lap and on the lap clock
  (:attr:`LapTelemetry.axis`, :attr:`~LapTelemetry.time_s`,
  :attr:`~LapTelemetry.progress`),
* basic per-lap metadata (lap_time_s, distance_m, top_speed_kmh, peaks).

The standalone app does::

    from lfs_telemetry.telemetry import LapTelemetry
    lap = LapTelemetry.from_csv("stint_bl1_fbm_lap01.csv")
    lap.enriched   # ready-to-plot DataFrame with friction_use_*, dl_*, ffb…
    lap.car        # CarSpec
    lap.summary    # dict with lap_time_s, distance_m, peak_lat_g, …
    lap.axis       # position of each sample on the lap, 0 = finish line

Position and time
-----------------

Every analysis that places a sample on the lap (charts by distance, lap
comparison, sectors, the map) reads the same three accessors:

``lap.axis``
    The :class:`~lfs_telemetry.telemetry.lap_position.LapAxis` of the
    file: one position per sample on the track ruler, 0 at the finish
    line, negative on the run from the grid, above the track length
    after the next crossing.
``lap.time_s``
    One time per sample on the *lap clock*: 0 when the car crossed the
    finish line into the lap. It never depends on the samples having a
    position, so a capture without one is still drawn by time.
``lap.progress``
    The samples at which the car was further along than ever before:
    strictly increasing positions with their times, which is what an
    interpolation "time at position" needs.

No analysis-engine imports are touched — the consumer pulls only
``pandas`` + ``numpy``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import lap_cache as _lap_cache
from .channels import ChannelInfo, channel_info, channels_by_group
from .constants import SPEED_MS_TO_KMH
from .derived import enrich_dataframe
from .frames import world_to_car
from .lap_position import LapAxis, lap_axis_from_frame
from .observables import CarSpec, car_spec_for
from .replay import detect_schema_version, read_csv_dataframe
from .track.loader import cached_track_geometry

#: How far beyond its first or last sample the position/time relation of a
#: lap is carried on. A per-lap file is cut when LFS reports the lap, which
#: is a few metres after the line, so the line itself is usually just
#: outside the file; further out than this the file simply does not hold
#: that part of the lap.
EDGE_REACH_M: float = 50.0
# The pace used for that is the one of this much data at the end concerned,
# and the car must have moved at least this far in it.
_EDGE_WINDOW_S: float = 0.2
_EDGE_MIN_RUN_M: float = 1.0

# Cached views that depend on ``raw`` (dropped by ``reset_cache``).
_DERIVED_VIEWS: tuple[str, ...] = (
    "track",
    "track_length_m",
    "axis",
    "_timeline",
    "lap_window",
    "lap_span",
    "is_race_start",
    "summary",
    "channels",
)


def _edge_pace(position: np.ndarray, time: np.ndarray, *, head: bool) -> float | None:
    """Seconds per metre over the first (``head``) or last stretch of a trace."""
    if position.size < 2:
        return None
    if head:
        far = int(np.searchsorted(time, time[0] + _EDGE_WINDOW_S, side="right")) - 1
        far = min(max(far, 1), position.size - 1)
        run = float(position[far] - position[0])
        took = float(time[far] - time[0])
    else:
        near = int(np.searchsorted(time, time[-1] - _EDGE_WINDOW_S, side="left"))
        near = min(max(near, 0), position.size - 2)
        run = float(position[-1] - position[near])
        took = float(time[-1] - time[near])
    if run < _EDGE_MIN_RUN_M or not took > 0.0:
        return None  # the car is all but standing there: nothing to carry on
    return took / run


@dataclass(frozen=True)
class LapProgress:
    """Where and when the car first reached each point of the lap.

    Three aligned arrays over the samples at which the car was further
    along than at any earlier sample. A car standing still, sliding back
    or reversing adds nothing here, so ``position_m`` is strictly
    increasing and can be interpolated on.

    Attributes
    ----------
    index:
        Row numbers of those samples in the lap's tables.
    position_m:
        Their position on the lap axis (see :attr:`LapTelemetry.axis`).
    time_s:
        Their time on the lap clock (see :attr:`LapTelemetry.time_s`).
    """

    index: np.ndarray
    position_m: np.ndarray
    time_s: np.ndarray

    def __len__(self) -> int:
        return int(self.position_m.size)

    @property
    def available(self) -> bool:
        """``False`` when there are not even two points to interpolate between."""
        return self.position_m.size >= 2

    def time_at(self, position_m: Any, *, reach_m: float = EDGE_REACH_M) -> np.ndarray:
        """Lap-clock time at which the car reached ``position_m``.

        Linear between samples. Up to ``reach_m`` beyond either end the
        pace of the nearest fifth of a second of data is carried on; further
        out, and wherever the car was not moving at that end, the answer
        is NaN. Returns an array of the shape of ``position_m``.
        """
        wanted = np.asarray(position_m, dtype=float)
        if not self.available:
            return np.full(wanted.shape, np.nan)
        pos, time = self.position_m, self.time_s
        out = np.interp(wanted, pos, time, left=np.nan, right=np.nan)
        out = np.atleast_1d(out).astype(float)
        flat = np.atleast_1d(wanted)
        if reach_m > 0.0:
            before = (flat < pos[0]) & (pos[0] - flat <= reach_m)
            if before.any():
                pace = _edge_pace(pos, time, head=True)
                if pace is not None:
                    out[before] = time[0] - (pos[0] - flat[before]) * pace
            after = (flat > pos[-1]) & (flat - pos[-1] <= reach_m)
            if after.any():
                pace = _edge_pace(pos, time, head=False)
                if pace is not None:
                    out[after] = time[-1] + (flat[after] - pos[-1]) * pace
        return out.reshape(wanted.shape)

    def position_at(self, time_s: Any) -> np.ndarray:
        """Position the car had reached at lap-clock time ``time_s`` (NaN outside)."""
        wanted = np.asarray(time_s, dtype=float)
        if not self.available:
            return np.full(wanted.shape, np.nan)
        return np.interp(wanted, self.time_s, self.position_m, left=np.nan, right=np.nan)

    def sample(self, values: Any, position_m: Any) -> np.ndarray:
        """``values`` (one per row of the lap) read at ``position_m``.

        Linear between the samples that have a value; before the first
        and after the last of them the value is held. All NaN when fewer
        than two samples have one.
        """
        wanted = np.asarray(position_m, dtype=float)
        column = np.asarray(values, dtype=float)
        if not self.available or column.size <= int(self.index.max()):
            return np.full(wanted.shape, np.nan)
        picked = column[self.index]
        valid = np.isfinite(picked)
        if int(valid.sum()) < 2:
            return np.full(wanted.shape, np.nan)
        return np.interp(wanted, self.position_m[valid], picked[valid])


_NO_PROGRESS = LapProgress(
    index=np.zeros(0, dtype=np.intp), position_m=np.zeros(0), time_s=np.zeros(0)
)


@dataclass
class LapTelemetry:
    """One captured lap, ready for analysis or plotting.

    Construct via :meth:`from_csv` (preferred) or directly from a
    DataFrame already loaded by the caller.
    """

    raw: pd.DataFrame
    car: CarSpec
    source_path: Path | None = None
    schema_version: str | None = None
    _enriched_cache: pd.DataFrame | None = field(default=None, repr=False)
    # True once ``reset_cache`` was called: ``raw`` may differ from the file.
    _raw_edited: bool = field(default=False, repr=False, compare=False)

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    @classmethod
    def from_csv(
        cls,
        path: str | Path,
        *,
        car: CarSpec | str | None = None,
    ) -> LapTelemetry:
        """Load a captured CSV from :func:`write_csv_replay`.

        ``car`` accepts a :class:`CarSpec`, a short LFS car name (e.g.
        ``"FBM"``), or ``None`` to auto-detect from the first ``car``
        cell of the file.

        A user-scoped on-disk cache (``lap_cache``) memoizes the enriched
        view, keyed by file ``(path, mtime, size)``. It is only reused when
        the car parameters, the track geometry and the code that derives
        the channels are the same as when it was written; otherwise the
        CSV is not parsed again but the derived channels are recomputed.
        Warm hits return in roughly 10-30 ms.
        """
        path = Path(path)
        cached = _lap_cache.load(path)
        if cached is not None:
            raw = cached.raw()
            spec = _resolve_car(car, raw)
            inst = cls(
                raw=raw,
                car=spec,
                source_path=path,
                schema_version=detect_schema_version(path),
            )
            if cached.signature == inst._enrichment_signature():
                inst._enriched_cache = cached.enriched
            return inst

        df = read_csv_dataframe(path)
        spec = _resolve_car(car, df)
        return cls(
            raw=df,
            car=spec,
            source_path=path,
            schema_version=detect_schema_version(path),
        )

    @classmethod
    def from_dataframe(
        cls,
        df: pd.DataFrame,
        *,
        car: CarSpec | str | None = None,
    ) -> LapTelemetry:
        """Wrap an already-loaded DataFrame (no I/O)."""
        return cls(raw=df, car=_resolve_car(car, df))

    # ------------------------------------------------------------------
    # Derived views
    # ------------------------------------------------------------------

    @property
    def enriched(self) -> pd.DataFrame:
        """Enriched DataFrame (raw plus the derived channels). Cached."""
        if self._enriched_cache is None:
            self._enriched_cache = enrich_dataframe(self.raw, self.car)
            # Persist on first compute so the next process to open the
            # same CSV gets a warm hit. Not after ``reset_cache``: the raw
            # frame may have been edited and no longer matches the file.
            if self.source_path is not None and not self._raw_edited:
                _lap_cache.save(
                    self.source_path,
                    self.raw,
                    self._enriched_cache,
                    self._enrichment_signature(),
                )
        return self._enriched_cache

    def _enrichment_signature(self) -> str:
        """What the enriched view depends on besides the CSV (see lap_cache)."""
        return _lap_cache.enrichment_signature(self.car, self.track)

    def reset_cache(self) -> None:
        """Drop everything computed from ``raw`` (e.g. after editing it).

        From then on the lap no longer mirrors its source file, so its
        enriched view is not written to the disk cache.
        """
        self._raw_edited = True
        self._enriched_cache = None
        for name in _DERIVED_VIEWS:
            self.__dict__.pop(name, None)

    # ------------------------------------------------------------------
    # Where and when: the lap axis, the lap clock
    # ------------------------------------------------------------------

    @cached_property
    def track(self) -> str | None:
        """LFS track code of the lap (``"BL1"``), when the file says it."""
        df = self.raw
        if "ctx_track" not in df.columns or not len(df):
            return None
        values = df["ctx_track"].dropna().astype(str).str.strip()
        values = values[values != ""]
        if values.empty:
            return None
        return str(values.mode().iloc[0]).upper()

    @cached_property
    def track_length_m(self) -> float | None:
        """Length of one lap on the track ruler, when the track is known.

        Taken from the track's own table (``racing_lines/<TRACK>_racing.csv``);
        ``None`` for an unknown track or one that is not a circuit. The
        length the axis ends up using is :attr:`LapAxis.track_length_m`,
        which falls back to the one measured in the data.
        """
        track = self.track
        if not track:
            return None
        geometry = cached_track_geometry(track)
        if geometry is None or not geometry.closed:
            return None
        length = float(geometry.lap_length_m)
        return length if np.isfinite(length) and length > 0.0 else None

    @cached_property
    def axis(self) -> LapAxis:
        """Position of every sample on the lap (cached).

        The project's one definition of lap position
        (:mod:`lfs_telemetry.telemetry.lap_position`): the track ruler, 0
        at the finish line, continuous over the crossings. Check
        ``axis.available`` before using it: a capture made with the basic
        OutSim packet has no position at all.
        """
        return lap_axis_from_frame(self.raw, track_length_m=self.track_length_m)

    @cached_property
    def _timeline(self) -> tuple[np.ndarray, LapProgress]:
        """``(time_s, progress)``: both need the same pass over the samples."""
        df = self.raw
        n = len(df)
        if "time_ms" in df.columns and n:
            clock = pd.to_numeric(df["time_ms"], errors="coerce").to_numpy(dtype=float) / 1000.0
        else:
            clock = np.full(n, np.nan)
        position = self.axis.position_m
        rows = np.flatnonzero(np.isfinite(position) & np.isfinite(clock))
        if rows.size:
            reached = position[rows]
            furthest = np.maximum.accumulate(reached)
            ahead = np.concatenate(([True], reached[1:] > furthest[:-1]))
            rows = rows[ahead]
        on_file_clock = LapProgress(index=rows, position_m=position[rows], time_s=clock[rows])

        # The lap clock starts when the car crosses the finish line. A file
        # that does not come near the line counts from its first sample.
        start = float("nan")
        if on_file_clock.available:
            start = float(on_file_clock.time_at(0.0))
        if not np.isfinite(start):
            timed = clock[np.isfinite(clock)]
            start = float(timed[0]) if timed.size else 0.0
        progress = LapProgress(
            index=rows, position_m=on_file_clock.position_m, time_s=on_file_clock.time_s - start
        )
        return clock - start, progress

    @property
    def time_s(self) -> np.ndarray:
        """Seconds on the lap clock, one value per sample (cached).

        Zero is the moment the car crossed the finish line into the lap:
        measured between the two samples around the line when the file
        contains it, carried back from the first samples when the file
        starts just after it (:data:`EDGE_REACH_M`). The run from the grid
        is therefore negative, like its positions. A file with no position,
        or one that starts in the middle of a lap, counts from its first
        sample. Every sample has a time: nothing is filtered by position.
        """
        return self._timeline[0]

    @property
    def progress(self) -> LapProgress:
        """Strictly increasing positions with their lap-clock times (cached).

        Use it to ask "when was the car at this point" or to read a
        channel at given positions; see :class:`LapProgress`.
        """
        return self._timeline[1]

    @cached_property
    def lap_window(self) -> slice:
        """Rows of the lap itself plus the fragments around it.

        The lap is ``axis.body``. The rows before and after it belong with
        it while they are fragments (the run from the grid, the metres
        after the line); when a whole other lap precedes or follows, as in
        a session file, the window stops at the body.
        """
        axis = self.axis
        n = len(self.raw)
        length = axis.track_length_m
        position = axis.position_m
        finite = position[np.isfinite(position)]
        if not length or finite.size == 0:
            return slice(0, n)
        start = 0 if float(finite.min()) > -length else axis.body.start
        stop = n if float(finite.max()) < 2.0 * length else axis.body.stop
        return slice(int(start), int(stop))

    @cached_property
    def lap_span(self) -> tuple[float, float] | None:
        """Stretch of its lap that the file covers: ``(from_m, to_m)``.

        A whole lap gives ``(0.0, track length)``. An end is the lap's own
        whenever the file comes within :data:`EDGE_REACH_M` of it; else it
        is the first or last position in the file (a lap cut short, an
        out-lap that joins after the line). ``None`` without position.
        """
        progress = self.progress
        if not progress.available:
            return None
        first = float(progress.position_m[0])
        last = float(progress.position_m[-1])
        start = 0.0 if np.isfinite(progress.time_at(0.0)) else max(first, 0.0)
        length = self.axis.track_length_m
        if length:
            end = float(length) if np.isfinite(progress.time_at(length)) else min(last, length)
        else:
            end = last
        if not end > start:
            return None
        return start, end

    def resample(self, column: str, position_m: Any, *, enriched: bool = True) -> np.ndarray:
        """Values of ``column`` at the given positions of the lap axis.

        The one place where a channel is put on a distance axis: lap
        comparison and :meth:`channel_vs_distance` both come here. NaN
        when the lap has no such column, no position, or the column is
        not numeric.
        """
        wanted = np.asarray(position_m, dtype=float)
        df = self.enriched if enriched else self.raw
        if column not in df.columns:
            return np.full(wanted.shape, np.nan)
        values = pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)
        return self.progress.sample(values, wanted)

    # ------------------------------------------------------------------
    # Quick metadata for app headers / lap selectors
    # ------------------------------------------------------------------

    @cached_property
    def is_race_start(self) -> bool:
        """``True`` if this lap starts from a stopped grid position.

        Heuristic: somewhere in the **first 10 seconds** of the slice
        the car is essentially stationary (``speed_ms < 1.0`` m/s).
        This catches both:

        * recording started before lights-out (sample 0 is stopped), and
        * recording started moments before a standing restart (briefly
          stopped within the first few seconds).

        Race-start laps include the launch from grid → first line
        crossing, so their **pre-line** segment is grid acceleration,
        not the tail of a previous flying lap. Downstream consumers
        (StintTelemetry) use this flag to leave the lap out of averages.
        """
        df = self.raw
        if "speed_ms" not in df.columns or df.empty or "time_ms" not in df.columns:
            return False
        try:
            t0 = float(df["time_ms"].iloc[0])
        except (TypeError, ValueError):
            return False
        window = df.loc[df["time_ms"] < t0 + 10_000.0, "speed_ms"]
        if window.empty:
            return False
        v_min = float(window.min())
        return bool(np.isfinite(v_min) and v_min < 1.0)

    @cached_property
    def summary(self) -> dict[str, Any]:
        """Compact dict of headline numbers for UI / list views."""
        df = self.raw
        out: dict[str, Any] = {
            "samples": len(df),
            "car": str(df["car"].iloc[0]) if "car" in df and len(df) else None,
            "schema_version": self.schema_version,
            "is_race_start": bool(self.is_race_start),
        }
        if "time_ms" in df and len(df):
            out["lap_time_s"] = float((df["time_ms"].iloc[-1] - df["time_ms"].iloc[0]) / 1000.0)
        span = self.lap_span
        if span is not None:
            # Length of the lap on the track ruler (not the metres the car
            # travelled, which depend on the line driven).
            out["distance_m"] = float(span[1] - span[0])
        if "speed_ms" in df and len(df):
            out["top_speed_kmh"] = float(df["speed_ms"].max() * SPEED_MS_TO_KMH)
        if "accel_x" in df and "accel_y" in df and "heading" in df and len(df):
            # OutSim acceleration is a world-frame vector: rotate it by the
            # heading before splitting it into longitudinal and lateral.
            a_long, a_lat = world_to_car(
                pd.to_numeric(df["accel_x"], errors="coerce"),
                pd.to_numeric(df["accel_y"], errors="coerce"),
                pd.to_numeric(df["heading"], errors="coerce"),
            )
            out["peak_long_g"] = _peak_abs(a_long) / self.car.g
            out["peak_lat_g"] = _peak_abs(a_lat) / self.car.g
        if self.track:
            out["track"] = self.track
        if "ctx_pit_stop_count" in df and len(df):
            pc = pd.to_numeric(df["ctx_pit_stop_count"], errors="coerce")
            pc = pc.dropna()
            if not pc.empty:
                p_start = int(pc.iloc[0])
                p_end = int(pc.iloc[-1])
                out["pit_count_end"] = p_end
                out["pit_in_lap"] = bool(p_end > p_start)
        return out

    # ------------------------------------------------------------------
    # Channel inventory & distance-aligned sampling (MoTeC-style plots)
    # ------------------------------------------------------------------

    @cached_property
    def channels(self) -> list[ChannelInfo]:
        """All channels available on the enriched DataFrame, with metadata."""
        return [channel_info(c) for c in self.enriched.columns]

    def channels_by_group(self) -> dict[str, list[ChannelInfo]]:
        """Group :attr:`channels` by ``ChannelInfo.group`` for the UI tree."""
        return channels_by_group(list(self.enriched.columns))

    def distance_grid_m(self, n_points: int = 1000) -> np.ndarray:
        """Uniform positions over :attr:`lap_span` (length ``n_points``)."""
        span = self.lap_span
        if span is None:
            return np.zeros(0, dtype=float)
        return np.linspace(span[0], span[1], int(n_points))

    def sectors(
        self,
        *,
        boundaries_m: list[float] | None = None,
        n_equal: int = 3,
    ) -> list:
        """Return per-sector :class:`Sector` records for this lap.

        Thin wrapper around :func:`lfs_telemetry.telemetry.sectors.lap_sectors`.
        Defaults to a 3-sector equal-distance split.
        """
        from .sectors import lap_sectors  # local import avoids cycle

        return lap_sectors(self, boundaries_m=boundaries_m, n_equal=n_equal)

    def track_map(self, *, n_points: int = 1000):
        """Return a :class:`TrackMap` built from this lap's pos_x/pos_y."""
        from .track_map import TrackMap  # local import avoids cycle

        return TrackMap.from_lap(self, n_points=n_points)

    def channel_vs_distance(
        self,
        column: str,
        *,
        n_points: int = 1000,
        enriched: bool = True,
    ) -> pd.Series:
        """``column`` on a uniform position grid over the lap.

        Returns a :class:`pandas.Series` with name ``column`` and an
        index named ``distance_m`` (positions on the lap axis, see
        :meth:`distance_grid_m`). NaN-filled if the column is absent.
        """
        grid = self.distance_grid_m(n_points=n_points)
        return pd.Series(
            self.resample(column, grid, enriched=enriched),
            index=pd.Index(grid, name="distance_m"),
            name=column,
        )


def _peak_abs(values: np.ndarray) -> float:
    """Largest magnitude among the finite samples (NaN when there are none)."""
    finite = np.abs(values[np.isfinite(values)])
    return float(finite.max()) if finite.size else float("nan")


def _resolve_car(car: CarSpec | str | None, df: pd.DataFrame) -> CarSpec:
    if isinstance(car, CarSpec):
        return car
    if isinstance(car, str):
        return car_spec_for(car)
    name = ""
    if "car" in df.columns and len(df):
        s = df["car"].dropna()
        if not s.empty:
            name = str(s.iloc[0])
    return car_spec_for(name)
