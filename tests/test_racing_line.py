"""Tests for racing-line and target-speed estimation."""

from __future__ import annotations

import numpy as np
import pytest

from lfs_telemetry.telemetry.track.pth import compute_profile, parse_pth
from lfs_telemetry.telemetry.track.racing_line import (
    compute_edges,
    compute_geometric_line,
    compute_target_speed,
    corridor_bounds,
)
from lfs_telemetry.telemetry.track.segments import segment_track
from tests.real_files import LFS_PTH_DIR

SMX = LFS_PTH_DIR
pytestmark = pytest.mark.skipif(
    not SMX.exists(),
    reason="Optional PTH data folder unavailable",
)


def _bl1():
    return compute_profile(parse_pth(SMX / "BL1.pth"))


def _lateral(prof, xy):
    """Signed distance of ``xy`` from each node, positive to the right of travel."""
    d = prof.direction[:, :2]
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    right = np.column_stack([d[:, 1], -d[:, 0]])
    return ((xy - prof.pos[:, :2]) * right).sum(axis=1)


def test_edges_match_width_and_side():
    prof = _bl1()
    left, right = compute_edges(prof)
    # Edge-to-edge distance ≈ width at every node.
    sep = np.linalg.norm(left - right, axis=1)
    np.testing.assert_allclose(sep, prof.width, atol=1e-6)
    # And each edge is on its own side: the left limit (≤ 0) on the left.
    np.testing.assert_allclose(_lateral(prof, left), prof.drive_left_m, atol=1e-5)
    np.testing.assert_allclose(_lateral(prof, right), prof.drive_right_m, atol=1e-5)
    # Raw node 0 is on the approach to the right-hand first corner, where
    # the AI line runs along the left of a 16 m wide road.
    row = int(prof.rows_of_nodes([0])[0])
    assert prof.drive_left_m[row] == pytest.approx(-2.10, abs=0.05)
    assert prof.drive_right_m[row] == pytest.approx(14.10, abs=0.05)


def test_target_speed_bounded_and_positive():
    prof = _bl1()
    v = compute_target_speed(prof, mu_lat=1.4, mu_long=1.2, v_cap_ms=80.0)
    assert v.shape == prof.s.shape
    assert (v > 0).all()
    assert (v <= 80.0).all()
    # Sanity: BL1 has long straights, top speed should reach the cap or close.
    assert v.max() > 60.0


def test_geometric_line_stays_within_the_drivable_corridor():
    """Per side, not within half the width of the PTH line.

    The PTH line is the AI's line, not the middle of the road, so the old
    symmetric bound let the line out on the narrow side (BL1: 13 % of the
    nodes of the committed file).
    """
    prof = _bl1()
    segs = segment_track(prof)
    line = compute_geometric_line(prof, segs, edge_margin_m=0.4)
    lo, hi = corridor_bounds(prof, 0.4)
    assert (line.offset_m >= lo - 1e-9).all()
    assert (line.offset_m <= hi + 1e-9).all()
    assert (line.offset_m >= prof.drive_left_m - 1e-9).all()
    assert (line.offset_m <= prof.drive_right_m + 1e-9).all()
    np.testing.assert_allclose(_lateral(prof, line.line_xy), line.offset_m, atol=1e-5)


def test_apexes_sit_on_the_inside_limit():
    """Left turn: the apex is on the left limit of the corridor; right turn, the right."""
    prof = _bl1()
    segs = segment_track(prof)
    line = compute_geometric_line(prof, segs, edge_margin_m=0.4, smooth_nodes=0.0)
    lo, hi = corridor_bounds(prof, 0.4)
    checked = 0
    # Use raw (un-smoothed) offsets so the pinned apex is exact.
    for seg in segs:
        if seg.kind == "straight" or seg.node_end - seg.node_start < 2:
            continue
        mid = (seg.node_start + seg.node_end) // 2
        inside = lo if seg.kind == "left" else hi
        assert line.offset_m[mid] == pytest.approx(inside[mid]), f"{seg.kind} apex {seg.index}"
        checked += 1
    assert checked >= 4


def test_aero_curve_increases_corner_speed():
    """Positive ``mu_lat_aero_k`` must raise (or equal) cornering speeds vs k=0."""
    prof = _bl1()
    v_flat = compute_target_speed(prof, mu_lat=1.4, mu_long=1.2, v_cap_ms=100.0, mu_lat_aero_k=0.0)
    v_aero = compute_target_speed(prof, mu_lat=1.4, mu_long=1.2, v_cap_ms=100.0, mu_lat_aero_k=2e-4)
    # Aero never makes you slower; must beat or match the flat curve.
    assert (v_aero >= v_flat - 1e-6).all()
    # And on at least some nodes it should be strictly higher.
    assert (v_aero > v_flat + 0.1).any()


def test_target_speed_is_consistent_across_every_finish_line():
    """On every closed layout the last node and row 0 obey the grip limits.

    The loop test used to be "first-to-last gap under 5 m", false for all
    real circuits (the gap is one node spacing), so the sweeps stopped at
    the array ends: 15 circuits jumped by more than 20 km/h at the line
    (WE4R: 93 km/h on the last node, 190 km/h on the first).
    """
    from lfs_telemetry.telemetry.constants import GRAVITY
    from lfs_telemetry.telemetry.track.pth import list_path_files

    two_a = 2.0 * 1.2 * GRAVITY
    checked = 0
    for pth_file in list_path_files(SMX):
        prof = compute_profile(parse_pth(pth_file))
        if not prof.closed:
            continue
        v = compute_target_speed(prof, mu_lat=1.4, mu_long=1.2, v_cap_ms=80.0)
        closing = prof.lap_length_m - float(prof.s[-1])
        assert abs(v[0] ** 2 - v[-1] ** 2) <= two_a * closing + 1e-6, pth_file.stem
        assert abs(v[0] - v[-1]) * 3.6 < 20.0, pth_file.stem
        checked += 1
    assert checked >= 80
