"""The synthetic PTH / SMX / KNW / PIN builders produce files the parsers read.

These tests need no LFS install: every file is built in memory by
``tests/track_builders.py``. They pin the round trip (what goes into a
builder comes out of the parser) so the later geometry tests can rely on
the builders.
"""

from __future__ import annotations

import math
import struct

import numpy as np
import pytest

from lfs_telemetry.telemetry.track.knw import parse_knw_bytes
from lfs_telemetry.telemetry.track.pin import parse_pin_bytes
from lfs_telemetry.telemetry.track.pth import compute_profile, parse_pth_bytes
from lfs_telemetry.telemetry.track.smx import parse_smx_bytes
from tests.track_builders import (
    PTH_HEADER_BYTES,
    PTH_NODE_BYTES,
    argb,
    build_knw,
    build_pin,
    build_pth,
    build_smx,
    circle_xyz,
    quad_strip,
    stadium_xyz,
    straight_xyz,
    unit_tangents,
)

# ---------------------------------------------------------------------------
# PTH
# ---------------------------------------------------------------------------


def test_pth_circle_round_trip_positions_and_directions():
    xyz = circle_xyz(100.0, 200, z=3.5)
    path = parse_pth_bytes(build_pth(xyz), name="RING")
    assert path.name == "RING"
    assert path.num_nodes == 200
    # Positions survive the Q16.16 fixed point (1/65536 m resolution).
    np.testing.assert_allclose(path.pos, xyz, atol=1.0 / 65536)
    # Directions are the unit tangents the builder wrote (float32).
    np.testing.assert_allclose(path.direction, unit_tangents(xyz, closed=True), atol=1e-6)
    np.testing.assert_allclose(np.linalg.norm(path.direction, axis=1), 1.0, atol=1e-6)


@pytest.mark.parametrize(("ccw", "sign"), [(True, +1.0), (False, -1.0)])
def test_pth_circle_curvature_is_one_over_radius(ccw, sign):
    radius = 80.0
    profile = compute_profile(parse_pth_bytes(build_pth(circle_xyz(radius, 240, ccw=ccw))))
    # Counter-clockwise = left-hand bend = positive curvature.
    np.testing.assert_allclose(profile.curvature_1_per_m, sign / radius, rtol=1e-3)
    np.testing.assert_allclose(profile.radius_m, radius, rtol=1e-3)


def test_pth_asymmetric_corridor_round_trip():
    n = 50
    xyz = straight_xyz((0.0, 0.0, 0.0), (245.0, 0.0, 0.0), n)
    drive_left = np.linspace(-2.0, -3.0, n)
    drive_right = np.linspace(9.0, 12.0, n)
    data = build_pth(
        xyz,
        loop=False,
        drive_left=drive_left,
        drive_right=drive_right,
        limit_left=drive_left - 4.0,
        limit_right=drive_right + 20.0,
    )
    path = parse_pth_bytes(data)
    np.testing.assert_allclose(path.drive_left, drive_left, atol=1e-6)
    np.testing.assert_allclose(path.drive_right, drive_right, atol=1e-6)
    np.testing.assert_allclose(path.limit_left, drive_left - 4.0, atol=1e-6)
    np.testing.assert_allclose(path.limit_right, drive_right + 20.0, atol=1e-5)
    np.testing.assert_allclose(path.width, drive_right - drive_left, atol=1e-6)
    # The corridor is not centred on the path: that is the point of the preset.
    assert np.all(-path.drive_left < path.drive_right)


def test_pth_pit_nodes_follow_the_main_nodes():
    main = circle_xyz(60.0, 90)
    pit0 = straight_xyz((300.0, 0.0, 0.0), (300.0, 90.0, 0.0), 10)
    pit1 = straight_xyz((400.0, 0.0, 0.0), (400.0, 40.0, 0.0), 5)
    data = build_pth(main, pit0_xyz=pit0, pit1_xyz=pit1, finish_node=17, split_nodes=(40, 70))
    # Header counts sit at byte offsets 16 / 18 / 20 (official text).
    assert struct.unpack_from("<HHH", data, 16) == (90, 10, 5)
    assert struct.unpack_from("<4i", data, 24) == (17, 40, 70, -1)
    assert len(data) == PTH_HEADER_BYTES + 105 * PTH_NODE_BYTES
    path = parse_pth_bytes(data)
    assert path.num_nodes == 105
    np.testing.assert_allclose(path.pos[:90], main, atol=1.0 / 65536)
    np.testing.assert_allclose(path.pos[90:100], pit0, atol=1.0 / 65536)
    np.testing.assert_allclose(path.pos[100:], pit1, atol=1.0 / 65536)
    assert path.finish_line_node == 17
    assert path.split_nodes == (40, 70)


def test_pth_truncated_inside_a_node_is_rejected():
    data = build_pth(circle_xyz(50.0, 40))
    with pytest.raises(ValueError, match="not a multiple"):
        parse_pth_bytes(data[:-10])


def test_pth_too_short_and_bad_magic_are_rejected():
    data = build_pth(circle_xyz(50.0, 40))
    with pytest.raises(ValueError, match="too short"):
        parse_pth_bytes(data[:30])
    with pytest.raises(ValueError, match="bad magic"):
        parse_pth_bytes(b"LFSPTH" + data[6:])


def test_stadium_preset_is_a_closed_evenly_spaced_loop():
    xyz = stadium_xyz(straight_m=200.0, radius_m=20.0, step_m=5.0)
    gaps = np.linalg.norm(np.roll(xyz, -1, axis=0) - xyz, axis=1)
    # Every gap, the closing one included, is one step: no repeated point.
    assert gaps.min() > 4.0
    assert gaps.max() < 6.0
    perimeter = float(gaps.sum())
    assert perimeter == pytest.approx(2 * 200.0 + 2 * math.pi * 20.0, rel=5e-3)


# ---------------------------------------------------------------------------
# SMX
# ---------------------------------------------------------------------------


def _two_object_smx(**kwargs) -> bytes:
    pts_a, tris_a = quad_strip(0.0, 10.0, 4.0, z=1.0)
    pts_b, tris_b = quad_strip(10.0, 20.0, 4.0, z=2.0)
    grey = [argb(80, 80, 80)] * 4
    return build_smx([(pts_a, grey, tris_a), (pts_b, grey, tris_b)], **kwargs)


def test_smx_round_trip_geometry_and_footer():
    data = _two_object_smx(track="Synthetic Ring", ground_rgb=(10, 20, 30), cp_objects=(1,))
    mesh = parse_smx_bytes(data, name="syn")
    assert mesh.track_label == "Synthetic Ring"
    assert mesh.ground_rgb == (10, 20, 30)
    assert mesh.num_objects == 2
    assert mesh.num_vertices == 8
    assert mesh.num_triangles == 4
    assert mesh.colors.shape == (8, 4)
    # Vertices are in metres; the second object's triangles are offset by
    # the first object's vertex count.
    np.testing.assert_allclose(mesh.vertices[0], [0.0, -4.0, 1.0], atol=1.0 / 65536)
    np.testing.assert_allclose(mesh.vertices[4], [10.0, -4.0, 2.0], atol=1.0 / 65536)
    np.testing.assert_array_equal(mesh.triangles[2], [4, 5, 6])
    assert (mesh.objects[1].vertex_start, mesh.objects[1].vertex_end) == (4, 8)
    np.testing.assert_array_equal(mesh.cp_object_indices, [1])


def test_smx_without_footer_still_parses():
    mesh = parse_smx_bytes(_two_object_smx(cp_objects=None))
    assert mesh.num_vertices == 8
    assert mesh.cp_object_indices.size == 0


def test_smx_truncated_inside_an_object_is_rejected():
    data = _two_object_smx(cp_objects=None)
    with pytest.raises(ValueError, match="truncated"):
        parse_smx_bytes(data[:-20])


def test_smx_triangle_index_out_of_range_is_rejected():
    pts, _ = quad_strip(0.0, 10.0, 4.0)
    data = build_smx([(pts, [argb(80, 80, 80)] * 4, [[0, 1, 9]])])
    with pytest.raises(ValueError, match="out of range"):
        parse_smx_bytes(data)


# ---------------------------------------------------------------------------
# KNW / PIN
# ---------------------------------------------------------------------------


def test_knw_and_pin_builders_parse():
    knw = parse_knw_bytes(build_knw(pth_nodes=64), layout="XX1", car="FBM")
    assert knw.pth_node_count == 64
    assert [(s.node_start, s.node_end) for s in knw.segments] == [(4, 13), (13, 28), (28, 4)]
    pin = parse_pin_bytes(build_pin(4, -1152.0, 512.0, -832.0, 832.0), env="BL")
    assert pin.layout_count == 4
    assert pin.bbox == (-1152.0, -832.0, 512.0, 832.0)
