"""Where a car is and how it moves, for a picture made between two readings."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


def number(value: object) -> float | None:
    """A finite number of the snapshot, or ``None``."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    read = float(value)
    return read if math.isfinite(read) else None


@dataclass(frozen=True, slots=True)
class Pose:
    """Where a car is, where it points and how it moves, in world axes."""

    x: float
    y: float
    heading: float
    vx: float = 0.0
    vy: float = 0.0
    turn: float = 0.0  # radians a second, anticlockwise
    #: OutSim says it, of our car. InSim says it of every one, and less often.
    fine: bool = True

    @property
    def moves(self) -> bool:
        """Is it seen to move? A car that stands still trembles."""
        return math.hypot(self.vx, self.vy) > 0.1

    def after(self, seconds: float) -> Pose:
        """The car a moment later, at the same speed and in the same turn.

        To the centimetre, and as much a hundred metres away: a car that stands
        shakes less than that, and its road is not drawn again.
        """
        half = self.turn * seconds / 2.0
        return Pose(
            round(self.x + (self.vx - self.vy * half) * seconds, 2),
            round(self.y + (self.vy + self.vx * half) * seconds, 2),
            round(self.heading + self.turn * seconds, 4),
        )


def _pose(values: Mapping[str, Any], keys: tuple[str, ...], *, fine: bool) -> Pose | None:
    x, y, heading, *motion = (number(values.get(key)) for key in keys)
    if x is None or y is None or heading is None:
        return None
    vx, vy, turn = (value or 0.0 for value in motion)
    return Pose(x, y, heading, vx, vy, turn, fine)


def fine_pose(told: object) -> Pose | None:
    """The pose OutSim gives of the observed car (``view_pose``)."""
    keys = ("x", "y", "heading_rad", "vx_ms", "vy_ms", "yaw_rate")
    if not isinstance(told, Mapping) or any(number(told.get(key)) is None for key in keys):
        return None
    return _pose(told, keys, fine=True)


def row_pose(row: Mapping[str, Any]) -> Pose | None:
    """The one InSim gives of a car, in its row of the standings."""
    return _pose(row, ("x", "y", "heading_rad", "vx", "vy", "w"), fine=False)


__all__ = ["Pose", "fine_pose", "number", "row_pose"]
