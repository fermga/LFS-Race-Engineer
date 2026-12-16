"""Lap arrays handed to the charts: full resolution, numeric only (OPT-12)."""

from __future__ import annotations

import numpy as np
import pytest

from lfs_telemetry.studio import charts
from lfs_telemetry.studio.charts import LapArrayCache, lap_x_array, lap_y_array
from tests.studio._workbook_fixtures import make_lap


def test_arrays_are_the_whole_lap_whatever_its_length():
    # 6 000 samples used to be the point where a lap was cut to 1 500.
    for n in (5_990, 6_010, 30_000):
        lap = make_lap(n=n, columns=["throttle"])
        cache = LapArrayCache()

        x, y = cache.xy(lap, "throttle", "time")

        assert x.size == n and y.size == n
        np.testing.assert_array_equal(y, lap.enriched["throttle"].to_numpy())


def test_x_is_distance_or_time():
    lap = make_lap(n=101, duration_s=10.0, length_m=500.0, columns=[])
    cache = LapArrayCache()

    assert cache.x(lap, "distance")[[0, -1]] == pytest.approx([0.0, 500.0])
    assert cache.x(lap, "time")[[0, -1]] == pytest.approx([0.0, 10.0])
    np.testing.assert_array_equal(cache.x(lap, "time"), lap_x_array(lap, "time"))
    assert cache.x_extent(lap, "distance") == pytest.approx((0.0, 500.0))
    assert cache.x_is_sorted(lap, "distance") is True


def test_arrays_are_computed_once_per_lap_and_dropped_with_it():
    lap = make_lap(columns=["throttle"])
    cache = LapArrayCache()

    first = cache.xy(lap, "throttle", "distance")
    again = cache.xy(lap, "throttle", "distance")
    assert again[0] is first[0] and again[1] is first[1]

    cache.drop_lap(lap)
    fresh = cache.xy(lap, "throttle", "distance")
    assert fresh[1] is not first[1]
    np.testing.assert_array_equal(fresh[1], first[1])


def test_channels_come_out_as_floats_with_their_gaps():
    gappy = np.linspace(0.0, 1.0, 600)
    gappy[10:20] = np.nan
    lap = make_lap(
        columns=[],
        extra={"gear_lfs": np.arange(600) % 6, "abs_active": np.arange(600) % 2 == 0, "g": gappy},
    )

    assert lap_y_array(lap, "gear_lfs").dtype == float
    assert set(np.unique(lap_y_array(lap, "abs_active"))) == {0.0, 1.0}
    assert np.isnan(lap_y_array(lap, "g")).sum() == 10


def test_a_missing_or_text_channel_is_an_error_not_a_trace():
    lap = make_lap(columns=["throttle"], extra={"car": "XFG"})
    cache = LapArrayCache()

    with pytest.raises(KeyError):
        cache.y(lap, "not_there")
    with pytest.raises(TypeError, match="not numeric"):
        cache.y(lap, "car")
    # A failure is not remembered as a result.
    with pytest.raises(TypeError):
        cache.y(lap, "car")


def test_an_out_of_order_x_axis_is_reported():
    lap = make_lap(n=50, columns=[])
    lap._unwrapped_cache = (
        np.arange(50),
        np.linspace(0.0, 100.0, 50),
        np.concatenate((np.linspace(5.0, 10.0, 25), np.linspace(0.0, 4.0, 25))),
    )
    cache = LapArrayCache()

    assert cache.x_is_sorted(lap, "distance") is True
    assert cache.x_is_sorted(lap, "time") is False


def test_the_fixed_decimation_is_gone():
    # Nothing in the package thins a trace before pyqtgraph sees it.
    for name in ("lttb", "maybe_decimate", "DECIMATE_THRESHOLD", "DECIMATE_TARGET"):
        assert not hasattr(charts, name), name
    assert not hasattr(LapArrayCache, "xy_decimated")
    # ... and the lap no longer carries a cache nothing ever read.
    assert not hasattr(make_lap(columns=[]), "_decimate_cache")
