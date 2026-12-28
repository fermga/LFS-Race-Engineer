"""Cameras beside the track, held with the free view of LFS.

A camera of these does not move. It stands beyond the edge of the road and
turns towards the car with every IS_MCI, closing or opening its lens with the
distance, and the next one takes over as the car leaves: the view named Track.
The places are worked out from the road of the track that the program already
has, so there is one set for every circuit with a road table and none for an
open area.

Nothing here knows what stands beside the road. Tried in LFS 0.8D on Blackwood,
about one camera in eight had a pillar, a wall or branches in front of it. That
is why a camera can be switched off, one track at a time: its neighbours then
cover its stretch.

The lens is turned as the eye of a shot that follows the car is moved (see
follow_shot): towards where the car will be a moment later, and with a time
several times the gap between two packets, so that they do not beat in the
picture. The time is shorter here. A car that passes close makes the lens turn
faster and faster and then slower, and LFS, which eases every move, cuts that
corner: measured in LFS 0.8D with cars at up to 260 km/h, with 800 ms the car
was a quarter of the width of the picture or more away from its middle in the
fast part of a pass, and with 400 ms no more than a seventh, and a fiftieth as
a rule. The beat of the packets is not seen with either.

LFS cannot be asked how its lens is doing: TINY_SCP answers with the heading it
was told to reach, at once, while the picture turns towards it over the time
given. Of the place of the camera it tells where it is on its way. The numbers
above were read by sending the heading as a place.

The idea of cameras placed by camera packets for a broadcast is credited in
CREDITS.md. This is written from InSim.txt and from what LFS does with it.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from .follow_shot import AIM_UP_M
from .packets import CCI_OOB, CompCar, build_cpp_packet

if TYPE_CHECKING:
    from ..track.loader import TrackGeometry

#: Time LFS takes to turn the lens to each heading, in ms: four times the 100 ms
#: between two, and how far ahead the car is aimed at, in s, to make up for the
#: lens trailing a share of that time. Both measured: see above.
CAMERA_TIME_MS = 400
CAMERA_LEAD_S = 0.29
#: Metres of lap for each camera. With one every 140 m the picture changes every
#: three seconds on a straight, which is too often to follow a car.
CAMERA_EVERY_M = 275.0
#: A camera looks for a bend this far to each side of the middle of its stretch,
#: as a share of the stretch: the outside of a bend sees the cars come and go.
_BEND_REACH = 1.0 / 3.0
#: The road turns at least this much, in rad over ``_BEND_OVER_M``, in a bend.
_BEND_RAD = 0.12
_BEND_OVER_M = 60.0
#: Metres beyond the edge of the road, on the outside of a bend and on a
#: straight, where a wall is often closer, and above the road.
_BEYOND_BEND_M = 12.0
_BEYOND_STRAIGHT_M = 8.0
_CAMERA_UP_M = 6.0
#: A camera this much nearer to any road than it was put, in m, is on another
#: stretch of the track or beside it: the other side is tried, and then none.
_ROAD_CLEAR_M = 1.0
#: Half the width of what the lens frames around the car, in m, and the limits
#: of its field of view, in degrees.
_FRAME_HALF_M = 9.0
_FOV_DEG = 10.0, 75.0
#: The next camera is chosen for where the car will be this much later, in s:
#: it shows more of a car that comes than of one that leaves.
_CHOICE_AHEAD_S = 1.0
#: Another camera takes over when it is this much nearer than the one on air,
#: and never before the one on air has had this long, in s.
_NEARER = 0.8
_CAMERA_MIN_S = 4.0


@dataclass(frozen=True, slots=True)
class TrackCamera:
    """Where a camera stands, in m, and the metres of lap of the road beside it."""

    x_m: float
    y_m: float
    z_m: float
    s_m: float

    @property
    def key(self) -> int:
        """What a camera is known by from one run of the program to the next."""
        return round(self.s_m)


def place_cameras(road: TrackGeometry) -> tuple[TrackCamera, ...]:
    """The cameras of a circuit: one for every stretch of ``CAMERA_EVERY_M``.

    Each goes on the outside of the sharpest bend near the middle of its stretch.
    On a straight it goes at the middle, left and right of the road in turns.
    Nothing for an open area, a road without edges or a lap too short for two.
    """
    edges = road.drive_edges()
    lap = road.lap_length_m
    if edges is None or not road.closed or lap < 2 * CAMERA_EVERY_M:
        return ()
    s, count = road.s_m, road.num_nodes
    before = np.searchsorted(s, (s - _BEND_OVER_M / 2) % lap) % count
    after = np.searchsorted(s, (s + _BEND_OVER_M / 2) % lap) % count
    # Positive where the road turns left: its outside is then on the right.
    turn = (road.heading_rad[after] - road.heading_rad[before] + math.pi) % math.tau - math.pi
    stretch = lap / round(lap / CAMERA_EVERY_M)
    # Everything known of the road: the path and both edges, from node to node.
    lines = [np.vstack((line, line[:1])) for line in (road.xy, edges[:, 0], edges[:, 1])]
    starts = np.vstack([line[:-1] for line in lines])
    spans = np.vstack([line[1:] for line in lines]) - starts
    lengths = np.maximum(np.einsum("ij,ij->i", spans, spans), 1e-9)
    cameras, side = [], 1
    for middle in np.arange(stretch / 2, lap, stretch):
        near = np.flatnonzero(np.abs(s - middle) <= stretch * _BEND_REACH)
        at_middle = int(np.argmin(np.abs(s - middle)))
        # A table with few nodes may have none that near: then the one at the middle.
        i = int(near[np.argmax(np.abs(turn[near]))]) if near.size else at_middle
        bend = abs(turn[i]) >= _BEND_RAD
        if bend:
            side = 1 if turn[i] > 0 else -1
        else:
            i, side = at_middle, -side
        left, right = edges[i, 0], edges[i, 1]
        across = (right - left) / np.linalg.norm(right - left)  # from the left edge to the right
        beyond = _BEYOND_BEND_M if bend else _BEYOND_STRAIGHT_M
        for way in (side, -side):
            eye = right + across * beyond if way > 0 else left - across * beyond
            # Nearer to the road than it was put: another stretch passes there.
            along = np.clip(np.einsum("ij,ij->i", eye - starts, spans) / lengths, 0.0, 1.0)
            if (
                np.min(np.hypot(*(starts + spans * along[:, None] - eye).T))
                > beyond - _ROAD_CLEAR_M
            ):
                break
        else:
            continue
        cameras.append(
            TrackCamera(
                float(eye[0]), float(eye[1]), float(road.z_m[i]) + _CAMERA_UP_M, float(s[i])
            )
        )
    return tuple(cameras)


def _ahead(car: CompCar, ahead_s: float) -> tuple[float, float]:
    travel = car.speed_ms * ahead_s
    return (
        car.x_m - math.sin(car.direction_rad) * travel,
        car.y_m + math.cos(car.direction_rad) * travel,
    )


def aim(
    camera: TrackCamera, car: CompCar, ahead_s: float = CAMERA_LEAD_S
) -> tuple[float, float, float]:
    """Heading, pitch and field of view, in degrees, from ``camera`` to ``car`` as it will be ``ahead_s`` later.

    The angles are those of follow_shot: the camera looks along its heading plus
    half a turn, and a positive pitch looks down.
    """
    x, y = _ahead(car, ahead_s)
    off_x, off_y = camera.x_m - x, camera.y_m - y
    flat = math.hypot(off_x, off_y)
    to_car = math.degrees(math.atan2(off_x, -off_y))
    down = math.degrees(math.atan2(camera.z_m - car.z_m - AIM_UP_M, flat))
    fov = math.degrees(2 * math.atan2(_FRAME_HALF_M, flat))
    return to_car + 180.0, down, min(_FOV_DEG[1], max(_FOV_DEG[0], fov))


class TrackCameras:
    """The cameras of one track: those switched off and the one on air."""

    def __init__(
        self,
        track: str,
        cameras: tuple[TrackCamera, ...] = (),
        off: Iterable[int] = (),
        *,
        lap_m: float = 0.0,
        node_s_m: Mapping[int, float] | None = None,
    ) -> None:
        self.track = track
        self._cameras = cameras
        # Metres of lap of each node that LFS reports a car at: with them the
        # cameras take over in the order of the lap, also where the road comes
        # back beside itself.
        self._lap_m = lap_m
        self._node_s_m = node_s_m or {}
        self._off = {c.key for c in cameras} & set(off)
        if len(self._off) == len(cameras):
            self._off.clear()  # a list from another version of the places: no track is left dark
        self._on: TrackCamera | None = None
        self._since = 0.0

    def __bool__(self) -> bool:
        return bool(self._cameras)

    @property
    def off(self) -> tuple[int, ...]:
        """The cameras switched off, by their key."""
        return tuple(sorted(self._off))

    @property
    def counts(self) -> tuple[int, int]:
        """How many cameras work and how many are switched off."""
        return len(self._cameras) - len(self._off), len(self._off)

    def packet(self, car: CompCar, now: float, *, cut: bool, still: bool = False) -> bytes:
        """The IS_CPP that turns the camera for ``car`` towards it. A new camera is a cut.

        ``still`` says that the game is paused: the car is looked at where it
        is, not where the speed it still reports would take it (see
        follow_shot.shot_packet).
        """
        away = self._away(car, still)
        near, held = min(away, key=away.__getitem__), self._on
        if (
            cut
            or held not in away
            or (away[near] < _NEARER * away[held] and now - self._since >= _CAMERA_MIN_S)
        ):
            cut = cut or near is not held
            if near is not held:
                self._on, self._since = near, now
        camera = self._on
        assert camera is not None
        heading, pitch, fov = aim(camera, car, 0.0 if still else CAMERA_LEAD_S)
        return build_cpp_packet(
            camera.x_m,
            camera.y_m,
            camera.z_m,
            heading,
            pitch,
            fov,
            0 if cut else CAMERA_TIME_MS,
            free=True,
        )

    def _away(self, car: CompCar, still: bool = False) -> dict[TrackCamera, float]:
        """How far each working camera is from where the car will be, in m of lap.

        In a straight line for a car at a node the road table does not have,
        and for one that LFS says is outside the path: its node is then that
        of wherever it left the road, or of another stretch.
        """
        working = [c for c in self._cameras if c.key not in self._off]
        ahead_s = 0.0 if still else _CHOICE_AHEAD_S
        s = None if car.info & CCI_OOB else self._node_s_m.get(car.node)
        if s is None:
            x, y = _ahead(car, ahead_s)
            return {c: math.dist((c.x_m, c.y_m, c.z_m), (x, y, car.z_m)) for c in working}
        s, half = s + car.speed_ms * ahead_s, self._lap_m / 2
        return {c: abs((c.s_m - s + half) % self._lap_m - half) for c in working}

    def switch_off(self) -> bool:
        """Do without the camera on air on this track. The last one stays."""
        camera = self._on
        if camera is None or camera.key in self._off or self.counts[0] < 2:
            return False
        self._off.add(camera.key)
        return True

    def bring_back(self) -> bool:
        """Use again every camera that was switched off."""
        if not self._off:
            return False
        self._off.clear()
        return True


def track_cameras(track: str, off: Iterable[int] = ()) -> TrackCameras:
    """The cameras of ``track``, none when the program has no road for it."""
    # pandas waits for a view that asks for these cameras.
    from ..track.loader import cached_track_geometry

    road = cached_track_geometry(track)
    if road is None:
        return TrackCameras(track)
    nodes = road.pth_node
    return TrackCameras(
        track,
        place_cameras(road),
        off,
        lap_m=road.lap_length_m,
        node_s_m=None
        if nodes is None
        else dict(zip(nodes.tolist(), road.s_m.tolist(), strict=True)),
    )
