"""A synthetic track with a lap and a mesh on it, for tests without LFS.

The track is a circle (or any closed shape) written as PTH bytes and run
through the real profile and racing-line code; the lap is laid on its
path; the mesh is a ring of coloured vertices around it. No Qt in here.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.lap import LapTelemetry
from lfs_telemetry.telemetry.track.loader import build_racing_table
from lfs_telemetry.telemetry.track.pth import TrackProfile, compute_profile, parse_pth_bytes
from lfs_telemetry.telemetry.track.racing_line import compute_geometric_line, compute_target_speed
from lfs_telemetry.telemetry.track.segments import segment_track
from tests.track_builders import argb, build_knw, build_pth, build_smx, circle_xyz

GREY = argb(100, 100, 100)  # classified as asphalt
GREEN = argb(60, 140, 60)  # classified as grass


@dataclass
class SyntheticTrack:
    """A closed circular track and the files the application reads for it."""

    name: str
    profile: TrackProfile  # rows start at the finish line
    folder: Path
    pth_path: Path
    table_path: Path  # ``<name>_racing.csv``

    @property
    def lap_length_m(self) -> float:
        return float(self.profile.lap_length_m)

    def at(self, position_m: np.ndarray | float) -> np.ndarray:
        """World ``(x, y, z)`` of the path at lap position(s), round the lap."""
        prof = self.profile
        s = np.append(prof.s, prof.lap_length_m)
        pos = np.vstack([prof.pos, prof.pos[:1]])
        where = np.mod(np.atleast_1d(np.asarray(position_m, dtype=float)), prof.lap_length_m)
        return np.column_stack([np.interp(where, s, pos[:, k]) for k in range(3)])


def make_track(
    folder: Path,
    name: str = "XX1",
    *,
    radius: float = 100.0,
    n_nodes: int = 120,
    finish_node: int = 30,
    height: Callable[[np.ndarray], np.ndarray] | None = None,
    half_width: float = 5.0,
) -> SyntheticTrack:
    """Write ``<name>.pth`` and ``<name>_racing.csv`` for a circle and load its profile.

    ``height`` maps the angle of each node (radians, 0 at PTH node 0) to
    its height; flat when omitted. The finish line is at ``finish_node``,
    so the profile, and with it the lap ruler, starts there.
    """
    xyz = circle_xyz(radius, n_nodes)
    if height is not None:
        xyz[:, 2] = height(2.0 * math.pi * np.arange(n_nodes) / n_nodes)
    return make_track_from(folder, name, xyz, finish_node=finish_node, half_width=half_width)


def make_track_from(
    folder: Path,
    name: str,
    xyz: np.ndarray,
    *,
    finish_node: int = 0,
    half_width: float = 5.0,
) -> SyntheticTrack:
    """Write the files of a closed track of any shape: ``xyz`` are its nodes, in order.

    A stadium (:func:`tests.track_builders.stadium_xyz`) gives a track
    with straights and corners; :func:`make_track` gives a circle.
    """
    data = build_pth(xyz, finish_node=finish_node, drive_left=-half_width, drive_right=half_width)
    folder.mkdir(parents=True, exist_ok=True)
    pth_path = folder / f"{name}.pth"
    pth_path.write_bytes(data)
    profile = compute_profile(parse_pth_bytes(data, name=name))
    segments = segment_track(profile)
    line = compute_geometric_line(profile, segments)
    table = build_racing_table(profile, segments, line, compute_target_speed(profile))
    table_path = folder / f"{name}_racing.csv"
    table.to_csv(table_path, index=False)
    return SyntheticTrack(name, profile, folder, pth_path, table_path)


def write_knw(track: SyntheticTrack, car: str = "XFG", *, lateral: float = 0.0) -> Path:
    """Write ``<track>_<car>.knw`` next to the PTH: the AI line, ``lateral`` m to the right."""
    n = int(track.profile.s.size)
    segments = [(0, 0, n // 2, 0.0, lateral), (0, n // 2, 0, 0.0, lateral)]
    path = track.folder / f"{track.name}_{car}.knw"
    path.write_bytes(build_knw(pth_nodes=n, segments=segments))
    return path


def make_lap(
    track: SyntheticTrack,
    name: str = "lap01.csv",
    *,
    start_m: float = 0.0,
    length_m: float | None = None,
    speed_ms: float = 40.0,
    hz: float = 20.0,
    car: str = "XFG",
    first_time_ms: float = 5000.0,
    ruler: bool = True,
    travelled: bool = True,
    track_name: str | None = "",
    height_offset: float = -0.4,
) -> LapTelemetry:
    """A lap driven on the path of ``track`` at constant speed.

    It starts ``start_m`` after the finish line (negative: before it, like
    a lap from the grid) and covers ``length_m`` (one lap when omitted).
    ``ruler`` writes ``indexed_distance_m`` as LFS does, wrapping at the
    line; ``travelled=False`` leaves ``current_lap_dist_m`` at zero, as LFS
    does on the first lap of a race. ``track_name=None`` writes no
    ``ctx_track`` column.
    """
    lap_length = track.lap_length_m
    length = lap_length if length_m is None else float(length_m)
    n = max(round(length / speed_ms * hz) + 1, 2)
    t = np.arange(n) / hz
    position = start_m + speed_ms * t
    xyz = track.at(position)
    data: dict[str, object] = {
        "time_ms": first_time_ms + 1000.0 * t,
        "pos_x": xyz[:, 0],
        "pos_y": xyz[:, 1],
        "pos_z": xyz[:, 2] + height_offset,
        "speed_ms": np.full(n, speed_ms),
        "car": np.array([car] * n, dtype=object),
    }
    if ruler:
        data["indexed_distance_m"] = np.mod(position, lap_length)
    data["current_lap_dist_m"] = np.mod(position, lap_length) if travelled else np.zeros(n)
    if track_name is not None:
        data["ctx_track"] = np.array([track_name or track.name] * n, dtype=object)
    return LapTelemetry(raw=pd.DataFrame(data), car=CarSpec(), source_path=Path(name))


def ring_mesh_bytes(
    track: SyntheticTrack,
    *,
    half_road: float = 5.0,
    verge: float = 20.0,
    cross_slope: float = 0.05,
    below_path: float = 0.5,
    road_colour: Callable[[float], int] = lambda _s: GREY,
    wall_at: Callable[[float], bool] = lambda _s: False,
    extra_objects: Sequence[tuple] = (),
) -> bytes:
    """An SMX mesh of the ring: a banked road with a green verge on both sides.

    One cross-section per metre of path, seven vertices across, joined
    into triangles all the way round. The road rises ``cross_slope`` to
    the right and lies ``below_path`` under the path, as the official
    meshes do. ``road_colour(s)`` paints the road at lap position ``s``;
    ``wall_at(s)`` stands a 3 m grey wall on the right edge there (a second
    object, with more vertices than the road has in the same stretch).
    ``extra_objects`` are appended as they are: ``(points, colours,
    triangles)`` each.
    """
    lap = track.lap_length_m
    stations = np.arange(0.0, lap, 1.0)
    n_sections = stations.size
    centre = track.at(stations)
    ahead = track.at(stations + 0.5) - centre
    tangent = ahead[:, :2] / np.linalg.norm(ahead[:, :2], axis=1, keepdims=True)
    right = np.column_stack([tangent[:, 1], -tangent[:, 0]])
    offsets = np.array([-verge, -half_road, -half_road / 2, 0.0, half_road / 2, half_road, verge])
    n_across = offsets.size
    points: list[list[float]] = []
    colours: list[int] = []
    wall_points: list[list[float]] = []
    wall_heights = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0)
    for i, s in enumerate(stations):
        road = road_colour(float(s))
        for off in offsets:
            x, y = centre[i, :2] + right[i] * off
            z = centre[i, 2] - below_path + cross_slope * float(np.clip(off, -half_road, half_road))
            points.append([x, y, z])
            colours.append(road if abs(off) <= half_road else GREEN)
        if wall_at(float(s)):
            x, y = centre[i, :2] + right[i] * half_road
            foot = centre[i, 2] - below_path + cross_slope * half_road
            wall_points.extend([x, y, foot + up] for up in wall_heights)
    # Two triangles per cell of the (section, offset) grid, closing the ring.
    triangles: list[list[int]] = []
    for i in range(n_sections):
        nxt = (i + 1) % n_sections
        for j in range(n_across - 1):
            a, b = i * n_across + j, i * n_across + j + 1
            c, d = nxt * n_across + j, nxt * n_across + j + 1
            triangles.append([a, b, c])
            triangles.append([b, d, c])
    objects = [(np.asarray(points), np.asarray(colours), np.asarray(triangles))]
    if wall_points:
        rows = len(wall_points) // len(wall_heights)
        wall_tris: list[list[int]] = []
        for i in range(rows - 1):
            for j in range(len(wall_heights) - 1):
                a, b = i * len(wall_heights) + j, i * len(wall_heights) + j + 1
                c, d = a + len(wall_heights), b + len(wall_heights)
                wall_tris.append([a, b, c])
                wall_tris.append([b, d, c])
        if not wall_tris:
            wall_tris = [[0, 1, 2]]
        objects.append((np.asarray(wall_points), np.full(len(wall_points), GREY), wall_tris))
    objects.extend(extra_objects)
    return build_smx(objects, track="Synthetic")


def write_mesh(folder: Path, track: SyntheticTrack, stem: str | None = None, **kwargs) -> Path:
    """Write the ring mesh as ``<folder>/<stem>.smx`` (stem defaults to the track name)."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem or track.name}.smx"
    path.write_bytes(ring_mesh_bytes(track, **kwargs))
    return path
