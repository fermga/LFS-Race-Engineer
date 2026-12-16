"""Body sideslip angle ``beta`` is measured in the car frame (ERR-03).

It used to be ``atan2(vel_y, vel_x)`` on the world-frame velocity, which
is the course over the map (any value between -180° and 180°), not the
angle between the car's nose and its direction of travel.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import channel_info, enrich_dataframe
from lfs_telemetry.telemetry.derived import SIDESLIP_MIN_SPEED_MS
from lfs_telemetry.telemetry.observables import CarSpec
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import real_lap_csv


def _frame(heading: float, slip_deg: float, speed: float = 30.0, n: int = 20) -> pd.DataFrame:
    """Car pointing at ``heading`` while moving ``slip_deg`` to the right of its nose.

    Written with the LFS convention: at heading ``h`` the nose is
    ``(-sin h, cos h)`` and the right side ``(cos h, sin h)`` in world axes.
    """
    nose = np.array([-math.sin(heading), math.cos(heading)])
    right = np.array([math.cos(heading), math.sin(heading)])
    slip = math.radians(slip_deg)
    vel = speed * (math.cos(slip) * nose + math.sin(slip) * right)
    return pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "car": "FOX",
            "heading": np.full(n, heading),
            "vel_x": np.full(n, vel[0]),
            "vel_y": np.full(n, vel[1]),
        }
    )


@pytest.mark.parametrize("heading", [0.0, 1.0, math.pi / 2, 2.5, -2.0])
def test_no_sideslip_when_moving_along_the_nose(heading):
    out = enrich_dataframe(_frame(heading, 0.0), CarSpec())
    np.testing.assert_allclose(out["beta_rad"], 0.0, atol=1e-9)
    np.testing.assert_allclose(out["beta_deg"], 0.0, atol=1e-9)


@pytest.mark.parametrize("heading", [0.0, 1.0, math.pi / 2, 2.5, -2.0])
def test_sideslip_sign_and_size_do_not_depend_on_the_heading(heading):
    to_the_right = enrich_dataframe(_frame(heading, 10.0), CarSpec())
    to_the_left = enrich_dataframe(_frame(heading, -10.0), CarSpec())
    np.testing.assert_allclose(to_the_right["beta_deg"], 10.0, atol=1e-9)
    np.testing.assert_allclose(to_the_left["beta_deg"], -10.0, atol=1e-9)
    np.testing.assert_allclose(to_the_right["beta_rad"], math.radians(10.0), atol=1e-12)


def test_sideslip_is_undefined_when_nearly_stopped():
    slow = enrich_dataframe(_frame(1.0, 30.0, speed=SIDESLIP_MIN_SPEED_MS - 0.1), CarSpec())
    assert slow["beta_deg"].isna().all()
    assert slow["beta_rad"].isna().all()
    rolling = enrich_dataframe(_frame(1.0, 30.0, speed=SIDESLIP_MIN_SPEED_MS + 0.1), CarSpec())
    np.testing.assert_allclose(rolling["beta_deg"], 30.0, atol=1e-9)


def test_sideslip_is_documented_in_the_registry():
    for col in ("beta_deg", "beta_rad"):
        info = channel_info(col)
        assert info.group == "Derived"
        assert "right" in info.description
        assert "right" in info.interpretation
    assert channel_info("beta_deg").units == "°"
    assert "derecha" in channel_info("beta_deg").tooltip_html(language="es")


def test_real_lap_sideslip_is_a_few_degrees():
    out = enrich_dataframe(read_csv_dataframe(real_lap_csv()))
    beta = out["beta_deg"].abs().dropna()
    assert len(beta) > 0.9 * len(out)
    # The world-frame formula gave a median of 82° on this lap.
    assert beta.median() < 5.0, beta.median()
    assert beta.quantile(0.99) < 20.0, beta.quantile(0.99)
