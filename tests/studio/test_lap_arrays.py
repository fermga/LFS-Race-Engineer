"""Lap arrays handed to the charts: full resolution, numeric only (OPT-12)."""

from __future__ import annotations

import numpy as np
import pytest

from lfs_telemetry.studio import charts
from lfs_telemetry.studio.charts import LapArrayCache, lap_x_array, lap_y_array
from tests.lap_builders import as_lap, drive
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

    assert cache._x and cache._y
    cache.drop_lap(lap)
    # Not ``fresh is not first``: whether a second read of a column gives a
    # new array object depends on the pandas version.
    assert not cache._x and not cache._y and not cache._sorted
    fresh = cache.xy(lap, "throttle", "distance")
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
    # The car backs up for a moment: by distance the trace returns on itself.
    lap = make_lap(n=50, columns=[])
    lap.raw["current_lap_dist_m"] = np.concatenate(
        (np.linspace(0.0, 60.0, 30), np.linspace(59.0, 40.0, 10), np.linspace(41.0, 100.0, 10))
    )
    cache = LapArrayCache()

    assert cache.x_is_sorted(lap, "time") is True
    assert cache.x_is_sorted(lap, "distance") is False
    # The samples of the manoeuvre are data: none is dropped from either axis.
    assert cache.x(lap, "distance").size == 50 and cache.x(lap, "time").size == 50


def test_all_channels_at_one_cursor_share_a_single_search_even_on_a_reversing_lap(monkeypatch):
    lap = make_lap(n=5, columns=[])
    lap.raw["current_lap_dist_m"] = [0.0, 10.0, 20.0, 15.0, 25.0]
    cache = LapArrayCache()
    calls = 0
    find = np.nanargmin

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return find(*args, **kwargs)

    _ = lap.axis
    monkeypatch.setattr(np, "nanargmin", counted)
    for _ in range(12):
        assert cache.nearest(lap, "distance", 16.0) == 3
        assert cache.nearest(lap, "time", 16.0) == 1
    assert calls == 1
    assert cache.nearest(lap, "distance", 19.0) == 2
    assert calls == 2
    cache.drop_lap(lap)
    assert cache.nearest(lap, "distance", 19.0) == 2
    assert calls == 3
    cache.clear()
    assert cache.nearest(lap, "distance", 19.0) == 2
    assert calls == 4


def test_infinite_endpoints_do_not_extend_the_recorded_range():
    lap = make_lap(n=4, columns=[])
    lap.elapsed_s = np.array([0.0, 1.0, 2.0, np.inf])
    cache = LapArrayCache()
    assert not cache.x_is_sorted(lap, "time")
    assert cache.x_extent(lap, "time") == (0.0, 2.0)
    assert cache.nearest(lap, "time", 4.0) is None


def test_a_car_standing_still_stays_on_the_time_axis():
    # Three seconds on the spot in the middle of a lap (a spin, a pit stop).
    n = 900
    distance = np.concatenate(
        (np.linspace(0.0, 900.0, 300), np.full(300, 900.0), np.linspace(900.3, 1800.0, 300))
    )
    lap = make_lap(n=n, duration_s=9.0, columns=["throttle"])
    lap.raw["current_lap_dist_m"] = distance
    cache = LapArrayCache()

    time, throttle = cache.xy(lap, "throttle", "time")
    assert time.size == n and throttle.size == n
    assert np.all(np.diff(time) > 0)
    # By distance the same samples pile up at 900 m; they are still drawn.
    position, _ = cache.xy(lap, "throttle", "distance")
    assert position.size == n
    assert np.count_nonzero(position == 900.0) == 301  # the arrival and the 300 on the spot
    assert cache.x_is_sorted(lap, "distance") is True


def test_the_time_axis_does_not_need_a_position():
    # Basic OutSim: the distance columns are written but empty.
    lap = make_lap(n=200, duration_s=2.0, columns=["throttle"])
    lap.raw["current_lap_dist_m"] = np.nan
    cache = LapArrayCache()

    assert cache.x_extent(lap, "time") == pytest.approx((0.0, 2.0))
    assert cache.xy(lap, "throttle", "time")[0].size == 200
    assert np.isnan(cache.x(lap, "distance")).all()
    assert cache.x_extent(lap, "distance") is None


def test_the_run_from_the_grid_is_drawn_before_zero():
    lap = as_lap(drive(start_m=-70.0, end_m=1008.0, travelled="zero"))
    lap._enriched_cache = lap.raw
    cache = LapArrayCache()

    low, high = cache.x_extent(lap, "distance")
    assert low == pytest.approx(-70.0) and high == pytest.approx(1008.0, abs=0.5)
    # By time the axis counts from the first sample of the file, as the map
    # and elevation docks read a cursor: the launch is at 0, the line later.
    low_t, high_t = cache.x_extent(lap, "time")
    assert low_t == 0.0 and high_t > 30.0
    on_the_line = int(np.argmin(np.abs(cache.x(lap, "distance"))))
    assert cache.x(lap, "time")[on_the_line] == pytest.approx(-lap.time_s[0], abs=0.01)
    assert cache.x(lap, "time")[on_the_line] > 2.0
    x, speed = cache.xy(lap, "speed_ms", "distance")
    assert x.size == speed.size == len(lap.raw)


def test_the_fixed_decimation_is_gone():
    # Nothing in the package thins a trace before pyqtgraph sees it.
    for name in ("lttb", "maybe_decimate", "DECIMATE_THRESHOLD", "DECIMATE_TARGET"):
        assert not hasattr(charts, name), name
    assert not hasattr(LapArrayCache, "xy_decimated")
    # ... and the lap no longer carries a cache nothing ever read.
    assert not hasattr(make_lap(columns=[]), "_decimate_cache")
