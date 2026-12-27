"""Heading-aligned frame projection (single source of truth).

LFS InSim uses an unsigned 16-bit ``heading`` value where ``0`` points to
world +y (north) and rotation is **anticlockwise** (``32768`` is south,
``16384`` is west). At heading ``h`` the car forward unit vector in
world XY is ``(-sin h,  cos h)`` and the right-hand vector is
``( cos h,  sin h)``.

This module exposes the canonical :func:`project_to_local` used by both
the live snapshot publisher (radar overlay) and the traffic analyser
(helicorsa-style proximity fallback). Keeping a single implementation
prevents the two consumers from drifting apart if the convention is
ever revisited. :func:`velocity` and :func:`motion_to_local` say how a
car moves in the same two frames.
"""

from __future__ import annotations

import math

from .protocol.packets import CompCar


def _turned(view: CompCar, dx: float, dy: float) -> tuple[float, float]:
    """World XY as right and forward of ``view``."""
    cos_h, sin_h = math.cos(view.heading_rad), math.sin(view.heading_rad)
    return dx * cos_h + dy * sin_h, -dx * sin_h + dy * cos_h


def project_to_local(view: CompCar, other: CompCar) -> tuple[float, float]:
    """Project ``other``'s world XY into ``view``'s heading-aligned frame.

    Returns ``(x_local, y_local)`` in metres, right- and forward-positive,
    matching the helicorsa / acRadar convention so opponents always
    appear on the side they really are when the view car is yawed in a
    corner.
    """
    return _turned(view, other.x_m - view.x_m, other.y_m - view.y_m)


def velocity(car: CompCar) -> tuple[float, float]:
    """World XY in metres a second. A car can go another way than it points."""
    way = car.direction_rad
    return -car.speed_ms * math.sin(way), car.speed_ms * math.cos(way)


def motion_to_local(view: CompCar, other: CompCar) -> tuple[float, float]:
    """How fast ``other`` moves in the frame of :func:`project_to_local`.

    That frame goes and turns with ``view``: seen from a car that spins, one
    that stands goes round it.
    """
    x, y = project_to_local(view, other)
    (vx, vy), (own_vx, own_vy) = velocity(other), velocity(view)
    right, forward = _turned(view, vx - own_vx, vy - own_vy)
    return right + view.ang_vel_rads * y, forward - view.ang_vel_rads * x


__all__ = ["motion_to_local", "project_to_local", "velocity"]
