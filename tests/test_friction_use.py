"""``friction_use_<c>``: tyre mu times measured load, gated on load (ERR-09).

The channel used to multiply the *whole-car*, speed-dependent
``mu_lat_at(v)`` (which folds downforce into mu) by the measured wheel
load (which already contains the downforce), and was only blanked below
50 N, so it reached 9.3 on a real lap.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import channel_info, enrich_dataframe
from lfs_telemetry.telemetry.derived import FRICTION_MIN_LOAD_FRACTION
from lfs_telemetry.telemetry.observables import CarSpec, car_spec_for
from lfs_telemetry.telemetry.protocol.packets import WHEEL_ORDER
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import HEADING_EAST, real_lap_csv, world_motion


def _frame(
    *,
    load_n: float,
    lat_n: float = 0.0,
    long_n: float = 0.0,
    speed: float = 30.0,
    touching: int = 1,
    n: int = 10,
) -> pd.DataFrame:
    """Every wheel with the same vertical load and (car-frame) forces."""
    cols: dict[str, object] = {
        "time_ms": np.arange(n) * 10,
        "car": "FOX",
        "speed_ms": np.full(n, speed),
        **world_motion(n, heading=HEADING_EAST, v_long=speed),
    }
    for c in WHEEL_ORDER:
        cols[f"wheel_{c}_vertical_load_n"] = load_n
        cols[f"wheel_{c}_x_force_n"] = lat_n  # to the car's right
        cols[f"wheel_{c}_y_force_n"] = long_n  # forwards
        cols[f"wheel_{c}_steer_rad"] = 0.0
        cols[f"wheel_{c}_touching"] = touching
    return pd.DataFrame(cols)


def test_nearly_unloaded_wheel_is_undefined():
    """60 N on a wheel with 500 N of lateral force is not '6x the grip'."""
    out = enrich_dataframe(_frame(load_n=60.0, lat_n=500.0), CarSpec())
    for c in WHEEL_ORDER:
        assert out[f"friction_use_{c}"].isna().all(), c


def test_gate_is_a_fraction_of_each_wheels_static_load():
    spec = CarSpec()
    static = spec.static_corner_loads_n()
    front_gate = FRICTION_MIN_LOAD_FRACTION * static["FL"]
    rear_gate = FRICTION_MIN_LOAD_FRACTION * static["RL"]
    assert rear_gate > front_gate  # the default car is rear-heavy
    between = 0.5 * (front_gate + rear_gate)
    out = enrich_dataframe(_frame(load_n=between, lat_n=50.0), spec)
    assert out["friction_use_FL"].notna().all()  # above the front gate
    assert out["friction_use_RL"].isna().all()  # below the rear gate


def test_airborne_wheel_is_undefined_even_with_a_load_reading():
    out = enrich_dataframe(_frame(load_n=1500.0, lat_n=500.0, touching=0), CarSpec())
    assert out["friction_use_FL"].isna().all()


def test_tyre_at_its_limit_reads_one_with_aero_load():
    """BF1 at 80 m/s: downforce is in the measured load, not in mu again."""
    spec = car_spec_for("BF1")
    assert spec.mu_lat_aero_k > 0
    load = 2.5 * spec.static_corner_loads_n()["FL"]  # weight + downforce
    out = enrich_dataframe(_frame(load_n=load, lat_n=spec.mu_lat * load, speed=80.0), spec)
    for c in WHEEL_ORDER:
        assert out[f"friction_use_{c}"].iloc[0] == pytest.approx(1.0, abs=0.05), c


def test_longitudinal_and_combined_limits_read_one():
    spec = CarSpec()
    load = 2000.0
    braking = enrich_dataframe(_frame(load_n=load, long_n=-spec.mu_long * load), spec)
    assert braking["friction_use_RR"].iloc[0] == pytest.approx(1.0)
    # On the ellipse: (0.6)² + (0.8)² = 1.
    combined = enrich_dataframe(
        _frame(load_n=load, long_n=0.6 * spec.mu_long * load, lat_n=-0.8 * spec.mu_lat * load),
        spec,
    )
    assert combined["friction_use_FL"].iloc[0] == pytest.approx(1.0)
    half = enrich_dataframe(_frame(load_n=load, lat_n=0.5 * spec.mu_lat * load), spec)
    assert half["friction_use_FL"].iloc[0] == pytest.approx(0.5)


def test_definition_is_documented():
    info = channel_info("friction_use_FL")
    assert "measured load" in info.description
    assert "10 %" in info.interpretation
    assert "(0..1)" not in info.interpretation


def test_real_lap_friction_use_stays_in_a_physical_range():
    out = enrich_dataframe(read_csv_dataframe(real_lap_csv()))
    for c in WHEEL_ORDER:
        use = out[f"friction_use_{c}"]
        assert use.isna().mean() < 0.02, c
        assert use.max() < 5.0, (c, use.max())  # was up to 9.3
        assert 0.8 < use.quantile(0.95) < 1.4, (c, use.quantile(0.95))
