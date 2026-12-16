"""Reference frames of LFS telemetry and the rotations between them.

This module is the single place where the axis and sign conventions are
written down. Everything that needs a longitudinal or a lateral quantity
goes through the functions below instead of re-deriving the rotation.

World frame
    What OutSim sends in ``Pos``, ``Vel``, ``Accel`` and ``AngVel``
    (CSV columns ``pos_*``, ``vel_*``, ``accel_*``, ``ang_vel_*``):
    X and Y lie on the ground (X east, Y north on the LFS map), Z is up.
    These components do **not** follow the car: ``accel_x`` is the
    acceleration along the map's X axis whatever way the car points.

Heading
    ``heading`` is measured anticlockwise seen from above, and is zero
    when the car points along world +Y. At heading ``h`` the car's unit
    vectors in world axes are::

        forward = (-sin h,  cos h)
        right   = ( cos h,  sin h)

Car frame
    ``longitudinal`` is positive forwards (along the nose) and
    ``lateral`` is positive to the car's **right**. Hence braking gives a
    negative longitudinal acceleration and a right-hand corner a positive
    lateral acceleration. The rotation uses the heading only, so both axes
    stay horizontal (pitch and roll are a few hundredths of a radian).

Other signs that follow from the above and are used across the package:
the yaw rate (``ang_vel_z``) and steering angles are positive to the
left; ``pitch`` is positive nose up and ``roll`` positive right side down
(OutSim: "anticlockwise from right" / "anticlockwise from front").

All functions are vectorised: they accept scalars, sequences, numpy
arrays or pandas Series and return numpy ``float64`` arrays (0-d for
scalar input).
"""

from __future__ import annotations

from typing import TypeAlias

import numpy as np
import numpy.typing as npt

FloatArray: TypeAlias = npt.NDArray[np.float64]


def _along_and_right(
    x: npt.ArrayLike, y: npt.ArrayLike, angle_rad: npt.ArrayLike
) -> tuple[FloatArray, FloatArray]:
    """Components of ``(x, y)`` along a direction and to its right.

    The direction is ``angle_rad`` anticlockwise from the +Y axis.
    """
    xa = np.asarray(x, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)
    a = np.asarray(angle_rad, dtype=np.float64)
    s = np.sin(a)
    c = np.cos(a)
    return -xa * s + ya * c, xa * c + ya * s


def world_to_car(
    x: npt.ArrayLike, y: npt.ArrayLike, heading_rad: npt.ArrayLike
) -> tuple[FloatArray, FloatArray]:
    """Rotate a world-frame horizontal vector into the car frame.

    Returns ``(longitudinal, lateral_right)``: the components of the
    vector ``(x, y)`` along the car's nose and towards its right side.
    """
    return _along_and_right(x, y, heading_rad)


def car_to_world(
    longitudinal: npt.ArrayLike, lateral_right: npt.ArrayLike, heading_rad: npt.ArrayLike
) -> tuple[FloatArray, FloatArray]:
    """Inverse of :func:`world_to_car`: returns the world ``(x, y)``."""
    lon = np.asarray(longitudinal, dtype=np.float64)
    lat = np.asarray(lateral_right, dtype=np.float64)
    h = np.asarray(heading_rad, dtype=np.float64)
    s = np.sin(h)
    c = np.cos(h)
    return -lon * s + lat * c, lon * c + lat * s


__all__ = ["FloatArray", "car_to_world", "world_to_car"]
