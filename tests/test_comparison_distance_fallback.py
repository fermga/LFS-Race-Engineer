"""Which column places a lap on the track, seen through the helper older callers use.

``_unwrapped_lap_arrays`` used to prefer the distance travelled and to
count from the first sample of the file. It now returns the lap axis:
positions on the track ruler (the travelled distance only for files that
have no ruler), measured from the finish line.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.comparison import _unwrapped_lap_arrays
from lfs_telemetry.telemetry.lap import LapTelemetry
from lfs_telemetry.telemetry.lap_position import RULER_COLUMN, TRAVELLED_COLUMN


def _make_lap(df: pd.DataFrame) -> LapTelemetry:
    return LapTelemetry(raw=df, car=CarSpec())


def test_the_ruler_places_the_lap_even_when_a_travelled_distance_is_present():
    n = 50
    df = pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "current_lap_dist_m": np.linspace(0, 520, n),  # longer line driven
            "indexed_distance_m": np.linspace(1000, 1500, n),
        }
    )
    lap = _make_lap(df)
    idx, d, t = _unwrapped_lap_arrays(lap)

    assert lap.axis.source == RULER_COLUMN
    # Positions on the track, not metres since the first sample of the file.
    assert d[0] == pytest.approx(1000.0) and d[-1] == pytest.approx(1500.0)
    assert idx.tolist() == list(range(n))
    # The file is nowhere near the line: its clock counts from its first sample.
    assert t[0] == 0.0 and t[-1] == pytest.approx((n - 1) * 0.01)


def test_the_travelled_distance_is_used_when_there_is_no_ruler_column():
    n = 50
    df = pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "current_lap_dist_m": np.linspace(200, 700, n),
        }
    )
    lap = _make_lap(df)
    _, d, _ = _unwrapped_lap_arrays(lap)
    assert lap.axis.source == TRAVELLED_COLUMN
    assert d.size == n
    assert d[0] == pytest.approx(200.0) and d[-1] == pytest.approx(700.0)


def test_the_travelled_distance_is_used_when_the_ruler_is_empty():
    n = 50
    df = pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "indexed_distance_m": np.full(n, np.nan),
            "current_lap_dist_m": np.linspace(0, 500, n),
        }
    )
    lap = _make_lap(df)
    _, d, _ = _unwrapped_lap_arrays(lap)
    assert lap.axis.source == TRAVELLED_COLUMN
    assert d.size == n
    assert d[-1] == pytest.approx(500.0)


def test_a_travelled_distance_of_all_zeros_is_not_a_position():
    # What LFS reports during the first lap of a race.
    n = 50
    zeros = pd.DataFrame({"time_ms": np.arange(n) * 10, "current_lap_dist_m": np.zeros(n)})
    idx, d, t = _unwrapped_lap_arrays(_make_lap(zeros))
    assert idx.size == 0 and d.size == 0 and t.size == 0

    with_ruler = zeros.assign(indexed_distance_m=np.linspace(300, 800, n))
    _, d, _ = _unwrapped_lap_arrays(_make_lap(with_ruler))
    assert d.size == n and d[0] == pytest.approx(300.0)


def test_only_the_lap_and_its_fragments_are_returned_for_a_file_of_several_laps():
    # On a track of 1 km: 200 m, two whole laps and 300 m more.
    position = np.arange(-200.0, 2300.0, 0.5)
    session = pd.DataFrame(
        {"time_ms": np.arange(position.size) * 10, "indexed_distance_m": np.mod(position, 1000.0)}
    )
    idx, d, t = _unwrapped_lap_arrays(_make_lap(session))
    # The first whole lap is the lap; the 200 m before it come with it,
    # the second lap and what follows do not.
    assert d[0] == pytest.approx(-200.0, abs=0.01)
    assert d[-1] == pytest.approx(999.5, abs=0.01)
    assert np.all(np.diff(d) > 0)
    assert (idx[0], idx[-1]) == (0, 2399)
    # The lap clock reads zero at the line (the 401st sample).
    assert t[400] == pytest.approx(0.0, abs=0.006)
