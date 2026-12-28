"""Building blocks for synthetic telemetry frames that follow LFS conventions.

OutSim reports velocity and acceleration in world axes (X east, Y north)
and the heading anticlockwise from +Y. Fixtures state what the car does
in its own frame (forward speed, braking, cornering) and use
:func:`world_motion` to express it the way a capture would contain it.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry.telemetry.frames import car_to_world
from tests.real_files import REAL_CAPTURE_DIR

# Heading of a car whose nose points along world +X (east).
HEADING_EAST = -math.pi / 2

# A real capture (XFG at Blackwood GP) used for extra checks when present.
# It is not part of the repository: tests that use it must skip without it.
_REAL_CAPTURE_DIR = REAL_CAPTURE_DIR


def world_motion(
    n: int,
    *,
    heading: float | np.ndarray = HEADING_EAST,
    v_long: float | np.ndarray = 0.0,
    v_lat: float | np.ndarray = 0.0,
    a_long: float | np.ndarray = 0.0,
    a_lat: float | np.ndarray = 0.0,
) -> dict[str, np.ndarray]:
    """World-frame OutSim columns for a motion given in the car frame.

    ``v_long`` / ``a_long`` are positive forwards and ``v_lat`` / ``a_lat``
    positive to the car's right. Returns ``heading``, ``vel_x``, ``vel_y``,
    ``accel_x`` and ``accel_y`` arrays of length ``n``.
    """
    h = np.broadcast_to(np.asarray(heading, dtype=float), (n,)).copy()
    vel_x, vel_y = car_to_world(v_long, v_lat, h)
    accel_x, accel_y = car_to_world(a_long, a_lat, h)
    return {
        "heading": h,
        "vel_x": np.broadcast_to(vel_x, (n,)).copy(),
        "vel_y": np.broadcast_to(vel_y, (n,)).copy(),
        "accel_x": np.broadcast_to(accel_x, (n,)).copy(),
        "accel_y": np.broadcast_to(accel_y, (n,)).copy(),
    }


def real_lap_csv(suffix: str = "_lap01.csv") -> Path:
    """Path of a per-lap file of the real capture; skips the test if absent."""
    if _REAL_CAPTURE_DIR.is_dir():
        matches = sorted(_REAL_CAPTURE_DIR.glob(f"*{suffix}"))
        if matches:
            return matches[0]
    pytest.skip(f"real capture not available in {_REAL_CAPTURE_DIR}")


def real_session_csv() -> Path:
    """Path of the session file of the real capture; skips the test if absent."""
    if _REAL_CAPTURE_DIR.is_dir():
        for path in sorted(_REAL_CAPTURE_DIR.glob("*.csv")):
            if "_lap" not in path.name:
                return path
    pytest.skip(f"session file of the real capture not available in {_REAL_CAPTURE_DIR}")
