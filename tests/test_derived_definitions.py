"""Derived channels with a single, mirror-symmetric definition (ERR-19).

(a) understeer index, (b) real vs theoretical load transfers, (c) steering
and throttle reversal counters, (d) roll / pitch gradients from the
suspension, (e) quasi-static per-wheel loads.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import channel_info, enrich_dataframe
from lfs_telemetry.telemetry.derived import (
    STEER_REVERSAL_GAP_RAD,
    THROTTLE_REVERSAL_GAP,
    UNDERSTEER_MIN_SPEED_MS,
    UNDERSTEER_MIN_STEER_RAD,
    reversal_events,
    understeer_index,
)
from lfs_telemetry.telemetry.observables import CarSpec, car_spec_for, quasi_static_corner_loads_n
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import HEADING_EAST, real_lap_csv, world_motion

G = 9.80665

# ---------------------------------------------------------------------------
# (a) understeer index
# ---------------------------------------------------------------------------


def _steer_frame(steer, yaw, speed=20.0) -> pd.DataFrame:
    steer = np.atleast_1d(np.asarray(steer, dtype=float))
    n = steer.size
    return pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "car": "FOX",
            "speed_ms": np.broadcast_to(speed, (n,)).copy(),
            **world_motion(n, heading=HEADING_EAST, v_long=speed),
            "input_steer": steer,
            "ang_vel_z": np.broadcast_to(np.asarray(yaw, dtype=float), (n,)).copy(),
        }
    )


def test_understeer_index_values():
    spec = CarSpec()
    neutral = 20.0 * math.tan(0.1) / spec.wheelbase_m  # yaw rate of a neutral car
    steer = [0.1, 0.1, 0.1, 0.1]
    yaw = [neutral, 0.5, 1.0, 0.0]  # neutral, understeer, oversteer, ploughing straight
    out = enrich_dataframe(_steer_frame(steer, yaw), spec)
    np.testing.assert_allclose(
        out["understeer_index"],
        [0.0, 1.0 - 0.5 / neutral, 1.0 - 1.0 / neutral, 1.0],
        atol=1e-12,
    )
    assert out["understeer_index"].iloc[1] > 0  # understeer
    assert out["understeer_index"].iloc[2] < 0  # oversteer


def test_understeer_index_is_mirror_symmetric():
    """The same manoeuvre to the left and to the right reads the same."""
    rng = np.random.default_rng(3)
    steer = rng.uniform(0.03, 0.3, 200) * rng.choice([-1.0, 1.0], 200)
    yaw = rng.uniform(0.0, 1.5, 200) * np.sign(steer)  # turning the way it is steered
    yaw[::7] *= -1.0  # ...and now and then against the steering (opposite lock)
    left = enrich_dataframe(_steer_frame(steer, yaw), CarSpec())
    right = enrich_dataframe(_steer_frame(-steer, -yaw), CarSpec())
    assert left["understeer_index"].notna().all()
    np.testing.assert_allclose(left["understeer_index"], right["understeer_index"])
    # A right-hander with understeer is positive too (it used to be negative).
    spec = CarSpec()
    out = enrich_dataframe(_steer_frame([-0.1], [-0.5]), spec)
    expected = 1.0 - 0.5 / (20.0 * math.tan(0.1) / spec.wheelbase_m)
    assert out["understeer_index"].iloc[0] == pytest.approx(expected)


def test_understeer_index_opposite_lock_reads_as_oversteer():
    # Yawing left (+) while steering right (-): catching a slide.
    out = enrich_dataframe(_steer_frame([-0.1], [0.5]), CarSpec())
    assert out["understeer_index"].iloc[0] < -1.0
    mirrored = enrich_dataframe(_steer_frame([0.1], [-0.5]), CarSpec())
    assert mirrored["understeer_index"].iloc[0] == pytest.approx(out["understeer_index"].iloc[0])


def test_understeer_index_is_masked_at_low_speed_and_small_steer():
    slow = enrich_dataframe(
        _steer_frame([0.1], [0.1], speed=UNDERSTEER_MIN_SPEED_MS - 0.5), CarSpec()
    )
    assert slow["understeer_index"].isna().all()
    straight = enrich_dataframe(
        _steer_frame([UNDERSTEER_MIN_STEER_RAD / 2, 0.0], [0.3, 0.3]), CarSpec()
    )
    assert straight["understeer_index"].isna().all()
    direct = understeer_index(
        np.array([0.2, 0.2]), np.array([0.5, 0.5]), np.array([20.0, 1.0]), np.array([0.1, 0.1])
    )
    assert direct[0] == pytest.approx(0.6) and np.isnan(direct[1])


# ---------------------------------------------------------------------------
# (b) load transfers: real and theoretical are the same quantity
# ---------------------------------------------------------------------------


def _loaded_frame(spec: CarSpec, a_long: float, a_lat: float, n: int = 10) -> pd.DataFrame:
    """Wheel loads of a rigid car under the given car-frame accelerations."""
    weight = spec.mass_kg * spec.g
    d_long = spec.mass_kg * a_long * spec.cg_height_m / spec.wheelbase_m  # front -> rear
    track = 0.5 * (spec.track_front_m + spec.track_rear_m)
    d_lat = spec.mass_kg * a_lat * spec.cg_height_m / track  # right -> left
    front = spec.weight_dist_front * weight - d_long
    rear = (1.0 - spec.weight_dist_front) * weight + d_long
    cols: dict[str, object] = {
        "time_ms": np.arange(n) * 10,
        "car": "FOX",
        **world_motion(n, heading=1.1, v_long=30.0, a_long=a_long, a_lat=a_lat),
        "wheel_FL_vertical_load_n": front / 2 + d_lat / 2,
        "wheel_FR_vertical_load_n": front / 2 - d_lat / 2,
        "wheel_RL_vertical_load_n": rear / 2 + d_lat / 2,
        "wheel_RR_vertical_load_n": rear / 2 - d_lat / 2,
    }
    return pd.DataFrame(cols)


@pytest.mark.parametrize(
    ("a_long", "a_lat"),
    [(-6.0, 0.0), (3.0, 0.0), (0.0, 5.0), (0.0, -5.0), (-4.0, 6.0)],
)
def test_real_and_theoretical_transfers_overlay(a_long, a_lat):
    spec = CarSpec()
    out = enrich_dataframe(_loaded_frame(spec, a_long, a_lat), spec)
    np.testing.assert_allclose(
        out["transfer_long_n_real"], out["transfer_long_n_theoretical"], atol=1e-6
    )
    np.testing.assert_allclose(
        out["transfer_lat_n_real"], out["transfer_lat_n_theoretical"], atol=1e-6
    )
    # Signs: + = load to the rear (acceleration) / to the left (right-hander).
    assert np.sign(out["transfer_long_n_real"].iloc[0]) == np.sign(a_long)
    assert np.sign(out["transfer_lat_n_real"].iloc[0]) == np.sign(a_lat)


def test_real_lap_transfers_agree_in_sign_and_scale():
    out = enrich_dataframe(read_csv_dataframe(real_lap_csv()))
    for axis in ("long", "lat"):
        real = out[f"transfer_{axis}_n_real"]
        theory = out[f"transfer_{axis}_n_theoretical"]
        assert np.corrcoef(real, theory)[0, 1] > 0.8, axis
        slope = np.polyfit(theory, real, 1)[0]
        assert 0.7 < slope < 1.4, (axis, slope)


# ---------------------------------------------------------------------------
# (c) reversal counters
# ---------------------------------------------------------------------------


def test_monotonic_staircase_has_no_reversal():
    stairs = np.repeat(np.linspace(0.0, 1.0, 11), 20)  # rise, hold, rise, hold...
    assert not reversal_events(stairs, THROTTLE_REVERSAL_GAP).any()
    assert not reversal_events(-stairs, THROTTLE_REVERSAL_GAP).any()
    assert not reversal_events(np.full(50, 0.3), 0.01).any()


def test_sine_has_two_reversals_per_period_on_its_turning_points():
    t = np.arange(0, 5.0, 0.01)
    freq, amplitude = 2.0, 0.05
    signal = amplitude * np.sin(2 * np.pi * freq * t)
    events = reversal_events(signal, STEER_REVERSAL_GAP_RAD)
    # 10 periods -> 20 turning points; the first one only starts the count.
    assert events.sum() in (19, 20)
    assert np.all(np.abs(signal[events]) > 0.99 * amplitude)  # on the peaks and troughs
    np.testing.assert_array_equal(events, reversal_events(-signal, STEER_REVERSAL_GAP_RAD))


def test_wiggles_smaller_than_the_gap_are_ignored():
    t = np.arange(0, 3.0, 0.01)
    ripple = 0.3 * STEER_REVERSAL_GAP_RAD * np.sin(2 * np.pi * 8.0 * t)
    assert not reversal_events(ripple, STEER_REVERSAL_GAP_RAD).any()
    # ...also when they ride on a slow, real movement.
    slow = 0.2 * np.sin(2 * np.pi * 0.25 * t)  # 0.75 of a period: one peak and one trough
    assert reversal_events(slow + ripple, STEER_REVERSAL_GAP_RAD).sum() == 1


def test_nan_samples_are_skipped():
    signal = np.array([0.0, 0.1, np.nan, 0.2, 0.1, np.nan, 0.0, 0.1, 0.2])
    events = reversal_events(signal, 0.05)
    assert events.tolist() == [False, False, False, True, False, False, True, False, False]


def _inputs_frame(steer: np.ndarray, throttle: np.ndarray) -> pd.DataFrame:
    n = steer.size
    return pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "car": "FOX",
            "input_steer": steer,
            "throttle": throttle,
        }
    )


def test_steer_and_throttle_reversal_rates_share_one_definition():
    t = np.arange(0, 6.0, 0.01)
    freq = 2.0
    # Sawing at the wheel in the middle of a corner: the angle never
    # changes sign, yet the driver reverses four times a second.
    steer = 0.30 + 0.05 * np.sin(2 * np.pi * freq * t)
    throttle = 0.50 + 0.20 * np.sin(2 * np.pi * freq * t)
    out = enrich_dataframe(_inputs_frame(steer, throttle), CarSpec())
    steady = slice(200, None)  # once the 1 s window is full
    assert out["steer_reversal_rate_hz"].iloc[steady].between(3.0, 5.0).all()
    assert out["throttle_reversal_rate_hz"].iloc[steady].between(3.0, 5.0).all()
    assert out["steer_reversal_rate_hz"].iloc[steady].median() == pytest.approx(2 * freq)
    assert out["throttle_reversal_rate_hz"].iloc[steady].median() == pytest.approx(2 * freq)


def test_stepped_inputs_are_not_reversals():
    n = 400
    steer = np.repeat(np.linspace(0.0, 0.4, 8), n // 8)  # turn-in applied in steps
    throttle = np.repeat(np.linspace(0.0, 1.0, 8), n // 8)  # throttle fed in steps
    out = enrich_dataframe(_inputs_frame(steer, throttle), CarSpec())
    assert (out["steer_reversal_rate_hz"] == 0).all()
    assert (out["throttle_reversal_rate_hz"] == 0).all()


# ---------------------------------------------------------------------------
# (d) roll / pitch gradients come from the suspension, not from the attitude
# ---------------------------------------------------------------------------


def _gradient_frame(
    spec: CarSpec,
    *,
    a_lat: float = 0.0,
    a_long: float = 0.0,
    road_roll: float = 0.0,
    road_pitch: float = 0.0,
) -> pd.DataFrame:
    """100 samples at rest-like cruise, then 100 samples under acceleration.

    The body rolls 0.025 rad per g away from the corner and pitches
    0.015 rad per g (dive / squat) on a car whose springs already sit
    unevenly at rest (front 30 mm, rear 60 mm, left 2 mm more than right).
    """
    n_rest, n_load = 100, 100
    n = n_rest + n_load
    lat = np.r_[np.zeros(n_rest), np.full(n_load, a_lat)]
    lon = np.r_[np.zeros(n_rest), np.full(n_load, a_long)]
    roll = -0.025 * lat / G  # + = right side down; a right-hander rolls it left
    pitch = 0.015 * lon / G  # + = nose up; braking makes it negative
    half_roll_f = 0.5 * roll * spec.track_front_m
    half_roll_r = 0.5 * roll * spec.track_rear_m
    half_pitch = 0.5 * pitch * spec.wheelbase_m
    cols: dict[str, object] = {
        "time_ms": np.arange(n) * 10,
        "car": "FOX",
        **world_motion(n, heading=0.7, v_long=30.0, a_long=lon, a_lat=lat),
        # Absolute attitude: what the road does (banking, gradient) dominates.
        "roll": np.full(n, road_roll) + roll,
        "pitch": np.full(n, road_pitch) + pitch,
        "wheel_FL_susp_deflect_m": 0.032 - half_roll_f - half_pitch,
        "wheel_FR_susp_deflect_m": 0.030 + half_roll_f - half_pitch,
        "wheel_RL_susp_deflect_m": 0.062 - half_roll_r + half_pitch,
        "wheel_RR_susp_deflect_m": 0.060 + half_roll_r + half_pitch,
    }
    return pd.DataFrame(cols)


@pytest.mark.parametrize("a_lat", [5.0, -5.0])
@pytest.mark.parametrize("road_roll", [0.0, 0.10, -0.10])
def test_roll_gradient_ignores_banking_and_direction(a_lat, road_roll):
    spec = CarSpec()
    out = enrich_dataframe(_gradient_frame(spec, a_lat=a_lat, road_roll=road_roll), spec)
    gradient = out["chassis_roll_per_lat_g_rad_per_g"]
    assert gradient.iloc[:100].isna().all()  # no lateral load: undefined
    np.testing.assert_allclose(gradient.iloc[100:], 0.025, rtol=1e-9)


@pytest.mark.parametrize("a_long", [-6.0, 3.0])
@pytest.mark.parametrize("road_pitch", [0.0, 0.08, -0.08])
def test_pitch_gradient_ignores_road_gradient(a_long, road_pitch):
    spec = CarSpec()
    out = enrich_dataframe(_gradient_frame(spec, a_long=a_long, road_pitch=road_pitch), spec)
    gradient = out["chassis_pitch_per_long_g_rad_per_g"]
    assert gradient.iloc[:100].isna().all()
    np.testing.assert_allclose(gradient.iloc[100:], 0.015, rtol=1e-9)


def test_gradients_need_suspension_data_not_roll_and_pitch():
    spec = CarSpec()
    frame = _gradient_frame(spec, a_lat=5.0, a_long=-6.0)
    without_attitude = enrich_dataframe(frame.drop(columns=["roll", "pitch"]), spec)
    assert without_attitude["chassis_roll_per_lat_g_rad_per_g"].notna().any()
    susp = [c for c in frame.columns if c.endswith("_susp_deflect_m")]
    without_susp = enrich_dataframe(frame.drop(columns=susp), spec)
    assert "chassis_roll_per_lat_g_rad_per_g" not in without_susp.columns
    assert "chassis_pitch_per_long_g_rad_per_g" not in without_susp.columns


def test_real_lap_roll_gradient_is_that_of_a_road_car():
    out = enrich_dataframe(read_csv_dataframe(real_lap_csv()))
    roll = out["chassis_roll_per_lat_g_rad_per_g"].dropna()
    # XFG: about 2.4 degrees of roll per g, in both directions.
    assert 0.03 < roll.median() < 0.06, roll.median()
    assert roll.quantile(0.25) > 0.02 and roll.quantile(0.75) < 0.07
    pitch = out["chassis_pitch_per_long_g_rad_per_g"].dropna()
    assert 0.0 < pitch.median() < 0.06, pitch.median()


# ---------------------------------------------------------------------------
# (e) quasi-static per-wheel loads
# ---------------------------------------------------------------------------


def test_quasi_static_lateral_transfer_is_whole_and_loads_the_outside():
    spec = car_spec_for("FOX")
    a_lat = 1.5 * spec.g  # hard right-hand corner
    loads = quasi_static_corner_loads_n(spec, 0.0, a_lat)
    static = spec.static_corner_loads_n()
    front_transfer = (
        spec.mass_kg * spec.weight_dist_front * a_lat * spec.cg_height_m / spec.track_front_m
    )
    rear_transfer = (
        spec.mass_kg * (1 - spec.weight_dist_front) * a_lat * spec.cg_height_m / spec.track_rear_m
    )
    # Right-hander: the left wheels are the outside ones and gain the
    # whole transfer of their axle (it used to be half, on the inside).
    assert loads["FL"] == pytest.approx(static["FL"] + front_transfer)
    assert loads["FR"] == pytest.approx(static["FR"] - front_transfer)
    assert loads["RL"] == pytest.approx(static["RL"] + rear_transfer)
    assert loads["RR"] == pytest.approx(static["RR"] - rear_transfer)
    assert sum(loads.values()) == pytest.approx(spec.mass_kg * spec.g)
    mirrored = quasi_static_corner_loads_n(spec, 0.0, -a_lat)
    assert mirrored["FR"] == pytest.approx(loads["FL"])
    assert mirrored["RL"] == pytest.approx(loads["RR"])


def test_quasi_static_longitudinal_transfer_and_floor():
    spec = car_spec_for("FOX")
    braking = quasi_static_corner_loads_n(spec, -1.0 * spec.g, 0.0)
    static = spec.static_corner_loads_n()
    transfer = spec.mass_kg * spec.g * spec.cg_height_m / spec.wheelbase_m
    assert braking["FL"] == pytest.approx(static["FL"] + transfer / 2)
    assert braking["RR"] == pytest.approx(static["RR"] - transfer / 2)
    # A wheel cannot pull on the road.
    assert min(quasi_static_corner_loads_n(spec, 0.0, 20.0 * spec.g).values()) == 0.0


def test_quasi_static_loads_survive_a_degenerate_car_spec():
    no_geometry = CarSpec(wheelbase_m=0.0, track_front_m=0.0, track_rear_m=0.0)
    loads = quasi_static_corner_loads_n(no_geometry, -8.0, 6.0)
    assert loads == pytest.approx(no_geometry.static_corner_loads_n())
    # ...and so does the enrichment: no theoretical channel, no exception.
    frame = _loaded_frame(CarSpec(), -4.0, 3.0)
    out = enrich_dataframe(frame, no_geometry)
    assert "transfer_long_n_theoretical" not in out.columns
    assert "transfer_lat_n_theoretical" not in out.columns
    assert "transfer_long_n_real" in out.columns


def test_registry_describes_the_new_definitions():
    assert "oversteer" in channel_info("understeer_index").description
    assert "|yaw_theoretical|" in channel_info("understeer_index").interpretation
    assert "front" in channel_info("transfer_long_n_real").description
    assert channel_info("transfer_lat_n_theoretical").interpretation
    assert "0.5°" in channel_info("steer_reversal_rate_hz").description
    assert "suspension" in channel_info("chassis_roll_per_lat_g_rad_per_g").interpretation
    assert "subviraje" in channel_info("understeer_index").tooltip_html(language="es")
