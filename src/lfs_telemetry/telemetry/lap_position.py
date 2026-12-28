"""Where the car is on the lap: the one definition the project uses.

LFS reports two distances in OutSimPack2:

* ``IndexedDistance`` (column ``indexed_distance_m``) is the position on
  the track's own ruler, measured along the path from the finish line.
  Two cars side by side have the same value whatever line they drove. It
  jumps from the track length back to zero at the finish *node* of the
  path, which is a few metres before the timing line (7.2 m on
  Blackwood): the wrap comes a fraction of a second before LFS counts
  the lap.
* ``CurrentLapDist`` (column ``current_lap_dist_m``) is the distance the
  car has travelled in the current lap. It depends on the line driven
  (a real lap of Blackwood: 3329.9 m travelled on a 3296.6 m ruler), and
  LFS does not move it during the whole first lap of a race.

Everything that places a sample on the lap (charts by distance, lap
comparison, sectors, the cursor on the map) therefore uses the ruler, and
falls back to the travelled distance only for files that have no ruler.

The axis built here is *continuous*: inside the body of the lap it is the
ruler value itself (0 at the finish line), and it carries on without
wrapping on both sides, so the run from the grid to the line has negative
positions and the metres after the next crossing are above the track
length. Two files of the same lap cut at different places therefore give
the same position to the same sample.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    import pandas as pd

__all__ = [
    "RULER_COLUMN",
    "TRAVELLED_COLUMN",
    "LapAxis",
    "estimate_track_length",
    "finish_crossings",
    "lap_axis",
    "lap_axis_from_frame",
]

#: Position on the track ruler (preferred).
RULER_COLUMN = "indexed_distance_m"
#: Distance travelled in the lap (fallback for files without the ruler).
TRAVELLED_COLUMN = "current_lap_dist_m"

#: A step between two consecutive samples larger than this fraction of the
#: track length is the ruler wrapping at the finish line, not the car moving.
_WRAP_FRACTION = 0.5
#: While the track length is unknown, a single-sample drop of at least this
#: many metres is taken as a wrap candidate. A car covers about 1 m per
#: sample at 100 Hz, so nothing it does on the track looks like this.
_MIN_WRAP_M = 100.0


@dataclass(frozen=True)
class LapAxis:
    """Continuous lap position for the samples of one file.

    Attributes
    ----------
    position_m:
        One value per sample, ``NaN`` where the source has no value. Inside
        :attr:`body` it equals the source value; outside it continues
        without wrapping.
    track_length_m:
        Length of the ruler: the one given, else the one measured from the
        wraps in the data, else ``None`` (no wrap seen, nothing given).
    crossings:
        Index of the first sample after each forward crossing of the
        finish line.
    body:
        The stretch between two crossings (or a file end) that covers most
        ruler: the lap itself, without the run-in and the run-out.
    source:
        Name of the column the axis was built from, when built from a frame.
    """

    position_m: np.ndarray
    track_length_m: float | None
    crossings: np.ndarray
    body: slice
    source: str | None = None

    @property
    def available(self) -> bool:
        """``False`` when the file has no usable position at all."""
        return bool(np.isfinite(self.position_m).any())


def _as_array(position: Any) -> np.ndarray:
    return np.array(position, dtype=float, copy=True).reshape(-1)


def _wrap_candidates(values: np.ndarray) -> np.ndarray:
    """Positions ``j`` in ``values`` whose step from ``j - 1`` is a big drop."""
    return np.flatnonzero(np.diff(values) < -_MIN_WRAP_M) + 1


def _length_from_wraps(values: np.ndarray, wraps: np.ndarray) -> float | None:
    """Ruler length implied by the wraps at positions ``wraps`` of ``values``.

    Just before the line the ruler reads ``L - e1``; just after, ``e2``; the
    car moved ``e1 + e2`` in that sample interval, which is about the step
    it makes in the neighbouring intervals. Hence
    ``L = before - after + step``.
    """
    if wraps.size == 0:
        return None
    steps = np.diff(values)
    lengths = []
    for j in wraps:
        near = np.concatenate((steps[max(0, j - 4) : j - 1], steps[j : j + 3]))
        near = near[(near >= 0.0) & (near < _MIN_WRAP_M)]
        step = float(np.median(near)) if near.size else 0.0
        lengths.append(float(values[j - 1] - values[j]) + step)
    return float(np.median(lengths))


def estimate_track_length(position: Any) -> float | None:
    """Measure the ruler length from the wraps in ``position``.

    Returns ``None`` when the data never crosses the finish line.
    """
    pos = _as_array(position)
    values = pos[np.isfinite(pos)]
    if values.size < 2:
        return None
    return _length_from_wraps(values, _wrap_candidates(values))


def _wraps(
    pos: np.ndarray, track_length_m: float | None
) -> tuple[np.ndarray, np.ndarray, float | None]:
    """Return ``(forward, backward, length)``.

    ``forward`` and ``backward`` are indices into ``pos`` of the first sample
    after the car crossed the finish line driving forwards / backwards.
    """
    empty = np.zeros(0, dtype=np.intp)
    finite = np.flatnonzero(np.isfinite(pos))
    if finite.size < 2:
        return empty, empty, track_length_m
    values = pos[finite]
    length = track_length_m if track_length_m and track_length_m > 0 else None
    if length is None:
        length = _length_from_wraps(values, _wrap_candidates(values))
    if length is None:
        # No wrap and no length: nothing to unwrap. A jump forwards cannot
        # be told from a gap in the capture, so it is left alone.
        return empty, empty, None
    steps = np.diff(values)
    threshold = _WRAP_FRACTION * length
    forward = finite[np.flatnonzero(steps < -threshold) + 1]
    backward = finite[np.flatnonzero(steps > threshold) + 1]
    return forward, backward, length


def finish_crossings(position: Any, *, track_length_m: float | None = None) -> np.ndarray:
    """Index of the first sample after each forward crossing of the finish line.

    This is the project's only detector of a finish crossing in recorded
    positions. Lap *counting* and lap *times* belong to InSim (``IS_LAP``);
    this says at which sample the ruler wrapped, which is the finish node
    of the path, a few metres before the timing line.
    """
    forward, _backward, _length = _wraps(_as_array(position), track_length_m)
    return forward


def lap_axis(position: Any, *, track_length_m: float | None = None) -> LapAxis:
    """Build the continuous lap position from ruler values.

    ``track_length_m`` is the ruler length when the caller knows it (from
    the track files); otherwise it is measured from the wraps in the data.
    """
    pos = _as_array(position)
    n = pos.size
    finite_mask = np.isfinite(pos)
    # LFS reports 0 for the whole first race lap in CurrentLapDist, and a
    # basic OutSim stream has no distance at all: both mean "no position".
    if not finite_mask.any() or not np.any(pos[finite_mask] != 0.0):
        return LapAxis(
            position_m=np.full(n, np.nan),
            track_length_m=track_length_m if track_length_m and track_length_m > 0 else None,
            crossings=np.zeros(0, dtype=np.intp),
            body=slice(0, n),
        )

    forward, backward, length = _wraps(pos, track_length_m)
    if length is None or (forward.size == 0 and backward.size == 0):
        return LapAxis(position_m=pos, track_length_m=length, crossings=forward, body=slice(0, n))

    turns = np.zeros(n)
    turns[forward] += 1.0
    turns[backward] -= 1.0
    laps_done = np.cumsum(turns)

    # The body is the stretch between crossings that covers most ruler.
    bounds = np.unique(np.concatenate(([0], forward, backward, [n])))
    best = slice(0, n)
    best_span = -1.0
    for start, stop in itertools.pairwise(bounds.tolist()):
        chunk = pos[start:stop]
        chunk = chunk[np.isfinite(chunk)]
        span = float(chunk.max() - chunk.min()) if chunk.size else -1.0
        if span > best_span:
            best, best_span = slice(start, stop), span

    continuous = pos + (laps_done - laps_done[best.start]) * length
    return LapAxis(position_m=continuous, track_length_m=length, crossings=forward, body=best)


def lap_axis_from_frame(df: pd.DataFrame, *, track_length_m: float | None = None) -> LapAxis:
    """Build the lap position of a telemetry table.

    Uses the track ruler; a file that has no ruler values falls back to the
    travelled distance (its ``track_length_m`` is then the distance driven,
    not the ruler length, so the one passed in is ignored). The result says
    which column it used in ``source``.
    """
    import pandas as pd

    n = len(df)
    for column in (RULER_COLUMN, TRAVELLED_COLUMN):
        if column not in df.columns:
            continue
        values = pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)
        known = track_length_m if column == RULER_COLUMN else None
        axis = lap_axis(values, track_length_m=known)
        if axis.available:
            return LapAxis(axis.position_m, axis.track_length_m, axis.crossings, axis.body, column)
    return LapAxis(
        position_m=np.full(n, np.nan),
        track_length_m=None,
        crossings=np.zeros(0, dtype=np.intp),
        body=slice(0, n),
    )
