"""A lap as a line painted by a datum, and the axis the marks of a map are placed along.

What the track map of Studio draws, without Qt: the stretches a lap is
cut in, the value that colours each, the scale it is read on, and the
paths that gather the stretches of one colour. Synthetic laps on a circle.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.track_map import (
    NEEDS_TWO_LAPS,
    NO_CHANNEL,
    NO_POSITION,
    PAINT_DELTA,
    PAINT_KINDS,
    PAINT_LAP,
    PAINT_PEDALS,
    PAINT_SPEED,
    PAINT_TYRES,
    TYRE_FAR,
    TYRE_GOOD,
    TYRE_NEAR,
    LinePaint,
    TrackAxis,
    delta_slope,
    lap_trace,
    line_paint,
    paint_problem,
    worst_tyre_band,
)
from tests.track_scenes import make_lap, make_track

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS


@pytest.fixture
def track(tmp_path: Path):
    return make_track(tmp_path, "XX1", radius=RADIUS, n_nodes=120, finish_node=30)


def _paint(values, low=0.0, high=1.0) -> LinePaint:
    value = np.asarray(values, dtype=float)
    points = np.arange(value.size + 1, dtype=float)
    return LinePaint("speed", points, 10.0 * points, value, low, high)


# ---------------------------------------------------------------------------
# Stretches, colours and paths
# ---------------------------------------------------------------------------


def test_a_lap_is_cut_in_stretches_of_the_path_driven(track):
    trace = lap_trace(make_lap(track, hz=100.0))  # 0.4 m per sample
    starts = trace.stretches(2.0)
    assert starts[0] == 0 and np.all(np.diff(starts) > 0)
    # Five samples to a stretch of 2 m, all the way round.
    assert np.median(np.diff(starts)) == 5
    assert starts.size == pytest.approx(LAP / 2.0, rel=0.02)
    assert np.isfinite(trace.x_m[starts]).all()
    # A file without a world position has no path to cut.
    blind = make_lap(track)
    blind.raw = blind.raw.drop(columns=["pos_x", "pos_y"])
    assert lap_trace(blind).stretches().size == 0


def test_a_scale_saturates_at_its_ends_and_skips_what_has_no_value():
    paint = _paint([-5.0, 0.0, 0.24, 0.26, 0.99, 1.0, 7.0, np.nan], low=0.0, high=1.0)
    assert paint.levels(4).tolist() == [0, 0, 0, 1, 3, 3, 3, -1]
    # A scale with a middle, cut in an odd number: zero has a colour of its own.
    centred = _paint([-1.0, -0.04, 0.0, 0.04, 1.0], low=-1.0, high=1.0)
    assert centred.levels(21).tolist() == [0, 10, 10, 10, 20]
    assert _paint([0.5], low=1.0, high=1.0).levels(4).tolist() == [-1], "a scale without a span"


def test_stretches_of_one_colour_are_one_path_with_gaps():
    paint = _paint([0.1, 0.2, 0.9, np.nan, 0.8, 0.1])
    paths = paint.paths(2)
    assert sorted(paths) == [0, 1]
    low_x, low_y = paths[0]
    # Stretches 0 and 1 (points 0 to 2), a gap, then stretch 5 (points 5 and 6).
    np.testing.assert_array_equal(low_x, [0.0, 1.0, 2.0, np.nan, 5.0, 6.0])
    np.testing.assert_array_equal(low_y, [0.0, 10.0, 20.0, np.nan, 50.0, 60.0])
    high_x, _ = paths[1]
    np.testing.assert_array_equal(high_x, [2.0, 3.0, np.nan, 4.0, 5.0])
    # Two neighbours of different colours share their point: the line has no hole.
    assert low_x[2] == high_x[0]
    # The rim under the paint follows every stretch that has a value, and no other.
    rim_x, _ = paint.painted_path()
    np.testing.assert_array_equal(rim_x, [0.0, 1.0, 2.0, 3.0, np.nan, 4.0, 5.0, 6.0])
    assert _paint([np.nan, np.nan]).painted_path() is None
    assert _paint([np.nan]).paths(8) == {}


# ---------------------------------------------------------------------------
# The data
# ---------------------------------------------------------------------------


def test_speed_is_in_kmh_on_a_scale_that_fits_the_lap(track):
    lap = make_lap(track)
    lap.raw["speed_ms"] = np.linspace(20.0, 50.0, len(lap.raw))
    paint = line_paint(PAINT_SPEED, lap, lap_trace(lap))
    assert paint is not None and (paint.kind, paint.unit) == (PAINT_SPEED, "km/h")
    assert paint.x_m.size == paint.value.size + 1 == paint.y_m.size
    assert paint.value[0] == pytest.approx(72.0, abs=1.0)
    assert paint.value[-1] == pytest.approx(180.0, abs=1.0)
    assert (paint.low, paint.high) == (60.0, 180.0)
    np.testing.assert_allclose(np.hypot(paint.x_m, paint.y_m), RADIUS, atol=0.05)


def test_time_lost_per_metre_is_what_the_difference_of_pace_says(track):
    """36 m/s against 40 m/s: 1/36 - 1/40 seconds lost every metre."""
    reference = make_lap(track, "fast.csv", speed_ms=40.0)
    slower = make_lap(track, "slow.csv", speed_ms=36.0)
    position, slope = delta_slope(reference, slower)
    assert position[0] >= 0.0 and position[-1] <= LAP + 1.0
    np.testing.assert_allclose(slope, 1 / 36 - 1 / 40, rtol=0.02)
    _position, gain = delta_slope(slower, reference)
    np.testing.assert_allclose(gain, 1 / 40 - 1 / 36, rtol=0.02)  # the faster lap gains
    paint = line_paint(PAINT_DELTA, slower, lap_trace(slower), reference)
    assert paint is not None and paint.unit == "s/100 m"
    known = paint.value[np.isfinite(paint.value)]
    assert known.size > 0.97 * paint.value.size  # all but the last metres of the file
    np.testing.assert_allclose(known, 100.0 * (1 / 36 - 1 / 40), rtol=0.02)
    assert paint.low == -paint.high
    # A lap that shares no stretch of the track with the reference.
    elsewhere = make_lap(track, "partial.csv", start_m=300.0, length_m=100.0)
    early = make_lap(track, "early.csv", start_m=10.0, length_m=100.0)
    assert delta_slope(early, elsewhere)[0].size == 0


def test_what_the_car_did_before_the_line_is_not_compared(track):
    """A lap from the grid: its run to the line is no part of the lap."""
    reference = make_lap(track, "fast.csv", speed_ms=40.0)
    from_grid = make_lap(track, "grid.csv", start_m=-80.0, length_m=LAP + 80.0, speed_ms=36.0)
    paint = line_paint(PAINT_DELTA, from_grid, lap_trace(from_grid), reference)
    assert paint is not None
    before_the_line = int(80.0 / 2.0) - 2
    assert np.isnan(paint.value[:before_the_line]).all()
    assert np.isfinite(paint.value[before_the_line + 4 : -2]).all()


def test_pedals_are_the_throttle_above_zero_and_the_brake_below(track):
    lap = make_lap(track)
    n = len(lap.raw)
    lap.raw["throttle"] = np.where(np.arange(n) < n // 2, 0.8, 0.1)
    lap.raw["brake"] = np.where(np.arange(n) < n // 2, 0.0, 0.5)
    paint = line_paint(PAINT_PEDALS, lap, lap_trace(lap))
    assert paint is not None and (paint.low, paint.high, paint.unit) == (-100.0, 100.0, "%")
    assert paint.value[5] == pytest.approx(80.0)
    assert paint.value[-5] == pytest.approx(-50.0), "the pedal pressed harder is the one shown"
    # A capture with the pedals of OutSim only.
    other = make_lap(track, "outsim.csv")
    other.raw["input_throttle"] = 1.0
    other.raw["input_brake"] = 0.0
    assert line_paint(PAINT_PEDALS, other, lap_trace(other)).value[3] == pytest.approx(100.0)


def _with_tyres(lap: LapTelemetry) -> LapTelemetry:
    n = len(lap.raw)
    for wheel in ("FL", "FR", "RL", "RR"):
        lap.raw[f"wheel_{wheel}_slip_fraction"] = np.full(n, 0.3)
        lap.raw[f"wheel_{wheel}_slip_ratio"] = np.full(n, 0.01)
        lap.raw[f"wheel_{wheel}_tan_slip_angle"] = np.full(n, 0.02)
        lap.raw[f"wheel_{wheel}_vertical_load_n"] = np.full(n, 3000.0)
        lap.raw[f"wheel_{wheel}_touching"] = np.ones(n)
    return lap


def test_a_lock_up_of_one_sample_is_not_lost_between_two_points(track):
    """The worst tyre of the worst sample of each stretch is what paints it."""
    lap = _with_tyres(make_lap(track, hz=100.0))  # five samples to a stretch
    lap.raw.loc[1003, "wheel_RR_slip_fraction"] = 1.0
    lap.raw.loc[1003, "wheel_RR_slip_ratio"] = -1.0  # locked solid for a hundredth of a second
    lap.raw.loc[1200:1220, "wheel_FL_slip_fraction"] = 0.8
    band = worst_tyre_band(lap.enriched)
    assert band is not None and band[1003] == TYRE_FAR and band[1002] == TYRE_GOOD
    paint = line_paint(PAINT_TYRES, lap, lap_trace(lap))
    assert paint is not None and (paint.low, paint.high) == (0.5, 4.5)
    levels = paint.levels(4)
    assert np.count_nonzero(levels == 3) == 1, "one stretch far past the limit"
    assert levels[1003 // 5] == 3
    assert 4 <= np.count_nonzero(levels == 1) <= 6
    assert np.count_nonzero(levels == 0) > 250
    assert set(np.unique(band[np.isfinite(band)])) == {TYRE_GOOD, TYRE_NEAR, TYRE_FAR}


def test_no_wheel_on_the_ground_is_no_tyre_state(track):
    lap = _with_tyres(make_lap(track))
    for wheel in ("FL", "FR", "RL", "RR"):
        lap.raw.loc[10:20, f"wheel_{wheel}_touching"] = 0.0
    band = worst_tyre_band(lap.enriched)
    assert np.isnan(band[10:21]).all() and band[9] == TYRE_GOOD
    assert worst_tyre_band(make_lap(track, "bare.csv").enriched) is None


def test_why_a_lap_cannot_be_painted(track):
    lap = make_lap(track)
    other = make_lap(track, "other.csv")
    assert paint_problem(PAINT_LAP, lap) == ""
    assert paint_problem(PAINT_SPEED, lap) == ""
    assert paint_problem(PAINT_DELTA, lap) == NEEDS_TWO_LAPS
    assert paint_problem(PAINT_DELTA, lap, lap) == NEEDS_TWO_LAPS, "a lap against itself"
    assert paint_problem(PAINT_DELTA, lap, other) == ""
    assert paint_problem(PAINT_PEDALS, lap) == NO_CHANNEL
    assert paint_problem(PAINT_TYRES, lap) == NO_CHANNEL
    assert paint_problem(PAINT_TYRES, _with_tyres(make_lap(track, "tyres.csv"))) == ""
    basic = make_lap(track, "basic.csv", ruler=False)
    basic.raw = basic.raw.drop(columns=["current_lap_dist_m"])
    assert paint_problem(PAINT_DELTA, basic, other) == NO_POSITION
    assert paint_problem(PAINT_SPEED, basic) == "", "a lap without position still has a path"
    no_speed = LapTelemetry(raw=lap.raw.drop(columns=["speed_ms"]), car=CarSpec())
    assert paint_problem(PAINT_SPEED, no_speed) == NO_CHANNEL
    # What cannot be painted gives no line; neither does "lap", which paints nothing.
    for kind in PAINT_KINDS:
        if paint_problem(kind, lap):
            assert line_paint(kind, lap, lap_trace(lap)) is None
    assert line_paint(PAINT_LAP, lap, lap_trace(lap)) is None
    empty = LapTelemetry(raw=pd.DataFrame({"time_ms": [0.0], "speed_ms": [1.0]}), car=CarSpec())
    assert line_paint(PAINT_SPEED, empty, lap_trace(empty)) is None


# ---------------------------------------------------------------------------
# The middle of the road
# ---------------------------------------------------------------------------


def test_axis_of_a_track_says_where_the_road_is_and_which_way_is_right(track):
    axis = TrackAxis.from_profile(track.profile)
    assert axis.lap_length_m == pytest.approx(LAP, rel=0.01)
    assert axis.centre == pytest.approx((0.0, 0.0), abs=1.0)
    for position in (0.0, 123.0, LAP - 1.0):
        at = axis.at(position)
        here = track.at(position)[0]
        assert (at.x_m, at.y_m) == pytest.approx((here[0], here[1]), abs=0.1)
        # The ring is driven anticlockwise: the right of the car is the outside.
        outward = np.array([here[0], here[1]]) / RADIUS
        assert (at.right_x, at.right_y) == pytest.approx(tuple(outward), abs=0.02)
        assert (at.left_m, at.right_m) == pytest.approx((5.0, 5.0))
    # A circuit goes round: a position past the line is a position after it.
    wrapped, plain = axis.at(axis.lap_length_m + 50.0), axis.at(50.0)
    assert (wrapped.x_m, wrapped.y_m) == pytest.approx((plain.x_m, plain.y_m), abs=0.05)
    assert axis.at(float("nan")) is None


def test_axis_of_a_lap_is_the_line_it_drove_and_ends_where_the_file_does(track):
    trace = lap_trace(make_lap(track, start_m=100.0, length_m=200.0))
    axis = TrackAxis.from_trace(trace)
    assert axis is not None and axis.lap_length_m is None
    at = axis.at(150.0)
    here = track.at(150.0)[0]
    assert (at.x_m, at.y_m) == pytest.approx((here[0], here[1]), abs=0.05)
    assert (at.left_m, at.right_m) == (0.0, 0.0), "the edges of the road are not known"
    assert axis.at(50.0) is None and axis.at(350.0) is None
    basic = make_lap(track, "basic.csv", ruler=False)
    basic.raw = basic.raw.drop(columns=["current_lap_dist_m"])
    assert TrackAxis.from_trace(lap_trace(basic)) is None


def test_the_number_of_a_bend_goes_on_its_outside_at_the_edge_of_the_road(track):
    axis = TrackAxis.from_profile(track.profile)
    here = np.array(track.at(123.0)[0][:2])
    outward = here / RADIUS
    # The ring is driven anticlockwise: a left-hand bend, with its outside on the right.
    x, y, away_x, away_y = axis.outside(123.0, "left")
    assert (away_x, away_y) == pytest.approx(tuple(outward), abs=0.02)
    assert (x, y) == pytest.approx(tuple(here + 5.0 * outward), abs=0.15)
    # A right-hand bend there would have it on the other side of the road.
    x, y, away_x, away_y = axis.outside(123.0, "right")
    assert (away_x, away_y) == pytest.approx(tuple(-outward), abs=0.02)
    assert (x, y) == pytest.approx(tuple(here - 5.0 * outward), abs=0.15)
    assert axis.outside(float("nan"), "left") is None
    # The line of a lap has no edges: the number goes beside the line itself.
    lap_axis = TrackAxis.from_trace(lap_trace(make_lap(track, start_m=100.0, length_m=200.0)))
    at = lap_axis.at(150.0)
    assert lap_axis.outside(150.0, "left")[:2] == pytest.approx((at.x_m, at.y_m))
    assert lap_axis.outside(400.0, "left") is None


def test_the_colours_of_each_scale_run_from_its_low_end_to_its_high_end():
    from lfs_telemetry.telemetry.map_style import (
        MAP_GAIN_COLOR,
        MAP_LEVEL_COLOR,
        MAP_LOSS_COLOR,
        MAP_SPEED_COLORS,
        MAP_TYRE_BAND_COLORS,
        colour_ramp,
    )
    from lfs_telemetry.telemetry.track_map import paint_colours

    delta, speed, pedals, tyres = (paint_colours(kind) for kind in PAINT_KINDS[1:])
    # An odd count for the two scales with a middle: "neither" has a colour of its own.
    assert len(delta) == len(pedals) == 21 and len(speed) == 24
    assert (delta[0], delta[10], delta[-1]) == (MAP_GAIN_COLOR, MAP_LEVEL_COLOR, MAP_LOSS_COLOR)
    assert pedals == delta[::-1]  # the brake below zero and the throttle above
    assert (speed[0], speed[-1]) == (MAP_SPEED_COLORS[0], MAP_SPEED_COLORS[-1])
    assert tyres == list(MAP_TYRE_BAND_COLORS)
    # A ramp goes in even steps from stop to stop, each part of the colour by itself.
    assert colour_ramp(("#000000", "#ffffff"), 3) == ["#000000", "#808080", "#ffffff"]
    assert colour_ramp(("#000000", "#102030", "#ff0000"), 5) == [
        "#000000",
        "#081018",
        "#102030",
        "#881018",
        "#ff0000",
    ]
    assert colour_ramp(("#AbCdEf",), 2) == ["#abcdef", "#abcdef"]
    assert colour_ramp(("#000000", "#ffffff"), 1) == ["#000000"]
