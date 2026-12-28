"""The surfaces of an SMX mesh and the sight lines of a track (geom3d module)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry.telemetry.track import geom3d
from lfs_telemetry.telemetry.track.smx import SmxMesh, parse_smx
from tests.real_files import SMX_PACK_DIR


def _coloured_vertices(colors: np.ndarray) -> SmxMesh:
    """A mesh of loose vertices, one of each colour."""
    return SmxMesh(
        name="synthetic",
        track_label="synthetic",
        smx_version=0,
        game_version=0,
        game_revision=0,
        resolution=0,
        ground_rgb=(0, 0, 0),
        vertices=np.zeros((colors.shape[0], 3)),
        colors=colors,
        triangles=np.empty((0, 3), dtype=np.uint32),
    )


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
    mesh = _coloured_vertices(colors)
    out = geom3d.classify_surface(mesh)
    got = [geom3d.SURFACE_CLASSES[i] for i in out]
    assert got == [name for _, name in cases]


def test_classify_surface_ignores_the_opacity_byte():
    """The class depends on R, G, B only, whatever the fourth byte holds."""
    rgb = np.array([[80, 80, 80], [112, 121, 96], [220, 40, 40], [200, 170, 90]], dtype=np.uint8)
    classes = []
    for alpha in (255, 0, 17):
        colors = np.column_stack([rgb, np.full(len(rgb), alpha, dtype=np.uint8)])
        mesh = _coloured_vertices(colors)
        classes.append(geom3d.classify_surface(mesh).tolist())
    assert classes[0] == classes[1] == classes[2]
    si = geom3d.SURFACE_INDEX
    assert classes[0] == [si["asphalt"], si["grass"], si["kerb"], si["runoff"]]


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
# The seven meshes of the official pack
# ---------------------------------------------------------------------------

_SMX_FILES = sorted(SMX_PACK_DIR.glob("*.smx")) if SMX_PACK_DIR.exists() else []
# Precomputed ids: when ``_SMX_FILES`` is empty, pytest's parametrize
# inserts a NotSet sentinel into the param list and would call the
# lambda-form ``ids`` on it, breaking collection. A precomputed list
# (empty here) avoids that path entirely.
_SMX_IDS = [p.stem for p in _SMX_FILES]


@pytest.mark.skipif(not _SMX_FILES, reason="no bundled SMX files")
@pytest.mark.parametrize("smx_path", _SMX_FILES, ids=_SMX_IDS)
def test_a_real_mesh_has_asphalt(smx_path: Path):
    mesh = parse_smx(smx_path)
    classes = geom3d.classify_surface(mesh)
    assert classes.shape == (mesh.num_vertices,)
    # Every real track should contain at least some asphalt vertices.
    asphalt_count = int((classes == geom3d.SURFACE_INDEX["asphalt"]).sum())
    assert asphalt_count > 0, f"no asphalt detected in {smx_path.name}"
