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
    finish line into the lap. What the analyses count with: two files of
    one lap give every sample the same time, wherever each was cut.
``lap.progress``
    The samples at which the car was further along than ever before:
    strictly increasing positions with their times, which is what an
    interpolation "time at position" needs.
``lap.elapsed_s``
    One time per sample counted from the first sample of the file: the
    time axis of the Studio charts and docks. Neither time depends on
    the samples having a position, so a capture without one is still
    drawn by time.

No analysis-engine imports are touched — the consumer pulls only
``pandas`` + ``numpy``.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from functools import cached_property
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import lap_cache as _lap_cache
from .channels import ChannelInfo, channel_info, channels_by_group
from .constants import SPEED_MS_TO_KMH
from .csv_meta import KIND_IMPORT, KIND_LAP, KIND_SESSION, read_preamble
from .derived import coerce_numeric_columns, enrich_dataframe, ground_speed_ms, sample_period_s
from .frames import world_to_car
from .lap_position import RULER_COLUMN, TRAVELLED_COLUMN, LapAxis, lap_axis_from_frame
from .observables import CarSpec, car_spec_for
from .replay import read_csv_dataframe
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

# Columns that only LFS's extended OutSim packet (OutSimPack2) fills,
# besides the per-wheel ones (``wheel_*``).
_OUTSIM2_COLUMNS: frozenset[str] = frozenset(
    {
        "current_lap_dist_m",
        "indexed_distance_m",
        "steer_torque_nm",
        "engine_ang_vel_rads",
        "max_torque_at_vel_nm",
        "input_throttle",
        "input_brake",
        "input_steer",
        "input_clutch",
        "input_handbrake",
    }
)

# Cached views that depend on ``raw`` (dropped by ``reset_cache``).
_DERIVED_VIEWS: tuple[str, ...] = (
    "track",
    "track_length_m",
    "axis",
    "_timeline",
    "elapsed_s",
    "lap_window",
    "lap_span",
    "facts",
    "summary",
    "is_basic_outsim",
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


#: ``lap_time_source`` values: the time LFS reported, the time between the
#: two crossings of the line in the file, the time the rows cover.
LAP_TIME_OFFICIAL = "official"
LAP_TIME_MEASURED = "measured"
LAP_TIME_DURATION = "duration"


@dataclass(frozen=True)
class LapFacts:
    """What a capture holds, from its preamble and from its samples.

    Attributes
    ----------
    kind:
        ``"lap"``, ``"session"`` (everything recorded in one run, several
        laps) or ``"import"`` (a lap converted from another format).
    lap_index:
        Number of the lap in its session, the one in the file name;
        ``None`` when nothing says it.
    complete:
        The file holds the lap from the finish line to the next crossing.
        ``False`` for a lap cut short, an out-lap that joins the track
        after the line, and for sessions.
    is_race_start:
        The lap starts from the grid (see :attr:`LapTelemetry.is_race_start`).
    lap_time_s, lap_time_source:
        Lap time and where it comes from: :data:`LAP_TIME_OFFICIAL` (what
        LFS reported), :data:`LAP_TIME_MEASURED` (between the two
        crossings of the line in the file) or :data:`LAP_TIME_DURATION`
        (the time the rows cover, when the file has no position). ``None``
        for a session and for a lap that is not complete.
    duration_s:
        Time the rows cover.
    distance_m:
        Length of the lap on the track ruler (of all that was driven, for
        a session); ``None`` without position.
    laps:
        Whole laps in the file: 1 for a lap, the count for a session.
    samples:
        Number of rows.
    start_time_ms:
        Session clock of the first row: orders the laps of one session.
    car, track:
        LFS codes, as text.
    """

    kind: str
    lap_index: int | None
    complete: bool
    is_race_start: bool
    lap_time_s: float | None
    lap_time_source: str | None
    duration_s: float | None
    distance_m: float | None
    laps: int
    samples: int
    start_time_ms: float | None
    car: str | None
    track: str | None

    @property
    def is_session(self) -> bool:
        return self.kind == KIND_SESSION

    @property
    def is_flying(self) -> bool:
        """A whole lap started at speed: the kind that enters averages."""
        return not self.is_session and self.complete and not self.is_race_start and self.samples > 0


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
    #: The ``# meta`` object of the file's preamble (see ``csv_meta``);
    #: empty for files written before it existed and for in-memory laps.
    meta: dict[str, Any] = field(default_factory=dict, repr=False)
    _enriched_cache: pd.DataFrame | None = field(default=None, repr=False)
    # True once ``reset_cache`` was called: ``raw`` may differ from the file.
    _raw_edited: bool = field(default=False, repr=False, compare=False)
    # Only from_csv knows which version of a file supplied the raw rows.
    _source_key: _lap_cache.CacheKey | None = field(
        default=None, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        # A column without a single value is a channel this capture does
        # not have: the file schema always writes every column, and LFS's
        # basic OutSim packet (or a session without InSim) leaves whole
        # groups of them empty. Kept in the table they would be offered as
        # channels that draw nothing, and read by analyses as data.
        raw = self.raw
        if len(raw):
            empty = [column for column in raw.columns if not raw[column].notna().any()]
            if empty:
                self.raw = raw.drop(columns=empty)

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    @classmethod
    def from_csv(
        cls,
        path: str | Path,
        *,
        car: CarSpec | str | None = None,
        cache: bool = True,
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

        ``cache=False`` reads the file without looking in that cache or
        adding to it: for a reader that goes through every lap once, as
        it is written, and would only push out the laps the user works on.
        """
        path = Path(path)
        key = _lap_cache.CacheKey.for_path(path) if cache else None
        preamble = read_preamble(path)
        cached = _lap_cache.load(key) if key is not None else None
        raw = cached.raw() if cached is not None else None
        if raw is None or _guessed_text_columns(raw):
            # Also reread entries made when pandas could turn a car id into a number.
            raw = _read_capture(path)
            cached = None
        inst = cls(
            raw=raw,
            car=_resolve_car(car, raw),
            source_path=path,
            schema_version=preamble.schema_version,
            meta=dict(preamble.meta),
        )
        inst._source_key = key
        if cached is not None and cached.signature == inst._enrichment_signature():
            inst._enriched_cache = cached.enriched
        return inst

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

    @cached_property
    def is_basic_outsim(self) -> bool:
        """``True`` for a capture made with LFS's basic (64-byte) OutSim packet.

        Without ``OutSim Opts`` LFS sends position, velocity, acceleration
        and attitude only. Such a capture has no per-wheel channels (load,
        slip, suspension, tyre temperature), no driver inputs from OutSim,
        no steering torque and no lap distance: none of those columns is
        in :attr:`raw`, nothing is derived from them, and
        ``axis.available`` is ``False``, so the lap can be drawn by time
        but not by distance, compared or cut in sectors. A UI can say so
        with this flag.
        """
        if self.is_empty:
            return False
        return not any(
            column.startswith("wheel_") or column in _OUTSIM2_COLUMNS for column in self.raw.columns
        )

    @property
    def is_empty(self) -> bool:
        """``True`` when the capture has no samples at all.

        An empty file, one with only its header, or a capture that was
        stopped before the first sample. Such a lap loads without error
        and every view of it is empty; check this before drawing it.
        """
        return len(self.raw) == 0

    @property
    def enriched(self) -> pd.DataFrame:
        """Enriched DataFrame (raw plus the derived channels). Cached."""
        if self._enriched_cache is None:
            self._enriched_cache = enrich_dataframe(self.raw, self.car)
            # Persist on first compute so the next process to open the
            # same CSV gets a warm hit. Not after ``reset_cache``: the raw
            # frame may have been edited and no longer matches the file.
            # Nor for a capture without samples: there is nothing to save.
            if self._source_key is not None and not self._raw_edited and not self.is_empty:
                _lap_cache.save(
                    self._source_key,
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
        declared = self.meta.get("track")
        if isinstance(declared, str) and declared.strip():
            return declared.strip().upper()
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

    @cached_property
    def elapsed_s(self) -> np.ndarray:
        """Seconds since the first sample of the file, one value per sample (cached).

        The time axis of the Studio charts, and the one the map and
        elevation docks read a cursor by time with: 0 is the first sample
        that has a time stamp, whatever the file knows about position.
        It differs from :attr:`time_s` by a constant, the lap-clock time
        of that first sample (negative for a file that starts on the
        grid, a fraction of a second for one cut just after the line).
        """
        clock = self.time_s
        timed = clock[np.isfinite(clock)]
        return clock - float(timed[0]) if timed.size else clock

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
    def facts(self) -> LapFacts:
        """What this capture is: a lap or a session, whole or not, how long.

        Cached. What the file's preamble declares (:attr:`meta`) wins;
        everything it does not say is worked out from the samples. The
        capture catalog shows the same record for a file it has not
        loaded.
        """
        return _describe(self)

    @property
    def is_race_start(self) -> bool:
        """``True`` if the lap starts from the grid (or from a standstill).

        Either the car is all but stationary somewhere in the first 10
        seconds of the file (measured with the speed over the ground: the
        speedometer follows the wheels and drops to zero when they lock),
        or LFS did not move the travelled distance until the timing line,
        which can come a few metres before the track ruler wraps.

        The run to the line of such a lap is the launch, not the end of a
        flying lap, and its lap time counts from the green light:
        :class:`StintTelemetry` leaves it out of averages and trends.
        """
        return self.facts.is_race_start

    @property
    def is_flying(self) -> bool:
        """``True`` for a lap whose time and sectors are representative.

        A lap file (not a session), holding the lap from the finish line
        to the next crossing, not started from the grid. Only these laps
        enter averages, trends and the theoretical best.
        """
        return self.facts.is_flying

    @cached_property
    def written_at(self) -> float | None:
        """When the capture was written (POSIX time), to order captures.

        The ``created_utc`` of the preamble when it has one, else the
        modification time of the file; ``None`` for a lap that is not a
        file.
        """
        declared = _parse_utc(self.meta.get("created_utc"))
        if declared is not None:
            return declared
        if self.source_path is None:
            return None
        try:
            return float(self.source_path.stat().st_mtime)
        except OSError:
            return None

    @cached_property
    def summary(self) -> dict[str, Any]:
        """Compact dict of headline numbers for UI / list views.

        The keys of :attr:`facts` (``kind``, ``lap_index``, ``complete``,
        ``lap_time_s`` with its ``lap_time_source``, ``distance_m``, ...)
        plus the peaks of the lap and its fuel. ``lap_time_s`` is the time
        LFS reported for the lap whenever the file has it; ``distance_m``
        is the length of the lap on the track ruler. ``lap_index`` is the
        number of the lap in its session (the one in the file name or in
        the preamble). Keys without a value are left out, except ``car``.

        ``basic_outsim`` says the capture was made with the basic OutSim
        packet (see :attr:`is_basic_outsim`).

        Fuel is in fractions of the tank, the unit of the ``fuel``
        channel: ``fuel_start_frac``, ``fuel_end_frac`` and
        ``fuel_used_frac`` (0..1; absent on a lap with a refuel, which
        has ``refuel`` set instead).

        ``pit_in_lap`` says the car stopped at its box during the lap, and
        ``pit_stop_at`` how far along the lap that was (0 at the start of
        the file, 1 at its end).
        """
        df = self.raw
        facts = self.facts
        out: dict[str, Any] = {
            key: value for key, value in asdict(facts).items() if value is not None
        }
        out.setdefault("car", None)
        out["schema_version"] = self.schema_version
        out["basic_outsim"] = bool(self.is_basic_outsim)
        out.update(fuel_of_the_lap(df))
        speed = _speed_over_ground(df)
        if speed is not None and np.isfinite(speed).any():
            out["top_speed_kmh"] = float(np.nanmax(speed) * SPEED_MS_TO_KMH)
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
        if "ctx_pit_stop_count" in df and len(df):
            pc = pd.to_numeric(df["ctx_pit_stop_count"], errors="coerce")
            pc = pc.dropna()
            if not pc.empty:
                p_start = int(pc.iloc[0])
                p_end = int(pc.iloc[-1])
                out["pit_count_end"] = p_end
                out["pit_in_lap"] = bool(p_end > p_start)
                if p_end > p_start:
                    # Where the car stopped at its box, to tell the lap into
                    # the pits from the lap out of them (lap_averages).
                    counts = pd.to_numeric(df["ctx_pit_stop_count"], errors="coerce")
                    stopped = np.flatnonzero(counts.to_numpy(dtype=float) > p_start)
                    where = _share_driven(df, int(stopped[0]), speed)
                    if where is not None:
                        out["pit_stop_at"] = where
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


# Columns of a capture file that hold text (the ones of ``TEXT_COLUMNS``
# that the schema has; the others are derived).
_RAW_TEXT_COLUMNS: tuple[str, ...] = (
    "car",
    "ctx_track",
    "ctx_view_car",
    "ctx_lfs_version",
    "ctx_view_last_hlv_name",
    "ctx_view_tyre_compounds",
)


def _guessed_text_columns(df: pd.DataFrame) -> list[str]:
    """Text columns that came out as numbers (``012345`` read as 12345)."""
    return [
        column
        for column in _RAW_TEXT_COLUMNS
        if column in df.columns
        and pd.api.types.is_numeric_dtype(df[column])
        and df[column].notna().any()
    ]


def _read_capture(path: Path) -> pd.DataFrame:
    """The table of a capture file, typed: text as text, the rest as numbers.

    * A file with no table at all (empty, or only its preamble) gives an
      empty table instead of an error.
    * The car is text even when it looks like a number: a mod is named by
      six hexadecimal digits, and pandas reads ``012345`` as 12345 and
      ``12e345`` as infinity. Such columns are read again as text.
    * A cell of a numeric column that is not a number (the half-written
      last row of a capture that was killed) is a missing sample.
    """
    try:
        df = read_csv_dataframe(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()
    guessed = _guessed_text_columns(df)
    if guessed:
        text = pd.read_csv(path, comment="#", encoding="utf-8-sig", usecols=guessed, dtype=str)
        if len(text) == len(df):
            for column in guessed:
                df[column] = text[column].to_numpy()
    return coerce_numeric_columns(df)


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


# ---------------------------------------------------------------------------
# What a capture is: kind, completeness, lap time
# ---------------------------------------------------------------------------

_LAP_NAME = re.compile(r"_lap(\d+)$", re.IGNORECASE)
_KINDS = (KIND_LAP, KIND_SESSION, KIND_IMPORT)

# A lap that LFS timed differs from the same lap measured on the ruler by
# hundredths of a second (the ruler does not start exactly on the timing
# line). Further apart than this, the time in the file is another lap's.
_OFFICIAL_TOLERANCE_S = 0.1
# Without positions the only check is the time the rows cover, and the file
# is cut when LFS reports the lap, which takes a moment.
_OFFICIAL_TOLERANCE_NO_POSITION_S = 1.0
# A file with one whole lap is still a lap while what was driven around it
# is short (the run from the grid, the metres after the line).
_FRAGMENTS_MAX_FRACTION = 0.25
# "Standing" for the race-start test, and how far into the file it looks.
_STANDING_SPEED_MS = 1.0
_STANDING_WINDOW_S = 10.0
# The travelled distance only says "first lap of a race" over a real stretch.
_MIN_BODY_FOR_STILL_TRAVEL_M = 100.0


def lap_index_from_name(path: str | Path | None) -> int | None:
    """Lap number in a capture's file name (``..._lap07.csv`` gives 7)."""
    if path is None:
        return None
    found = _LAP_NAME.search(Path(path).stem)
    return int(found.group(1)) if found else None


def _parse_utc(value: Any) -> float | None:
    """ISO 8601 text (``created_utc``) as POSIX seconds; ``None`` if it is not."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        moment = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.timestamp()


def _first_text(df: pd.DataFrame, column: str) -> str | None:
    """First non-empty value of a text column."""
    if column not in df.columns or not len(df):
        return None
    values = df[column].dropna().astype(str).str.strip()
    values = values[values != ""]
    return str(values.iloc[0]) if not values.empty else None


def _positive(value: Any) -> float | None:
    """``value`` as a positive finite float, else ``None`` (booleans are not numbers)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if np.isfinite(number) and number > 0.0 else None


def _last_positive(df: pd.DataFrame, column: str) -> float | None:
    """Last finite, positive value of a numeric column."""
    if column not in df.columns:
        return None
    values = pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)
    values = values[np.isfinite(values) & (values > 0.0)]
    return float(values[-1]) if values.size else None


def _speed_over_ground(df: pd.DataFrame) -> np.ndarray | None:
    """How fast the car moves, one value per row.

    The OutSim ground speed; rows (or files) without it fall back to the
    speedometer, which follows the wheels. ``None`` when there is neither.
    """
    ground = ground_speed_ms(df)
    speedo = (
        pd.to_numeric(df["speed_ms"], errors="coerce").to_numpy(dtype=float)
        if "speed_ms" in df.columns
        else None
    )
    if ground is None:
        return speedo
    if speedo is None:
        return ground
    return np.where(np.isfinite(ground), ground, speedo)


def _share_driven(df: pd.DataFrame, row: int, speed: np.ndarray | None) -> float | None:
    """How much of the way of the file has been driven at ``row``, from 0 to 1.

    By the distance covered (speed over time), which does not depend on the
    track ruler: what the ruler says inside the pit lane is not relied on.
    """
    if speed is None or "time_ms" not in df.columns or len(df) < 2:
        return None
    time_s = pd.to_numeric(df["time_ms"], errors="coerce").to_numpy(dtype=float) / 1000.0
    step = np.clip(np.diff(time_s, prepend=time_s[0]), 0.0, None)
    driven = np.cumsum(np.nan_to_num(speed) * np.nan_to_num(step))
    whole = float(driven[-1])
    if not np.isfinite(whole) or whole <= 0.0:
        return None
    return float(driven[row] / whole)


# The fuel level never rises while driving: a step up of more than this
# fraction of the tank between two samples is a refuel.
_REFUEL_STEP_FRAC = 0.001


def fuel_of_the_lap(df: pd.DataFrame) -> dict[str, Any]:
    """Fuel at both ends of the table and what was used, in fractions of the tank.

    A table with a refuel in it has no ``fuel_used_frac``: its two ends do
    not say what was burnt.
    """
    if "fuel" not in df.columns or not len(df):
        return {}
    level = pd.to_numeric(df["fuel"], errors="coerce").to_numpy(dtype=float)
    level = level[np.isfinite(level)]
    if not level.size:
        return {}
    out: dict[str, Any] = {
        "fuel_start_frac": float(level[0]),
        "fuel_end_frac": float(level[-1]),
        "refuel": bool(level.size > 1 and float(np.diff(level).max()) > _REFUEL_STEP_FRAC),
    }
    if not out["refuel"]:
        out["fuel_used_frac"] = max(float(level[0] - level[-1]), 0.0)
    return out


def _still_travel_to_line(ruler: np.ndarray, travelled: np.ndarray) -> bool:
    """LFS does not move the distance until the first timed crossing of a race.

    It reads 0 in the first race since LFS started. After a restart, or in a
    later race, it stays where the drive before left it: 2067.3 m all the way
    round, for instance (LFS 0.8D).
    """
    known = travelled[np.isfinite(travelled)]
    if not known.size:
        return False
    # The readings that do not move must cover the lap. A few isolated ones
    # in an otherwise empty channel say nothing about the start.
    still = ruler[(travelled == known[0]) & np.isfinite(ruler)]
    if still.size < 2 or still[-1] - still[0] <= _MIN_BODY_FOR_STILL_TRAVEL_M:
        return False
    if (
        still[0] - np.nanmin(ruler) > EDGE_REACH_M
        or np.nanmax(ruler) - still[-1] > EDGE_REACH_M
        or np.any(np.abs(np.diff(still)) > EDGE_REACH_M)
    ):
        return False
    # When the timing line comes first, the last few samples already
    # report metres of the next lap. Only allow that short tail.
    moving = np.flatnonzero(known != known[0])
    if not moving.size:
        return True
    tail = known[moving[0] :]
    return bool(tail[0] > 0 and tail[-1] <= EDGE_REACH_M and np.all(np.diff(tail) >= 0))


def _starts_from_the_grid(lap: LapTelemetry) -> bool:
    """See :attr:`LapTelemetry.is_race_start`."""
    df = lap.raw
    if not len(df):
        return False
    speed = _speed_over_ground(df)
    if speed is not None and "time_ms" in df.columns:
        stamps = pd.to_numeric(df["time_ms"], errors="coerce").to_numpy(dtype=float)
        timed = stamps[np.isfinite(stamps)]
        if timed.size:
            early = speed[stamps < timed[0] + _STANDING_WINDOW_S * 1000.0]
            early = early[np.isfinite(early)]
            if early.size and float(early.min()) < _STANDING_SPEED_MS:
                return True
    axis = lap.axis
    if axis.source == RULER_COLUMN and TRAVELLED_COLUMN in df.columns:
        travelled = pd.to_numeric(df[TRAVELLED_COLUMN], errors="coerce").to_numpy(dtype=float)
        return _still_travel_to_line(axis.position_m[axis.body], travelled[axis.body])
    return False


def _kind_from_content(lap: LapTelemetry, name_index: int | None) -> str:
    """Lap or session, for a file whose preamble does not say."""
    df = lap.raw
    axis = lap.axis
    whole_laps = max(int(axis.crossings.size) - 1, 0) if axis.available else 0
    if whole_laps >= 2:
        return KIND_SESSION
    if "ctx_view_lap_count" in df.columns:
        # The lap counter of the driver: more than two values in one file
        # means the file went through more than one lap.
        counts = pd.to_numeric(df["ctx_view_lap_count"], errors="coerce").dropna().unique()
        if counts.size > 2:
            return KIND_SESSION
    length = axis.track_length_m
    if whole_laps == 1 and name_index is None and length:
        finite = axis.position_m[np.isfinite(axis.position_m)]
        around = max(-float(finite.min()), 0.0) + max(float(finite.max()) - length, 0.0)
        if around > _FRAGMENTS_MAX_FRACTION * length:
            return KIND_SESSION
    return KIND_LAP


def _lap_time(
    lap: LapTelemetry, *, complete: bool, race_start: bool, duration_s: float | None
) -> tuple[float | None, str | None]:
    """Lap time of a lap file and where it comes from (see :class:`LapFacts`)."""
    declared = _positive(lap.meta.get("lap_time_ms"))
    if declared is not None:
        return declared / 1000.0, LAP_TIME_OFFICIAL
    if not complete:
        return None, None
    measured: float | None = None
    length = lap.axis.track_length_m
    if length and lap.lap_span is not None:
        line_to_line = float(lap.progress.time_at(length) - lap.progress.time_at(0.0))
        if np.isfinite(line_to_line) and line_to_line > 0.0:
            measured = line_to_line
    reported_ms = _last_positive(lap.raw, "ctx_view_last_lap_ms")
    if reported_ms is not None:
        reported = reported_ms / 1000.0
        reference = measured if measured is not None else duration_s
        tolerance = (
            _OFFICIAL_TOLERANCE_S if measured is not None else _OFFICIAL_TOLERANCE_NO_POSITION_S
        )
        # The clock of a race's first lap starts at the green light, before
        # the car reaches the line: that lap is longer than what the file
        # shows between crossings, never shorter.
        if (
            reference is None
            or abs(reported - reference) <= tolerance
            or (race_start and reported > reference - tolerance)
        ):
            return reported, LAP_TIME_OFFICIAL
    if measured is not None:
        return measured, LAP_TIME_MEASURED
    if duration_s is not None:
        return duration_s, LAP_TIME_DURATION
    return None, None


def _describe(lap: LapTelemetry) -> LapFacts:
    """Work out the :class:`LapFacts` of ``lap``."""
    df = lap.raw
    meta = lap.meta
    axis = lap.axis
    samples = len(df)

    start_ms: float | None = None
    duration: float | None = _positive(meta.get("duration_s"))
    if "time_ms" in df.columns and samples:
        stamps = pd.to_numeric(df["time_ms"], errors="coerce").to_numpy(dtype=float)
        timed = stamps[np.isfinite(stamps)]
        if timed.size:
            start_ms = float(timed[0])
            if duration is None:
                # Every row stands for one sample period, the last one too.
                period = float(np.median(sample_period_s(df).to_numpy(dtype=float)))
                duration = float(timed[-1] - timed[0]) / 1000.0 + period

    name_index = lap_index_from_name(lap.source_path)
    declared_index = meta.get("lap_index")
    lap_index = (
        int(declared_index)
        if isinstance(declared_index, int) and not isinstance(declared_index, bool)
        else name_index
    )
    declared_kind = meta.get("kind")
    kind = declared_kind if declared_kind in _KINDS else _kind_from_content(lap, name_index)
    car = meta.get("car") if isinstance(meta.get("car"), str) else None
    car = (car or "").strip() or _first_text(df, "car")

    if kind == KIND_SESSION:
        finite = axis.position_m[np.isfinite(axis.position_m)]
        whole_laps = max(int(axis.crossings.size) - 1, 0) if axis.available else 0
        return LapFacts(
            kind=kind,
            lap_index=lap_index,
            complete=False,
            is_race_start=False,
            lap_time_s=None,
            lap_time_source=None,
            duration_s=duration,
            distance_m=float(finite.max() - finite.min()) if finite.size else None,
            laps=whole_laps,
            samples=samples,
            start_time_ms=start_ms,
            car=car,
            track=lap.track,
        )

    span = lap.lap_span
    length = axis.track_length_m
    declared_complete = meta.get("complete")
    if isinstance(declared_complete, bool):
        complete = declared_complete
    elif not samples:
        complete = False
    elif span is None or not length:
        complete = True  # nothing in the file says otherwise
    else:
        complete = span[0] <= 1e-6 and span[1] >= length - 1e-6
    race_start = _starts_from_the_grid(lap)
    lap_time, source = _lap_time(lap, complete=complete, race_start=race_start, duration_s=duration)
    return LapFacts(
        kind=kind,
        lap_index=lap_index,
        complete=complete,
        is_race_start=race_start,
        lap_time_s=lap_time,
        lap_time_source=source,
        duration_s=duration,
        distance_m=float(span[1] - span[0]) if span is not None else None,
        laps=1,
        samples=samples,
        start_time_ms=start_ms,
        car=car,
        track=lap.track,
    )
