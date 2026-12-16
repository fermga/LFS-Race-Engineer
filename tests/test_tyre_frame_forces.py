"""Wheel X/Y forces are in car axes; the tyre split needs the steer angle (ERR-20).

OutSim ``XForce`` / ``YForce`` are "force right" / "force forward" of the
car. The enrichment used Y as the tyre's longitudinal force, so on a
steered wheel the cornering force leaked into brake bias, brake power,
the friction split and the tyre work.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import channel_info, enrich_dataframe
from lfs_telemetry.telemetry.frames import car_to_tyre
from lfs_telemetry.telemetry.observables import CarSpec
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import HEADING_EAST, real_lap_csv, world_motion

SPEED = 25.0
STEER = 0.3  # rad, front wheels steered to the left
FRONT_LOAD = 3000.0
REAR_LOAD = 2500.0


def _in_car_axes(tyre_long: float, tyre_lat: float, steer: float) -> tuple[float, float]:
    """Car-frame (X right, Y forward) components of a tyre-frame force.

    At steer angle ``d`` (positive to the left) the tyre's rolling
    direction is ``(-sin d, cos d)`` and its right side ``(cos d, sin d)``.
    """
    x = -tyre_long * math.sin(steer) + tyre_lat * math.cos(steer)
    y = tyre_long * math.cos(steer) + tyre_lat * math.sin(steer)
    return x, y


def _frame(
    *,
    front_long: float = 0.0,
    front_lat: float = 0.0,
    rear_long: float = 0.0,
    rear_lat: float = 0.0,
    brake: float = 0.0,
    steer: float | None = STEER,
    n: int = 20,
) -> pd.DataFrame:
    """Tyre forces given along/across each tyre, written as OutSim sends them."""
    cols: dict[str, object] = {
        "time_ms": np.arange(n) * 10,
        "car": "FOX",
        "speed_ms": np.full(n, SPEED),
        **world_motion(n, heading=HEADING_EAST, v_long=SPEED),
        "throttle": np.zeros(n),
        "brake": np.full(n, brake),
    }
    front_x, front_y = _in_car_axes(front_long, front_lat, steer or 0.0)
    for c, x, y, load, wheel_steer in (
        ("FL", front_x, front_y, FRONT_LOAD, steer),
        ("FR", front_x, front_y, FRONT_LOAD, steer),
        ("RL", rear_lat, rear_long, REAR_LOAD, 0.0),
        ("RR", rear_lat, rear_long, REAR_LOAD, 0.0),
    ):
        cols[f"wheel_{c}_x_force_n"] = x
        cols[f"wheel_{c}_y_force_n"] = y
        cols[f"wheel_{c}_vertical_load_n"] = load
        cols[f"wheel_{c}_tan_slip_angle"] = 0.10
        cols[f"wheel_{c}_slip_ratio"] = 0.05
        if wheel_steer is not None:
            cols[f"wheel_{c}_steer_rad"] = wheel_steer
    return pd.DataFrame(cols)


def test_car_to_tyre_axes():
    # Not steered: X is the tyre's lateral axis, Y its rolling direction.
    lon, lat = car_to_tyre(100.0, 30.0, 0.0)
    assert (float(lon), float(lat)) == pytest.approx((30.0, 100.0))
    # Steered 90° to the left: the tyre rolls towards the car's left, so a
    # force towards the car's right pushes it backwards.
    lon, lat = car_to_tyre(100.0, 0.0, math.pi / 2)
    assert (float(lon), float(lat)) == pytest.approx((-100.0, 0.0), abs=1e-9)
    lon, lat = car_to_tyre(0.0, 100.0, math.pi / 2)
    assert (float(lon), float(lat)) == pytest.approx((0.0, 100.0), abs=1e-9)


def test_steered_wheel_under_pure_lateral_force():
    """Cornering left with free-rolling front wheels and the brake pedal held."""
    spec = CarSpec()
    lateral = -3000.0  # N, towards the tyres' left (the inside of the corner)
    out = enrich_dataframe(
        _frame(front_lat=lateral, rear_lat=-2000.0, brake=0.5),
        spec,
    )
    # In car axes the front wheels do show a rearward force...
    assert out["wheel_FL_y_force_n"].iloc[0] == pytest.approx(lateral * math.sin(STEER))
    # ...but along the tyre there is none: it is all lateral.
    np.testing.assert_allclose(out["wheel_FL_tyre_long_force_n"], 0.0, atol=1e-9)
    np.testing.assert_allclose(out["wheel_FL_tyre_lat_force_n"], lateral)
    np.testing.assert_allclose(out["wheel_RL_tyre_lat_force_n"], -2000.0)

    # No tyre is braking, so there is no brake power and no brake bias.
    np.testing.assert_allclose(out["brake_power_w"], 0.0, atol=1e-6)
    assert out["brake_bias_front_real"].isna().all()
    # The friction ellipse is used laterally only...
    np.testing.assert_allclose(out["friction_use_FL"], abs(lateral) / (spec.mu_lat * FRONT_LOAD))
    # ...and the tyre only does lateral slip work: |F_lat| · v · tan(alpha).
    np.testing.assert_allclose(out["tyre_work_w_FL"], abs(lateral) * SPEED * 0.10)


def test_trail_braking_bias_ignores_the_cornering_force():
    """Front tyres brake at 1500 N each and corner; rears brake at 500 N each."""
    out = enrich_dataframe(
        _frame(front_long=-1500.0, front_lat=-3000.0, rear_long=-500.0, brake=0.6),
        CarSpec(),
    )
    np.testing.assert_allclose(out["wheel_FR_tyre_long_force_n"], -1500.0)
    np.testing.assert_allclose(out["brake_bias_front_real"], 3000.0 / 4000.0)
    np.testing.assert_allclose(out["brake_power_w"], 4000.0 * SPEED)


def test_unsteered_or_unknown_steer_leaves_the_forces_as_they_are():
    for steer in (0.0, None):  # None: no steer_rad column for the fronts
        out = enrich_dataframe(_frame(front_long=-800.0, front_lat=1200.0, steer=steer), CarSpec())
        np.testing.assert_allclose(out["wheel_FL_tyre_long_force_n"], -800.0)
        np.testing.assert_allclose(out["wheel_FL_tyre_lat_force_n"], 1200.0)


def test_registry_separates_car_axes_from_tyre_axes():
    assert "car" in channel_info("wheel_FL_x_force_n").label.lower()
    assert "car axes" in channel_info("wheel_FL_y_force_n").description
    lon = channel_info("wheel_FR_tyre_long_force_n")
    lat = channel_info("wheel_FR_tyre_lat_force_n")
    assert lon.label == "Tyre long. force FR" and lon.group == "Tyre" and lon.units == "N"
    assert lat.label == "Tyre lat. force FR" and lat.group == "Tyre"
    assert "rolling direction" in lon.interpretation
    assert "neumático" in lon.tooltip_html(language="es")


def test_real_lap_free_rolling_front_wheels_have_little_longitudinal_force():
    """Coasting through corners: what Y shows on the fronts is cornering force."""
    raw = read_csv_dataframe(real_lap_csv())
    out = enrich_dataframe(raw)
    coasting = (
        (raw["throttle"] < 0.02)
        & (raw["brake"] < 0.02)
        & (out["ground_speed_ms"] > 15.0)
        & (raw["wheel_FL_steer_rad"].abs() > 0.08)
    )
    assert coasting.sum() > 100
    for c in ("FL", "FR"):
        car_y = raw.loc[coasting, f"wheel_{c}_y_force_n"].abs().mean()
        tyre_long = out.loc[coasting, f"wheel_{c}_tyre_long_force_n"].abs().mean()
        assert car_y > 1000.0, (c, car_y)
        assert tyre_long < 0.4 * car_y, (c, tyre_long, car_y)
