"""Numbers for a table somebody else will read.

A capture stores every channel in the unit LFS or the physics gives it,
one row per sample: right for the analysis, wrong for a table handed to
a person or imported into a spreadsheet. This
module turns laps into the numbers such a table carries:

* :func:`shown_column` puts a channel in the unit Studio shows it in
  (:mod:`.display`) and rounds it to the digits that unit deserves: a
  speed to a tenth of a km/h, not to fifteen decimals of a m/s;
* :func:`resample_by_distance` gives one row every few metres of the
  lap instead of one every hundredth of a second: 660 rows for a lap of
  Blackwood at 5 m, in place of 11 000. A line channel is averaged over
  the step, a flag is on if it was on at any moment of it, a step
  channel (the gear) keeps its last value;
* :func:`delta_to_reference` adds what no single lap has: the time lost
  or gained to the reference lap at each position.

Nothing here writes a file or knows Qt: the headers, the description of
each column and the file itself belong to whoever exports
(``studio.export``).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

from .comparison import LapComparison
from .display import FLAG, STEP, display_for
from .lap import LapTelemetry

#: Decimals a value keeps in a table, by the unit it is shown in.
DECIMALS_BY_UNIT: dict[str, int] = {
    "km/h": 1,
    "%": 1,
    "°": 2,
    "°/s": 1,
    "°/g": 2,
    "g": 3,
    "kN": 3,
    "kW": 1,
    "Nm": 1,
    "mm": 1,
    "mm/s": 0,
    "°C": 1,
    "rpm": 0,
    "bar": 2,
    "m": 2,
    "m/s": 2,
    "s": 3,
    "Hz": 2,
    "1/m": 5,
    "1/s": 3,
}
#: For a unit the table above does not list (a ratio, an index).
DEFAULT_DECIMALS = 4

#: Steps offered for a resampled table, in metres.
COMPACT_STEPS_M: tuple[float, ...] = (5.0, 10.0)


def decimals_for(column: str) -> int:
    """Decimals of ``column`` in a table: by its unit shown, none for a flag or a step."""
    display = display_for(column)
    if display.kind in (FLAG, STEP):
        return 0
    return DECIMALS_BY_UNIT.get(display.unit, DEFAULT_DECIMALS)


def shown_column(column: str, values: Any) -> np.ndarray:
    """``values`` of ``column`` (stored unit) in the unit shown, rounded for a table."""
    shown = display_for(column).shown(values)
    return np.round(shown, decimals_for(column))


def _numeric(frame: pd.DataFrame, column: str) -> np.ndarray | None:
    """The column as floats, or ``None`` when the lap lacks it or it is text."""
    if column not in frame.columns:
        return None
    try:
        return frame[column].to_numpy(dtype=float, na_value=np.nan)
    except (TypeError, ValueError):
        return None


def resample_by_distance(
    lap: LapTelemetry,
    columns: Sequence[str],
    step_m: float,
    window: tuple[float, float] | None = None,
) -> pd.DataFrame:
    """One row for every ``step_m`` metres of ``lap`` inside ``window``.

    Columns: ``distance_m`` (where the step starts on the lap axis, 0 at
    the finish line), ``time_s`` (the lap clock when the car enters the
    step) and one per channel, still in the stored unit. A line channel
    is the mean over the step, a flag its maximum (on if it was on at any
    moment), a step channel its last value. A channel the lap lacks, or
    a text one, is left out.

    The rows run without a gap from the first step the lap reaches to the
    last one. A step with no sample of its own (a fast car, a recorder
    slower than the step) is filled from its neighbours: a line channel
    and the clock by interpolation, a step channel with the value before
    it, a flag with 0. Empty when the lap has no position.
    """
    if step_m <= 0.0:
        raise ValueError("step_m must be positive")
    position = np.asarray(lap.axis.position_m, dtype=float)
    clock = np.asarray(lap.time_s, dtype=float)
    keep = np.isfinite(position)
    if window is not None:
        keep &= (position >= window[0]) & (position <= window[1])
    if not keep.any():
        return pd.DataFrame(columns=["distance_m", "time_s"])
    # Steps are counted from zero so that every lap of a track shares the
    # same rows, whatever stretch of it is asked for.
    step_index = np.floor(position[keep] / step_m).astype(np.int64)
    frame = lap.enriched
    data: dict[str, np.ndarray] = {"__step": step_index, "time_s": clock[keep]}
    how: dict[str, str] = {"time_s": "min"}
    for column in dict.fromkeys(columns):
        values = _numeric(frame, column)
        if values is None:
            continue
        kind = display_for(column).kind
        data[column] = values[keep]
        how[column] = "max" if kind == FLAG else "last" if kind == STEP else "mean"
    grouped = pd.DataFrame(data).groupby("__step", sort=True).agg(how)
    every = np.arange(int(grouped.index.min()), int(grouped.index.max()) + 1)
    if every.size != len(grouped):
        # Fill skipped steps only. A sampled step with no reading for one
        # channel must keep its gap, even if another step was skipped.
        skipped = ~np.isin(every, grouped.index)
        grouped = grouped.reindex(every)
        for column, rule in how.items():
            if rule == "max":
                grouped.loc[skipped, column] = 0.0
            elif rule == "last":
                grouped.loc[skipped, column] = grouped[column].ffill()[skipped]
            else:
                grouped.loc[skipped, column] = grouped[column].interpolate(limit_area="inside")[
                    skipped
                ]
    grouped.insert(0, "distance_m", grouped.index.to_numpy(dtype=float) * step_m)
    return grouped.reset_index(drop=True)


def delta_to_reference(
    reference: LapTelemetry, lap: LapTelemetry, position_m: Any
) -> np.ndarray | None:
    """Seconds ``lap`` is behind (+) or ahead (-) of ``reference`` at each position.

    ``None`` when the two cannot be compared (no shared stretch, no
    positions); NaN outside the stretch both laps cover.
    """
    try:
        comparison = LapComparison.from_laps(reference, lap)
    except Exception:
        return None
    grid = np.asarray(comparison.distance_grid_m, dtype=float)
    delta = np.asarray(comparison.delta_time_s, dtype=float)
    if grid.size < 2 or delta.size != grid.size:
        return None
    where = np.asarray(position_m, dtype=float)
    return np.interp(where, grid, delta, left=np.nan, right=np.nan)


__all__ = [
    "COMPACT_STEPS_M",
    "DECIMALS_BY_UNIT",
    "DEFAULT_DECIMALS",
    "decimals_for",
    "delta_to_reference",
    "resample_by_distance",
    "shown_column",
]
