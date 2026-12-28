"""How much grip a car showed (``telemetry.calibrate``), for the mu of ``cars.json``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import estimate_mu_lat, estimate_mu_lat_curve, estimate_mu_long

G = 9.80665
MU, AERO_K, BRAKING = 1.2, 2e-4, 1.1


def _window(*, aero_k: float = AERO_K) -> pd.DataFrame:
    """Four corners in five on the limit at 10 to 60 m/s, and the brakes on straights."""
    speed = np.linspace(10.0, 60.0, 8_000)
    turning = np.arange(speed.size) % 5 > 0
    lateral = np.where(turning, (MU + aero_k * speed**2) * G, 0.0)
    return pd.DataFrame(
        {
            "speed_ms": speed,
            "lat_accel": np.where(np.arange(speed.size) % 2 > 0, lateral, -lateral),
            "long_accel": np.where(turning, 0.0, -BRAKING * G),
            "brake": np.where(turning, 0.0, 1.0),
        }
    )


def test_the_grip_of_a_car_without_downforce():
    window = _window(aero_k=0.0)
    window.loc[100, "lat_accel"] = 9.0 * G  # a contact

    assert estimate_mu_lat(window) == pytest.approx(MU)
    assert estimate_mu_long(window) == pytest.approx(BRAKING)
    mu, k, _bins = estimate_mu_lat_curve(window)
    assert mu == pytest.approx(MU) and k == pytest.approx(0.0, abs=1e-9)


def test_the_downforce_is_the_slope_over_the_square_of_the_speed():
    mu, k, bins = estimate_mu_lat_curve(_window())

    assert bins == 8
    assert k == pytest.approx(AERO_K, rel=0.10)
    assert mu == pytest.approx(MU, abs=0.05)


def test_a_table_without_accelerations_has_no_estimate():
    speeds = pd.DataFrame({"speed_ms": np.linspace(10.0, 60.0, 500)})
    assert np.isnan(estimate_mu_lat(speeds)) and np.isnan(estimate_mu_long(speeds))
    assert np.isnan(estimate_mu_lat_curve(speeds)[0])
