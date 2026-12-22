"""Per-lap x/y array extraction with a tiny in-process cache.

Channel toggles re-render the same lap many times; ``LapArrayCache``
memoizes the x-array (position on the lap or time) per ``(lap, axis
kind)`` and each channel's y-array per ``(lap, column)``.

The arrays are the lap at full resolution, one value per sample of the
file, whatever the axis: nothing is decimated here (thinning what gets
painted is pyqtgraph's job, because only the plot knows how many pixels
it has and which part of the lap is in view) and no sample is dropped
either. A car standing on the grid or reversing out of the gravel is
part of the lap; by distance its samples pile up at one position, by
time they are drawn as they happened.

Both axes come from the lap itself. The distance axis is
:attr:`LapTelemetry.axis <lfs_telemetry.telemetry.lap.LapTelemetry.axis>`,
the one the lap comparison, the sectors and the map use, so it lines up
with every delta the rest of the package produces: 0 is the finish line,
the run from the grid is negative. The time axis is
:attr:`~lfs_telemetry.telemetry.lap.LapTelemetry.elapsed_s`, seconds
since the first sample of the file, which is how the map and elevation
docks read a cursor by time.
"""

from __future__ import annotations

import numpy as np


def lap_x_array(lap, axis_kind: str) -> np.ndarray:
    """Return the x-axis array for ``lap`` in either ``distance`` or ``time``.

    ``distance`` is the position of each sample on the lap axis, in
    metres from the finish line (NaN for a sample without position: all
    of them in a capture made with the basic OutSim packet); ``time`` is
    the seconds since the first sample of the file. The time axis never
    depends on the lap having positions.

    Every consumer of a cursor value (the map, the elevation profile, the
    replay) must read it the same way; the lap clock, with 0 at the
    finish line, is ``lap.time_s`` and is what the analyses use.
    """
    if axis_kind == "distance":
        return lap.axis.position_m
    return lap.elapsed_s


def lap_y_array(lap, column: str) -> np.ndarray:
    """Return one channel's values (float) aligned with ``lap_x_array``.

    Raises ``KeyError`` if the lap has no such column and ``TypeError``
    if the column is not numeric (``car``, ``ctx_track``…): a text
    column cannot be drawn as a trace.
    """
    df = lap.enriched
    if column not in df.columns:
        raise KeyError(column)
    try:
        return df[column].to_numpy(dtype=float, na_value=np.nan)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"channel {column!r} is not numeric") from exc


class LapArrayCache:
    """Per-lap memoization of the x arrays and the channel arrays.

    One instance is owned by :class:`MultiChannelChart`; it lives as
    long as the chart panel. Entries are keyed by ``id(lap)``, so the
    owner must call :meth:`drop_lap` when it lets go of a lap.
    """

    def __init__(self) -> None:
        self._x: dict[tuple[int, str], np.ndarray] = {}
        self._y: dict[tuple[int, str], np.ndarray] = {}
        self._sorted: dict[tuple[int, str], bool] = {}

    def x(self, lap, axis_kind: str) -> np.ndarray:
        key = (id(lap), axis_kind)
        hit = self._x.get(key)
        if hit is not None:
            return hit
        arr = lap_x_array(lap, axis_kind)
        self._x[key] = arr
        return arr

    def y(self, lap, column: str) -> np.ndarray:
        """The channel's values aligned with :meth:`x` (see ``lap_y_array``)."""
        key = (id(lap), column)
        hit = self._y.get(key)
        if hit is not None:
            return hit
        arr = lap_y_array(lap, column)
        self._y[key] = arr
        return arr

    def xy(self, lap, column: str, axis_kind: str) -> tuple[np.ndarray, np.ndarray]:
        """Full-resolution ``(x, y)`` of one channel of one lap."""
        return self.x(lap, axis_kind), self.y(lap, column)

    def x_is_sorted(self, lap, axis_kind: str) -> bool:
        """True if the x array never decreases and has no gaps.

        pyqtgraph's clip-to-view searches the x array as a sorted one;
        a lap in which the car went backwards (by distance), or with a
        sample that has no position, must be drawn without that
        optimisation.
        """
        key = (id(lap), axis_kind)
        hit = self._sorted.get(key)
        if hit is None:
            x = self.x(lap, axis_kind)
            hit = bool(x.size < 2 or np.all(np.diff(x) >= 0))
            self._sorted[key] = hit
        return hit

    def x_extent(self, lap, axis_kind: str) -> tuple[float, float] | None:
        """``(min, max)`` of the lap's finite x values, or ``None`` if it has none."""
        x = self.x(lap, axis_kind)
        finite = x[np.isfinite(x)]
        if finite.size == 0:
            return None
        return float(finite.min()), float(finite.max())

    def nearest(self, lap, axis_kind: str, x: float) -> int | None:
        """Index of the nearest recorded sample, without extending short laps."""
        xs = self.x(lap, axis_kind)
        if not xs.size or not np.isfinite(x):
            return None
        if self.x_is_sorted(lap, axis_kind):
            if not xs[0] <= x <= xs[-1]:
                return None
            right = min(int(np.searchsorted(xs, x)), xs.size - 1)
            left = max(right - 1, 0)
            return left if abs(xs[left] - x) <= abs(xs[right] - x) else right
        extent = self.x_extent(lap, axis_kind)
        if extent is None or not extent[0] <= x <= extent[1]:
            return None
        return int(np.nanargmin(np.abs(xs - x)))

    def drop_lap(self, lap) -> None:
        """Forget every entry owned by ``lap`` (call when lap is closed)."""
        ident = id(lap)
        self._x = {k: v for k, v in self._x.items() if k[0] != ident}
        self._y = {k: v for k, v in self._y.items() if k[0] != ident}
        self._sorted = {k: v for k, v in self._sorted.items() if k[0] != ident}

    def clear(self) -> None:
        self._x.clear()
        self._y.clear()
        self._sorted.clear()


__all__ = ["LapArrayCache", "lap_x_array", "lap_y_array"]
