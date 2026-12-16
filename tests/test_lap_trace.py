"""``LapTrace``: where the car was, on the lap ruler and in time.

The map and elevation docks place their laps and cursors with it. The
laps here are synthetic; the last tests also read the real capture when it
is on the machine.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry, TrackMap
from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.track_map import AXIS_DISTANCE, AXIS_TIME, lap_trace
from tests.synth import real_lap_csv

TRACK_LENGTH = 3300.0
RADIUS = TRACK_LENGTH / (2.0 * np.pi)


def _lap(
    position: np.ndarray,
    *,
    hz: float = 100.0,
    ruler: bool = True,
    travelled: bool | np.ndarray = True,
    first_time_ms: float = 60_000.0,
    drop: tuple[str, ...] = (),
) -> LapTelemetry:
    """A lap on a circle of circumference ``TRACK_LENGTH``; ``position`` is continuous."""
    n = position.size
    angle = position / RADIUS
    wrapped = np.mod(position, TRACK_LENGTH)
    data: dict[str, object] = {
        "time_ms": first_time_ms + 1000.0 * np.arange(n) / hz,
        "pos_x": RADIUS * np.cos(angle),
        "pos_y": RADIUS * np.sin(angle),
        "pos_z": 5.0 * np.sin(angle),
        "speed_ms": np.full(n, 40.0),
    }
    if ruler:
        data["indexed_distance_m"] = wrapped
    if isinstance(travelled, np.ndarray):
        data["current_lap_dist_m"] = travelled
    else:
        data["current_lap_dist_m"] = wrapped if travelled else np.zeros(n)
    for column in drop:
        data.pop(column)
    return LapTelemetry(raw=pd.DataFrame(data), car=CarSpec())


def _expected_xy(position: float) -> tuple[float, float]:
    return RADIUS * np.cos(position / RADIUS), RADIUS * np.sin(position / RADIUS)


def test_lap_that_wraps_inside_the_file_is_one_continuous_lap():
    """The file starts 300 m before the line; LFS wraps the ruler at the line."""
    position = np.arange(-300.0, 3100.0, 0.4)  # 0.4 m per sample = 40 m/s at 100 Hz
    trace = lap_trace(_lap(position))
    assert trace.has_position and trace.has_xy and trace.has_z
    np.testing.assert_allclose(trace.position_m, position, atol=1e-6)
    assert trace.position_range == pytest.approx((-300.0, 3099.6))
    assert trace.track_length_m == pytest.approx(TRACK_LENGTH, abs=0.5)
    # Time is counted from the first sample of the file.
    assert trace.time_s[0] == 0.0
    assert trace.duration_s == pytest.approx((position.size - 1) / 100.0)
    # The two axes say the same thing about any moment of the lap.
    for seconds in (0.0, 5.0, 7.5, 42.0):
        where = -300.0 + 40.0 * seconds
        assert trace.position_at_time(seconds) == pytest.approx(where, abs=1e-6)
        assert trace.time_at(AXIS_DISTANCE, where) == pytest.approx(seconds, abs=1e-6)
        assert trace.time_at(AXIS_TIME, seconds) == seconds
        assert trace.value_at(AXIS_DISTANCE, seconds) == pytest.approx(where, abs=1e-6)
        assert trace.value_at(AXIS_TIME, seconds) == seconds
        assert trace.xy_at_time(seconds) == pytest.approx(_expected_xy(where), abs=1e-3)
    # The finish line is where the ruler reads zero, 7.5 s into this file.
    assert trace.xy_at_time(trace.time_at_position(0.0)) == pytest.approx((RADIUS, 0.0), abs=1e-3)


def test_cursor_beyond_the_lap_is_clamped_to_its_ends():
    position = np.arange(10.0, 3290.0, 0.4)
    trace = lap_trace(_lap(position))
    assert trace.time_at(AXIS_DISTANCE, -500.0) == 0.0
    assert trace.time_at(AXIS_DISTANCE, 9999.0) == pytest.approx(trace.duration_s)
    assert trace.time_at(AXIS_TIME, -3.0) == 0.0
    assert trace.time_at(AXIS_TIME, 1e6) == pytest.approx(trace.duration_s)
    assert np.isnan(trace.time_at(AXIS_DISTANCE, float("nan")))


def test_first_race_lap_has_a_position_although_lfs_reports_no_distance():
    """``CurrentLapDist`` stays at 0 for the whole first lap of a race."""
    position = np.arange(-70.0, 3300.0, 0.4)
    lap = _lap(position, travelled=False)
    trace = lap_trace(lap)
    assert trace.has_position
    assert trace.position_range == pytest.approx((-70.0, 3299.6))
    # ... so the lap can be drawn: this used to raise "no usable distance data".
    tmap = TrackMap.from_lap(lap, n_points=400)
    assert tmap.distance_m[0] == pytest.approx(-70.0)
    assert tmap.length_m == pytest.approx(3369.6)
    assert np.allclose(np.hypot(tmap.x_m, tmap.y_m), RADIUS, atol=0.05)
    x0, y0 = tmap.xy_at_distance(0.0)
    assert (x0, y0) == pytest.approx((RADIUS, 0.0), abs=0.05)


def test_file_without_the_ruler_falls_back_to_the_distance_travelled():
    position = np.arange(0.0, 3000.0, 0.4)
    trace = lap_trace(_lap(position, ruler=False))
    assert trace.has_position
    np.testing.assert_allclose(trace.position_m, position, atol=1e-6)


def test_basic_outsim_capture_can_be_followed_by_time_only():
    """No distance column at all: no place on the distance axis, but a path and a clock."""
    position = np.arange(0.0, 1000.0, 0.4)
    lap = _lap(position, ruler=False, drop=("current_lap_dist_m",))
    trace = lap_trace(lap)
    assert not trace.has_position
    assert trace.position_range is None
    assert not trace.supports(AXIS_DISTANCE)
    assert trace.supports(AXIS_TIME)
    assert np.isnan(trace.time_at(AXIS_DISTANCE, 100.0))
    assert np.isnan(trace.value_at(AXIS_DISTANCE, 1.0))
    assert trace.xy_at_time(10.0) == pytest.approx(_expected_xy(400.0), abs=1e-3)
    x, y = trace.outline(200)
    assert x.size == 200 and np.allclose(np.hypot(x, y), RADIUS, atol=0.05)
    assert trace.profile()[0].size == 0
    with pytest.raises(ValueError):
        TrackMap.from_lap(lap)


def test_a_position_means_the_first_time_the_car_was_there():
    """Stopped on the grid, then a spin that rolls the car back 20 m."""
    grid = np.full(200, -50.0)  # 2 s standing still
    run = np.arange(-50.0, 500.0, 0.5)
    back = np.arange(500.0, 480.0, -0.5)
    again = np.arange(480.0, 900.0, 0.5)
    position = np.concatenate([grid, run, back, again])
    trace = lap_trace(_lap(position))
    assert trace.n_samples == position.size  # nothing is dropped: time moves on
    assert trace.time_at_position(-50.0) == 0.0
    t_490 = trace.time_at_position(490.0)
    assert t_490 == pytest.approx((200 + (490.0 + 50.0) / 0.5) / 100.0, abs=0.011)
    # The height profile never doubles back.
    profile_x, profile_z = trace.profile()
    assert np.all(np.diff(profile_x) > 0)
    assert profile_x[-1] == pytest.approx(899.5)
    assert profile_z.shape == profile_x.shape
    # During the spin the car really was behind the 500 m mark again.
    t_spin = trace.time_at_position(500.0) + 0.2
    assert trace.position_at_time(t_spin) < 500.0


def test_rows_without_a_time_or_a_position_do_not_break_the_trace():
    """The truncated last line of a killed capture is a row of NaN."""
    position = np.arange(0.0, 2000.0, 0.4)
    lap = _lap(position)
    raw = lap.raw.copy()
    raw.loc[len(raw) - 1, :] = np.nan  # truncated last line
    raw.loc[100:102, ["pos_x", "pos_y", "pos_z"]] = np.nan
    raw.loc[300, "indexed_distance_m"] = np.nan
    raw.loc[400, "time_ms"] = raw.loc[399, "time_ms"]  # a repeated time stamp
    trace = lap_trace(LapTelemetry(raw=raw, car=CarSpec()))
    assert trace.n_samples == position.size - 2
    assert np.all(np.diff(trace.time_s) > 0)
    assert np.isfinite(trace.xy_at_time(1.01)).all()  # bridged over the missing rows
    assert trace.position_at_time(3.0) == pytest.approx(120.0, abs=1e-6)
    assert trace.time_at_position(1999.0) == pytest.approx(49.975, abs=0.01)


@pytest.mark.parametrize("columns", [(), ("pos_x",), ("time_ms", "pos_x")])
def test_file_without_a_time_column_gives_an_empty_trace(columns):
    raw = pd.DataFrame({name: [1.0, 2.0, 3.0] for name in columns})
    if "time_ms" in raw.columns:
        raw["time_ms"] = np.nan
    trace = lap_trace(LapTelemetry(raw=raw, car=CarSpec()))
    assert trace.n_samples == 0
    assert trace.duration_s == 0.0
    assert not trace.supports(AXIS_TIME) and not trace.supports(AXIS_DISTANCE)
    assert np.isnan(trace.time_at(AXIS_TIME, 1.0))
    assert trace.outline()[0].size == 0


def test_outline_keeps_the_shape_with_few_points():
    position = np.arange(0.0, TRACK_LENGTH, 0.4)
    trace = lap_trace(_lap(position))
    x, y = trace.outline(300)
    assert x.size == 300
    assert np.allclose(np.hypot(x, y), RADIUS, atol=0.2)
    # A lap with fewer samples than asked for is returned as it is.
    short = lap_trace(_lap(np.arange(0.0, 40.0, 0.4)))
    assert short.outline(1000)[0].size == 100


def test_track_map_of_several_laps_uses_the_stretch_they_share():
    early = _lap(np.arange(-200.0, 3000.0, 0.4))
    late = _lap(np.arange(50.0, 3310.0, 0.4))
    tmap = TrackMap.from_laps([early, late], n_points=200)
    assert tmap.distance_m[0] == pytest.approx(50.0)
    assert tmap.distance_m[-1] == pytest.approx(2999.6)
    assert np.allclose(np.hypot(tmap.x_m, tmap.y_m), RADIUS, atol=0.05)
    with pytest.raises(ValueError):
        TrackMap.from_laps([_lap(np.arange(0.0, 500.0, 0.4)), _lap(np.arange(900.0, 1500.0, 0.4))])


# ---------------------------------------------------------------------------
# The real capture, when it is on the machine
# ---------------------------------------------------------------------------


def test_real_first_race_lap_starts_before_the_line():
    lap = LapTelemetry.from_dataframe(_read(real_lap_csv("_lap00.csv")))
    trace = lap_trace(lap)
    assert trace.has_position
    lo, hi = trace.position_range
    assert lo == pytest.approx(-68.6, abs=0.5)  # on the grid
    assert hi == pytest.approx(3303.5, abs=1.0)
    assert trace.track_length_m == pytest.approx(3296.5, abs=0.5)
    assert trace.duration_s == pytest.approx(112.43, abs=0.05)
    # The car is at the same place when its position reads 100 m and one lap later.
    here = np.array(trace.xy_at_time(trace.time_at_position(0.0)))
    there = np.array(trace.xy_at_time(trace.time_at_position(trace.track_length_m)))
    assert np.linalg.norm(here - there) < 15.0  # two different lines through the same place


def test_real_flying_lap_matches_the_track_ruler():
    from lfs_telemetry.telemetry.track.loader import cached_track_geometry

    lap = LapTelemetry.from_dataframe(_read(real_lap_csv("_lap01.csv")))
    trace = lap_trace(lap)
    assert trace.position_range == pytest.approx((7.29, 3304.05), abs=0.1)
    geometry = cached_track_geometry("BL1")
    if geometry is None:
        pytest.skip("no bundled racing-line table for BL1")
    # The lap position of a sample is its distance along the bundled path.
    for where in (100.0, 1500.0, 3000.0):
        x, y = trace.xy_at_time(trace.time_at_position(where))
        along = geometry.lookup([x], [y])["track_s_m"][0]
        assert along == pytest.approx(where, abs=1.0)


def _read(path) -> pd.DataFrame:
    from lfs_telemetry.telemetry.replay import read_csv_dataframe

    return read_csv_dataframe(path)
