"""Synthetic laps for the tests of the analysis tabs (Stint, Sectors, Dampers).

Unlike ``_workbook_fixtures.make_lap`` these laps hold a raw frame in the
capture schema and go through the real enrichment, so a tab under test
reads the same tables it reads from a capture: the per-lap stint table,
the sector times and the derived damper speed. No file is read.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from lfs_telemetry.telemetry.lap import LapTelemetry
from tests.synth import HEADING_EAST, world_motion

SAMPLE_HZ = 100
WHEELS = ("FL", "FR", "RL", "RR")
# Damper movement of each wheel relative to ``damper_amp_m``: the rear
# works harder, so the four traces are told apart.
_DAMPER_SHARE = {"FL": 1.0, "FR": 1.2, "RL": 1.6, "RR": 2.0}
_DAMPER_HZ = 2.0


def analysis_lap(
    name: str = "lap01.csv",
    *,
    sector_times_s: Sequence[float] = (20.0, 20.0, 20.0),
    sector_lengths_m: Sequence[float] = (1000.0, 1000.0, 1000.0),
    fuel_start: float = 0.50,
    fuel_used: float = 0.025,
    damper_amp_m: float = 0.004,
    tyre_temp_end_c: float = 70.0,
    standing_start: bool = False,
    pit_stop: bool = False,
    with_splits: bool = True,
    with_position: bool = True,
    with_wheels: bool = True,
) -> LapTelemetry:
    """A lap driven at one constant speed per sector.

    ``sector_times_s`` and ``sector_lengths_m`` describe the lap piece by
    piece; give times that are whole hundredths so the sector ends fall
    on samples. The InSim split columns hold the time at the end of each
    sector but the last, as a capture has them at the end of a lap, so
    the split positions are the sector ends. ``fuel_start`` and
    ``fuel_used`` are fractions of the tank (the ``fuel`` column is 0..1).
    ``with_position=False`` leaves both distance columns empty, as in a
    capture made with the basic OutSim packet; ``with_wheels=False`` leaves
    out every per-wheel channel, which such a capture does not have either.
    """
    times = np.asarray(sector_times_s, dtype=float)
    lengths = np.asarray(sector_lengths_m, dtype=float)
    assert times.size == lengths.size
    knots_t = np.concatenate(([0.0], np.cumsum(times)))
    knots_d = np.concatenate(([0.0], np.cumsum(lengths)))
    n = round(float(knots_t[-1]) * SAMPLE_HZ) + 1
    t = np.arange(n) / SAMPLE_HZ
    distance = np.interp(t, knots_t, knots_d)
    sector = np.minimum(np.searchsorted(knots_t, t, side="right") - 1, times.size - 1)
    speed = (lengths / times)[sector]
    if standing_start:
        speed = speed.copy()
        speed[:SAMPLE_HZ] = 0.0  # one second on the grid

    columns: dict[str, object] = {
        "time_ms": np.round(t * 1000.0).astype(np.int64),
        "car": "XFG",
        "ctx_track": "XX1",  # no track files: the track channels stay out
        "speed_ms": speed,
        "current_lap_dist_m": distance if with_position else np.nan,
        "indexed_distance_m": distance if with_position else np.nan,
        "fuel": np.linspace(fuel_start, fuel_start - fuel_used, n),
        "throttle": 0.6,
        "brake": 0.0,
        "input_steer": 0.02,
        "ctx_view_last_lap_ms": float(knots_t[-1]) * 1000.0,
        # The box is before the finish line: the stop is late in its lap.
        "ctx_pit_stop_count": np.where(t >= 0.9 * t[-1], 1, 0) if pit_stop else 0,
        **world_motion(n, heading=HEADING_EAST, v_long=speed, a_long=2.0, a_lat=-5.0),
    }
    if with_splits:
        for number, split_s in enumerate(knots_t[1:-1], start=1):
            columns[f"ctx_view_last_split{number}_ms"] = float(split_s) * 1000.0
    for corner in WHEELS if with_wheels else ():
        amplitude = damper_amp_m * _DAMPER_SHARE[corner]
        columns[f"wheel_{corner}_susp_deflect_m"] = 0.05 + amplitude * np.sin(
            2.0 * np.pi * _DAMPER_HZ * t
        )
        columns[f"wheel_{corner}_air_temp_c"] = np.linspace(40.0, tyre_temp_end_c, n)
        columns[f"wheel_{corner}_vertical_load_n"] = 2500.0 + 500.0 * np.sin(t)
        columns[f"wheel_{corner}_slip_ratio"] = 0.02
        columns[f"wheel_{corner}_tan_slip_angle"] = 0.05
        columns[f"wheel_{corner}_slip_fraction"] = 0.2
        columns[f"wheel_{corner}_x_force_n"] = 800.0
        columns[f"wheel_{corner}_y_force_n"] = 300.0
        columns[f"wheel_{corner}_steer_rad"] = 0.0
        columns[f"wheel_{corner}_touching"] = 1

    lap = LapTelemetry.from_dataframe(pd.DataFrame(columns), car="XFG")
    # Enrich now, while the lap has no file: nothing goes to the disk cache.
    assert len(lap.enriched) == n
    lap.source_path = Path(name)
    return lap


def bars_of(plot) -> list:
    """The bar items of a pyqtgraph plot, in the order they were added."""
    import pyqtgraph as pg

    return [item for item in plot.items if isinstance(item, pg.BarGraphItem)]


def lines_of(plot) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """``{name: (x, y)}`` of the named curves of a pyqtgraph plot."""
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for item in plot.listDataItems():
        x, y = item.getData()
        if item.name() and x is not None:
            out[item.name()] = (np.asarray(x, dtype=float), np.asarray(y, dtype=float))
    return out


def write_lap_csv(path: Path, **lap_options) -> Path:
    """Write a capture file holding ``analysis_lap(**lap_options)`` and return it.

    The file has the schema line a capture starts with, so the catalogue
    lists it and the loader reads it like a recorded lap.
    """
    from lfs_telemetry.telemetry.replay import SCHEMA_HEADER

    lap = analysis_lap(path.name, **lap_options)
    with path.open("w", encoding="utf-8", newline="") as fp:
        fp.write(SCHEMA_HEADER + "\n")
        lap.raw.to_csv(fp, index=False)
    return path
