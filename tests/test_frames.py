"""World <-> car frame rotations (``telemetry.frames``).

The expected values are written out by hand from the LFS convention
(heading anticlockwise from above, 0 = nose along world +Y) so the tests
do not depend on the implementation they check.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.frames import car_to_world, world_to_car

# (heading, world direction of the nose, world direction of the right side)
_AXES = [
    (0.0, (0.0, 1.0), (1.0, 0.0)),  # facing north: right is east
    (math.pi / 2, (-1.0, 0.0), (0.0, 1.0)),  # facing west: right is north
    (math.pi, (0.0, -1.0), (-1.0, 0.0)),  # facing south: right is west
    (-math.pi / 2, (1.0, 0.0), (0.0, -1.0)),  # facing east: right is south
]


@pytest.mark.parametrize(("heading", "forward", "right"), _AXES)
def test_world_to_car_axes(heading, forward, right):
    lon, lat = world_to_car(forward[0], forward[1], heading)
    assert float(lon) == pytest.approx(1.0)
    assert float(lat) == pytest.approx(0.0, abs=1e-12)
    lon, lat = world_to_car(right[0], right[1], heading)
    assert float(lon) == pytest.approx(0.0, abs=1e-12)
    assert float(lat) == pytest.approx(1.0)


@pytest.mark.parametrize(("heading", "forward", "right"), _AXES)
def test_car_to_world_axes(heading, forward, right):
    x, y = car_to_world(1.0, 0.0, heading)
    assert (float(x), float(y)) == pytest.approx(forward, abs=1e-12)
    x, y = car_to_world(0.0, 1.0, heading)
    assert (float(x), float(y)) == pytest.approx(right, abs=1e-12)


def test_round_trip_is_identity_and_keeps_the_norm():
    rng = np.random.default_rng(7)
    x = rng.normal(size=500)
    y = rng.normal(size=500)
    heading = rng.uniform(-math.pi, math.pi, size=500)
    lon, lat = world_to_car(x, y, heading)
    np.testing.assert_allclose(np.hypot(lon, lat), np.hypot(x, y))
    x2, y2 = car_to_world(lon, lat, heading)
    np.testing.assert_allclose(x2, x, atol=1e-12)
    np.testing.assert_allclose(y2, y, atol=1e-12)


def test_accepts_series_and_scalar_heading():
    x = pd.Series([0.0, 3.0, 0.0])
    y = pd.Series([2.0, 0.0, -5.0])
    lon, lat = world_to_car(x, y, 0.0)  # facing north
    assert isinstance(lon, np.ndarray)
    np.testing.assert_allclose(lon, [2.0, 0.0, -5.0])
    np.testing.assert_allclose(lat, [0.0, 3.0, 0.0])


def test_nan_heading_gives_nan():
    lon, lat = world_to_car([1.0, 1.0], [0.0, 0.0], [0.0, np.nan])
    assert np.isfinite(lon[0]) and np.isfinite(lat[0])
    assert np.isnan(lon[1]) and np.isnan(lat[1])
