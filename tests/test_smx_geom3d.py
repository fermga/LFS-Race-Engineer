"""Tests for the SMX-derived 3D geometry features (geom3d module)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry.telemetry.track import geom3d, smx
from lfs_telemetry.telemetry.track.pth import TrackProfile
from lfs_telemetry.telemetry.track.smx import (
    SmxMesh,
    SmxObject,
    parse_smx,
)
from tests.real_files import SMX_PACK_DIR

# ---------------------------------------------------------------------------
# Helpers: synthetic meshes
# ---------------------------------------------------------------------------


def _make_synthetic_mesh(
    vertices: np.ndarray,
    colors: np.ndarray,
    *,
    cp_indices: np.ndarray | None = None,
    objects: list[SmxObject] | None = None,
) -> SmxMesh:
    """Build a minimal SmxMesh for unit tests."""
    if objects is None:
        objects = [
            SmxObject(
                index=0,
                centre=vertices.mean(axis=0),
                radius_m=1.0,
                vertex_start=0,
                vertex_end=vertices.shape[0],
                tri_start=0,
                tri_end=0,
            )
        ]
    return SmxMesh(
        name="synthetic",
        track_label="synthetic",
        smx_version=0,
        game_version=0,
        game_revision=0,
        resolution=0,
        ground_rgb=(0, 0, 0),
        vertices=vertices,
        colors=colors,
        triangles=np.empty((0, 3), dtype=np.uint32),
        objects=objects,
        cp_object_indices=(np.empty(0, dtype=np.int64) if cp_indices is None else cp_indices),
    )


def _plane_strip(
    *,
    n_s: int = 40,
    n_t: int = 11,
    s_max: float = 100.0,
    half_width: float = 6.0,
    z_func=None,
    color=(80, 80, 80, 255),
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a flat XY rectangular strip aligned with +X.

    ``color`` is R, G, B, A (mid grey = asphalt by default).
    Returns (vertices, colors, centreline_xyz).
    """
    s = np.linspace(0, s_max, n_s)
    t = np.linspace(-half_width, half_width, n_t)
    ss, tt = np.meshgrid(s, t, indexing="ij")
    zz = np.zeros_like(ss) if z_func is None else np.vectorize(z_func)(ss, tt)
    verts = np.column_stack([ss.ravel(), tt.ravel(), zz.ravel()])
    cols = np.tile(np.array(color, dtype=np.uint8), (verts.shape[0], 1))
    centre = np.column_stack([s, np.zeros_like(s), np.zeros_like(s)])
    return verts, cols, centre


# ---------------------------------------------------------------------------
# classify_surface
# ---------------------------------------------------------------------------


def test_classify_surface_palette():
    """One palette on the real R, G, B channels (colours are R, G, B, A).

    The muted rows are colours measured on the official meshes: asphalt
    inside the PTH corridor and the olive of the verges next to it.
    """
    cases = [
        ((80, 80, 80), "asphalt"),  # mid grey
        ((30, 30, 30), "asphalt"),  # dark grey
        ((109, 112, 112), "asphalt"),  # Westhill, inside the corridor
        ((124, 123, 118), "asphalt"),  # Aston, inside the corridor
        ((220, 40, 40), "kerb"),  # bright red
        ((170, 90, 80), "kerb"),  # muted red kerb
        ((230, 230, 230), "kerb"),  # near-white paint
        ((60, 160, 60), "grass"),  # saturated green
        ((112, 121, 96), "grass"),  # Westhill verge: olive, blue lowest
        ((110, 113, 90), "grass"),  # Kyoto verge
        ((200, 170, 90), "runoff"),  # sand
        ((0, 0, 200), "other"),  # blue
        ((90, 100, 130), "other"),  # blue-ish grey: not a track surface
    ]
    colors = np.array([[*rgb, 255] for rgb, _ in cases], dtype=np.uint8)
    mesh = _make_synthetic_mesh(np.zeros((colors.shape[0], 3)), colors)
    out = geom3d.classify_surface(mesh)
    got = [geom3d.SURFACE_CLASSES[i] for i in out]
    assert got == [name for _, name in cases]


def test_classify_surface_ignores_the_opacity_byte():
    """The class depends on R, G, B only, whatever the fourth byte holds."""
    rgb = np.array([[80, 80, 80], [112, 121, 96], [220, 40, 40], [200, 170, 90]], dtype=np.uint8)
    classes = []
    for alpha in (255, 0, 17):
        colors = np.column_stack([rgb, np.full(len(rgb), alpha, dtype=np.uint8)])
        mesh = _make_synthetic_mesh(np.zeros((len(rgb), 3)), colors)
        classes.append(geom3d.classify_surface(mesh).tolist())
    assert classes[0] == classes[1] == classes[2]
    si = geom3d.SURFACE_INDEX
    assert classes[0] == [si["asphalt"], si["grass"], si["kerb"], si["runoff"]]


# ---------------------------------------------------------------------------
# Banking — synthetic
# ---------------------------------------------------------------------------


def test_banking_flat_synthetic():
    verts, cols, centre = _plane_strip()
    mesh = _make_synthetic_mesh(verts, cols)
    out = geom3d.compute_banking_profile(
        centre,
        mesh,
        half_width_m=8.0,
        slice_thickness_m=4.0,
    )
    # Interior stations should give ~0 banking.
    interior = out[5:-5]
    finite = interior[np.isfinite(interior)]
    assert finite.size > 0
    assert np.max(np.abs(finite)) < np.deg2rad(0.5)


def test_banking_tilted_synthetic():
    angle = np.deg2rad(5.0)
    # In LFS coords, with tangent +X the right-hand normal is (0, -1),
    # so a vertex at world-Y = +Y lies at lateral t = -Y (LFS-LEFT).
    # To express "peraltado hacia LFS-right (+t) by `angle`" we must
    # raise Z toward -Y in world frame.
    verts, cols, centre = _plane_strip(
        z_func=lambda s, t: -t * np.tan(angle),
    )
    mesh = _make_synthetic_mesh(verts, cols)
    out = geom3d.compute_banking_profile(
        centre,
        mesh,
        half_width_m=8.0,
        slice_thickness_m=4.0,
    )
    interior = out[5:-5]
    finite = interior[np.isfinite(interior)]
    assert finite.size > 0
    assert np.allclose(finite, angle, atol=np.deg2rad(0.5))


# ---------------------------------------------------------------------------
# surface_distribution_along
# ---------------------------------------------------------------------------


def test_surface_distribution_rows_sum_to_one():
    verts, cols, centre = _plane_strip()
    mesh = _make_synthetic_mesh(verts, cols)
    frac = geom3d.surface_distribution_along(
        centre[:, :2],
        mesh,
        half_width_m=10.0,
    )
    totals = frac.sum(axis=1)
    touched = totals > 0
    assert touched.any()
    assert np.allclose(totals[touched], 1.0, atol=1e-9)


def test_kerb_mask_side_selection():
    # Asphalt strip + a kerb row only on the LFS-right flank.
    # With tangent +X, LFS-right = world Y < 0.
    verts_a, cols_a, centre = _plane_strip()
    n_s = 40
    s = np.linspace(0, 100, n_s)
    kerb_verts = np.column_stack([s, np.full_like(s, -5.0), np.zeros_like(s)])
    kerb_cols = np.tile(np.array([220, 40, 40, 255], dtype=np.uint8), (n_s, 1))
    verts = np.vstack([verts_a, kerb_verts])
    cols = np.vstack([cols_a, kerb_cols])
    mesh = _make_synthetic_mesh(verts, cols)
    right = geom3d.kerb_mask_along(
        centre[:, :2],
        mesh,
        side=+1,
        half_width_m=10.0,
        min_kerb_vertices=1,
    )
    left = geom3d.kerb_mask_along(
        centre[:, :2],
        mesh,
        side=-1,
        half_width_m=10.0,
        min_kerb_vertices=1,
    )
    assert right.any()
    assert not left.any()


# ---------------------------------------------------------------------------
# Checkpoint geometry
# ---------------------------------------------------------------------------


def test_extract_checkpoint_geometry_synthetic_rect():
    # Build a rectangular CP object spanning t∈[-4,4] at s=10.
    pts = np.array(
        [
            [10.0, -4.0, 0.0],
            [10.0, 4.0, 0.0],
            [10.2, -4.0, 0.0],
            [10.2, 4.0, 0.0],
        ]
    )
    cols = np.tile(np.array([0, 0, 200, 255], dtype=np.uint8), (4, 1))
    obj = SmxObject(
        index=0,
        centre=pts.mean(axis=0),
        radius_m=4.0,
        vertex_start=0,
        vertex_end=4,
        tri_start=0,
        tri_end=0,
    )
    mesh = _make_synthetic_mesh(
        pts,
        cols,
        cp_indices=np.array([0], dtype=np.int64),
        objects=[obj],
    )
    cps = geom3d.extract_checkpoint_geometry(mesh)
    assert len(cps) == 1
    cp = cps[0]
    assert cp.polygon_xy.shape[0] >= 3
    # principal axis should be ~ ±Y (the long side)
    assert abs(cp.normal_xy[1]) > 0.9
    assert cp.half_width_m == pytest.approx(4.0, abs=0.1)


# ---------------------------------------------------------------------------
# Corridor heightmap
# ---------------------------------------------------------------------------


def test_corridor_heightmap_shape_and_roundtrip(tmp_path: Path):
    verts, cols, centre = _plane_strip()
    s = np.arange(centre.shape[0]) * (100.0 / (centre.shape[0] - 1))
    mesh = _make_synthetic_mesh(verts, cols)
    hm = geom3d.corridor_heightmap(
        centre,
        s,
        mesh,
        n_t=11,
        half_width_m=5.0,
        slice_thickness_m=4.0,
    )
    assert hm.z.shape == (centre.shape[0], 11)
    finite = np.isfinite(hm.z)
    assert finite.sum() > hm.z.size * 0.5
    # Z is ~0 everywhere on a flat plane.
    assert np.nanmax(np.abs(hm.z)) < 1e-6
    out = hm.save_npz(tmp_path / "hm.npz")
    hm2 = geom3d.CorridorHeightmap.load_npz(out)
    assert np.array_equal(hm2.s, hm.s)
    assert np.array_equal(hm2.t, hm.t)
    assert np.allclose(
        np.nan_to_num(hm2.z),
        np.nan_to_num(hm.z),
    )
    assert hm2.half_width_m == hm.half_width_m


# ---------------------------------------------------------------------------
# Apex visibility (synthetic crest)
# ---------------------------------------------------------------------------


def test_apex_visibility_distance_basic():
    s = np.linspace(0, 400, 201)
    # A flat road: visibility should equal the lookahead cap on interior
    # nodes well within the array.
    vis_flat = geom3d.apex_visibility_distance(
        s,
        np.zeros_like(s),
        max_lookahead_m=150.0,
    )
    assert vis_flat[50] == pytest.approx(150.0, abs=4.0)
    # A sharp crest at s=100 hiding a descending back side: the
    # approach should be visibility-limited (cannot see past the crest)
    # while the very top of the crest itself sees the whole back side.
    z_hill = np.where(s <= 100.0, 0.05 * s, 5.0 - 0.05 * (s - 100.0))
    vis_h = geom3d.apex_visibility_distance(
        s,
        z_hill,
        eye_height_m=1.0,
        look_height_m=0.5,
        max_lookahead_m=300.0,
    )
    # Before the crest (approach), driver cannot see the descending side.
    assert vis_h[30] < 150.0
    # At/after the crest the road opens up.
    assert vis_h[60] > vis_h[30]
    assert vis_h.min() >= 0.0
    assert vis_h.max() <= 300.0


# ---------------------------------------------------------------------------
# enrich_profile_with_smx (end-to-end synthetic)
# ---------------------------------------------------------------------------


def test_enrich_profile_with_smx_synthetic():
    verts, cols, centre = _plane_strip(
        z_func=lambda s, t: t * np.tan(np.deg2rad(3.0)),
    )
    mesh = _make_synthetic_mesh(verts, cols)
    n = centre.shape[0]
    s = np.linspace(0, 100, n)
    profile = TrackProfile(
        name="syn",
        s=s,
        pos=centre,
        direction=np.tile([1.0, 0.0, 0.0], (n, 1)),
        slope_pct=np.zeros(n),
        curvature_1_per_m=np.zeros(n),
        radius_m=np.full(n, 1e6),
        heading_rad=np.zeros(n),
        drive_left_m=np.full(n, -6.0),
        drive_right_m=np.full(n, 6.0),
        limit_left_m=np.full(n, -10.0),
        limit_right_m=np.full(n, 10.0),
    )
    enriched = geom3d.enrich_profile_with_smx(
        profile,
        mesh,
        half_width_m=8.0,
    )
    assert enriched.banking_rad is not None
    assert enriched.banking_rad.shape == (n,)
    assert enriched.surface_fractions is not None
    assert enriched.surface_fractions.shape == (n, len(geom3d.SURFACE_CLASSES))
    assert enriched.surface_classes == geom3d.SURFACE_CLASSES
    assert enriched.apex_visibility_m is not None
    assert enriched.apex_visibility_m.shape == (n,)
    # Original profile is unchanged.
    assert profile.banking_rad is None


# ---------------------------------------------------------------------------
# Optional height gate (bridges over the track)
# ---------------------------------------------------------------------------


def _strip_with_bridge(datum: float = -0.5):
    """Flat road at z = 0 with a bridge 7 m above it between s = 40 and 60.

    The centreline runs ``-datum`` metres above the road, like a PTH line
    over an official mesh.
    """
    verts, cols, centre = _plane_strip(n_s=101, n_t=13)
    bridge, bridge_cols, _ = _plane_strip(n_s=101, n_t=13, z_func=lambda s, t: 7.0 + 0.4 * t)
    on_bridge = (bridge[:, 0] >= 40.0) & (bridge[:, 0] <= 60.0)
    mesh = _make_synthetic_mesh(
        np.vstack([verts, bridge[on_bridge]]), np.vstack([cols, bridge_cols[on_bridge]])
    )
    centre = centre.copy()
    centre[:, 2] = -datum
    return mesh, centre


def test_height_datum_is_the_offset_between_line_and_mesh():
    mesh, centre = _strip_with_bridge(datum=-2.5)
    assert smx.estimate_height_datum(mesh, centre) == pytest.approx(-2.5)
    # Without heights there is nothing to compare.
    assert np.isnan(smx.estimate_height_datum(mesh, centre[:, :2]))
    far = centre + np.array([0.0, 500.0, 0.0])
    assert np.isnan(smx.estimate_height_datum(mesh, far))


def test_banking_gate_keeps_a_bridge_out_of_the_fit():
    mesh, centre = _strip_with_bridge()
    under = (centre[:, 0] >= 42.0) & (centre[:, 0] <= 58.0)
    plain = geom3d.compute_banking_profile(centre, mesh, half_width_m=8.0, slice_thickness_m=2.0)
    gated = geom3d.compute_banking_profile(
        centre, mesh, half_width_m=8.0, slice_thickness_m=2.0, z_gate_m=3.0
    )
    # The road is flat everywhere. Without the gate the bridge's vertices
    # are fitted together with the road's and tilt the result.
    assert np.abs(plain[under]).min() > np.deg2rad(5.0)
    assert np.nanmax(np.abs(gated[5:-5])) < np.deg2rad(0.5)
    # Away from the bridge the gate changes nothing.
    clear = (centre[:, 0] < 37.0) | (centre[:, 0] > 63.0)
    np.testing.assert_allclose(gated[clear][5:-5], plain[clear][5:-5], atol=1e-12)


def test_envelope_gate_keeps_a_bridge_out_of_the_band():
    mesh, centre = _strip_with_bridge()
    s = centre[:, 0].copy()
    under = (s >= 42.0) & (s <= 58.0)
    _, _, hi_plain = smx.elevation_envelope(mesh, centre[:, :2], s, half_width_m=8.0)
    _, lo, hi = smx.elevation_envelope(
        mesh, centre[:, :2], s, half_width_m=8.0, centreline_z=centre[:, 2], z_gate_m=3.0
    )
    assert hi_plain[under].min() > 4.0  # the bridge is in the band
    assert np.nanmax(hi) == pytest.approx(0.0, abs=1e-9)  # only the road is
    assert np.nanmin(lo) == pytest.approx(0.0, abs=1e-9)
    # Stations without a height are left ungated, not emptied.
    z_partial = centre[:, 2].copy()
    z_partial[under] = np.nan
    _, _, hi_partial = smx.elevation_envelope(
        mesh, centre[:, :2], s, half_width_m=8.0, centreline_z=z_partial, z_gate_m=3.0
    )
    assert hi_partial[under].min() > 4.0


def test_heightmap_gate_keeps_a_bridge_out():
    mesh, centre = _strip_with_bridge()
    s = centre[:, 0].copy()
    plain = geom3d.corridor_heightmap(centre, s, mesh, n_t=9, half_width_m=5.0)
    gated = geom3d.corridor_heightmap(centre, s, mesh, n_t=9, half_width_m=5.0, z_gate_m=3.0)
    assert np.nanmax(plain.z) > 4.0
    assert np.nanmax(np.abs(gated.z)) < 1e-9


# ---------------------------------------------------------------------------
# Parametrised over the 7 shipped SMX files
# ---------------------------------------------------------------------------

_SMX_FILES = sorted(SMX_PACK_DIR.glob("*.smx")) if SMX_PACK_DIR.exists() else []
# Precomputed ids: when ``_SMX_FILES`` is empty, pytest's parametrize
# inserts a NotSet sentinel into the param list and would call the
# lambda-form ``ids`` on it, breaking collection. A precomputed list
# (empty here) avoids that path entirely.
_SMX_IDS = [p.stem for p in _SMX_FILES]


@pytest.mark.skipif(not _SMX_FILES, reason="no bundled SMX files")
@pytest.mark.parametrize("smx_path", _SMX_FILES, ids=_SMX_IDS)
def test_classify_and_checkpoints_on_real_smx(smx_path: Path):
    mesh = parse_smx(smx_path)
    classes = geom3d.classify_surface(mesh)
    assert classes.shape == (mesh.num_vertices,)
    # Every real track should contain at least some asphalt vertices.
    asphalt_count = int((classes == geom3d.SURFACE_INDEX["asphalt"]).sum())
    assert asphalt_count > 0, f"no asphalt detected in {smx_path.name}"
    # Each track should have at least one checkpoint object.
    cps = geom3d.extract_checkpoint_geometry(mesh)
    if mesh.cp_object_indices.size > 0:
        assert len(cps) >= 1
        bmin, bmax = mesh.bounds_xyz()
        for cp in cps:
            assert np.all(cp.centre >= bmin - 1.0)
            assert np.all(cp.centre <= bmax + 1.0)


@pytest.mark.skipif(not _SMX_FILES, reason="no bundled SMX files")
@pytest.mark.parametrize("smx_path", _SMX_FILES, ids=_SMX_IDS)
def test_banking_on_real_smx_reasonable(smx_path: Path):
    mesh = parse_smx(smx_path)
    # Build a coarse centreline by sampling 200 points along the mesh
    # bounding box X axis at mid-Y.
    bmin, bmax = mesh.bounds_xyz()
    centre = np.column_stack(
        [
            np.linspace(bmin[0], bmax[0], 80),
            np.full(80, 0.5 * (bmin[1] + bmax[1])),
            np.full(80, 0.5 * (bmin[2] + bmax[2])),
        ]
    )
    banking = geom3d.compute_banking_profile(
        centre,
        mesh,
        half_width_m=15.0,
        slice_thickness_m=4.0,
    )
    # Note: this centreline is a straight diagonal across the bounding
    # box, not the actual racing line, so the slices may catch off-track
    # ramps. We only require that the function runs end-to-end and that
    # at least some stations produce a finite (non-NaN) banking value.
    finite = banking[np.isfinite(banking)]
    assert finite.size > 0, f"no banking samples on {smx_path.name}"
