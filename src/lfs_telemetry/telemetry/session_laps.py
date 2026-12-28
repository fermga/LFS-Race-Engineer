"""The laps of the session under way, each reduced to what a page compares.

A lap file holds a hundred samples a second of every channel: megabytes.
The race engineer's page of Observer lists the laps of the session while
it is driven and compares two of them, also over the Internet, so each
lap is read once, when it has been written, and reduced here to a
:class:`LapDigest`:

* the figures of the lap for a list: its time, its sectors, the fuel it
  used, the temperature its tyres ended with;
* what it did in each corner (:mod:`.corner_report`);
* a few channels at even steps of lap position (:func:`lap_grid`): the
  lap clock, speed, pedals, steering, gear, the path driven and what the
  worst tyre was doing.

The best lap of another car, which is known only by the places it was seen
at (:mod:`.car_laps`), is reduced to the same document with what those
tell (:func:`rival_document`): the lap clock, the speed and the path, and
its corners without the pedals. A lap of the driver is compared with it
as with one of his own.

Everything in a digest belongs to one lap. What takes two laps (the time
gained along the lap, corner by corner) is a subtraction of two digests,
which the page does: any two laps of the session can be compared without
reading a file again.

:class:`SessionLaps` takes the laps in as they are written, hands each
one out once as a document and keeps only its line of the list. It puts
the laps in the order driven, tells the stints apart (practice,
qualifying and a race are three) and says what a stint table says about
the one under way (:func:`stint_figures`).

Where the figures come from
---------------------------
From the functions of the Studio tabs, so that the page and Studio agree:
the lap position and the lap clock of :class:`.lap.LapTelemetry`, the
corners of :mod:`.corners`, the corner figures and the zones of
:mod:`.corner_report`, the laps that count of :mod:`.lap_averages`. One
difference, on purpose: the sectors are the split times LFS reported (the
ones the live timing shows), not times read off the samples at the split
lines, so that they add up to the lap time of LFS.

No Qt and nothing written. The documents are plain ``dict`` values ready
for ``json.dumps``: numbers, lists, and ``None`` where a lap has no value.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .car_laps import CarLap
from .catalog import chronological
from .constants import SPEED_MS_TO_KMH
from .corner_report import (
    CornerFigures,
    CornerLike,
    corner_table,
    slowing_points,
    zone_times,
    zones,
)
from .corners import Corner, corners_of
from .lap import LAP_TIME_OFFICIAL, LapTelemetry, _last_positive
from .lap_averages import pit_lap_numbers, stint_lap_numbers
from .session_naming import without_lap_index
from .track.loader import cached_track_geometry
from .track_map import PAINT_SPEED, LapTrace, TrackAxis, lap_trace, line_paint, worst_tyre_band

__all__ = [
    "MAX_POINTS",
    "STEP_M",
    "LapDigest",
    "SessionLaps",
    "digest_lap",
    "lap_grid",
    "official_sectors_ms",
    "rival_document",
    "stint_figures",
]

#: Metres between two points of the channels of a digest ...
STEP_M = 2.0
#: The lap of the table of a track and the one the laps of a session are read
#: along are the same length to this (m), or the track is another.
SAME_LENGTH_M = 0.5
#: ... and the most points a lap gets: a longer lap is cut in longer steps.
MAX_POINTS = 2000

_SPLIT_COLUMNS = (
    "ctx_view_last_split1_ms",
    "ctx_view_last_split2_ms",
    "ctx_view_last_split3_ms",
)
_DEG = 180.0 / math.pi


def lap_grid(length_m: float) -> np.ndarray:
    """Lap positions from the finish line to the next crossing, at even steps.

    Every :data:`STEP_M`, or further apart on a track so long that it
    would take more than :data:`MAX_POINTS`. The first is 0 and the last
    is ``length_m``, so two laps of one track are read at the same places.
    """
    points = min(max(math.ceil(float(length_m) / STEP_M) + 1, 2), MAX_POINTS)
    return np.linspace(0.0, float(length_m), points)


def official_sectors_ms(lap: LapTelemetry) -> tuple[int, ...] | None:
    """The sectors of ``lap`` as LFS timed them, in milliseconds.

    LFS reports each split as a time since the lap began, and the lap
    time at the line: the sectors are what lies between them, so they
    add up to the lap time. ``None`` for a lap without the lap time of
    LFS, on a track without splits, and when the splits the file holds do
    not grow up to the lap time (they are then not all of this lap).
    """
    facts = lap.facts
    if facts.lap_time_source != LAP_TIME_OFFICIAL or facts.lap_time_s is None:
        return None
    edges = [0]
    for column in _SPLIT_COLUMNS:
        split = _last_positive(lap.raw, column)
        if split is None:
            break
        edges.append(round(split))
    edges.append(round(facts.lap_time_s * 1000.0))
    if len(edges) < 3 or any(b <= a for a, b in itertools.pairwise(edges)):
        return None
    return tuple(b - a for a, b in itertools.pairwise(edges))


@dataclass(frozen=True, slots=True)
class LapDigest:
    """One lap of a session, reduced (see the module docstring).

    ``traces`` holds one list per channel, all as long as the grid of the
    lap (:func:`lap_grid` of ``length_m``): ``t`` (the lap clock, ms),
    ``speed`` (km/h), ``throttle`` and ``brake`` (%), ``steer`` (degrees of
    the steered wheels), ``gear`` (-1 reverse, 0 neutral), ``x`` / ``y``
    (the path driven, metres) and ``tyre`` (the band of the tyre that is
    worst off over the stretch that begins at each point, 1 to 4: see
    :func:`.track_map.worst_tyre_band`). A channel the capture lacks is
    left out.

    ``speed_scale`` are the two ends, in km/h, of the colour scale the map
    of Studio paints this lap by its speed with (:func:`.track_map.line_paint`).

    ``corners`` has one entry per corner of the track, in driving order,
    ``None`` for a corner the lap does not cover; ``zones_s`` the seconds
    over each zone of :func:`.corner_report.zones`.
    """

    #: Number of the lap in its session (the one in the file name).
    lap: int | None
    time_ms: int
    #: The lap time is the one LFS reported (else measured in the file).
    official: bool
    #: A whole lap started at speed: the kind that sets a best.
    flying: bool
    race_start: bool
    #: The car stopped at its box during the lap.
    pit_in: bool
    sectors_ms: tuple[int, ...] | None
    fuel_used_frac: float | None
    fuel_end_frac: float | None
    refuel: bool
    top_kmh: float | None
    length_m: float
    speed_scale: tuple[float, float] | None
    traces: dict[str, list[Any]]
    corners: tuple[dict[str, Any] | None, ...]
    zones_s: tuple[float | None, ...]
    #: What orders the laps of a session (see :func:`.catalog.chronological`).
    order: tuple[Any, ...] = ()
    #: How far along the lap that stop was, from 0 to 1 (see :mod:`.lap_averages`).
    pit_at: float | None = None

    @property
    def time_s(self) -> float:
        return self.time_ms / 1000.0

    def entry(self) -> dict[str, Any]:
        """The lap as a line of a list of laps."""
        return {
            "lap": self.lap,
            "time_ms": self.time_ms,
            "official": self.official,
            "flying": self.flying,
            "race_start": self.race_start,
            "pit_in": self.pit_in,
            "sectors_ms": None if self.sectors_ms is None else list(self.sectors_ms),
            "fuel_used_pct": _percent(self.fuel_used_frac),
            "fuel_end_pct": _percent(self.fuel_end_frac),
            "refuel": self.refuel,
            "top_kmh": None if self.top_kmh is None else round(self.top_kmh, 1),
        }

    def document(self) -> dict[str, Any]:
        """Everything the page needs to draw the lap and compare it with another."""
        return {
            **self.entry(),
            "length_m": round(self.length_m, 2),
            "points": len(self.traces.get("t", ())),
            "speed_scale": None if self.speed_scale is None else list(self.speed_scale),
            "traces": self.traces,
            "corners": list(self.corners),
            "zones_s": list(self.zones_s),
        }

    def line(self) -> LapDigest:
        """The lap without its channels and corners: what a list and a stint table need."""
        return replace(self, traces={}, corners=(), zones_s=())

    @property
    def session(self) -> tuple[str, str] | None:
        """What the laps of one stint share: their folder and their name but the lap number."""
        path = self.order[0] if self.order else None
        if not isinstance(path, Path):
            return None
        return (str(path.parent).casefold(), without_lap_index(path.stem).casefold())


def _percent(fraction: float | None) -> float | None:
    return None if fraction is None else round(fraction * 100.0, 2)


def _listed(values: np.ndarray, digits: int) -> list[Any]:
    """``values`` as a list for JSON: rounded, ``None`` where there is no value."""
    rounded = np.round(np.asarray(values, dtype=float), digits)
    if digits <= 0:
        return [int(v) if math.isfinite(v) else None for v in rounded.tolist()]
    return [v if math.isfinite(v) else None for v in rounded.tolist()]


def _finite(value: Any) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _channel(lap: LapTelemetry, names: Iterable[str]) -> str | None:
    """The first of ``names`` that ``lap`` has with values."""
    table = lap.enriched
    for name in names:
        if name in table.columns and pd.to_numeric(table[name], errors="coerce").notna().any():
            return name
    return None


def _held(lap: LapTelemetry, column: str, grid: np.ndarray) -> np.ndarray:
    """``column`` at ``grid`` as it was at the sample before: a gear is not interpolated."""
    progress = lap.progress
    # A gear is a whole number that can be missing: pandas 2.1 does not turn such a gap
    # into a number unless it is told which.
    values = pd.to_numeric(lap.enriched[column], errors="coerce").to_numpy(
        dtype=float, na_value=np.nan
    )
    at = np.searchsorted(progress.position_m, grid, side="right") - 1
    return values[progress.index[np.clip(at, 0, len(progress) - 1)]]


def _worst_tyre(lap: LapTelemetry, grid: np.ndarray) -> list[Any] | None:
    """What the worst tyre does over each stretch that begins at a point of ``grid``.

    The worst of the samples of the stretch, as the painted map of Studio
    takes it: a lock-up of a tenth of a second must not fall between two
    points. The last point repeats the stretch before it, and a stretch
    no sample fell in takes the one before. ``None`` when the capture has
    no tyre data.
    """
    band = worst_tyre_band(lap.enriched)
    if band is None or grid.size < 2:
        return None
    progress = lap.progress
    position = np.asarray(progress.position_m, dtype=float)
    inside = (position >= grid[0]) & (position <= grid[-1])
    stretch = np.clip(np.searchsorted(grid, position[inside], side="right") - 1, 0, grid.size - 2)
    values = np.nan_to_num(band[np.asarray(progress.index)[inside]], nan=0.0)
    worst = np.zeros(grid.size)
    np.maximum.at(worst, stretch, values)
    held = np.bincount(stretch, minlength=grid.size) > 0
    worst = worst[np.maximum.accumulate(np.where(held, np.arange(grid.size), 0))]
    return _listed(np.where(worst > 0.0, worst, np.nan), 0)


def _speed_scale(lap: LapTelemetry, trace: LapTrace) -> tuple[float, float] | None:
    paint = line_paint(PAINT_SPEED, lap, trace)
    return None if paint is None else (float(paint.low), float(paint.high))


def _traces(lap: LapTelemetry, grid: np.ndarray, trace: LapTrace) -> dict[str, list[Any]]:
    out: dict[str, list[Any]] = {"t": _listed(lap.progress.time_at(grid) * 1000.0, 0)}
    # The speed over the ground, else the one of the speedometer, which
    # follows the wheels: the choice of the corner figures.
    speed = _channel(lap, ("ground_speed_ms", "speed_ms"))
    if speed:
        out["speed"] = _listed(lap.resample(speed, grid) * SPEED_MS_TO_KMH, 1)
    # The pedals as the dashboard reports them, else as OutSim does.
    for throttle, brake in (("throttle", "brake"), ("input_throttle", "input_brake")):
        if _channel(lap, (throttle,)) and _channel(lap, (brake,)):
            out["throttle"] = _listed(lap.resample(throttle, grid) * 100.0, 0)
            out["brake"] = _listed(lap.resample(brake, grid) * 100.0, 0)
            break
    if _channel(lap, ("input_steer",)):
        out["steer"] = _listed(lap.resample("input_steer", grid) * _DEG, 1)
    if _channel(lap, ("gear_lfs",)):
        out["gear"] = _listed(_held(lap, "gear_lfs", grid), 0)
    position, x, y = trace.path_by_position()
    if position.size >= 2:
        out["x"] = _listed(np.interp(grid, position, x), 1)
        out["y"] = _listed(np.interp(grid, position, y), 1)
    tyre = _worst_tyre(lap, grid)
    if tyre is not None:
        out["tyre"] = tyre
    return out


def _slowing(
    grid: np.ndarray, traces: dict[str, list[Any]], corners: Sequence[CornerLike]
) -> list[float | None]:
    """Where the lap of ``traces`` began to slow down for each corner, by its speed alone."""
    speed = traces.get("speed")
    if speed is None:
        return [None] * len(corners)
    kmh = np.array([math.nan if value is None else value for value in speed], dtype=float)
    return slowing_points(grid, kmh, corners)


def _before_apex(corner: CornerLike, place_m: float | None) -> float | None:
    return None if place_m is None else round(corner.apex_m - place_m, 1)


def _corner(
    corner: CornerLike, figures: CornerFigures | None, slows_at_m: float | None
) -> dict[str, Any] | None:
    if figures is None:
        return None
    brake, floored = figures.brake_from_m, figures.full_throttle_from_m
    return {
        "n": corner.number,
        "entry_kmh": round(figures.entry_kmh, 1),
        "min_kmh": round(figures.min_kmh, 1),
        "exit_kmh": round(figures.exit_kmh, 1),
        # As the corner table of Studio reads them: metres before the apex
        # and metres after it.
        "brake_m": _before_apex(corner, brake),
        "floored_m": None if floored is None else round(floored - corner.apex_m, 1),
        # Where the speed began to fall, pedal or not: what can be set
        # beside a car of which only the speed is known.
        "slows_m": _before_apex(corner, slows_at_m),
        "locked_s": round(figures.locked_s, 2),
        "spinning_s": round(figures.spinning_s, 2),
        "sliding_front_s": round(figures.sliding_front_s, 2),
        "sliding_rear_s": round(figures.sliding_rear_s, 2),
        "time_ms": round(figures.time_s * 1000.0),
    }


def digest_lap(
    lap: LapTelemetry, corners: Sequence[CornerLike], *, length_m: float | None = None
) -> LapDigest | None:
    """Reduce ``lap``; ``None`` for a file that is not a whole, timed lap.

    A whole-session file, a lap cut short, an out-lap that joins the
    track after the line and a capture without lap position are not laps
    to list or to compare: Studio shows them, the page does not.

    ``corners`` are the corners of the track, the same for every lap of
    a session (:func:`.corners.corners_of` of any of them on a track the
    application knows). ``length_m`` is the length of the lap its
    channels are read along; by default the one ``lap`` knows. A track
    the application has no table for is measured in each file, to the
    centimetre: the laps of a session must be given one length to be
    read at the same places.
    """
    facts = lap.facts
    length = length_m or lap.axis.track_length_m
    if (
        facts.is_session
        or not facts.complete
        or facts.lap_time_s is None
        or not length
        or not lap.progress.available
    ):
        return None
    summary = lap.summary
    grid = lap_grid(float(length))
    trace = lap_trace(lap)
    ordered = sorted(corners, key=lambda corner: corner.start_m)
    rows = corner_table([lap], ordered)
    over_zones = zone_times(lap, zones(ordered, float(length)))
    traces = _traces(lap, grid, trace)
    slows = _slowing(grid, traces, ordered)
    return LapDigest(
        lap=facts.lap_index,
        time_ms=round(facts.lap_time_s * 1000.0),
        official=facts.lap_time_source == LAP_TIME_OFFICIAL,
        flying=facts.is_flying,
        race_start=facts.is_race_start,
        pit_in=bool(summary.get("pit_in_lap", False)),
        pit_at=_finite(summary.get("pit_stop_at")),
        sectors_ms=official_sectors_ms(lap),
        fuel_used_frac=_finite(summary.get("fuel_used_frac")),
        fuel_end_frac=_finite(summary.get("fuel_end_frac")),
        refuel=bool(summary.get("refuel", False)),
        top_kmh=_finite(summary.get("top_speed_kmh")),
        length_m=float(length),
        speed_scale=_speed_scale(lap, trace),
        traces=traces,
        corners=tuple(
            _corner(corner, row[0], slows_at)
            for corner, row, slows_at in zip(ordered, rows, slows, strict=True)
        ),
        zones_s=tuple(
            round(float(seconds), 3) if math.isfinite(seconds) else None for seconds in over_zones
        ),
        order=(lap.source_path, lap.written_at, facts.start_time_ms, facts.lap_index),
    )


def rival_document(lap: CarLap, corners: Sequence[CornerLike], length_m: float) -> dict[str, Any]:
    """A lap of another car as the document of a lap, with what its places tell.

    The page compares a lap of the driver with it as it compares two of
    his: read at the same places (:func:`lap_grid` of ``length_m``, the
    length the laps of the session are read along) and in the same
    ``corners``. It has the lap clock, the speed and the path driven, and
    of each corner its time, its speeds and where the car began to slow
    down for it (``slows_m``, as in a lap of the driver). Nothing of the
    pedals, the steering, the gear or the tyres: LFS says them of no car
    but the one that is watched.
    """
    grid = lap_grid(length_m)
    along = lap.along_m
    kmh = np.interp(grid, along, lap.kmh)
    ordered = sorted(corners, key=lambda corner: corner.start_m)
    rows: list[dict[str, Any]] = []
    for corner, slows_at in zip(ordered, slowing_points(grid, kmh, ordered), strict=True):
        edges = [corner.start_m, corner.end_m]
        into, out = (float(v) for v in np.interp(edges, along, lap.clock_s))
        entry, leaving = (float(v) for v in np.interp(edges, along, lap.kmh))
        inside = lap.kmh[(along >= corner.start_m) & (along <= corner.end_m)]
        rows.append(
            {
                "n": corner.number,
                "entry_kmh": round(entry, 1),
                "min_kmh": round(min(entry, leaving, *inside.tolist()), 1),
                "exit_kmh": round(leaving, 1),
                "slows_m": _before_apex(corner, slows_at),
                "time_ms": round((out - into) * 1000.0),
            }
        )
    return {
        "lap": lap.number,
        "time_ms": lap.time_ms,
        "driver": lap.driver,
        "length_m": round(length_m, 2),
        "points": int(grid.size),
        "traces": {
            "t": _listed(np.interp(grid, along, lap.clock_s) * 1000.0, 0),
            "speed": _listed(kmh, 1),
            "x": _listed(np.interp(grid, along, lap.x), 1),
            "y": _listed(np.interp(grid, along, lap.y), 1),
        },
        "corners": rows,
    }


def _road_axis(lap: LapTelemetry) -> TrackAxis | None:
    """What the marks of a map are placed along: the road, else the line ``lap`` drove.

    The choice of the map of Studio, with the track tables that come with
    the application: the page needs no LFS folder.
    """
    geometry = cached_track_geometry(lap.track) if lap.track else None
    if geometry is not None and geometry.drive_limits_m is not None:
        return TrackAxis.from_geometry(geometry)
    return TrackAxis.from_trace(lap_trace(lap))


def _numbers(laps: Sequence[LapDigest]) -> list[int]:
    """What each lap is called: its own number, else its place (see ``StintTelemetry``)."""
    own = [lap.lap for lap in laps]
    numbered = [number for number in own if number is not None]
    if len(numbered) == len(own) and all(b > a for a, b in itertools.pairwise(numbered)):
        return numbered
    return list(range(1, len(laps) + 1))


def stint_figures(laps: Sequence[LapDigest]) -> dict[str, Any]:
    """What the stint table of Studio says about ``laps``, given in the order driven.

    Only the laps of the stint proper count (:mod:`.lap_averages`): not
    a launch from the grid, a lap into the pits or the lap out of them.

    ``counted`` are their places in ``laps`` (from 0). ``mean_ms``,
    ``best_ms`` and ``spread_ms`` (the standard deviation) are of their
    lap times; ``trend_ms_per_lap`` is the slope of a line through them,
    positive when the pace drops. ``fuel_pct_per_lap`` is the mean of
    the laps without a refuel and ``fuel_laps`` how many more of them the
    fuel left after the last one lasts. ``theoretical_ms`` adds up the
    best sector of each kind among the flying laps, and ``best_sectors``
    says which place in ``laps`` set each. A figure that cannot be worked
    out is ``None``.
    """
    numbers = _numbers(laps)
    stops = {place: lap.pit_at for place, lap in enumerate(laps, start=1) if lap.pit_in}
    places = stint_lap_numbers(
        len(laps),
        out_laps=[place for place, lap in enumerate(laps, start=1) if not lap.flying],
        pit_laps=pit_lap_numbers(stops, [lap.lap for lap in laps]),
    )
    counted = [laps[place - 1] for place in places]
    out: dict[str, Any] = {
        "counted": [place - 1 for place in places],
        "mean_ms": None,
        "best_ms": None,
        "spread_ms": None,
        "trend_ms_per_lap": None,
        "fuel_pct_per_lap": None,
        "fuel_laps": None,
        "theoretical_ms": None,
        "best_sectors": None,
    }
    if counted:
        times = np.array([lap.time_s for lap in counted])
        out["mean_ms"] = round(float(times.mean()) * 1000.0)
        out["best_ms"] = round(float(times.min()) * 1000.0)
        out["spread_ms"] = round(float(times.std(ddof=0)) * 1000.0)
        along = np.array([numbers[place - 1] for place in places], dtype=float)
        if along.size >= 2 and np.ptp(along) > 0.0:
            out["trend_ms_per_lap"] = round(float(np.polyfit(along, times, 1)[0]) * 1000.0)
        used = [lap.fuel_used_frac for lap in counted if lap.fuel_used_frac is not None]
        left = [lap.fuel_end_frac for lap in counted if lap.fuel_end_frac is not None]
        if used:
            mean_use = sum(used) / len(used)
            out["fuel_pct_per_lap"] = round(mean_use * 100.0, 3)
            if left and mean_use > 1e-8:
                out["fuel_laps"] = round(left[-1] / mean_use, 2)
    best = _best_sectors(laps)
    if best is not None:
        out["theoretical_ms"] = sum(time for time, _place in best)
        out["best_sectors"] = [place for _time, place in best]
    return out


def _best_sectors(laps: Sequence[LapDigest]) -> list[tuple[int, int]] | None:
    """``(time, place)`` of the best sector of each kind among the flying laps."""
    timed = [
        (place, lap.sectors_ms)
        for place, lap in enumerate(laps)
        if lap.flying and lap.sectors_ms is not None
    ]
    if not timed:
        return None
    # The laps of one track have the same sectors: one that has another
    # count was timed on other splits and does not compete.
    count = max(len(sectors) for _place, sectors in timed)
    timed = [(place, sectors) for place, sectors in timed if len(sectors) == count]
    return [min((sectors[k], place) for place, sectors in timed) for k in range(count)]


class SessionLaps:
    """The laps of one car on one track, as a session writes them.

    Feed it every lap file as it is written (:meth:`add`): it hands the
    lap back as a document, once, and keeps only the line of the list, so
    a long race does not grow in memory by its channels. Ask it for the
    list at any time (:meth:`listing`). A lap is known by its ``id``, a
    number that is never given twice.

    The laps share a car and a track; :meth:`accepts` says whether a lap
    belongs with the ones already here. They need not be of one stint:
    each line says which stint it is of, counted from 1 in the order
    driven, so the best lap of qualifying can be compared in the race.
    """

    def __init__(self) -> None:
        self._lines: dict[int, LapDigest] = {}
        self._next = 1
        self._key: tuple[str | None, str | None] | None = None
        self._corners: tuple[Corner, ...] = ()
        self._axis: TrackAxis | None = None
        self._length_m: float | None = None

    def __len__(self) -> int:
        return len(self._lines)

    @property
    def track(self) -> str | None:
        return self._key[0] if self._key else None

    @property
    def car(self) -> str | None:
        return self._key[1] if self._key else None

    def rival(self, lap: CarLap, lap_m: float) -> dict[str, Any] | None:
        """``lap`` of another car as a document to compare the laps here with.

        :func:`rival_document` with the corners and the length of these
        laps. ``lap_m`` is how long the lap was that the car was followed
        along (the table of its track). ``None`` while there is no lap to
        compare it with, and when these are read along another length: they
        are not laps of that track.
        """
        length = self._length_m
        if length is None or abs(lap_m - length) > SAME_LENGTH_M:
            return None
        return rival_document(lap, self._corners, length)

    def accepts(self, lap: LapTelemetry) -> bool:
        """``lap`` was driven with the car and on the track of the laps here (or is the first)."""
        return self._key is None or self._key == (lap.track, lap.facts.car)

    def add(self, lap: LapTelemetry) -> tuple[int, dict[str, Any]] | None:
        """Take in ``lap``. Returns its ``id`` and its document; ``None`` when it is not listed.

        The document is :meth:`LapDigest.document` with the ``id``. It is
        given here and not kept: whoever serves it stores it as it goes
        out. Not listed: a lap of another car or track (:meth:`accepts`)
        and a file that is not a whole, timed lap (:func:`digest_lap`).
        """
        if not self.accepts(lap):
            return None
        # The corners of a track the application knows are the same for
        # every lap. On another track they are those of the first lap
        # taken in, so that "corner 4" stays the same piece of road.
        corners = self._corners if self._key is not None else tuple(corners_of(lap))
        digest = digest_lap(lap, corners, length_m=self._length_m)
        if digest is None:
            return None
        if self._key is None:
            self._key = (lap.track, lap.facts.car)
            self._corners = tuple(sorted(corners, key=lambda corner: corner.start_m))
            self._axis = _road_axis(lap)
            self._length_m = digest.length_m
        lap_id = self._next
        self._next += 1
        self._lines[lap_id] = digest.line()
        return lap_id, {"id": lap_id, **digest.document()}

    def _number_place(self, corner: Corner) -> list[float] | None:
        place = self._axis.outside(corner.apex_m, corner.kind) if self._axis is not None else None
        if place is None:
            return None
        return [round(place[0], 1), round(place[1], 1), round(place[2], 3), round(place[3], 3)]

    def _ordered(self) -> list[tuple[int, LapDigest]]:
        return chronological(list(self._lines.items()), lambda item: item[1].order)

    def listing(self) -> dict[str, Any]:
        """The laps in the order driven, and what those of the last stint add up to.

        ``laps`` are :meth:`LapDigest.entry` with the ``id`` of each and
        the ``stint`` it is of (1, 2, 3... in the order driven). ``stint``
        is :func:`stint_figures` of the laps of the last stint, with its
        places counted in ``laps``. ``corners`` and ``zones`` are the
        corners of the track and the lap cut at them, which the figures
        of every lap refer to. The ``number`` of a corner is where a map
        writes it (:meth:`.track_map.TrackAxis.outside`): a point beside
        the road and the direction that leaves it, ``[x, y, east, north]``.
        """
        ordered = self._ordered()
        length = self._length_m
        stints: list[int] = []
        for place, (_lap_id, digest) in enumerate(ordered):
            same = place > 0 and digest.session == ordered[place - 1][1].session
            stints.append(stints[-1] if same else len(set(stints)) + 1)
        first = stints.index(stints[-1]) if stints else 0
        figures = stint_figures([digest for _lap_id, digest in ordered[first:]])
        figures["counted"] = [first + place for place in figures["counted"]]
        if figures["best_sectors"] is not None:
            figures["best_sectors"] = [first + place for place in figures["best_sectors"]]
        return {
            "track": self.track,
            "car": self.car,
            "length_m": None if length is None else round(length, 2),
            "corners": [
                {
                    "n": corner.number,
                    # Which way it turns: the arrow beside its number in the table.
                    "kind": getattr(corner, "kind", ""),
                    "start_m": round(corner.start_m, 1),
                    "apex_m": round(corner.apex_m, 1),
                    "end_m": round(corner.end_m, 1),
                    "number": self._number_place(corner),
                }
                for corner in self._corners
            ],
            "zones": [
                {"start_m": round(zone.start_m, 1), "end_m": round(zone.end_m, 1), "n": zone.corner}
                for zone in (zones(self._corners, length) if length else ())
            ],
            "laps": [
                {"id": lap_id, "stint": stint, **digest.entry()}
                for (lap_id, digest), stint in zip(ordered, stints, strict=True)
            ],
            "stint": figures,
        }
