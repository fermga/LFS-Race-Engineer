"""The corners of a track, numbered as a driver counts them.

The map writes a number beside every corner, the charts shade them and a
table lists what the car did in each one. All of them ask this module, so
that "corner 4" is the same piece of track everywhere.

:func:`corners_of` gives the corners of the track a lap was driven on;
:func:`corner_at` says which of them a lap position lies in.

Where the corners come from
---------------------------
From the segments of the track (the ``segment_kind`` of every sample of
an enriched lap: "straight", "left" or "right", see
:mod:`lfs_telemetry.telemetry.track.segments`) and its curvature, along
the lap ruler (the lap position of
:mod:`lfs_telemetry.telemetry.lap_position`: metres from the finish line).

* When the track is known, both are those of its own path: the table
  ``racing_lines/<TRACK>_racing.csv``, which is where the enriched
  channels ``segment_kind``, ``segment_id`` and
  ``track_curvature_1_per_m`` are read from. The table is asked, not the
  samples of the lap, which is what makes the answer the same for every
  lap of the track: a lap cut short, an out-lap and a lap driven wide all
  get the same corners with the same numbers.
* A lap on a track the application has no table for is asked for its own
  path: the change of heading per metre of the line driven, smoothed and
  cut in segments by the same function. The rules are the same; the
  numbers are those of that lap.

What a corner is
----------------
The rules are meant to be the ones a driver would give:

* a corner lies in a segment that is a bend ("left" or "right"). It
  begins and ends where the road gets tighter and wider than
  :data:`STRAIGHT_RADIUS_M`, the limit the segments are cut with;
* two bends to the same side are one corner when the road between them
  never opens beyond :data:`OPEN_RADIUS_M` (a long corner that eases in
  the middle, a banked turn with two apexes); with a piece of straight
  between them they are two. A left and a right are always two corners,
  so the two halves of a chicane are counted one by one;
* a **kink** is not a corner: a bend that turns the car less than
  :data:`MIN_TURN_DEG`, or a wide one (its tightest radius is over
  :data:`WIDE_RADIUS_M`) that turns it less than
  :data:`MIN_WIDE_TURN_DEG`. Blackwood has two, both taken flat out: the
  right after the second corner (17 degrees, 160 m of radius) and the
  one onto the pit straight (24 degrees, 175 m);
* number 1 is the first corner that begins after the finish line, and
  the numbers follow the lap. A corner that runs across the line belongs
  to the end of the lap: it is the last one, and its ``apex_m`` or
  ``end_m`` are then beyond the track length, on the lap axis that
  carries on past the line.

Nothing is kept between calls (a track has a few hundred nodes: finding
its corners takes a fraction of a millisecond). No Qt in here.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np

from .lap import LapTelemetry
from .track.loader import cached_track_geometry
from .track.pth import TrackProfile
from .track.segments import segment_labels, segment_track

__all__ = [
    "MIN_TURN_DEG",
    "MIN_WIDE_TURN_DEG",
    "OPEN_RADIUS_M",
    "STRAIGHT_RADIUS_M",
    "WIDE_RADIUS_M",
    "Corner",
    "corner_at",
    "corners_of",
    "track_corners",
]

#: A stretch whose radius is above this is straight: the limit
#: ``segment_track`` cuts the segments with (``straight_radius_m``).
STRAIGHT_RADIUS_M = 250.0
#: Two bends to the same side are one corner unless the road between them
#: opens beyond this radius.
OPEN_RADIUS_M = 400.0
#: A bend that turns the car less than this is a kink, not a corner.
MIN_TURN_DEG = 15.0
#: A bend whose tightest radius is above this is wide ...
WIDE_RADIUS_M = 150.0
#: ... and a wide bend is a corner only if it turns the car this much.
MIN_WIDE_TURN_DEG = 30.0

#: Step of the grid a lap's own path is put on, and the lengths its
#: position and its curvature are smoothed over (a gamepad steers in
#: steps, and a line driven is not a road).
_PATH_STEP_M = 2.0
_PATH_SMOOTH_M = 20.0
_CURVATURE_SMOOTH_M = 30.0

#: Stations within this share of the tightest curvature are the apex.
_APEX_PLATEAU = 0.97


@dataclass(frozen=True, slots=True)
class Corner:
    """One corner of a track.

    Positions are lap positions: metres from the finish line along the
    track ruler, the x axis of the charts by distance.
    """

    number: int  # 1, 2, 3... in driving order from the finish line
    kind: str  # "left" or "right"
    start_m: float  # where the bend begins
    apex_m: float  # where it is tightest
    end_m: float
    radius_m: float  # at the apex


def corners_of(lap: LapTelemetry) -> list[Corner]:
    """The corners of the track ``lap`` was driven on, in driving order.

    From the track's own path when the application knows the track, else
    from the path of the lap (see the module docstring). Empty when there
    is nothing to tell corners from: a track without bends, or an unknown
    track and a lap without lap position.
    """
    known = track_corners(lap.track)
    return _corners_of_own_path(lap) if known is None else known


def track_corners(track: str | None) -> list[Corner] | None:
    """The corners of a track the application knows, in driving order.

    From the track's own path, with no lap: what a map of the circuit
    numbers its bends by. ``None`` for a track the application has no
    table of.
    """
    geometry = cached_track_geometry(track) if track else None
    if geometry is None or geometry.num_nodes < 3:
        return None
    return _corners(
        geometry.s_m,
        geometry.curvature_1_per_m,
        geometry.segment_kind,
        lap_length_m=float(geometry.lap_length_m) if geometry.closed else None,
    )


def corner_at(corners: Sequence[Corner], position_m: float) -> Corner | None:
    """The corner ``position_m`` lies in, from its start to its end; else ``None``."""
    for corner in corners:
        if corner.start_m <= position_m <= corner.end_m:
            return corner
    return None


# ---------------------------------------------------------------------------
# From the segments and the curvature of a path
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _Bend:
    """Stations ``first`` to ``last`` are tighter than the limit, to ``side``."""

    side: float  # +1 left, -1 right
    first: int
    last: int
    start_m: float  # where the radius crosses the limit, between two stations
    end_m: float


def _corners(
    s_m: np.ndarray, curvature: np.ndarray, kinds: np.ndarray, *, lap_length_m: float | None
) -> list[Corner]:
    """Corners of a path given as stations, their curvature and their segment kind.

    Curvature is positive to the left. ``lap_length_m`` is the length of
    the lap when the path is a circuit (the last station joins the
    first), ``None`` for an open path.
    """
    s = np.asarray(s_m, dtype=float)
    k = np.nan_to_num(np.asarray(curvature, dtype=float), nan=0.0)
    labels = np.asarray(kinds)
    side = np.where(labels == "left", 1.0, np.where(labels == "right", -1.0, 0.0))
    if s.size < 3 or not (s.size == k.size == side.size) or not np.all(np.diff(s) > 0.0):
        return []
    limit = 1.0 / STRAIGHT_RADIUS_M
    lap = lap_length_m if lap_length_m and lap_length_m > float(s[-1]) else None
    if lap is not None:
        if side[0] != 0.0 and np.all(side == side[0]):
            # One bend all the way round (a skid pad): it has no beginning.
            apex, radius = _apex(s, side[0] * k, 0, s.size - 1)
            return [Corner(1, _kind(float(side[0])), 0.0, apex, lap, radius)]
        # The lap is a ring: lay it out three times so that a bend across
        # the finish line is found whole, and keep one copy of each.
        s = np.concatenate((s - lap, s, s + lap))
        k, side = np.tile(k, 3), np.tile(side, 3)

    found: list[tuple[float, float, float, float, float]] = []
    for bend in _bridged(_bends(s, k, side, limit), k):
        if lap is not None and not 0.0 <= bend.start_m < lap:
            continue  # another copy of this bend begins inside the lap
        toward = bend.side * k
        first, last = bend.first, bend.last
        # The area under the curvature, by trapezia. Written out because
        # ``numpy.trapezoid`` only exists from NumPy 2.0 and 1.26 is supported.
        along, bent = s[first : last + 1], toward[first : last + 1]
        turn = float(np.sum(0.5 * (bent[1:] + bent[:-1]) * np.diff(along)))
        turn += 0.5 * (limit + toward[first]) * (float(s[first]) - bend.start_m)
        turn += 0.5 * (limit + toward[last]) * (bend.end_m - float(s[last]))
        apex, radius = _apex(s, toward, first, last)
        if _is_corner(math.degrees(turn), radius):
            found.append((bend.start_m, apex, bend.end_m, radius, bend.side))
    found.sort()
    return [
        Corner(number, _kind(side), start, apex, end, radius)
        for number, (start, apex, end, radius, side) in enumerate(found, start=1)
    ]


def _kind(side: float) -> str:
    return "left" if side > 0.0 else "right"


def _is_corner(turn_deg: float, radius_m: float) -> bool:
    """A bend that is not a kink."""
    if turn_deg < MIN_TURN_DEG:
        return False
    return radius_m <= WIDE_RADIUS_M or turn_deg >= MIN_WIDE_TURN_DEG


def _bends(s: np.ndarray, k: np.ndarray, side: np.ndarray, limit: float) -> list[_Bend]:
    """The bend of every "left" or "right" segment, in order.

    A segment may carry a few metres of straight at either end (stretches
    too short to be a segment of their own are given to a neighbour): the
    bend is the part of it that is tighter than ``limit`` to its side.
    """
    edges = np.flatnonzero(np.diff(side) != 0.0) + 1
    firsts = np.concatenate(([0], edges))
    lasts = np.concatenate((edges - 1, [side.size - 1]))
    bends = []
    for seg_first, seg_last in zip(firsts.tolist(), lasts.tolist(), strict=True):
        if side[seg_first] == 0.0:
            continue
        toward = side[seg_first] * k
        tight = np.flatnonzero(toward[seg_first : seg_last + 1] >= limit)
        if tight.size == 0:
            continue
        first, last = seg_first + int(tight[0]), seg_first + int(tight[-1])
        start = _crossing(s, toward, first - 1, first, limit) if first > 0 else float(s[0])
        end = _crossing(s, toward, last + 1, last, limit) if last < s.size - 1 else float(s[-1])
        bends.append(_Bend(float(side[seg_first]), first, last, start, end))
    return bends


def _crossing(s: np.ndarray, toward: np.ndarray, outside: int, inside: int, limit: float) -> float:
    """Where the curvature reaches ``limit`` between a station outside a bend and one inside."""
    if toward[outside] >= limit:
        return float(s[inside])  # the neighbour is as tight: another segment begins here
    share = (limit - toward[outside]) / (toward[inside] - toward[outside])
    return float(s[outside] + share * (s[inside] - s[outside]))


def _bridged(bends: list[_Bend], k: np.ndarray) -> list[_Bend]:
    """Join bends to the same side when the road between them never opens up."""
    still_bent = 1.0 / OPEN_RADIUS_M
    joined: list[_Bend] = []
    for bend in bends:
        before = joined[-1] if joined else None
        if (
            before is not None
            and before.side == bend.side
            and bend.first > before.last + 1
            and float(np.min(bend.side * k[before.last + 1 : bend.first])) >= still_bent
        ):
            before.last, before.end_m = bend.last, bend.end_m
        else:
            joined.append(bend)
    return joined


def _apex(s: np.ndarray, toward: np.ndarray, first: int, last: int) -> tuple[float, float]:
    """``(position, radius)`` of the tightest place between two stations.

    A bend of constant radius is equally tight all along: its apex is its
    middle, so the stations nearly as tight as the tightest count with it.
    """
    peak = first + int(np.argmax(toward[first : last + 1]))
    floor = _APEX_PLATEAU * toward[peak]
    low = high = peak
    while low > first and toward[low - 1] >= floor:
        low -= 1
    while high < last and toward[high + 1] >= floor:
        high += 1
    return 0.5 * float(s[low] + s[high]), 1.0 / float(toward[peak])


# ---------------------------------------------------------------------------
# From the path of a lap (a track without a table)
# ---------------------------------------------------------------------------


def _smooth(values: np.ndarray, length_m: float) -> np.ndarray:
    """Moving average of ``values`` (one per step of the path grid) over ``length_m``."""
    width = max(round(length_m / _PATH_STEP_M), 1) | 1  # odd: centred
    if width == 1 or values.size < width:
        return values
    padded = np.pad(values, width // 2, mode="edge")
    return np.convolve(padded, np.full(width, 1.0 / width), mode="valid")


def _corners_of_own_path(lap: LapTelemetry) -> list[Corner]:
    """Corners of the line ``lap`` drove, on its own lap positions."""
    progress = lap.progress
    raw = lap.raw
    if not progress.available or "pos_x" not in raw.columns or "pos_y" not in raw.columns:
        return []
    try:
        x = raw["pos_x"].to_numpy(dtype=float)[progress.index]
        y = raw["pos_y"].to_numpy(dtype=float)[progress.index]
    except (TypeError, ValueError):
        return []  # a column that is not numbers: no path to read
    known = np.isfinite(x) & np.isfinite(y)
    position = progress.position_m[known]
    if position.size < 2 or position[-1] - position[0] < 3.0 * _CURVATURE_SMOOTH_M:
        return []
    grid = np.arange(float(position[0]), float(position[-1]), _PATH_STEP_M)
    east = _smooth(np.interp(grid, position, x[known]), _PATH_SMOOTH_M)
    north = _smooth(np.interp(grid, position, y[known]), _PATH_SMOOTH_M)
    d_east, d_north = np.gradient(east), np.gradient(north)
    heading = np.unwrap(np.arctan2(d_north, d_east))  # anticlockwise: left is positive
    # Metres of path per step; where the car stood still there is no heading to trust.
    run = np.maximum(np.hypot(d_east, d_north), 0.25 * _PATH_STEP_M)
    curvature = _smooth(np.gradient(heading) / run, _CURVATURE_SMOOTH_M)
    corners = _corners(grid, curvature, _segment_kinds(grid, curvature), lap_length_m=None)
    length = lap.axis.track_length_m
    if length:
        # What the file holds before the line, or after the next crossing,
        # is the end of another lap.
        corners = [corner for corner in corners if 0.0 <= corner.start_m < length]
    else:
        corners = [corner for corner in corners if corner.start_m >= 0.0]
    return [replace(corner, number=number) for number, corner in enumerate(corners, start=1)]


def _segment_kinds(s: np.ndarray, curvature: np.ndarray) -> np.ndarray:
    """``segment_kind`` of the stations of an open path, as the track tables have it.

    The path of a lap is handed to the function that cuts the tracks in
    segments, so that a lap on an unknown track is read by the same rules.
    """
    n = int(s.size)
    nothing = np.zeros(n)
    with np.errstate(divide="ignore"):
        radius = np.minimum(1.0 / np.abs(curvature), 1e6)
    path = TrackProfile(
        name="",
        s=s,
        pos=np.zeros((n, 3)),
        direction=np.zeros((n, 3)),
        slope_pct=nothing,
        curvature_1_per_m=curvature,
        radius_m=radius,
        heading_rad=nothing,
        drive_left_m=nothing,
        drive_right_m=nothing,
        limit_left_m=nothing,
        limit_right_m=nothing,
        closed=False,
    )
    segments = segment_track(path, straight_radius_m=STRAIGHT_RADIUS_M)
    return segment_labels(segments, n)[1]
