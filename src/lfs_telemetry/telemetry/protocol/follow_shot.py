"""Shots that follow a car with the free view of LFS.

LFS offers a FOLLOW mode for its free view ("If ISS_SHIFTU_FOLLOW is set, Pos is
a camera position relative to the selected car"). Tried in LFS 0.8D it does not
hold a shot: the game drops the mode some five seconds after the last packet,
writes a line of its own on screen every time it is entered, and the camera
trails the car on a spring, by metres. What does hold one is what InSim.txt
itself suggests: "You can use frequently updated camera positions with a longer
Time value than the update frequency." One absolute place for every IS_MCI, the
place where the eye must be for the car as it will be a moment later, holds the
shot. The time matters more than it seems: LFS starts each move on the frame the
packet lands on, a few milliseconds early or late, and with a short time every
packet changes the speed of the camera: measured, the car then shakes 8 cm in
the picture ten times a second, which is seen as jerks. With 800 ms the same
beat is under 1 cm, and what is left is a slow sway of a few hand widths when
the car brakes or turns, as from a camera car.

The idea of cameras placed by camera packets for a broadcast is credited in
CREDITS.md. This is written from InSim.txt and from what LFS does with it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .packets import SHOT_FRONT, SHOT_LOW, SHOT_SIDE, CompCar, build_cpp_packet

#: Time LFS takes to reach each place, in ms: eight times the 100 ms between two.
SHOT_TIME_MS = 800
#: How far ahead the car is placed, in s. LFS never ends a move: the next place
#: comes first, so the eye trails its target by a share of ``SHOT_TIME_MS``.
#: Measured in LFS: with 0.43 s the eye stays 1.3 m behind where the shot wants
#: it at 110 km/h, and with 0.475 s within 10 cm between 80 and 220 km/h.
SHOT_LEAD_S = 0.475
#: Height above the origin of the car that the eye looks at, in m. The cameras
#: beside the track aim at the same point.
AIM_UP_M = 0.6


@dataclass(frozen=True, slots=True)
class FollowShot:
    """Where the eye is in the frame of the car, in m, and how wide it sees, in degrees."""

    back_m: float  # behind the car; negative is ahead of it
    left_m: float
    up_m: float
    fov_deg: float


SHOTS = {
    SHOT_FRONT: FollowShot(-8.0, 2.5, 1.3, 60.0),
    # Close and wide: from further away the eye is often behind a wall or a fence.
    SHOT_SIDE: FollowShot(0.5, 5.5, 1.1, 70.0),
    SHOT_LOW: FollowShot(6.0, -1.8, 0.45, 70.0),
}


def road_ahead(car: CompCar, ahead_s: float) -> tuple[float, float]:
    """Where ``car`` will be ``ahead_s`` later at the speed and in the direction it goes now, in m."""
    travel = car.speed_ms * ahead_s
    return (
        car.x_m - math.sin(car.direction_rad) * travel,
        car.y_m + math.cos(car.direction_rad) * travel,
    )


def place(
    car: CompCar, shot: FollowShot, ahead_s: float = SHOT_LEAD_S, climb_ms: float = 0.0
) -> tuple[float, float, float, float, float]:
    """The eye of ``shot`` for ``car`` as it will be ``ahead_s`` later: x, y, z in m, heading and pitch in degrees.

    A heading of LFS is measured from +Y and anticlockwise seen from above, so a
    car heading ``h`` moves along (-sin h, cos h). The camera looks along its own
    heading plus half a turn, and a positive pitch looks down: both read in LFS.

    ``climb_ms`` is how fast the car gains height, which its report does not
    tell. Without it the eye stays at the height the car had a moment ago: seen
    in LFS, up a slope of four in a hundred at 200 km/h the eye of the front
    shot was a metre and a half lower than its place, under the road.
    """
    heading = car.heading_rad + car.ang_vel_rads * ahead_s
    forward = -math.sin(heading), math.cos(heading)
    left = -forward[1], forward[0]
    off_x = -shot.back_m * forward[0] + shot.left_m * left[0]
    off_y = -shot.back_m * forward[1] + shot.left_m * left[1]
    x, y = road_ahead(car, ahead_s)
    to_car = math.degrees(math.atan2(off_x, -off_y))
    rise = math.degrees(math.atan2(AIM_UP_M - shot.up_m, math.hypot(off_x, off_y)))
    z = car.z_m + climb_ms * ahead_s + shot.up_m
    return x + off_x, y + off_y, z, to_car + 180.0, -rise


def shot_packet(
    car: CompCar, view: int, *, cut: bool, climb_ms: float = 0.0, still: bool = False
) -> bytes:
    """The IS_CPP that holds the shot ``view`` on ``car``. A cut goes there at once.

    ``still`` says that the game is paused. A car still reports the speed it
    had, and the eye would settle that much ahead of a car that goes nowhere:
    measured in LFS, 24 m ahead of one stopped at 190 km/h. A slow replay needs
    nothing: LFS slows the move of its camera with the game, and the same lead
    kept the eye within 30 cm at a half and at a quarter of the speed.
    """
    shot = SHOTS[view]
    x, y, z, heading, pitch = place(car, shot, 0.0 if still else SHOT_LEAD_S, climb_ms)
    return build_cpp_packet(
        x, y, z, heading, pitch, shot.fov_deg, 0 if cut else SHOT_TIME_MS, free=True
    )
