"""The fast paths of the track package give the results of the slow ones.

Each test keeps the previous, straightforward implementation as a
reference and compares the current one with it on synthetic data. No
timing is measured: these are equivalence tests, they only fail if a
result changes.
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry.telemetry.track import geom3d, pth, smx
from lfs_telemetry.telemetry.track.pth import (
    HEADER_BYTES,
    NODE_BYTES,
    PthPath,
    compute_profile,
    load_profile,
    load_pth,
    parse_pth_bytes,
)
from lfs_telemetry.telemetry.track.smx import SmxMesh
from tests.track_builders import build_pth, circle_xyz, straight_xyz

# ---------------------------------------------------------------------------
# PTH: one structured read == three unpacks per node
# ---------------------------------------------------------------------------


def _unpack_nodes(data: bytes) -> dict[str, np.ndarray]:
    """The node loop the parser used before the structured read."""
    body = data[HEADER_BYTES:]
    n = len(body) // NODE_BYTES
    flags, pos, direction, limits = [], [], [], []
    for i in range(n):
        off = i * NODE_BYTES
        flags.append(body[off])
        ix, iy, iz = struct.unpack_from("<3i", body, off + 4)
        pos.append([ix / 65536.0, iy / 65536.0, iz / 65536.0])
        direction.append([float(v) for v in struct.unpack_from("<3f", body, off + 16)])
        limits.append([float(v) for v in struct.unpack_from("<4f", body, off + 28)])
    lim = np.array(limits, dtype=np.float64).reshape(n, 4)
    return {
        "node_flags": np.array(flags, dtype=np.uint8),
        "pos": np.array(pos, dtype=np.float64).reshape(n, 3),
        "direction": np.array(direction, dtype=np.float64).reshape(n, 3),
        "limit_left": lim[:, 0],
        "limit_right": lim[:, 1],
        "drive_left": lim[:, 2],
        "drive_right": lim[:, 3],
    }


def _sample_pth() -> bytes:
    rng = np.random.default_rng(15)
    main = circle_xyz(137.3, 211, z=3.25)
    main[:, 2] += rng.normal(0.0, 0.7, 211)
    pit0 = straight_xyz((300.0, 1.5, 2.0), (300.0, 91.5, 2.5), 13)
    n = 224
    return build_pth(
        main,
        pit0_xyz=pit0,
        finish_node=97,
        split_nodes=(20, 150),
        drive_left=-rng.uniform(1.0, 6.0, n),
        drive_right=rng.uniform(1.0, 14.0, n),
        limit_left=-rng.uniform(8.0, 90.0, n),
        limit_right=rng.uniform(15.0, 40.0, n),
        node_flags=rng.integers(0, 256, n),
    )


def test_structured_read_matches_the_per_node_unpack():
    data = _sample_pth()
    path = parse_pth_bytes(data, name="FAST")
    expected = _unpack_nodes(data)
    for name, ref in expected.items():
        got = getattr(path, name)
        assert got.dtype == ref.dtype, name
        np.testing.assert_array_equal(got, ref, err_msg=name)
    assert path.num_nodes == 224
    # The node objects are views of the same data.
    assert len(path.nodes) == 224
    node = path.nodes[100]
    np.testing.assert_array_equal(node.pos, expected["pos"][100])
    np.testing.assert_array_equal(node.direction, expected["direction"][100])
    assert node.flags == int(expected["node_flags"][100])
    assert (node.limit_left, node.limit_right) == (
        expected["limit_left"][100],
        expected["limit_right"][100],
    )
    assert node.width == pytest.approx(expected["drive_right"][100] - expected["drive_left"][100])
    assert path.nodes is path.nodes  # built once


def test_parsed_arrays_are_read_only():
    path = parse_pth_bytes(_sample_pth())
    for name in ("pos", "direction", "drive_left", "drive_right", "limit_left", "limit_right"):
        with pytest.raises(ValueError, match="read-only"):
            getattr(path, name)[0] = 0.0


# ---------------------------------------------------------------------------
# PTH: cache keyed by (path, mtime, size)
# ---------------------------------------------------------------------------


def test_load_pth_and_profile_are_cached_until_the_file_changes(tmp_path: Path):
    pth.clear_cache()
    f = tmp_path / "XX1.pth"
    f.write_bytes(build_pth(circle_xyz(100.0, 120), finish_node=30))
    first = load_pth(f)
    assert isinstance(first, PthPath)
    assert load_pth(f) is first
    assert load_pth(str(f)) is first  # same file, however it is spelled
    profile = load_profile(f)
    assert load_profile(f) is profile
    assert profile.node_index[0] == 30
    # A cached profile is shared: it must not be writable.
    with pytest.raises(ValueError, match="read-only"):
        profile.s[0] = 1.0
    # Same numbers as an uncached computation.
    fresh = compute_profile(parse_pth_bytes(f.read_bytes(), name="XX1"))
    np.testing.assert_array_equal(profile.s, fresh.s)
    np.testing.assert_array_equal(profile.curvature_1_per_m, fresh.curvature_1_per_m)

    # Rewriting the file (different size) invalidates both entries.
    f.write_bytes(build_pth(circle_xyz(100.0, 90), finish_node=10))
    second = load_pth(f)
    assert second is not first
    assert second.num_main_nodes == 90
    assert load_profile(f).s.size == 90

    pth.clear_cache()
    assert load_pth(f) is not second


def test_cache_does_not_remember_failures(tmp_path: Path):
    pth.clear_cache()
    f = tmp_path / "BAD.pth"
    f.write_bytes(b"SRPATH" + b"\x00" * 10)
    for _ in range(2):
        with pytest.raises(ValueError, match="too short"):
            load_profile(f)
    f.write_bytes(build_pth(circle_xyz(50.0, 40)))
    assert load_profile(f).s.size == 40
    with pytest.raises(FileNotFoundError):
        load_pth(tmp_path / "missing.pth")


# ---------------------------------------------------------------------------
# Line of sight: vectorised == the double loop
# ---------------------------------------------------------------------------


def _visibility_double_loop(s, z, *, eye_height_m, look_height_m, max_lookahead_m):
    """The previous implementation; also says why each scan stopped."""
    n = s.shape[0]
    out = np.zeros(n)
    ran_out = np.zeros(n, dtype=bool)  # the scan reached the end of the data
    for i in range(n):
        eye = z[i] + eye_height_m
        s_i = s[i]
        last_ok_dist = 0.0
        stopped = False
        for j in range(i + 1, n):
            ds = s[j] - s_i
            if ds > max_lookahead_m:
                stopped = True
                break
            target = z[j] + look_height_m
            blocked = False
            if j > i + 1:
                ks = slice(i + 1, j)
                frac = (s[ks] - s_i) / max(ds, 1e-9)
                chord = eye + (target - eye) * frac
                if np.any(z[ks] > chord):
                    blocked = True
            if blocked:
                stopped = True
                break
            last_ok_dist = ds
        out[i] = last_ok_dist
        ran_out[i] = not stopped
    return out, ran_out


def _rolling_road(n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    s = np.cumsum(rng.uniform(3.0, 14.0, n))
    s -= s[0]
    z = 6.0 * np.sin(s / 90.0) + 2.5 * np.sin(s / 23.0 + 1.0) + np.cumsum(rng.normal(0.0, 0.08, n))
    return s, z


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("lookahead", [120.0, 800.0])
def test_visibility_matches_the_double_loop_on_an_open_road(seed, lookahead):
    s, z = _rolling_road(400, seed)
    kwargs = {"eye_height_m": 1.0, "look_height_m": 0.5, "max_lookahead_m": lookahead}
    ref, ran_out = _visibility_double_loop(s, z, **kwargs)
    got = geom3d.apex_visibility_distance(s, z, **kwargs)
    inside = ~ran_out
    assert inside.sum() > 300
    np.testing.assert_allclose(got[inside], ref[inside], rtol=0, atol=1e-9)
    # Where the old scan ran off the end of the data it returned the
    # distance to the last station; that is no longer reported as a limit.
    np.testing.assert_allclose(got[ran_out], lookahead)
    assert (ref[ran_out] < lookahead).all()


@pytest.mark.parametrize("seed", [4, 5])
def test_visibility_wraps_round_a_closed_lap(seed):
    s, z = _rolling_road(300, seed)
    z = z - np.linspace(0.0, z[-1] - z[0], z.size)  # make the lap close in height
    lap = float(s[-1] + 9.0)
    kwargs = {"eye_height_m": 1.0, "look_height_m": 0.5, "max_lookahead_m": 400.0}
    # Reference: the old loop on three laps laid end to end, middle lap.
    s3 = np.concatenate([s, s + lap, s + 2 * lap])
    z3 = np.concatenate([z, z, z])
    ref3, ran_out3 = _visibility_double_loop(s3, z3, **kwargs)
    n = s.size
    assert not ran_out3[n : 2 * n].any()
    got = geom3d.apex_visibility_distance(s, z, closed=True, lap_length_m=lap, **kwargs)
    np.testing.assert_allclose(got, ref3[n : 2 * n], rtol=0, atol=1e-9)
    # The last stations of the lap are not cut short by the end of the array.
    open_end = geom3d.apex_visibility_distance(s, z, **kwargs)
    assert got[-1] > 0.0
    assert open_end[-1] == 400.0  # "nothing hides the rest of the known road"


def test_end_of_a_flat_open_road_is_not_a_blind_crest():
    """The last 60 m of every lap used to read as less than 60 m of sight."""
    s = np.linspace(0.0, 1000.0, 201)
    flat = np.zeros_like(s)
    ref, _ = _visibility_double_loop(
        s, flat, eye_height_m=1.0, look_height_m=0.5, max_lookahead_m=800.0
    )
    assert (ref[-12:] < 60.0).all()  # the old behaviour
    vis = geom3d.apex_visibility_distance(s, flat)
    assert (vis >= 60.0).all()
    np.testing.assert_allclose(vis[:40], ref[:40])  # away from the end nothing changed


def test_visibility_ignores_stations_without_a_height():
    s = np.linspace(0.0, 400.0, 81)
    z = np.zeros_like(s)
    z[30] = np.nan
    kwargs = {"eye_height_m": 1.0, "look_height_m": 0.5, "max_lookahead_m": 100.0}
    ref, ran_out = _visibility_double_loop(s, z, **kwargs)
    got = geom3d.apex_visibility_distance(s, z, **kwargs)
    np.testing.assert_allclose(got[~ran_out], ref[~ran_out])
    assert np.isfinite(got).all()


# ---------------------------------------------------------------------------
# Mesh sampling: KD-tree prefilter == scanning the whole mesh per station
# ---------------------------------------------------------------------------


def _scattered_mesh(seed: int = 7) -> tuple[SmxMesh, np.ndarray]:
    """A curved, banked road of grey vertices in a field of grass ones."""
    rng = np.random.default_rng(seed)
    centre = circle_xyz(120.0, 90)[:40]
    centre[:, 2] = np.linspace(0.0, 4.0, 40)
    tangent = np.gradient(centre[:, :2], axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    right = np.column_stack([tangent[:, 1], -tangent[:, 0]])
    road = []
    for i in range(40):
        for t in np.linspace(-7.0, 7.0, 15):
            p = centre[i, :2] + right[i] * t + rng.normal(0.0, 0.3, 2)
            road.append([p[0], p[1], centre[i, 2] + 0.06 * t + rng.normal(0.0, 0.02)])
    road = np.array(road)
    field = np.column_stack(
        [rng.uniform(-60.0, 160.0, 4000), rng.uniform(-40.0, 160.0, 4000), rng.uniform(0, 5, 4000)]
    )
    verts = np.vstack([road, field])
    colors = np.vstack(
        [
            np.tile(np.array([90, 90, 92, 255], dtype=np.uint8), (road.shape[0], 1)),
            np.tile(np.array([112, 121, 96, 255], dtype=np.uint8), (field.shape[0], 1)),
        ]
    )
    # Shuffle so the road vertices are not contiguous in the mesh.
    order = rng.permutation(verts.shape[0])
    mesh = SmxMesh(
        name="scatter",
        track_label="scatter",
        smx_version=0,
        game_version=0,
        game_revision=0,
        resolution=0,
        ground_rgb=(0, 0, 0),
        vertices=verts[order],
        colors=colors[order],
        triangles=np.empty((0, 3), dtype=np.uint32),
    )
    return mesh, centre


def test_station_prefilter_selects_exactly_the_slab_vertices():
    mesh, centre = _scattered_mesh()
    tangents = geom3d._centreline_tangents(centre[:, :2])
    near = smx.vertices_near_stations(
        mesh.vertices, centre[:, :2], half_width_m=12.0, slice_thickness_m=3.0
    )
    assert len(near) == centre.shape[0]
    for i in range(centre.shape[0]):
        assert (np.diff(near[i]) > 0).all()  # ascending: the mesh order is kept
        whole = smx.cross_section_at(
            mesh, centre[i, :2], tangents[i], half_width_m=12.0, slice_thickness_m=3.0
        )
        part = smx.cross_section_of_vertices(
            mesh.vertices[near[i]],
            centre[i, :2],
            tangents[i],
            half_width_m=12.0,
            slice_thickness_m=3.0,
        )
        np.testing.assert_array_equal(part, whole)
    # Stations without a position get no vertices instead of an error.
    with_nan = centre[:, :2].copy()
    with_nan[3] = np.nan
    assert (
        smx.vertices_near_stations(
            mesh.vertices, with_nan, half_width_m=12.0, slice_thickness_m=3.0
        )[3].size
        == 0
    )


def test_banking_profile_matches_a_whole_mesh_scan():
    mesh, centre = _scattered_mesh()
    classes = geom3d.classify_surface(mesh)
    asphalt = mesh.vertices[classes == geom3d.SURFACE_INDEX["asphalt"]]
    tangents = geom3d._centreline_tangents(centre[:, :2])
    ref = np.full(centre.shape[0], np.nan)
    for i in range(centre.shape[0]):
        cs = smx.cross_section_of_vertices(
            asphalt, centre[i, :2], tangents[i], half_width_m=12.0, slice_thickness_m=3.0
        )
        if cs.shape[0] >= 6:
            ref[i] = float(np.arctan(np.polyfit(cs[:, 0], cs[:, 1], 1)[0]))
    got = geom3d.compute_banking_profile(centre, mesh, classes)
    np.testing.assert_array_equal(got, ref)
    # The road was built with a 6 % cross slope, rising to the right.
    assert np.nanmedian(got) == pytest.approx(np.arctan(0.06), abs=0.01)


def test_heightmap_matches_a_whole_mesh_scan():
    mesh, centre = _scattered_mesh()
    s = np.arange(centre.shape[0], dtype=float)
    classes = geom3d.classify_surface(mesh)
    keep = np.isin(classes, [geom3d.SURFACE_INDEX["asphalt"], geom3d.SURFACE_INDEX["kerb"]])
    sub = mesh.vertices[keep]
    tangents = geom3d._centreline_tangents(centre[:, :2])
    t_grid = np.linspace(-6.0, 6.0, 13)
    ref = np.full((centre.shape[0], 13), np.nan)
    for i in range(centre.shape[0]):
        cs = smx.cross_section_of_vertices(
            sub, centre[i, :2], tangents[i], half_width_m=6.0, slice_thickness_m=4.0
        )
        if cs.shape[0] < 2:
            continue
        order = np.argsort(cs[:, 0])
        t_sorted, z_sorted = cs[order, 0], cs[order, 1]
        keep_t = np.concatenate(([True], np.diff(t_sorted) > 1e-6))
        t_sorted, z_sorted = t_sorted[keep_t], z_sorted[keep_t]
        if t_sorted.size < 2:
            continue
        mask = (t_grid >= t_sorted[0]) & (t_grid <= t_sorted[-1])
        ref[i, mask] = np.interp(t_grid[mask], t_sorted, z_sorted)
    got = geom3d.corridor_heightmap(centre, s, mesh, classes, n_t=13, half_width_m=6.0)
    np.testing.assert_array_equal(got.z, ref)
    assert np.isfinite(got.z).mean() > 0.5


def test_barrier_offsets_match_the_per_row_loop():
    from scipy.spatial import cKDTree

    mesh, centre = _scattered_mesh()
    classes = geom3d.classify_surface(mesh)
    tangents = geom3d._centreline_tangents(centre[:, :2])
    left, right = geom3d.compute_barrier_offsets(
        centre[:, :2], tangents, mesh, classes, max_search_m=30.0
    )
    # Reference: the same scan with the first-hit search written as a loop.
    drivable = [geom3d.SURFACE_INDEX["asphalt"], geom3d.SURFACE_INDEX["kerb"]]
    tree = cKDTree(mesh.vertices[:, :2])
    nrm = np.column_stack((tangents[:, 1], -tangents[:, 0]))
    steps = np.arange(1, 61) * 0.5
    for side, got in ((+1, right), (-1, left)):
        ref = np.full(centre.shape[0], 30.0)
        for i in range(centre.shape[0]):
            for d in steps:
                dist, idx = tree.query(centre[i, :2] + side * d * nrm[i])
                if dist > 1.5 or classes[idx] not in drivable:
                    ref[i] = d
                    break
        np.testing.assert_array_equal(got, ref)
    assert (right < 30.0).any() and (left < 30.0).any()
