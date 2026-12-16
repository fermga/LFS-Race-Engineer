"""OutSim acceleration and velocity are world-frame vectors (ERR-04).

Every physical channel that needs "longitudinal" or "lateral" must first
rotate them by the heading. The scenarios below spell the world-frame
vectors out by hand from the LFS convention (heading anticlockwise from
above, 0 = nose along world +Y), so they do not lean on ``frames``.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import (
    LapTelemetry,
    StintTelemetry,
    channel_info,
    enrich_dataframe,
)
from lfs_telemetry.telemetry.live import TelemetrySample
from lfs_telemetry.telemetry.observables import CarSpec, observe_sample
from lfs_telemetry.telemetry.protocol.packets import OutGaugePacket, OutSimPacket
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import real_lap_csv

G = 9.80665
DECEL = 8.0  # m/s²
SPEED = 40.0  # m/s

# heading -> (unit vector of the nose in world axes)
_NOSE = {
    0.0: (0.0, 1.0),  # north
    math.pi / 2: (-1.0, 0.0),  # west
    math.pi: (0.0, -1.0),  # south
}


def _braking_frame(heading: float, n: int = 100) -> pd.DataFrame:
    """Straight-line braking at ``DECEL`` with the car pointing at ``heading``."""
    nose_x, nose_y = _NOSE[heading]
    return pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "car": "FOX",
            "heading": np.full(n, heading),
            # Velocity along the nose, acceleration against it.
            "vel_x": np.full(n, SPEED * nose_x),
            "vel_y": np.full(n, SPEED * nose_y),
            "accel_x": np.full(n, -DECEL * nose_x),
            "accel_y": np.full(n, -DECEL * nose_y),
            "speed_ms": np.full(n, SPEED),
            "ang_vel_z": np.zeros(n),
            "input_steer": np.zeros(n),
            "throttle": np.zeros(n),
            "brake": np.ones(n),
        }
    )


def _corner_frame(direction: str, n: int = 300) -> pd.DataFrame:
    """Steady corner of radius 50 m at 20 m/s, built from circle kinematics.

    ``direction`` is ``"right"`` (clockwise seen from above) or ``"left"``.
    """
    radius, speed = 50.0, 20.0
    t = np.arange(n) * 0.01
    turn = -1.0 if direction == "right" else 1.0  # sign of d(phi)/dt
    phi = 0.3 + turn * (speed / radius) * t  # polar angle of the car on the circle
    pos_x, pos_y = radius * np.cos(phi), radius * np.sin(phi)
    vel_x = -turn * speed * np.sin(phi)
    vel_y = turn * speed * np.cos(phi)
    # Centripetal acceleration points at the centre of the circle.
    accel_x = -(speed**2 / radius) * np.cos(phi)
    accel_y = -(speed**2 / radius) * np.sin(phi)
    # Nose along the velocity: (-sin h, cos h) = (vel_x, vel_y) / speed.
    heading = np.arctan2(-vel_x, vel_y)
    return pd.DataFrame(
        {
            "time_ms": (t * 1000).astype(int),
            "car": "FOX",
            "heading": heading,
            "pos_x": pos_x,
            "pos_y": pos_y,
            "vel_x": vel_x,
            "vel_y": vel_y,
            "accel_x": accel_x,
            "accel_y": accel_y,
            "speed_ms": np.full(n, speed),
            "ang_vel_z": np.full(n, turn * speed / radius),
        }
    )


def test_pure_braking_is_longitudinal_at_any_heading():
    spec = CarSpec()
    expected_transfer = spec.mass_kg * -DECEL * spec.cg_height_m / spec.wheelbase_m
    for heading in _NOSE:
        out = enrich_dataframe(_braking_frame(heading), spec)
        np.testing.assert_allclose(out["accel_long_mps2"], -DECEL, atol=1e-9)
        np.testing.assert_allclose(out["accel_lat_mps2"], 0.0, atol=1e-9)
        np.testing.assert_allclose(out["vel_long_mps"], SPEED, atol=1e-9)
        np.testing.assert_allclose(out["vel_lat_mps"], 0.0, atol=1e-9)
        np.testing.assert_allclose(out["transfer_long_n_theoretical"], expected_transfer, rtol=1e-9)
        np.testing.assert_allclose(out["transfer_lat_n_theoretical"], 0.0, atol=1e-6)


def test_lap_summary_peaks_do_not_depend_on_heading():
    laps = [LapTelemetry.from_dataframe(_braking_frame(h), car="FOX") for h in _NOSE]
    for lap in laps:
        assert lap.summary["peak_long_g"] == pytest.approx(DECEL / G)
        assert lap.summary["peak_lat_g"] == pytest.approx(0.0, abs=1e-9)
    # ... and neither do the stint rows built from the summaries.
    per_lap = StintTelemetry.from_laps(laps).per_lap
    np.testing.assert_allclose(per_lap["peak_long_g"], DECEL / G)
    np.testing.assert_allclose(per_lap["peak_lat_g"], 0.0, atol=1e-9)


def test_right_hand_corner_has_positive_lateral_acceleration():
    out = enrich_dataframe(_corner_frame("right"), CarSpec())
    np.testing.assert_allclose(out["accel_lat_mps2"], 8.0, atol=1e-6)
    np.testing.assert_allclose(out["accel_long_mps2"], 0.0, atol=1e-6)
    np.testing.assert_allclose(out["vel_long_mps"], 20.0, atol=1e-6)
    np.testing.assert_allclose(out["vel_lat_mps"], 0.0, atol=1e-6)
    assert (out["transfer_lat_n_theoretical"] > 0).all()


def test_left_hand_corner_mirrors_the_right_hand_one():
    out = enrich_dataframe(_corner_frame("left"), CarSpec())
    np.testing.assert_allclose(out["accel_lat_mps2"], -8.0, atol=1e-6)
    np.testing.assert_allclose(out["accel_long_mps2"], 0.0, atol=1e-6)
    assert (out["transfer_lat_n_theoretical"] < 0).all()


def test_no_car_frame_channels_without_a_heading():
    frame = _braking_frame(0.0).drop(columns=["heading"])
    out = enrich_dataframe(frame, CarSpec())
    for col in ("accel_long_mps2", "accel_lat_mps2", "transfer_long_n_theoretical"):
        assert col not in out.columns
    assert "peak_long_g" not in LapTelemetry.from_dataframe(frame, car="FOX").summary


def test_observe_sample_rotates_the_acceleration():
    """Quasi-static path: braking while facing west is still braking."""
    outsim = OutSimPacket(
        time_ms=0,
        ang_vel=(0.0, 0.0, 0.0),
        heading=math.pi / 2,  # nose along world -X
        pitch=0.0,
        roll=0.0,
        accel=(DECEL, 0.0, 0.0),  # +X: against the nose
        vel=(-SPEED, 0.0, 0.0),
        pos=(0.0, 0.0, 0.0),
    )
    outgauge = OutGaugePacket(
        time_ms=0,
        car="FOX",
        flags=0,
        gear=4,
        player_id=0,
        speed_ms=SPEED,
        rpm=6000.0,
        turbo_bar=0.0,
        eng_temp_c=0.0,
        fuel=0.5,
        oil_pressure_bar=0.0,
        oil_temp_c=0.0,
        dash_lights=0,
        show_lights=0,
        throttle=0.0,
        brake=1.0,
        clutch=0.0,
        display1="",
        display2="",
    )
    spec = CarSpec()
    obs = observe_sample(TelemetrySample(time_ms=0, outsim=outsim, outgauge=outgauge), spec)
    assert obs.long_accel == pytest.approx(-DECEL)
    assert obs.lat_accel == pytest.approx(0.0, abs=1e-9)
    static = spec.static_corner_loads_n()
    # Braking moves load to the front axle, equally left and right.
    assert obs.corner_load_n["FL"] > static["FL"]
    assert obs.corner_load_n["RL"] < static["RL"]
    assert obs.corner_load_n["FL"] == pytest.approx(obs.corner_load_n["FR"])


def test_real_lap_car_frame_matches_the_tyre_forces():
    """On a real capture the car-frame accelerations follow the tyre forces."""
    raw = read_csv_dataframe(real_lap_csv())
    out = enrich_dataframe(raw)
    wheels = ("FL", "FR", "RL", "RR")
    force_right = sum(raw[f"wheel_{w}_x_force_n"] for w in wheels)
    force_forward = sum(raw[f"wheel_{w}_y_force_n"] for w in wheels)
    corr_lat = float(np.corrcoef(out["accel_lat_mps2"], force_right)[0, 1])
    corr_long = float(np.corrcoef(out["accel_long_mps2"], force_forward)[0, 1])
    assert corr_lat > 0.95, corr_lat
    assert corr_long > 0.95, corr_long


def test_registry_tells_world_and_car_frame_apart():
    for raw in ("accel_x", "accel_y", "vel_x", "vel_y"):
        assert "world" in channel_info(raw).label.lower()
    assert channel_info("accel_long_mps2").label == "Long. accel"
    assert channel_info("accel_lat_mps2").label == "Lat. accel"
    assert "+right" in channel_info("accel_lat_mps2").description
    for col in ("accel_long_mps2", "accel_lat_mps2", "vel_long_mps", "vel_lat_mps"):
        info = channel_info(col)
        assert info.group == "Chassis"
        assert info.interpretation  # has its own "how to read it" text
        assert info.tooltip_html(language="es")  # renders in Spanish too
