"""How each channel is shown: unit on screen and range of its axis."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfs_telemetry.telemetry import display
from lfs_telemetry.telemetry.channels import CHANNELS
from lfs_telemetry.telemetry.display import (
    FLAG,
    LINE,
    STEP,
    axis_range,
    colour_limits,
    display_for,
)

UNITS_ON_SCREEN = {
    "", "%", "km/h", "m/s", "g", "°", "°/s", "°/g", "rpm", "Nm", "bar", "kN", "kW", "mm",
    "mm/s", "°C", "m", "1/m", "s", "Hz", "1/s", "ms", "min", "kg", "ratio", "rad/g",
}  # fmt: skip


def test_every_channel_a_chart_can_draw_has_a_display():
    for column, info in CHANNELS.items():
        if not info.plottable:
            continue
        shown = display_for(column)
        assert shown.kind in (LINE, STEP, FLAG), column
        assert shown.unit in UNITS_ON_SCREEN, (column, shown.unit)
        # Nothing a driver reads is left in radians, newtons, watts or fractions.
        assert shown.unit not in ("rad", "rad/s", "N", "W", "frac", "m/s²"), column
        if shown.fixed is not None:
            assert shown.fixed[0] < shown.fixed[1], column


def test_booleans_are_flags_and_counters_are_steps():
    for column, info in CHANNELS.items():
        if info.plottable and info.units == "bool":
            assert display_for(column).kind == FLAG, column
    assert display_for("gear").kind == STEP
    assert display_for("ctx_view_lap_count").kind == STEP
    assert display_for("segment_id").kind == STEP


@pytest.mark.parametrize(
    ("column", "stored", "shown", "unit"),
    [
        ("speed_ms", 50.0, 180.0, "km/h"),
        ("throttle", 0.25, 25.0, "%"),
        ("input_steer", math.pi / 6, 30.0, "°"),
        ("accel_lat_mps2", 9.80665, 1.0, "g"),
        ("engine_ang_vel_rads", 2 * math.pi * 100, 6000.0, "rpm"),
        ("wheel_FL_vertical_load_n", 5110.0, 5.11, "kN"),
        ("wheel_RR_slip_ratio", -0.07, -7.0, "%"),
        ("wheel_FL_tan_slip_angle", math.tan(math.radians(8)), 8.0, "°"),
        ("wheel_FR_lean_rel_road_rad", math.radians(-5.3), -5.3, "°"),
        ("wheel_RL_susp_deflect_m", 0.042, 42.0, "mm"),
        ("wheel_RL_susp_speed_mps", -0.15, -150.0, "mm/s"),
        ("tyre_work_w_FL", 12_000.0, 12.0, "kW"),
        ("yaw_rate_rads", math.radians(20), 20.0, "°/s"),
        ("fuel", 0.0498, 4.98, "%"),
        ("wheel_FL_air_temp_c", 44.0, 44.0, "°C"),
    ],
)
def test_units_a_driver_reads(column, stored, shown, unit):
    rule = display_for(column)
    assert rule.unit == unit
    assert float(rule.shown(stored)) == pytest.approx(shown, rel=1e-6)


def test_the_four_wheels_of_a_quantity_share_one_scale():
    for family in (
        "vertical_load_n",
        "slip_ratio",
        "tan_slip_angle",
        "air_temp_c",
        "susp_deflect_m",
    ):
        keys = {display.share_key(f"wheel_{c}_{family}") for c in ("FL", "FR", "RL", "RR")}
        assert len(keys) == 1, family
    assert display.share_key("speed_ms") == "speed_ms"
    assert display.share_key("friction_use_FL") == display.share_key("friction_use_RR")


def test_one_sample_of_wheelspin_does_not_set_the_scale():
    """A slip ratio of 5.7 made the chart run from -1 to 3: the tyre works within 15 %."""
    slip = np.r_[np.random.default_rng(1).normal(0.0, 0.03, 10_000), 5.7]
    assert axis_range([("wheel_FL_slip_ratio", slip)]) == (-30.0, 30.0)
    # A channel without a fixed range: the bulk of the samples decides.
    load = np.r_[np.random.default_rng(2).uniform(1500.0, 5000.0, 10_000), 60_000.0]
    low, high = axis_range([("wheel_FL_vertical_load_n", load)])
    assert low == 0.0 and 5.0 <= high <= 10.0


def test_signed_channels_are_centred_and_noise_is_not_a_mountain_range():
    low, high = axis_range([("accel_lat_mps2", np.array([-12.0, 3.0, 9.0]))])
    assert low == -high and high >= 1.2
    # A car that goes straight: 0.02 g of noise is drawn flat, on an axis of 1 g.
    low, high = axis_range([("accel_lat_mps2", np.random.default_rng(3).normal(0, 0.2, 5_000))])
    assert (low, high) == (-1.0, 1.0)


def test_speed_starts_at_zero_and_ends_on_a_round_number():
    low, high = axis_range([("speed_ms", np.linspace(15.0, 50.3, 2_000))])
    assert low == 0.0 and high == 200.0


def test_series_on_one_axis_get_one_range():
    front = np.linspace(1_000.0, 5_200.0, 1_000)
    rear = np.linspace(500.0, 3_200.0, 1_000)
    both = axis_range([("wheel_FL_vertical_load_n", front), ("wheel_RL_vertical_load_n", rear)])
    assert both == axis_range(
        [("wheel_RL_vertical_load_n", rear), ("wheel_FL_vertical_load_n", front)]
    )
    assert both[0] == 0.0 and both[1] >= 5.2


def test_fixed_ranges_and_nothing_to_show():
    assert axis_range([("throttle", np.array([0.2, 0.4]))]) == (0.0, 100.0)
    assert axis_range([("friction_use_FL", np.array([0.3, 2.4]))]) == (0.0, 1.5)
    assert axis_range([]) is None
    assert axis_range([("speed_ms", np.array([np.nan, np.nan]))]) is None


def test_a_column_nobody_knows_is_a_plain_line():
    shown = display_for("my_own_column")
    assert (shown.kind, shown.unit, shown.fixed) == (LINE, "", None)
    assert axis_range([("my_own_column", np.array([3.0, 7.0]))]) == (2.5, 7.5)


def test_limits_are_a_whole_number_of_round_steps():
    step = display._step
    assert [step(span) for span in (0.8, 2.0, 2.56, 4.0, 16.0, 181.0, 8000.0)] == [
        0.1,
        0.25,
        0.5,
        0.5,
        2.0,
        25.0,
        1000.0,
    ]
    # 1.28 g either side: an axis of 1.5 g, not of 2.5.
    low, high = axis_range([("accel_lat_mps2", np.array([-12.0] * 50 + [9.0] * 50))])
    assert (low, high) == (-1.5, 1.5)
    # Tyre temperatures of 30 to 45 degrees: 25 to 50, not 0 to 100.
    temps = np.linspace(30.0, 45.0, 500)
    assert axis_range([("wheel_FL_air_temp_c", temps)]) == (27.5, 47.5)


# ---------------------------------------------------------------------------
# Colour scales (the painted line of the track map)
# ---------------------------------------------------------------------------


def test_a_colour_scale_spends_its_colours_where_the_lap_is_driven():
    """A lap between 60 and 130 km/h: the scale does not start at zero as the axis does."""
    speed = np.linspace(60.0, 130.0, 2_000) / 3.6
    assert colour_limits("speed_ms", speed) == (60.0, 130.0)
    assert axis_range([("speed_ms", speed)]) == (0.0, 140.0)
    # A slow lap still gets a scale wide enough to read: the least span of the channel.
    low, high = colour_limits("speed_ms", np.linspace(40.0, 45.0, 500) / 3.6)
    assert high - low >= 50.0 and low <= 40.0 and high >= 45.0


def test_a_colour_scale_is_not_set_by_the_place_where_the_car_stood_still():
    """Time lost per metre: a spin that costs three seconds in forty metres is 1 % of a lap."""
    rng = np.random.default_rng(7)
    slope = rng.normal(0.0, 0.0008, 3_000)  # a tenth of a second or two per 100 m
    slope[1_000:1_030] = 0.075  # the spin: 7.5 s per 100 m
    low, high = colour_limits("delta_t_slope_s_per_m", slope)
    assert display_for("delta_t_slope_s_per_m").unit == "s/100 m"
    assert low == -high, "a gain and a loss of the same size get the same strength of colour"
    assert 0.1 <= high <= 0.25
    # The axis rule would have followed the spin and painted the rest of the lap grey.
    assert axis_range([("delta_t_slope_s_per_m", slope)])[1] > 5.0


def test_a_colour_scale_has_the_fixed_range_of_a_channel_that_has_one():
    assert colour_limits("throttle", np.array([0.2, 0.4])) == (0.0, 100.0)
    assert colour_limits("speed_ms", np.array([np.nan])) is None
    # Two laps that match to the hundredth: the least difference worth a colour.
    low, high = colour_limits("delta_t_slope_s_per_m", np.zeros(100))
    assert low == -high and 0.05 <= high <= 0.06
