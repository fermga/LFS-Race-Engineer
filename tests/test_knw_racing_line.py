"""Tests for ``compute_knw_line`` (the AI line read from a ``.knw`` file).

The synthetic tests build their own PTH and KNW bytes. They pin the
reading of the format worked out from the real files: segment node ids
are raw PTH node ids, the lateral offset is positive to the right, and it
is the target at the segment's end node. (The first version of this file
asserted the opposite sign and a midpoint anchor on profile rows.)
"""

from __future__ import annotations

import numpy as np
import pytest

from lfs_telemetry.telemetry.track.knw import (
    list_knw_files,
    load_all_for_layout,
    load_for,
    parse_knw,
    parse_knw_bytes,
)
from lfs_telemetry.telemetry.track.pth import (
    TrackProfile,
    compute_profile,
    parse_pth,
    parse_pth_bytes,
)
from lfs_telemetry.telemetry.track.racing_line import (
    RacingLine,
    compute_knw_line,
)
from tests.real_files import LFS_KNW_DIR, LFS_PTH_DIR
from tests.track_builders import build_knw, build_pth, circle_xyz, straight_xyz

# ---------------------------------------------------------------------------
# Synthetic profiles
# ---------------------------------------------------------------------------


def _straight_profile(n: int = 50, half_width: float = 6.0) -> TrackProfile:
    """Open path along +X, one node per metre. Right of travel is -Y."""
    xyz = straight_xyz((0.0, 0.0, 0.0), (float(n - 1), 0.0, 0.0), n)
    data = build_pth(xyz, loop=False, drive_left=-half_width, drive_right=half_width)
    return compute_profile(parse_pth_bytes(data, name="LINE"))


def _ring_profile(n: int = 100, radius: float = 100.0, finish: int = 40) -> TrackProfile:
    """Closed counter-clockwise circle. Right of travel is outwards."""
    data = build_pth(circle_xyz(radius, n), finish_node=finish, drive_left=-8.0, drive_right=8.0)
    return compute_profile(parse_pth_bytes(data, name="RING"))


def _knw(pth_nodes: int, segments):
    return parse_knw_bytes(
        build_knw(pth_nodes=pth_nodes, segments=segments), layout="XX1", car="FBM"
    )


# ---------------------------------------------------------------------------
# Reading of the format
# ---------------------------------------------------------------------------


def test_offsets_are_targets_at_segment_end_nodes_positive_right():
    prof = _straight_profile(n=50)
    knw = _knw(
        50,
        [
            (0, 0, 10, 0.0, +1.0),  # 1 m right at node 10
            (0, 10, 25, 0.0, -2.0),  # 2 m left at node 25
            (0, 25, 49, 0.0, +0.5),  # 0.5 m right at node 49
        ],
    )
    line = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=0.0)
    assert isinstance(line, RacingLine)
    assert line.line_xy.shape == (50, 2)
    # Travelling along +X, the right-hand side is -Y.
    assert line.line_xy[10, 1] == pytest.approx(-1.0, abs=1e-6)
    assert line.line_xy[25, 1] == pytest.approx(+2.0, abs=1e-6)
    assert line.line_xy[49, 1] == pytest.approx(-0.5, abs=1e-6)
    # Linear between targets: two thirds of the way from +1 to -2 is -1.
    assert line.line_xy[20, 1] == pytest.approx(+1.0, abs=1e-6)
    # Open path: the first target is held back to the start, not blended
    # with the last one.
    np.testing.assert_allclose(line.line_xy[:10, 1], -1.0, atol=1e-6)
    # The line stays on the node's own cross-section.
    np.testing.assert_allclose(line.line_xy[:, 0], prof.pos[:, 0], atol=1e-9)


def test_node_ids_are_raw_pth_ids_not_profile_rows():
    """The offset lands on the corner the file names, wherever the lap starts."""
    radius = 100.0
    prof = _ring_profile(n=100, radius=radius, finish=40)
    assert prof.node_index[0] == 40  # the profile starts 40 nodes into the file
    knw = _knw(
        100,
        [
            (0, 90, 10, 0.0, +2.0),  # 2 m right at raw node 10 (this record wraps)
            (0, 10, 30, 0.0, 0.0),
            (0, 30, 90, 0.0, 0.0),
        ],
    )
    line = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=None)
    # On a counter-clockwise circle "right" is outwards, so the distance
    # from the centre grows by the offset.
    outwards = np.hypot(line.line_xy[:, 0], line.line_xy[:, 1]) - np.hypot(
        prof.pos[:, 0], prof.pos[:, 1]
    )
    by_node = outwards[np.argsort(prof.node_index)]
    assert by_node[10] == pytest.approx(2.0, abs=1e-6)
    assert int(np.argmax(by_node)) == 10
    # The neighbouring targets are on the path itself.
    assert by_node[30] == pytest.approx(0.0, abs=1e-6)
    assert by_node[90] == pytest.approx(0.0, abs=1e-6)
    assert by_node[60] == pytest.approx(0.0, abs=1e-6)
    # Halfway along the wrapping record (raw node 0) the offset is half way.
    assert by_node[0] == pytest.approx(1.0, abs=1e-3)
    # And the line point of raw node 10 is on that node's radius.
    row = int(prof.rows_of_nodes([10])[0])
    ang_line = np.arctan2(line.line_xy[row, 1], line.line_xy[row, 0])
    ang_node = np.arctan2(prof.pos[row, 1], prof.pos[row, 0])
    assert ang_line == pytest.approx(ang_node, abs=1e-6)


def test_closed_path_interpolates_across_the_finish_line():
    prof = _ring_profile(n=100, finish=40)
    # Targets either side of the finish line (raw node 40): +1 at 30, +3 at 50.
    knw = _knw(100, [(0, 50, 30, 0.0, +1.0), (0, 30, 50, 0.0, +3.0)])
    line = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=None)
    right = line.offset_m
    by_node = right[np.argsort(prof.node_index)]
    assert by_node[30] == pytest.approx(1.0, abs=1e-6)
    assert by_node[50] == pytest.approx(3.0, abs=1e-6)
    assert by_node[40] == pytest.approx(2.0, abs=1e-3)  # on the line, half way
    # First and last rows of the profile are neighbours on the track.
    assert abs(right[0] - right[-1]) < 0.2


def test_line_is_clipped_to_the_track_width():
    prof = _straight_profile(n=20, half_width=2.0)
    knw = _knw(20, [(0, 0, 10, 0.0, +5.0), (0, 10, 19, 0.0, -5.0)])
    line = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=0.2)
    assert np.abs(line.offset_m).max() == pytest.approx(1.8)
    unclipped = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=None)
    assert np.abs(unclipped.offset_m).max() == pytest.approx(5.0)


def test_line_is_clipped_per_side_of_an_asymmetric_corridor():
    """The PTH line is not the middle of the road: clip each side on its own.

    A symmetric clip at half the width around the PTH line let a target
    4.8 m to the left through where the road ends 1 m to the left, and cut
    a legitimate one on the wide side.
    """
    xyz = straight_xyz((0.0, 0.0, 0.0), (19.0, 0.0, 0.0), 20)
    data = build_pth(xyz, loop=False, drive_left=-1.0, drive_right=9.0)
    prof = compute_profile(parse_pth_bytes(data))
    knw = _knw(20, [(0, 0, 10, 0.0, -5.0), (0, 10, 19, 0.0, +8.5)])
    line = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=0.2)
    assert line.offset_m.min() == pytest.approx(-0.8)  # 0.2 m inside the left limit
    assert line.offset_m.max() == pytest.approx(8.5)  # the wide side is not cut
    assert (line.offset_m >= prof.drive_left_m + 0.2 - 1e-9).all()
    assert (line.offset_m <= prof.drive_right_m - 0.2 + 1e-9).all()
    # Right of +X travel is -Y.
    assert line.line_xy[19, 1] == pytest.approx(-8.5, abs=1e-6)
    assert line.line_xy[5, 1] == pytest.approx(+0.8, abs=1e-6)


def test_smoothing_keeps_the_targets_close():
    prof = _ring_profile(n=100, finish=0)
    knw = _knw(100, [(0, 75, 25, 0.0, -1.5), (0, 25, 50, 0.0, 0.0), (0, 50, 75, 0.0, 0.5)])
    raw = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=None)
    smooth = compute_knw_line(prof, knw, edge_margin_m=None)
    # The default smoothing only rounds the kink at each target.
    assert 0.0 < np.abs(smooth.offset_m - raw.offset_m).max() < 0.08


def test_empty_segments_return_the_path_itself():
    prof = _straight_profile(n=10)
    line = compute_knw_line(prof, _knw(10, []))
    assert np.all(line.offset_m == 0.0)
    np.testing.assert_allclose(line.line_xy, prof.pos[:, :2])


def test_knw_made_for_another_path_is_refused():
    prof = _ring_profile(n=100)
    with pytest.raises(ValueError, match="made for a path of 120 nodes"):
        compute_knw_line(prof, _knw(120, [(0, 0, 60, 0.0, 1.0), (0, 60, 0, 0.0, 0.0)]))
    # Right count, but a segment names a node the path does not have.
    with pytest.raises(ValueError, match="out of range"):
        compute_knw_line(prof, _knw(100, [(0, 0, 60, 0.0, 1.0), (0, 60, 100, 0.0, 0.0)]))


# ---------------------------------------------------------------------------
# Optional track paths and driver lines
# ---------------------------------------------------------------------------


_HAS_INSTALL = LFS_KNW_DIR.exists() and LFS_PTH_DIR.exists()
install = pytest.mark.skipif(not _HAS_INSTALL, reason="Optional KNW or PTH data folder unavailable")


def _inside_share(prof: TrackProfile, offset_right: np.ndarray) -> float:
    inside = (offset_right >= prof.drive_left_m) & (offset_right <= prof.drive_right_m)
    return float(inside.mean())


@install
def test_install_bl1_lines_stay_inside_the_drivable_corridor():
    """Unclipped, every car's BL1 line is inside the corridor almost everywhere.

    The mirrored reading (positive = left) leaves it at about one node in
    ten, which is how the sign was told apart.
    """
    cars = load_all_for_layout("BL1", LFS_KNW_DIR)
    if not cars:
        pytest.skip("no BL1 .knw files")
    prof = compute_profile(parse_pth(LFS_PTH_DIR / "BL1.pth"))
    shares, mirrored = [], []
    for knw in cars.values():
        line = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=None)
        shares.append(_inside_share(prof, line.offset_m))
        mirrored.append(_inside_share(prof, -line.offset_m))
    assert min(shares) > 0.99, f"worst car {min(shares):.3f}"
    assert max(mirrored) < 0.95, f"mirrored reading {max(mirrored):.3f}"


@install
def test_install_bl1_fbm_apexes_are_inside_the_inner_limit():
    knw = load_for("BL1", "FBM", LFS_KNW_DIR)
    if knw is None:
        pytest.skip("BL1_FBM.knw missing")
    prof = compute_profile(parse_pth(LFS_PTH_DIR / "BL1.pth"))
    line = compute_knw_line(prof, knw, smooth_nodes=0.0, edge_margin_m=None)
    right = line.offset_m
    # Segment end nodes on tight bends are the apexes.
    rows = prof.rows_of_nodes([seg.node_end for seg in knw.segments])
    tight = np.abs(prof.curvature_1_per_m[rows]) > 0.01
    assert tight.sum() >= 6
    for row in rows[tight]:
        if prof.curvature_1_per_m[row] < 0:  # right-hander: inner limit on the right
            gap = prof.drive_right_m[row] - right[row]
        else:
            gap = right[row] - prof.drive_left_m[row]
        assert 1.5 < gap < 3.5, f"row {row}: {gap:.2f} m from the inner limit"


@install
def test_install_knw_node_counts_match_the_pth_main_path():
    """Every .knw was made for the main path of its layout's PTH."""
    bad: list[tuple[str, int, int]] = []
    sampled = 0
    main_nodes: dict[str, int] = {}
    for p in list_knw_files(LFS_KNW_DIR):
        info = parse_knw(p)
        pth_path = LFS_PTH_DIR / f"{info.layout}.pth"
        if not pth_path.exists():
            continue
        if info.layout not in main_nodes:
            main_nodes[info.layout] = parse_pth(pth_path).num_main_nodes
        sampled += 1
        n_main = main_nodes[info.layout]
        max_end = max((s.node_end for s in info.segments), default=0)
        if info.pth_node_count != n_main or max_end >= n_main:
            bad.append((p.name, info.pth_node_count, n_main))
    assert sampled > 0
    assert not bad, f"knw files that do not fit their PTH: {bad[:5]}"
