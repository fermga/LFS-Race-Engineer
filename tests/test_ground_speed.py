"""Physics uses the ground speed, not the speedometer (ERR-10).

OutGauge ``Speed`` (``speed_ms``) follows the wheels: it reads ~0 while
they are locked and too much while they spin. ``ground_speed_ms`` is the
magnitude of the OutSim velocity vector.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import channel_info, enrich_dataframe
from lfs_telemetry.telemetry.observables import CarSpec
from lfs_telemetry.telemetry.protocol.packets import WHEEL_ORDER
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import HEADING_EAST, real_lap_csv, world_motion

TRUE_SPEED = 30.0


def _frame(speedometer: float, *, n: int = 50, with_velocity: bool = True) -> pd.DataFrame:
    """Car really doing 30 m/s while the speedometer shows ``speedometer``."""
    cols: dict[str, object] = {
        "time_ms": np.arange(n) * 10,
        "car": "FOX",
        "speed_ms": np.full(n, speedometer),
        "ang_vel_z": np.full(n, 0.2),
        "input_steer": np.full(n, 0.05),
        "throttle": np.zeros(n),
        "brake": np.zeros(n),
    }
    if with_velocity:
        cols.update(world_motion(n, heading=HEADING_EAST, v_long=TRUE_SPEED))
        cols["vel_z"] = np.zeros(n)
    for c in WHEEL_ORDER:
        cols[f"wheel_{c}_vertical_load_n"] = 1500.0
        cols[f"wheel_{c}_x_force_n"] = 300.0
        cols[f"wheel_{c}_y_force_n"] = -500.0  # braking
        cols[f"wheel_{c}_tan_slip_angle"] = 0.04
        cols[f"wheel_{c}_slip_ratio"] = -0.02
    return pd.DataFrame(cols)


def test_ground_speed_is_the_velocity_magnitude_without_needing_a_heading():
    frame = pd.DataFrame(
        {
            "time_ms": [0, 10, 20],
            "car": "FOX",
            "vel_x": [3.0, 0.0, -3.0],
            "vel_y": [4.0, -5.0, 4.0],
            "vel_z": [0.0, 0.0, 12.0],
        }
    )
    out = enrich_dataframe(frame, CarSpec())
    np.testing.assert_allclose(out["ground_speed_ms"], [5.0, 5.0, 13.0])


def test_locked_wheels_do_not_zero_the_physics():
    """Speedometer at 0 (locked wheels) while the car still does 30 m/s."""
    spec = CarSpec()
    frame = _frame(speedometer=0.0)
    frame["brake"] = 1.0
    out = enrich_dataframe(frame, spec)
    np.testing.assert_allclose(out["ground_speed_ms"], TRUE_SPEED)
    np.testing.assert_allclose(
        out["yaw_rate_theoretical_rads"], TRUE_SPEED * math.tan(0.05) / spec.wheelbase_m
    )
    # 4 wheels x 500 N of braking force at 30 m/s.
    np.testing.assert_allclose(out["brake_power_w"], 4 * 500.0 * TRUE_SPEED)
    # |F_lat|·v·tan(alpha) + |F_long|·v·|slip ratio|
    expected_work = 300.0 * TRUE_SPEED * 0.04 + 500.0 * TRUE_SPEED * 0.02
    np.testing.assert_allclose(out["tyre_work_w_FL"], expected_work)


def test_wheelspin_does_not_inflate_the_physics():
    """Speedometer at 60 m/s (spinning wheels) while the car does 30 m/s."""
    spec = CarSpec()
    out = enrich_dataframe(_frame(speedometer=60.0), spec)
    np.testing.assert_allclose(
        out["yaw_rate_theoretical_rads"], TRUE_SPEED * math.tan(0.05) / spec.wheelbase_m
    )
    expected_work = 300.0 * TRUE_SPEED * 0.04 + 500.0 * TRUE_SPEED * 0.02
    np.testing.assert_allclose(out["tyre_work_w_RR"], expected_work)


def test_coasting_flag_follows_the_ground_speed():
    moving = enrich_dataframe(_frame(speedometer=0.0), CarSpec())
    assert moving["coasting"].all()  # rolling at 30 m/s off both pedals


def test_speedometer_is_only_a_fallback_without_outsim_velocity():
    spec = CarSpec()
    out = enrich_dataframe(_frame(speedometer=20.0, with_velocity=False), spec)
    assert "ground_speed_ms" not in out.columns
    np.testing.assert_allclose(
        out["yaw_rate_theoretical_rads"], 20.0 * math.tan(0.05) / spec.wheelbase_m
    )


def test_registry_says_which_speed_is_which():
    speedo = channel_info("speed_ms")
    assert "Speedometer" in speedo.description
    assert "wheel" in speedo.interpretation
    ground = channel_info("ground_speed_ms")
    assert ground.group == "Vehicle"
    assert ground.units == "m/s"
    assert "OutSim" in ground.description
    assert "velocímetro" in speedo.tooltip_html(language="es").lower()


def test_real_lap_speedometer_drops_while_the_car_keeps_moving():
    out = enrich_dataframe(read_csv_dataframe(real_lap_csv()))
    assert out["speed_ms"].min() < 1.0  # locked front wheels under braking
    assert out["ground_speed_ms"].min() > 10.0  # ...on a flying lap
    assert (out["ground_speed_ms"] - out["speed_ms"]).abs().max() > 20.0
    assert out["ground_speed_ms"].max() == pytest.approx(49.9, abs=0.5)
