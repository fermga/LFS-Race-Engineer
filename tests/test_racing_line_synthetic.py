"""Track edges and the heuristic racing line on synthetic profiles (no LFS needed).

Lateral offsets are positive to the right of the direction of travel, and
the PTH line is generally *not* the middle of the road, so every check
here uses an asymmetric corridor.
"""

from __future__ import annotations

import numpy as np
import pytest

from lfs_telemetry.telemetry.track.pth import TrackProfile, compute_profile, parse_pth_bytes
from lfs_telemetry.telemetry.track.racing_line import (
    compute_edges,
    compute_geometric_line,
    corridor_bounds,
    offsets_to_xy,
)
from lfs_telemetry.telemetry.track.segments import segment_track
from tests.track_builders import build_pth, circle_xyz, stadium_xyz, straight_xyz

DRIVE_LEFT = -1.5
DRIVE_RIGHT = 10.0


def _profile(xyz: np.ndarray, **kwargs) -> TrackProfile:
    kwargs.setdefault("drive_left", DRIVE_LEFT)
    kwargs.setdefault("drive_right", DRIVE_RIGHT)
    return compute_profile(parse_pth_bytes(build_pth(xyz, **kwargs), name="SYN"))


MID_STRAIGHT = 25  # node in the middle of the stadium's first straight


def _stadium(finish: int | None = MID_STRAIGHT, **kwargs) -> TrackProfile:
    """Counter-clockwise stadium: two 300 m straights, two left-hand hairpins.

    By default the lap starts in the middle of a straight, well away from
    the corners.
    """
    xyz = stadium_xyz(straight_m=300.0, radius_m=30.0, step_m=6.0)
    return _profile(xyz, finish_node=finish, **kwargs)


def _lateral(profile: TrackProfile, xy: np.ndarray) -> np.ndarray:
    """Signed distance of ``xy`` from each node, positive to the right of travel."""
    d = profile.direction[:, :2]
    right = np.column_stack([d[:, 1], -d[:, 0]])
    return ((xy - profile.pos[:, :2]) * right).sum(axis=1)


# ---------------------------------------------------------------------------
# Edges
# ---------------------------------------------------------------------------


def test_each_edge_is_on_its_own_side_of_a_straight():
    xyz = straight_xyz((0.0, 0.0, 0.0), (190.0, 0.0, 0.0), 20)
    prof = _profile(xyz, loop=False)
    left, right = compute_edges(prof)
    # Travelling along +X: left is +Y, right is -Y.
    np.testing.assert_allclose(left[:, 1], +1.5, atol=1e-6)
    np.testing.assert_allclose(right[:, 1], -10.0, atol=1e-6)
    np.testing.assert_allclose(left[:, 0], prof.pos[:, 0], atol=1e-9)


def test_each_edge_is_on_its_own_side_of_a_circle():
    radius = 100.0
    prof = _profile(circle_xyz(radius, 180))
    left, right = compute_edges(prof)
    # Counter-clockwise: the left edge is inside the circle, the right one outside.
    np.testing.assert_allclose(np.hypot(left[:, 0], left[:, 1]), radius - 1.5, atol=1e-3)
    np.testing.assert_allclose(np.hypot(right[:, 0], right[:, 1]), radius + 10.0, atol=1e-3)
    np.testing.assert_allclose(_lateral(prof, left), prof.drive_left_m, atol=1e-6)
    np.testing.assert_allclose(_lateral(prof, right), prof.drive_right_m, atol=1e-6)
    # Their separation is still the drivable width.
    np.testing.assert_allclose(np.linalg.norm(left - right, axis=1), prof.width, atol=1e-6)


def test_offsets_to_xy_is_positive_to_the_right():
    xyz = straight_xyz((0.0, 0.0, 0.0), (0.0, 90.0, 0.0), 10)  # heading north
    prof = _profile(xyz, loop=False)
    xy = offsets_to_xy(prof, 2.0)
    np.testing.assert_allclose(xy[:, 0], 2.0, atol=1e-6)  # right of north is east
    np.testing.assert_allclose(_lateral(prof, xy), 2.0, atol=1e-6)


def test_corridor_bounds_per_side_and_pinched():
    xyz = straight_xyz((0.0, 0.0, 0.0), (20.0, 0.0, 0.0), 3)
    prof = _profile(xyz, loop=False, drive_left=[-1.5, -0.2, -3.0], drive_right=[10.0, 0.3, 0.0])
    lo, hi = corridor_bounds(prof, 0.4)
    np.testing.assert_allclose(lo, [-1.1, 0.05, -2.6], atol=1e-6)
    # Node 1 is narrower than two margins: both bounds sit on its middle.
    np.testing.assert_allclose(hi, [9.6, 0.05, -0.4], atol=1e-6)


# ---------------------------------------------------------------------------
# Heuristic line
# ---------------------------------------------------------------------------


def test_geometric_line_never_leaves_an_asymmetric_corridor():
    prof = _stadium()
    segments = segment_track(prof)
    assert {s.kind for s in segments} == {"straight", "left"}
    for margin in (0.0, 0.4):
        for smooth in (0.0, 6.0):
            line = compute_geometric_line(prof, segments, edge_margin_m=margin, smooth_nodes=smooth)
            assert (line.offset_m >= prof.drive_left_m + margin - 1e-9).all()
            assert (line.offset_m <= prof.drive_right_m - margin + 1e-9).all()
            # The world coordinates agree with the offsets (positive = right).
            np.testing.assert_allclose(_lateral(prof, line.line_xy), line.offset_m, atol=1e-6)
    # It does use the wide side: a clip symmetric about the PTH line would
    # have stopped at half the width (5.75 m) on both sides.
    line = compute_geometric_line(prof, segments, edge_margin_m=0.4, smooth_nodes=0.0)
    assert line.offset_m.max() == pytest.approx(DRIVE_RIGHT - 0.4)
    assert line.offset_m.min() == pytest.approx(DRIVE_LEFT + 0.4)


def test_apex_on_the_inside_limit_entry_and_exit_on_the_outside():
    prof = _stadium()
    segments = segment_track(prof)
    line = compute_geometric_line(prof, segments, edge_margin_m=0.4, smooth_nodes=0.0)
    lo, hi = corridor_bounds(prof, 0.4)
    turns = [s for s in segments if s.kind == "left"]
    assert len(turns) == 2
    for seg in turns:
        mid = (seg.node_start + seg.node_end) // 2
        # Left-hander: the inside is the left limit, the outside the right one.
        assert line.offset_m[mid] == pytest.approx(lo[mid])
        assert line.offset_m[seg.node_start] == pytest.approx(hi[seg.node_start])
        assert line.offset_m[seg.node_end] == pytest.approx(hi[seg.node_end])


def test_right_hand_bends_mirror_the_pins():
    # The same stadium driven clockwise: two right-hand hairpins.
    xyz = stadium_xyz(straight_m=300.0, radius_m=30.0, step_m=6.0)[::-1].copy()
    prof = _profile(xyz, finish_node=xyz.shape[0] - 1 - MID_STRAIGHT)
    segments = segment_track(prof)
    line = compute_geometric_line(prof, segments, edge_margin_m=0.4, smooth_nodes=0.0)
    lo, hi = corridor_bounds(prof, 0.4)
    turns = [s for s in segments if s.kind == "right"]
    assert len(turns) == 2
    for seg in turns:
        mid = (seg.node_start + seg.node_end) // 2
        assert line.offset_m[mid] == pytest.approx(hi[mid])  # inside = right limit
        assert line.offset_m[seg.node_start] == pytest.approx(lo[seg.node_start])


def test_long_straights_are_anchored_on_the_middle_of_the_corridor():
    prof = _stadium()
    segments = segment_track(prof)
    line = compute_geometric_line(prof, segments, edge_margin_m=0.4, smooth_nodes=0.0)
    middle = 0.5 * (DRIVE_LEFT + DRIVE_RIGHT)
    for seg in segments:
        if seg.kind == "straight" and seg.node_end - seg.node_start >= 4:
            mid = (seg.node_start + seg.node_end) // 2
            assert line.offset_m[mid] == pytest.approx(middle)


def test_closed_line_is_continuous_across_the_finish_line():
    """The last row and row 0 are neighbours on a closed lap.

    Here the lap starts on the first node of a hairpin, so row 0 is pinned
    on the outside of the corner while the last row is the end of a
    straight. Without periodic interpolation the line held the straight's
    anchor (the middle of the road) up to the last row and jumped more
    than 5 m to row 0.
    """
    plain = _stadium(finish=None)
    hairpin = next(s for s in segment_track(plain) if s.kind == "left" and s.length_m > 50.0)
    prof = _stadium(finish=int(plain.node_index[hairpin.node_start]))
    segments = segment_track(prof)
    assert segments[0].kind == "left" and segments[-1].kind == "straight"
    for smooth in (0.0, 6.0):
        line = compute_geometric_line(prof, segments, edge_margin_m=0.4, smooth_nodes=smooth)
        steps = np.abs(np.diff(line.offset_m))
        seam = abs(line.offset_m[0] - line.offset_m[-1])
        assert seam <= steps.max() + 1e-9, f"jump of {seam:.2f} m at the finish line"
        assert seam < 0.5


def test_open_line_does_not_wrap_its_ends_together():
    """On an open path the two ends are not neighbours: no blending."""
    quarter = circle_xyz(40.0, 80)[:21]  # a 90-degree left-hand bend
    start = straight_xyz((40.0, -200.0, 0.0), (40.0, 0.0, 0.0), 40, endpoint=False)
    end = straight_xyz(quarter[-1], quarter[-1] + np.array([-200.0, 0.0, 0.0]), 41)[1:]
    xyz = np.vstack([start, quarter, end])
    n = xyz.shape[0]
    wide_end = np.full(n, DRIVE_RIGHT)
    wide_end[-10:] = 40.0  # only the far end of the path differs
    narrow = _profile(xyz, loop=False)
    wide = _profile(xyz, loop=False, drive_right=wide_end)
    assert not narrow.closed
    line_a = compute_geometric_line(narrow, segment_track(narrow), smooth_nodes=0.0)
    line_b = compute_geometric_line(wide, segment_track(wide), smooth_nodes=0.0)
    # The start of the line does not know about the end of the path.
    np.testing.assert_allclose(line_a.offset_m[:30], line_b.offset_m[:30], atol=1e-9)
    assert (line_a.offset_m >= narrow.drive_left_m - 1e-9).all()
    assert (line_a.offset_m <= narrow.drive_right_m + 1e-9).all()
