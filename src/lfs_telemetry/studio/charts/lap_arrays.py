"""Per-lap x/y array extraction with a tiny in-process cache.

Channel toggles re-render the same lap many times; ``LapArrayCache``
memoizes the x-array (distance-unwrapped or time) per ``(lap, axis
kind)`` and each channel's y-array per ``(lap, column)``.

The arrays are the lap at full resolution. Nothing is decimated here:
thinning what gets painted is pyqtgraph's job, because only the plot
knows how many pixels it has and which part of the lap is in view.

The unwrap for the distance axis is identical to
:func:`lfs_telemetry.telemetry.comparison._unwrapped_lap_arrays` — the
single source of truth — so the studio's distance axis lines up with
every comparison delta the rest of the package produces.
"""

from __future__ import annotations

import numpy as np

from ...telemetry.comparison import _unwrapped_lap_arrays


def lap_x_array(lap, axis_kind: str) -> np.ndarray:
    """Return the x-axis array for ``lap`` in either ``distance`` or ``time``.

    ``distance`` uses the line-anchored unwrap so reset-to-zero crossings
    don't fold the trace back on itself; ``time`` is elapsed seconds
    relative to the lap start.
    """
    _idx, d, t = _unwrapped_lap_arrays(lap)
    if axis_kind == "distance":
        return d
    return t


def lap_y_array(lap, column: str) -> np.ndarray:
    """Return one channel's values (float) aligned with ``lap_x_array``.

    Raises ``KeyError`` if the lap has no such column and ``TypeError``
    if the column is not numeric (``car``, ``ctx_track``…): a text
    column cannot be drawn as a trace.
    """
    idx, _, _ = _unwrapped_lap_arrays(lap)
    df = lap.enriched
    if column not in df.columns:
        raise KeyError(column)
    try:
        values = df[column].to_numpy(dtype=float, na_value=np.nan)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"channel {column!r} is not numeric") from exc
    return values[idx]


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
        """True if the x array never decreases.

        pyqtgraph's clip-to-view searches the x array as a sorted one;
        an out-of-order lap must be drawn without that optimisation.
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
