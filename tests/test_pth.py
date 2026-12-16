"""Tests for the PTH parser."""

from __future__ import annotations

import struct

import numpy as np
import pytest

from lfs_telemetry.telemetry.track.pth import (
    DEFAULT_SMX_DIR,
    HEADER_BYTES,
    NODE_BYTES,
    PTH_MAGIC,
    compute_profile,
    list_path_files,
    parse_pth,
)

SMX_DIR = DEFAULT_SMX_DIR


pytestmark = pytest.mark.skipif(
    not SMX_DIR.exists(),
    reason="LFS install not available at C:/LFS — PTH tests skipped.",
)


def test_magic_and_layout_bl1():
    p = parse_pth(SMX_DIR / "BL1.pth")
    assert p.name == "BL1"
    assert p.num_nodes == 548
    assert p.raw_header[:6] == PTH_MAGIC


def test_finish_line_node_parsed():
    # Empirically verified across BL1/AS3/KY1/SO1/FE1/WE1/RO1: the int32
    # at byte offset 24 of the PTH header is the finish-line node index
    # (and the next three int32s are split lines, with -1 = absent).
    # Autocross paths (AU1) carry -1 at every checkpoint slot.
    p = parse_pth(SMX_DIR / "BL1.pth")
    assert p.finish_line_node == 364
    assert p.split_nodes == (94, 254)
    p = parse_pth(SMX_DIR / "AS3.pth")
    assert p.finish_line_node == 535
    if (SMX_DIR / "AU1.pth").exists():
        p = parse_pth(SMX_DIR / "AU1.pth")
        assert p.finish_line_node is None
        assert p.split_nodes == ()


def test_profile_starts_at_finish_line():
    """``compute_profile`` rolls the centerline so ``s = 0`` is the
    LFS start/finish line. The first sample should therefore land near
    the raw PTH node ``finish_line_node`` instead of node 0.
    """
    p = parse_pth(SMX_DIR / "BL1.pth")
    prof = compute_profile(p)
    # First profile point must coincide with the raw finish-line node,
    # not the raw node 0.
    raw_finish_xy = p.nodes[p.finish_line_node].pos[:2]
    raw_zero_xy = p.nodes[0].pos[:2]
    d_finish = float(np.linalg.norm(prof.pos[0, :2] - raw_finish_xy))
    d_zero = float(np.linalg.norm(prof.pos[0, :2] - raw_zero_xy))
    assert d_finish < 1.0, f"profile[0] not at finish (d={d_finish:.2f}m)"
    assert d_zero > 50.0, f"profile[0] still at PTH node 0 (d={d_zero:.2f}m)"


def test_all_pth_files_parse():
    files = list_path_files(SMX_DIR)
    assert len(files) >= 80, f"only {len(files)} PTH files found"
    for f in files:
        p = parse_pth(f)
        # File size should equal header + N * node_size
        size = f.stat().st_size
        assert size == HEADER_BYTES + p.num_nodes * NODE_BYTES, f"{f.name}: layout mismatch"
        assert p.num_main_nodes + p.num_pit0_nodes + p.num_pit1_nodes == p.num_nodes
        assert (p.version, p.revision) == (0, 252), f.name


def test_every_real_path_profiles_exactly_its_main_nodes():
    """The profile has one row per main-path node, whatever the pit lane does.

    Six reversed layouts (BL3R, FE2R, FE3R, FE5R, FE6R, WE2R) start their
    pit path less than 50 m from the last main node; the old distance
    heuristic kept those pit nodes in the profile and did not roll the
    lap to the finish line.
    """
    files = list_path_files(SMX_DIR)
    assert len(files) >= 80
    for f in files:
        p = parse_pth(f)
        # The counts read straight from the header, independently of the parser.
        main, pit0, pit1 = struct.unpack_from("<HHH", f.read_bytes(), 16)
        assert (p.num_main_nodes, p.num_pit0_nodes, p.num_pit1_nodes) == (main, pit0, pit1)
        prof = compute_profile(p)
        expected = main if main >= 2 else 0
        assert prof.s.size == expected, f"{f.name}: {prof.s.size} rows for {main} main nodes"
        if expected == 0:
            continue
        assert sorted(prof.node_index.tolist()) == list(range(main)), f.name
        assert prof.closed == p.is_loop, f.name
        if prof.closed:
            assert p.finish_line_node is not None, f.name
            assert prof.node_index[0] == p.finish_line_node, f.name
            # The closing segment is one ordinary node spacing.
            closing = prof.lap_length_m - float(prof.s[-1])
            assert 0.5 < closing < 3.0 * float(np.median(np.diff(prof.s))), f.name
        else:
            assert prof.lap_length_m == pytest.approx(float(prof.s[-1])), f.name


@pytest.mark.parametrize(
    ("layout", "main_nodes"),
    [("BL3R", 423), ("FE2R", 436), ("FE3R", 591), ("FE5R", 477), ("FE6R", 215), ("WE2R", 614)],
)
def test_reversed_layouts_with_a_close_pit_lane(layout, main_nodes):
    pth_file = SMX_DIR / f"{layout}.pth"
    if not pth_file.exists():
        pytest.skip(f"{layout}.pth not present")
    p = parse_pth(pth_file)
    prof = compute_profile(p)
    assert prof.s.size == main_nodes
    assert prof.node_index[0] == p.finish_line_node
    # Same lap as the forward layout, driven the other way: same length.
    forward = compute_profile(parse_pth(SMX_DIR / f"{layout[:-1]}.pth"))
    assert prof.lap_length_m == pytest.approx(forward.lap_length_m, rel=2e-3)


def test_directions_are_unit():
    p = parse_pth(SMX_DIR / "BL1.pth")
    norms = np.linalg.norm(p.direction, axis=1)
    # Allow a small slack in case some nodes are zeroed.
    valid = norms > 0.5
    assert valid.sum() > 0
    np.testing.assert_allclose(norms[valid], 1.0, atol=1e-3)


def test_profile_bl1_reasonable():
    p = parse_pth(SMX_DIR / "BL1.pth")
    prof = compute_profile(p)
    # Blackwood GP (BL1): 402 main nodes, a lap of about 3.3 km.
    assert prof.s.size == 402
    assert prof.closed
    assert 3250.0 < prof.total_length_m < 3350.0, (
        f"BL1 length {prof.total_length_m:.0f}m out of range"
    )
    # The lap length includes the closing segment back to the finish node.
    assert prof.lap_length_m - float(prof.s[-1]) == pytest.approx(
        float(np.linalg.norm(prof.pos[0] - prof.pos[-1]))
    )
    zmin, zmax = prof.elevation_range_m
    assert (zmax - zmin) > 1.0, "BL1 should have elevation change"
    # Should have at least one tight corner (R < 60 m).
    assert prof.radius_m.min() < 60.0
    # End-to-start chord should be short — the path is a closed loop.
    closing = np.linalg.norm(prof.pos[-1] - prof.pos[0])
    assert closing < 30.0, f"BL1 not closed (chord={closing:.1f}m)"


def test_profile_handles_empty():
    # SO7.pth ships with zero nodes.
    so7 = SMX_DIR / "SO7.pth"
    if not so7.exists():
        pytest.skip("SO7.pth not present")
    p = parse_pth(so7)
    prof = compute_profile(p)
    assert prof.total_length_m == 0.0


def test_asymmetric_edges_have_consistent_signs():
    """PTH stores per-node L/R drive/limit offsets with strict sign convention.

    Verified empirically across AS1/AS2/BL1/KY1/KY3/WE1: the 4 trailing
    f32s per node are always ``(limit_left ≤ 0, limit_right ≥ 0,
    drive_left ≤ 0, drive_right ≥ 0)``. Drive edges must lie inside the
    outer limits, and ``width = drive_right - drive_left`` must be
    strictly positive.
    """
    p = parse_pth(SMX_DIR / "BL1.pth")
    prof = compute_profile(p)
    # Non-empty profile after pit-lane teleport cut.
    assert prof.drive_left_m.size > 0
    # Sign convention.
    assert (prof.drive_left_m <= 1e-6).all(), "drive_left must be ≤ 0"
    assert (prof.drive_right_m >= -1e-6).all(), "drive_right must be ≥ 0"
    assert (prof.limit_left_m <= 1e-6).all(), "limit_left must be ≤ 0"
    assert (prof.limit_right_m >= -1e-6).all(), "limit_right must be ≥ 0"
    # Drive edges inside outer limits.
    assert (prof.limit_left_m <= prof.drive_left_m + 1e-6).all()
    assert (prof.limit_right_m >= prof.drive_right_m - 1e-6).all()
    # Total drivable width is positive and matches the property.
    assert (prof.width > 0.0).all()
    np.testing.assert_allclose(
        prof.width,
        prof.drive_right_m - prof.drive_left_m,
        atol=1e-9,
    )
    # Reasonable magnitudes for an asphalt circuit (≤ 60 m total).
    assert prof.width.max() < 60.0
    assert prof.width.mean() > 5.0
