"""Track segmentation on synthetic profiles (no LFS needed)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.experimental.track_enrich import assign_segment
from lfs_telemetry.telemetry.track.pth import TrackProfile, compute_profile, parse_pth_bytes
from lfs_telemetry.telemetry.track.racing_line import compute_geometric_line, corridor_bounds
from lfs_telemetry.telemetry.track.segments import TrackSegment, segment_labels, segment_track
from tests.track_builders import build_pth, stadium_xyz

STEP = 10.0  # metres between nodes of the hand-made profiles


def _profile_from_kinds(blocks: list[tuple[str, int]], *, closed: bool = False) -> TrackProfile:
    """A profile whose nodes have the given kinds, ``blocks = [(kind, n_nodes), ...]``.

    Only the fields the segmentation reads are meaningful: 10 m between
    nodes, curvature +-1/50 in the bends and 0 on the straights.
    """
    curvature = np.concatenate(
        [
            np.full(count, {"left": 0.02, "right": -0.02, "straight": 0.0}[kind])
            for kind, count in blocks
        ]
    )
    n = curvature.size
    s = STEP * np.arange(n)
    zeros = np.zeros(n)
    return TrackProfile(
        name="KINDS",
        s=s,
        pos=np.column_stack([s, zeros, zeros]),
        direction=np.tile([1.0, 0.0, 0.0], (n, 1)),
        slope_pct=zeros,
        curvature_1_per_m=curvature,
        radius_m=np.where(curvature != 0.0, 50.0, 1e6),
        heading_rad=zeros,
        drive_left_m=np.full(n, -5.0),
        drive_right_m=np.full(n, 5.0),
        limit_left_m=np.full(n, -10.0),
        limit_right_m=np.full(n, 10.0),
        closed=closed,
        lap_length_m=float(STEP * n) if closed else float(s[-1]),
    )


def _spans(segments: list[TrackSegment]) -> list[tuple[str, int, int]]:
    return [(seg.kind, seg.node_start, seg.node_end) for seg in segments]


def _check_partition(segments: list[TrackSegment], n: int) -> None:
    """Every node is in exactly one segment and the indices are 0..K-1."""
    seen = np.concatenate([seg.node_indices() for seg in segments])
    assert sorted(seen.tolist()) == list(range(n))
    assert [seg.index for seg in segments] == list(range(len(segments)))
    for seg in segments:
        assert seg.num_nodes == seg.node_indices().size


# ---------------------------------------------------------------------------
# Merging
# ---------------------------------------------------------------------------


def test_left_one_node_straight_left_is_one_segment():
    """A one-node blip inside a bend does not split it in two.

    The merge used to absorb the tiny straight into the first half and
    leave the second half as a separate segment of the same kind.
    """
    prof = _profile_from_kinds([("left", 10), ("straight", 1), ("left", 10)])
    segments = segment_track(prof)
    assert _spans(segments) == [("left", 0, 20)]
    assert segments[0].length_m == pytest.approx(200.0)
    assert segments[0].num_nodes == 21


def test_tiny_segment_between_different_kinds_joins_the_previous_one():
    prof = _profile_from_kinds([("left", 10), ("straight", 2), ("right", 10)])
    assert _spans(segment_track(prof)) == [("left", 0, 11), ("right", 12, 21)]


def test_leading_tiny_segment_is_absorbed_by_the_next_one():
    """A tiny first segment has no predecessor on an open path."""
    prof = _profile_from_kinds([("straight", 1), ("left", 10), ("straight", 10)])
    assert _spans(segment_track(prof)) == [("left", 0, 10), ("straight", 11, 20)]


def test_merging_repeats_until_nothing_is_short():
    # A wiggle of three tiny bends inside a straight collapses completely.
    prof = _profile_from_kinds(
        [("straight", 10), ("left", 2), ("right", 2), ("left", 2), ("straight", 10)]
    )
    assert _spans(segment_track(prof)) == [("straight", 0, 25)]


def test_segments_at_the_threshold_are_kept():
    # Four nodes span 30 m: longer than the 25 m minimum.
    prof = _profile_from_kinds([("straight", 10), ("left", 4), ("straight", 10)])
    assert [seg.kind for seg in segment_track(prof)] == ["straight", "left", "straight"]
    # Three nodes span 20 m: absorbed.
    prof = _profile_from_kinds([("straight", 10), ("left", 3), ("straight", 10)])
    assert _spans(segment_track(prof)) == [("straight", 0, 22)]


def test_mean_radius_is_the_radius_of_the_mean_curvature():
    prof = _profile_from_kinds([("straight", 10), ("left", 10)])
    straight, left = segment_track(prof)
    assert straight.mean_radius_m == 1e6
    assert left.mean_radius_m == pytest.approx(50.0)
    assert left.mean_curvature == pytest.approx(0.02)


# ---------------------------------------------------------------------------
# Closed laps: the finish line is not a segment boundary
# ---------------------------------------------------------------------------


def test_start_finish_straight_is_one_segment_on_a_closed_lap():
    prof = _profile_from_kinds(
        [("straight", 6), ("left", 10), ("straight", 12), ("right", 10), ("straight", 8)],
        closed=True,
    )
    segments = segment_track(prof)
    n = prof.s.size
    _check_partition(segments, n)
    assert [seg.kind for seg in segments] == ["straight", "left", "straight", "right"]
    first = segments[0]
    # Segment 0 contains row 0 and starts before the finish line.
    assert first.wraps
    assert (first.node_start, first.node_end) == (38, 5)
    np.testing.assert_array_equal(
        first.node_indices(), [38, 39, 40, 41, 42, 43, 44, 45, 0, 1, 2, 3, 4, 5]
    )
    assert first.length_m == pytest.approx(130.0)  # 14 nodes, the closing segment included
    assert first.middle_node == 44
    assert not any(seg.wraps for seg in segments[1:])


def test_bend_split_by_the_finish_line_is_one_segment():
    prof = _profile_from_kinds(
        [("left", 4), ("straight", 12), ("right", 10), ("straight", 12), ("left", 5)],
        closed=True,
    )
    segments = segment_track(prof)
    _check_partition(segments, prof.s.size)
    assert [seg.kind for seg in segments] == ["left", "straight", "right", "straight"]
    assert segments[0].wraps
    assert segments[0].num_nodes == 9


def test_tiny_leading_run_joins_across_the_finish_line():
    # Two "left" nodes at the very start belong to the bend that ends the lap.
    prof = _profile_from_kinds(
        [("left", 2), ("straight", 12), ("right", 10), ("straight", 12), ("left", 8)],
        closed=True,
    )
    segments = segment_track(prof)
    assert [seg.kind for seg in segments] == ["left", "straight", "right", "straight"]
    assert (segments[0].node_start, segments[0].node_end) == (36, 1)


def test_whole_lap_of_one_kind_is_a_single_plain_segment():
    prof = _profile_from_kinds([("left", 20), ("straight", 1), ("left", 19)], closed=True)
    (only,) = segment_track(prof)
    assert (only.kind, only.node_start, only.node_end, only.num_nodes) == ("left", 0, 39, 40)
    assert not only.wraps
    assert only.length_m == pytest.approx(400.0)  # the lap length


def test_moving_the_finish_line_does_not_change_the_segments():
    """Seen as sets of raw PTH nodes, the segments do not depend on the line."""
    xyz = stadium_xyz(straight_m=300.0, radius_m=30.0, step_m=6.0)
    partitions = {}
    for finish in (None, 1, 25, 49, 70, 110, xyz.shape[0] - 1):
        prof = compute_profile(parse_pth_bytes(build_pth(xyz, finish_node=finish)))
        segments = segment_track(prof)
        _check_partition(segments, prof.s.size)
        kinds = [seg.kind for seg in segments]
        # Cyclically, no two neighbouring segments share a kind.
        assert all(a != b for a, b in zip(kinds, kinds[1:] + kinds[:1], strict=True)), kinds
        assert sorted(kinds) == ["left", "left", "straight", "straight"]
        assert segments[0].node_indices()[0] == segments[0].node_start
        assert 0 in segments[0].node_indices()
        partitions[finish] = {
            (seg.kind, frozenset(prof.node_index[seg.node_indices()].tolist())) for seg in segments
        }
    for finish, partition in partitions.items():
        assert partition == partitions[None], f"finish node {finish}"


def test_random_layouts_have_no_short_or_repeated_segments():
    rng = np.random.default_rng(20261216)
    for _ in range(200):
        closed = bool(rng.integers(0, 2))
        blocks = [
            (str(rng.choice(["straight", "left", "right"])), int(rng.integers(1, 9)))
            for _ in range(int(rng.integers(1, 12)))
        ]
        prof = _profile_from_kinds(blocks, closed=closed)
        segments = segment_track(prof)
        n = prof.s.size
        if n < 2:
            assert segments == []
            continue
        _check_partition(segments, n)
        kinds = [seg.kind for seg in segments]
        pairs = zip(kinds, kinds[1:] + (kinds[:1] if closed else []), strict=False)
        if len(segments) > 1:
            assert all(a != b for a, b in pairs), (blocks, kinds)
            assert all(seg.length_m >= 25.0 for seg in segments), (blocks, _spans(segments))
        assert 0 in segments[0].node_indices()


# ---------------------------------------------------------------------------
# Consumers of wrapping segments
# ---------------------------------------------------------------------------


def _closed_example() -> tuple[TrackProfile, list[TrackSegment]]:
    prof = _profile_from_kinds(
        [("straight", 6), ("left", 10), ("straight", 12), ("right", 10), ("straight", 8)],
        closed=True,
    )
    return prof, segment_track(prof)


def test_segment_labels_cover_both_ends_of_the_lap():
    prof, segments = _closed_example()
    ids, kinds = segment_labels(segments, prof.s.size)
    assert ids.tolist() == [0] * 6 + [1] * 10 + [2] * 12 + [3] * 10 + [0] * 8
    assert kinds[0] == kinds[-1] == "straight"
    assert kinds[20] == "straight" and kinds[10] == "left" and kinds[30] == "right"


def test_assign_segment_handles_wrapping_segments_and_unknown_nodes():
    _, segments = _closed_example()
    df = pd.DataFrame({"track_node": [0, 5, 6, 45, 38, 37, -1]})
    out = assign_segment(df, segments)
    assert out["segment_id"].tolist() == [0, 0, 1, 0, 0, 3, -1]
    assert out["segment_kind"].tolist() == [
        "straight",
        "straight",
        "left",
        "straight",
        "straight",
        "right",
        "",
    ]


def test_heuristic_line_puts_one_apex_in_a_bend_across_the_finish_line():
    """The apex of a bend that spans the line is pinned once, on the inside."""
    xyz = stadium_xyz(straight_m=300.0, radius_m=30.0, step_m=6.0)
    plain = compute_profile(parse_pth_bytes(build_pth(xyz)))
    hairpin = next(s for s in segment_track(plain) if s.kind == "left" and not s.wraps)
    # Put the finish line on the apex node of that hairpin.
    finish = int(plain.node_index[hairpin.middle_node])
    prof = compute_profile(
        parse_pth_bytes(build_pth(xyz, finish_node=finish, drive_left=-1.5, drive_right=10.0))
    )
    segments = segment_track(prof)
    assert segments[0].kind == "left" and segments[0].wraps
    assert segments[0].middle_node in (0, 1, prof.s.size - 1)
    line = compute_geometric_line(prof, segments, edge_margin_m=0.4, smooth_nodes=0.0)
    lo, hi = corridor_bounds(prof, 0.4)
    apex = segments[0].middle_node
    assert line.offset_m[apex] == pytest.approx(lo[apex])  # inside of a left-hander
    assert line.offset_m[segments[0].node_start] == pytest.approx(hi[segments[0].node_start])
    assert line.offset_m[segments[0].node_end] == pytest.approx(hi[segments[0].node_end])
