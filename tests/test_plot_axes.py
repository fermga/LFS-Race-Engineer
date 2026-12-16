"""Which channel goes on which axis of the stand-alone plots (ERR-38).

``scripts/motec_view.py`` drew the capture's ``accel_x`` as lateral g and
``accel_y`` as longitudinal g, and ``scripts/wheel_view.py`` took the
wheel's X force for the longitudinal one. ``telemetry.plot_axes`` now
decides; these tests pin it on a capture where the answer is known: a
clockwise circle is a right-hand corner at constant speed whichever way
the car points.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry, plot_axes
from lfs_telemetry.telemetry.constants import GRAVITY
from tests._capture_file import LATERAL_MPS2, RADIUS_M, SPEED_MS, write_capture


@pytest.fixture(scope="module")
def circle(tmp_path_factory) -> pd.DataFrame:
    path = write_capture(tmp_path_factory.mktemp("capture") / "circle_lap01.csv")
    return LapTelemetry.from_csv(path).enriched


def test_g_g_axes_are_car_frame_lateral_and_longitudinal(circle):
    lateral, longitudinal = plot_axes.g_g(circle)
    # A right-hander at constant speed: all of it lateral, to the right.
    assert lateral.values == pytest.approx(LATERAL_MPS2 / GRAVITY, abs=1e-3)
    assert longitudinal.values == pytest.approx(0.0, abs=1e-3)
    assert "Lateral" in lateral.label and "right" in lateral.label
    assert "Longitudinal" in longitudinal.label and "braking" in longitudinal.label
    # The world components the old plot used say neither: over a lap of
    # the circle each of them swings between -8 and +8 m/s².
    for column in ("accel_x", "accel_y"):
        assert circle[column].min() < -7.9 and circle[column].max() > 7.9


def test_g_g_puts_braking_at_the_bottom_whatever_the_heading():
    for heading, nose in ((0.0, (0.0, 1.0)), (np.pi / 2, (-1.0, 0.0)), (np.pi, (0.0, -1.0))):
        frame = pd.DataFrame(
            {
                "time_ms": np.arange(5) * 10,
                "car": "XFG",
                "heading": heading,
                "vel_x": 30.0 * nose[0],
                "vel_y": 30.0 * nose[1],
                "accel_x": -9.0 * nose[0],  # against the nose: braking
                "accel_y": -9.0 * nose[1],
            }
        )
        lateral, longitudinal = plot_axes.g_g(LapTelemetry.from_dataframe(frame).enriched)
        assert longitudinal.values == pytest.approx(-9.0 / GRAVITY)
        assert lateral.values == pytest.approx(0.0, abs=1e-9)


def test_friction_circle_axes_use_the_tyres_own_forces(circle):
    lateral, longitudinal = plot_axes.tyre_grip_use(circle, "FL")
    load = circle["wheel_FL_vertical_load_n"]
    assert lateral.values == pytest.approx(circle["wheel_FL_tyre_lat_force_n"] / load)
    assert longitudinal.values == pytest.approx(circle["wheel_FL_tyre_long_force_n"] / load)
    # In a right-hander every tyre pushes to the right.
    assert (lateral.values > 0.5).all()
    assert "Lateral" in lateral.label and "Longitudinal" in longitudinal.label
    # The capture's X force is in car axes: on the steered wheels it is
    # not the lateral tyre force, on the rear ones it is.
    assert not np.allclose(lateral.values, circle["wheel_FL_x_force_n"] / load, atol=1e-3)
    rear_lateral, _ = plot_axes.tyre_grip_use(circle, "RL")
    rear_load = circle["wheel_RL_vertical_load_n"]
    assert rear_lateral.values == pytest.approx(circle["wheel_RL_x_force_n"] / rear_load)


def test_friction_circle_is_undefined_for_a_wheel_in_the_air(circle):
    lifted = circle.copy()
    lifted.loc[lifted.index[:10], "wheel_FR_vertical_load_n"] = 0.0
    lateral, longitudinal = plot_axes.tyre_grip_use(lifted, "FR")
    assert np.isnan(lateral.values[:10]).all() and np.isnan(longitudinal.values[:10]).all()
    assert np.isfinite(lateral.values[10:]).all()


def test_lap_position_is_the_ruler_continued_past_the_line(circle):
    position = plot_axes.lap_position(circle)
    assert position.label == "Track position [m]"
    # The ruler jumps back to zero once in the capture; the axis does not.
    assert (np.diff(circle["indexed_distance_m"]) < -100.0).sum() == 1
    assert (np.diff(position.values) > 0.0).all()
    assert np.ptp(position.values) == pytest.approx(SPEED_MS * 19.99, rel=1e-3)
    assert np.ptp(position.values) > 2.0 * np.pi * RADIUS_M  # more than one lap of ruler
    no_ruler = circle.assign(indexed_distance_m=np.nan)
    assert plot_axes.lap_position(no_ruler).label == "Distance driven [m]"
    no_distance = no_ruler.assign(current_lap_dist_m=np.nan)
    by_time = plot_axes.lap_position(no_distance)
    assert by_time.label == "Time [s]" and by_time.values[-1] == pytest.approx(19.99)


def test_speed_is_the_ground_speed_not_the_speedometer(circle):
    speed = plot_axes.speed_kmh(circle)
    assert speed.label == "Ground speed [km/h]"
    assert speed.values == pytest.approx(SPEED_MS * 3.6)
    assert circle["speed_ms"].iloc[0] == pytest.approx(SPEED_MS * 1.02)  # the speedometer
    only_gauge = plot_axes.speed_kmh(circle.drop(columns=["ground_speed_ms"]))
    assert only_gauge.label == "Speedometer [km/h]"
    assert only_gauge.values == pytest.approx(SPEED_MS * 1.02 * 3.6)


def test_labels_come_from_the_channel_registry():
    assert plot_axes.label("accel_long_mps2") == "Long. accel [m/s²]"
    assert plot_axes.label("understeer_index") == "Understeer idx"  # no unit, no brackets
    assert plot_axes.wheel_label("vertical_load_n") == "Vert. load [N]"
    assert plot_axes.wheel_label("tyre_lat_force_n") == "Tyre lat. force [N]"
    assert plot_axes.WHEELS == ("FL", "FR", "RL", "RR")
    assert len(set(plot_axes.WHEEL_COLORS.values())) == 4
    assert tuple(plot_axes.WHEEL_COLORS) == plot_axes.WHEELS


def test_a_table_without_the_car_frame_channels_is_refused(circle):
    raw = LapTelemetry.from_dataframe(circle[["time_ms", "accel_x", "accel_y"]].copy()).raw
    with pytest.raises(KeyError, match="accel_lat_mps2"):
        plot_axes.g_g(raw)
    with pytest.raises(KeyError, match="wheel_FL_tyre_lat_force_n"):
        plot_axes.tyre_grip_use(raw, "FL")
