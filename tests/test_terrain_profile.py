"""Terrain along a track: band, surface, banking and sight lines (ERR-29).

The synthetic part builds a ring track and a mesh around it. The last
block reads the official SMX pack when it has been unpacked on the machine
(it is not part of LFS nor of the repository) and skips otherwise.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry.telemetry.track import geom3d, smx
from lfs_telemetry.telemetry.track.loader import cached_track_geometry, load_track_geometry
from tests.track_scenes import GREEN, GREY, make_track, ring_mesh_bytes

ASPHALT = geom3d.SURFACE_INDEX["asphalt"]
GRASS = geom3d.SURFACE_INDEX["grass"]

#: Where the official "S2 version SMX meshes" download may be unpacked.
_SMX_PACK = Path(
    os.environ.get(
        "LFS_RE_SMX_PACK_DIR",
        r"C:\Users\nuevo\AppData\Local\Temp\claude\s\247160283099\scratchpad\tracktmp_dl\extract",
    )
)


def _scene(tmp_path, **mesh_kwargs):
    track = make_track(tmp_path, "XX1", radius=150.0, n_nodes=180, finish_node=40)
    mesh = smx.parse_smx_bytes(ring_mesh_bytes(track, **mesh_kwargs), name="ring")
    geometry = load_track_geometry("XX1", path=track.table_path)
    assert geometry is not None
    centre = np.column_stack((geometry.xy, geometry.z_m))
    return track, mesh, geometry, centre


# ---------------------------------------------------------------------------
# Banking: the slope of the road triangles under the path
# ---------------------------------------------------------------------------


def test_road_banking_reads_the_cross_slope_of_the_road(tmp_path):
    _track, mesh, _geometry, centre = _scene(tmp_path, cross_slope=0.05)
    banking = geom3d.road_banking_profile(centre, mesh)
    assert np.isfinite(banking).all()
    np.testing.assert_allclose(banking, np.arctan(0.05), atol=1e-4)
    # A road that falls to the right has negative banking.
    _track, mesh, _geometry, centre = _scene(tmp_path / "b", cross_slope=-0.02)
    np.testing.assert_allclose(
        geom3d.road_banking_profile(centre, mesh), np.arctan(-0.02), atol=1e-4
    )


def test_a_grey_wall_does_not_tilt_the_banking(tmp_path):
    """Walls are grey like asphalt: the vertex fit takes them for road."""
    lap = 2.0 * np.pi * 150.0

    def wall(s: float) -> bool:
        return 0.25 * lap < s < 0.5 * lap

    _track, mesh, geometry, centre = _scene(tmp_path, cross_slope=0.03, wall_at=wall)
    walled = (geometry.s_m > 0.27 * lap) & (geometry.s_m < 0.48 * lap)
    true_deg = np.rad2deg(np.arctan(0.03))
    vertex_fit = np.rad2deg(geom3d.compute_banking_profile(centre, mesh))
    assert np.nanmedian(np.abs(vertex_fit[walled])) > 4.0 * true_deg
    from_triangles = np.rad2deg(geom3d.road_banking_profile(centre, mesh))
    np.testing.assert_allclose(from_triangles, true_deg, atol=0.01)


def test_road_banking_keeps_a_steep_real_bank(tmp_path):
    """The Kyoto oval is banked 17 degrees: that is road, not an outlier."""
    slope = float(np.tan(np.radians(18.0)))
    _track, mesh, _geometry, centre = _scene(tmp_path, cross_slope=slope)
    np.testing.assert_allclose(
        np.rad2deg(geom3d.road_banking_profile(centre, mesh)), 18.0, atol=0.01
    )


def test_road_banking_takes_the_level_the_path_is_on(tmp_path):
    """A tilted grey slab 6 m over the road (a bridge) is not the road."""
    track, mesh, geometry, centre = _scene(tmp_path, cross_slope=0.04)
    here = track.at(100.0)[0]
    slab = np.array(
        [
            [here[0] - 40.0, here[1] - 40.0, 6.0],
            [here[0] + 40.0, here[1] - 40.0, 6.0],
            [here[0] + 40.0, here[1] + 40.0, 30.0],
            [here[0] - 40.0, here[1] + 40.0, 30.0],
        ]
    )
    bridged = smx.parse_smx_bytes(
        ring_mesh_bytes(
            track,
            cross_slope=0.04,
            extra_objects=[(slab, np.full(4, GREY), [[0, 1, 2], [0, 2, 3]])],
        )
    )
    under = np.abs(geometry.s_m - 100.0) < 30.0
    assert under.sum() >= 5
    np.testing.assert_allclose(
        geom3d.road_banking_profile(centre, bridged)[under], np.arctan(0.04), atol=1e-4
    )
    # The vertex fit has no idea which level is which.
    assert np.isfinite(geom3d.road_banking_profile(centre, mesh)).all()


def test_road_surface_answers_what_is_under_a_point(tmp_path):
    track, mesh, _geometry, _centre = _scene(tmp_path, cross_slope=0.05, below_path=0.5)
    road = geom3d.RoadSurface(mesh)
    assert road.num_triangles > 1000
    on_path = track.at(250.0)[0]
    radial = on_path[:2] / np.linalg.norm(on_path[:2])  # outwards = to the right (anticlockwise)
    points = np.array(
        [
            on_path[:2],  # on the path
            on_path[:2] + 3.0 * radial,  # 3 m to the right, still road
            on_path[:2] + 12.0 * radial,  # on the verge: green
            on_path[:2] + 500.0 * radial,  # nowhere near
            [np.nan, 0.0],
        ]
    )
    z, normal = road.plane_under(points, np.full(5, -0.5), 2.0)
    assert z[0] == pytest.approx(-0.5, abs=1e-3)
    assert z[1] == pytest.approx(-0.5 + 0.05 * 3.0, abs=1e-3)
    assert np.isnan(z[2:]).all() and np.isnan(normal[2:]).all()
    # The normal leans away from the high side: the road rises outwards.
    lean = -(normal[0, 0] * radial[0] + normal[0, 1] * radial[1]) / normal[0, 2]
    assert lean == pytest.approx(0.05, abs=1e-4)
    # A reference height far from the road finds nothing.
    z_far, _ = road.plane_under(points[:2], np.full(2, 40.0), 2.0)
    assert np.isnan(z_far).all()


def test_road_banking_without_road_or_heights_is_nan(tmp_path):
    _track, mesh, _geometry, centre = _scene(tmp_path, road_colour=lambda _s: GREEN)
    assert np.isnan(geom3d.road_banking_profile(centre, mesh)).all()
    _track, mesh, _geometry, centre = _scene(tmp_path / "b")
    flat = centre.copy()
    flat[:, 2] = np.nan
    assert np.isnan(geom3d.road_banking_profile(flat, mesh)).all()
    assert geom3d.road_banking_profile(centre[:0], mesh).shape == (0,)


# ---------------------------------------------------------------------------
# terrain_profile
# ---------------------------------------------------------------------------


def test_terrain_profile_of_a_ring(tmp_path):
    lap = 2.0 * np.pi * 150.0

    def colour(s: float) -> int:
        return GREY if s < 0.5 * lap else GREEN

    _track, mesh, geometry, centre = _scene(
        tmp_path, cross_slope=0.05, below_path=0.5, road_colour=colour
    )
    terrain = geom3d.terrain_profile(centre, geometry.s_m, mesh)
    n = geometry.num_nodes
    assert terrain.has_terrain
    for arr in (terrain.s_m, terrain.z_lo_m, terrain.z_hi_m, terrain.surface, terrain.banking_rad):
        assert arr.shape == (n,)
    np.testing.assert_array_equal(terrain.s_m, geometry.s_m)
    # The band holds the road (0.5 m under the path, tilted 5 %) and the verges.
    assert terrain.height_datum_m == pytest.approx(-0.5, abs=0.05)
    np.testing.assert_allclose(terrain.z_lo_m, -0.5 - 0.25, atol=0.02)
    np.testing.assert_allclose(terrain.z_hi_m, -0.5 + 0.25, atol=0.02)
    # Surface: asphalt on the first half of the lap, grass on the second.
    first = (geometry.s_m > 0.02 * lap) & (geometry.s_m < 0.48 * lap)
    second = (geometry.s_m > 0.52 * lap) & (geometry.s_m < 0.98 * lap)
    assert (terrain.surface[first] == ASPHALT).all()
    assert (terrain.surface[second] == GRASS).all()
    # Banking: only where the road is asphalt.
    np.testing.assert_allclose(terrain.banking_rad[first], np.arctan(0.05), atol=1e-4)
    assert np.isnan(terrain.banking_rad[second]).all()


def _reference(mesh, geometry, centre):
    """The same three things from the single-purpose functions."""
    _, z_lo, z_hi = smx.elevation_envelope(mesh, centre[:, :2], geometry.s_m, half_width_m=25.0)
    fractions = geom3d.surface_distribution_along(centre[:, :2], mesh, half_width_m=15.0)
    surface = np.where(fractions.sum(axis=1) > 0, fractions.argmax(axis=1), -1)
    return z_lo, z_hi, surface, smx.estimate_height_datum(mesh, centre)


def test_terrain_profile_agrees_with_the_single_purpose_functions(tmp_path):
    """It searches the mesh once instead of four times; the answers are the same."""
    lap = 2.0 * np.pi * 150.0
    _track, mesh, geometry, centre = _scene(
        tmp_path, road_colour=lambda s: GREY if s < 0.6 * lap else GREEN, cross_slope=0.08
    )
    terrain = geom3d.terrain_profile(centre, geometry.s_m, mesh)
    z_lo, z_hi, surface, datum = _reference(mesh, geometry, centre)
    np.testing.assert_array_equal(terrain.z_lo_m, z_lo)
    np.testing.assert_array_equal(terrain.z_hi_m, z_hi)
    np.testing.assert_array_equal(terrain.surface, surface)
    assert terrain.height_datum_m == pytest.approx(datum, abs=1e-12)
    # Handing over what the caller already has changes nothing.
    classes = geom3d.classify_surface(mesh)
    again = geom3d.terrain_profile(
        centre, geometry.s_m, mesh, classes, road=geom3d.RoadSurface(mesh, classes)
    )
    np.testing.assert_array_equal(again.banking_rad, terrain.banking_rad)
    np.testing.assert_array_equal(again.z_hi_m, terrain.z_hi_m)


def test_terrain_profile_far_from_the_mesh_has_no_terrain(tmp_path):
    _track, mesh, geometry, centre = _scene(tmp_path)
    elsewhere = centre + np.array([5000.0, 0.0, 0.0])
    terrain = geom3d.terrain_profile(elsewhere, geometry.s_m, mesh)
    assert not terrain.has_terrain
    assert (terrain.surface == -1).all()
    assert np.isnan(terrain.banking_rad).all()
    assert np.isnan(terrain.height_datum_m)


def test_terrain_profile_checks_its_arguments(tmp_path):
    _track, mesh, geometry, centre = _scene(tmp_path)
    with pytest.raises(ValueError):
        geom3d.terrain_profile(centre[:, :2], geometry.s_m, mesh)
    with pytest.raises(ValueError):
        geom3d.terrain_profile(centre, geometry.s_m[:-1], mesh)


# ---------------------------------------------------------------------------
# Sight lines round a closed lap
# ---------------------------------------------------------------------------


def test_flat_closed_lap_has_no_blind_crest_anywhere(tmp_path):
    _track, _mesh, geometry, _centre = _scene(tmp_path)
    assert geometry.closed
    sight = geom3d.apex_visibility_distance(
        geometry.s_m, geometry.z_m, closed=True, lap_length_m=geometry.lap_length_m
    )
    assert (sight >= 60.0).all()
    assert sight[-1] > 60.0  # the last station sees past the finish line


def test_crest_just_after_the_line_hides_the_road_from_the_end_of_the_lap(tmp_path):
    """The look-ahead of the last stations continues on the next lap."""

    def bump(angle: np.ndarray) -> np.ndarray:
        # A sharp 4 m crest 30 m after the finish line (node 40 of 180).
        along = (angle - 2.0 * np.pi * 40 / 180) * 150.0
        return 4.0 * np.exp(-(((along - 30.0) / 8.0) ** 2))

    track = make_track(tmp_path, "XX2", radius=150.0, n_nodes=180, finish_node=40, height=bump)
    geometry = load_track_geometry("XX2", path=track.table_path)
    assert geometry is not None and geometry.closed
    look = {"max_lookahead_m": 200.0}
    wrapped = geom3d.apex_visibility_distance(
        geometry.s_m, geometry.z_m, closed=True, lap_length_m=geometry.lap_length_m, **look
    )
    open_end = geom3d.apex_visibility_distance(geometry.s_m, geometry.z_m, **look)
    last = slice(-4, None)  # the 20 m before the line
    assert (wrapped[last] < 60.0).all(), "the crest after the line must be seen from before it"
    assert (open_end[last] >= 60.0).all(), "without the wrap the lap just ends there"
    # More than a look-ahead away from the crest the two agree.
    mid = slice(60, 120)
    np.testing.assert_allclose(wrapped[mid], open_end[mid])


# ---------------------------------------------------------------------------
# The official meshes, when they are on the machine
# ---------------------------------------------------------------------------


def _official(track: str):
    path = smx.find_smx_for_track(track, _SMX_PACK) if _SMX_PACK.is_dir() else None
    if path is None:
        pytest.skip(f"official SMX pack not unpacked in {_SMX_PACK}")
    geometry = cached_track_geometry(track)
    if geometry is None:
        pytest.skip(f"no bundled racing-line table for {track}")
    mesh = smx.parse_smx(path)
    return mesh, geometry, np.column_stack((geometry.xy, geometry.z_m))


@pytest.mark.filterwarnings("ignore:Polyfit may be poorly conditioned")
@pytest.mark.parametrize("track", ["BL1", "AS5", "FE4", "SO4", "WE1"])
def test_official_mesh_banking_is_sane_from_the_triangles(track):
    """Five road circuits: a few degrees of cross slope, nowhere a wall's worth."""
    mesh, _geometry, centre = _official(track)
    classes = geom3d.classify_surface(mesh)
    vertex_fit = np.abs(np.rad2deg(geom3d.compute_banking_profile(centre, mesh, classes)))
    banking = np.abs(np.rad2deg(geom3d.road_banking_profile(centre, mesh, classes)))
    assert np.nanmax(vertex_fit) > 40.0, "the vertex fit is thrown by walls on every official mesh"
    assert np.nanmax(banking) < 8.0
    assert np.isfinite(banking).mean() > 0.95
    assert np.isfinite(banking).sum() > np.isfinite(vertex_fit).sum()


@pytest.mark.parametrize("track", ["KY1", "KY3"])
def test_official_kyoto_oval_keeps_its_banking(track):
    mesh, _geometry, centre = _official(track)
    banking = np.abs(np.rad2deg(geom3d.road_banking_profile(centre, mesh)))
    assert np.isfinite(banking).mean() > 0.95
    assert 16.0 < np.nanmax(banking) < 18.5  # the banked turns of the oval
    if track == "KY1":
        assert 4.0 < np.nanmedian(banking) < 8.0


def test_official_blackwood_terrain_profile():
    mesh, geometry, centre = _official("BL1")
    terrain = geom3d.terrain_profile(centre, geometry.s_m, mesh)
    assert terrain.has_terrain
    assert np.isfinite(terrain.z_lo_m).all() and np.isfinite(terrain.z_hi_m).all()
    assert terrain.height_datum_m == pytest.approx(-0.5, abs=0.05)
    z_lo, z_hi, surface, datum = _reference(mesh, geometry, centre)
    np.testing.assert_array_equal(terrain.z_lo_m, z_lo)
    np.testing.assert_array_equal(terrain.z_hi_m, z_hi)
    np.testing.assert_array_equal(terrain.surface, surface)
    assert terrain.height_datum_m == pytest.approx(datum, abs=1e-12)
    assert (terrain.z_hi_m >= terrain.z_lo_m).all()
    # The road is under the path everywhere: the band brackets it.
    road = geometry.z_m + terrain.height_datum_m
    assert np.mean((terrain.z_lo_m <= road + 0.3) & (terrain.z_hi_m >= road - 0.3)) > 0.95
    assert (terrain.surface == ASPHALT).mean() > 0.8
    sight = geom3d.apex_visibility_distance(
        geometry.s_m, geometry.z_m, closed=geometry.closed, lap_length_m=geometry.lap_length_m
    )
    assert (sight < 60.0).sum() <= 5  # Blackwood has no more than a couple of blind crests


def test_official_meshes_defeat_the_vertex_barrier_scan():
    """Why the dock stopped drawing "narrow wall" markers (see geom3d).

    The road of Blackwood GP is 12 m wide; the scan finds a median of 1 m,
    and less than 4 m on one side or the other at every station, which is
    what the dock used to mark.
    """
    mesh, geometry, _centre = _official("BL1")
    classes = geom3d.classify_surface(mesh)
    tangents = geom3d._centreline_tangents(geometry.xy)
    left, right = geom3d.compute_barrier_offsets(geometry.xy, tangents, mesh, classes)
    assert np.median(left + right) < 2.0
    assert np.mean(np.minimum(left, right) < 4.0) > 0.95
