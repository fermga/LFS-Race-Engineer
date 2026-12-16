"""Telemetry positions are projected onto the path, not snapped to a node.

No LFS install needed: the geometry comes from hand-made polylines and
from synthetic PTH bytes.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.experimental import track_enrich
from lfs_telemetry.experimental.track_enrich import TrackIndex
from lfs_telemetry.telemetry.track.loader import (
    NODE_TABLE_COLUMNS,
    TrackGeometry,
    build_racing_table,
    load_track_geometry,
)
from lfs_telemetry.telemetry.track.projection import PathProjector
from lfs_telemetry.telemetry.track.pth import TrackProfile, compute_profile, parse_pth_bytes
from lfs_telemetry.telemetry.track.racing_line import compute_geometric_line, compute_target_speed
from lfs_telemetry.telemetry.track.segments import segment_track
from tests.track_builders import build_pth, circle_xyz

# ---------------------------------------------------------------------------
# PathProjector
# ---------------------------------------------------------------------------

STRAIGHT = np.array([[0.0, 0.0], [10.0, 0.0], [20.0, 0.0], [30.0, 0.0]])
STRAIGHT_S = np.array([0.0, 10.0, 20.0, 30.0])
SQUARE = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]])  # counter-clockwise


def test_point_on_the_line_between_two_nodes():
    proj = PathProjector(STRAIGHT).project([15.0], [0.0])
    assert (proj.seg_start[0], proj.seg_end[0]) == (1, 2)
    assert proj.t[0] == pytest.approx(0.5)
    assert proj.offset_m[0] == pytest.approx(0.0, abs=1e-12)
    assert proj.distance_m[0] == pytest.approx(0.0, abs=1e-12)
    assert proj.node[0] in (1, 2)
    assert proj.along(STRAIGHT_S, np.array([10.0, 10.0, 10.0, 0.0]))[0] == pytest.approx(15.0)
    assert proj.lerp(np.array([0.0, 100.0, 200.0, 300.0]))[0] == pytest.approx(150.0)


def test_offset_is_positive_to_the_right_of_travel():
    # Travelling along +X the right-hand side is -Y.
    proj = PathProjector(STRAIGHT).project([14.0, 14.0, 26.0], [-2.0, 3.0, -0.5])
    np.testing.assert_allclose(proj.offset_m, [2.0, -3.0, 0.5])
    np.testing.assert_allclose(proj.distance_m, [2.0, 3.0, 0.5])
    np.testing.assert_allclose(proj.t, [0.4, 0.4, 0.6])
    np.testing.assert_array_equal(proj.seg_start, [1, 1, 2])
    # The nearest node is still reported, for per-node labels.
    np.testing.assert_array_equal(proj.node, [1, 1, 3])


def test_beyond_the_end_of_an_open_path():
    proj = PathProjector(STRAIGHT).project([35.0, -4.0], [1.0, -1.0])
    # Clamped to the last / first node along the path ...
    np.testing.assert_array_equal(proj.seg_start, [2, 0])
    np.testing.assert_allclose(proj.t, [1.0, 0.0])
    # ... the lateral offset is still the sideways part only ...
    np.testing.assert_allclose(proj.offset_m, [-1.0, 1.0])
    # ... and the distance the real one.
    np.testing.assert_allclose(proj.distance_m, [math.hypot(5.0, 1.0), math.hypot(4.0, 1.0)])


def test_closing_segment_exists_only_on_a_closed_path():
    s = np.array([0.0, 10.0, 20.0, 30.0])
    lengths = np.array([10.0, 10.0, 10.0, 10.0])
    # (-2, 5) is beside the segment from (0, 10) back to (0, 0), outside the square.
    closed = PathProjector(SQUARE, closed=True).project([-2.0], [5.0])
    assert (closed.seg_start[0], closed.seg_end[0]) == (3, 0)
    assert closed.t[0] == pytest.approx(0.5)
    assert closed.offset_m[0] == pytest.approx(2.0)  # counter-clockwise: outside = right
    assert closed.along(s, lengths)[0] == pytest.approx(35.0)
    # Interpolation on the closing segment goes back to node 0.
    assert closed.lerp(np.array([100.0, 0.0, 0.0, 200.0]))[0] == pytest.approx(150.0)
    opened = PathProjector(SQUARE, closed=False).project([-2.0], [5.0])
    assert opened.seg_start[0] in (0, 2)  # an existing segment next to the nearest node
    assert opened.distance_m[0] == pytest.approx(math.hypot(2.0, 5.0))


def test_outside_of_a_corner_keeps_one_sign():
    corner = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0]])  # a left-hand corner
    proj = PathProjector(corner).project([12.0, 8.0], [-2.0, 2.0])
    assert proj.offset_m[0] > 0.0  # outside the corner = right
    assert proj.distance_m[0] == pytest.approx(math.hypot(2.0, 2.0))
    assert proj.offset_m[1] < 0.0  # inside = left
    assert proj.distance_m[1] == pytest.approx(2.0)


def test_non_finite_points_are_skipped_not_fatal():
    proj = PathProjector(STRAIGHT).project([15.0, np.nan, 5.0, np.inf], [0.0, 0.0, np.nan, 1.0])
    np.testing.assert_array_equal(proj.valid, [True, False, False, False])
    np.testing.assert_array_equal(proj.node[1:], [-1, -1, -1])
    np.testing.assert_array_equal(proj.seg_start[1:], [-1, -1, -1])
    assert np.isnan(proj.offset_m[1:]).all()
    assert np.isnan(proj.distance_m[1:]).all()
    assert np.isnan(proj.lerp(STRAIGHT_S)[1:]).all()
    assert proj.offset_m[0] == pytest.approx(0.0, abs=1e-12)


def test_angles_are_interpolated_the_short_way_round():
    proj = PathProjector(STRAIGHT[:2]).project([5.0], [0.0])
    # Halfway between +3.1 and -3.1 rad is pi (heading west), not 0 (east).
    mid = proj.lerp_angle(np.array([3.1, -3.1]))[0]
    assert abs(abs(mid) - math.pi) < 1e-9
    assert proj.lerp_angle(np.array([0.2, 0.6]))[0] == pytest.approx(0.4)


def test_repeated_nodes_do_not_produce_nan():
    path = np.array([[0.0, 0.0], [0.0, 0.0], [10.0, 0.0]])
    proj = PathProjector(path).project([5.0, 0.0], [1.0, 1.0])
    np.testing.assert_allclose(proj.offset_m, [-1.0, -1.0])
    assert np.isfinite(proj.t).all()


def test_projector_rejects_bad_paths_and_mismatched_input():
    with pytest.raises(ValueError, match="at least one node"):
        PathProjector(np.zeros((0, 2)))
    with pytest.raises(ValueError, match="finite"):
        PathProjector(np.array([[0.0, 0.0], [np.nan, 1.0]]))
    with pytest.raises(ValueError, match="same length"):
        PathProjector(STRAIGHT).project([1.0, 2.0], [0.0])


# ---------------------------------------------------------------------------
# TrackGeometry.lookup on a generated racing-line file
# ---------------------------------------------------------------------------

N = 60
RADIUS = 100.0
FINISH = 17


def _ring_profile() -> TrackProfile:
    """Counter-clockwise ring with a hill, the lap starting at raw node 17."""
    xyz = circle_xyz(RADIUS, N)
    ang = 2.0 * np.pi * np.arange(N) / N
    xyz[:, 2] = 6.0 * np.sin(ang)
    return compute_profile(parse_pth_bytes(build_pth(xyz, finish_node=FINISH), name="XX1"))


@pytest.fixture
def ring(tmp_path: Path) -> tuple[TrackProfile, TrackGeometry, Path]:
    profile = _ring_profile()
    segments = segment_track(profile)
    line = compute_geometric_line(profile, segments)
    csv_path = tmp_path / "XX1_racing.csv"
    table = build_racing_table(profile, segments, line, compute_target_speed(profile))
    table.to_csv(csv_path, index=False)
    geom = load_track_geometry("XX1", path=csv_path)
    assert geom is not None
    return profile, geom, csv_path


def _midpoint(profile: TrackProfile, row: int, *, out: float = 0.0) -> tuple[float, float]:
    """Middle of the segment leaving ``row``, ``out`` metres to the right of it."""
    a = profile.pos[row, :2]
    b = profile.pos[(row + 1) % profile.s.size, :2]
    d = (b - a) / np.linalg.norm(b - a)
    right = np.array([d[1], -d[0]])
    p = 0.5 * (a + b) + out * right
    return float(p[0]), float(p[1])


def test_point_halfway_along_a_segment_on_the_centreline(ring):
    """Offset 0 and the interpolated distance, not half a node spacing off.

    The nearest-node lookup returned the distance to the node (5.2 m here)
    as the "lateral offset" and the node's own ``s``.
    """
    profile, geom, _ = ring
    x, y = _midpoint(profile, 10)
    out = geom.lookup([x], [y])
    assert out["track_offset_m"][0] == pytest.approx(0.0, abs=1e-9)
    assert out["track_s_m"][0] == pytest.approx(0.5 * (profile.s[10] + profile.s[11]))
    assert out["track_z_m"][0] == pytest.approx(0.5 * (profile.pos[10, 2] + profile.pos[11, 2]))
    assert out["track_slope_pct"][0] == pytest.approx(
        0.5 * (profile.slope_pct[10] + profile.slope_pct[11])
    )
    assert out["track_curvature_1_per_m"][0] == pytest.approx(1.0 / RADIUS, rel=1e-2)
    assert out["track_radius_m"][0] == pytest.approx(RADIUS, rel=1e-2)
    assert out["track_width_m"][0] == pytest.approx(10.0)
    # The heading is half way between the two nodes' headings.
    h10, h11 = profile.heading_rad[10], profile.heading_rad[11]
    expected = h10 + 0.5 * ((h11 - h10 + np.pi) % (2 * np.pi) - np.pi)
    got = out["track_heading_rad"][0]
    assert abs((got - expected + np.pi) % (2 * np.pi) - np.pi) < 1e-9
    assert out["track_node"][0] in (10, 11)
    assert out["segment_id"][0] >= 0


def test_offset_is_signed_positive_to_the_right(ring):
    profile, geom, _ = ring
    xo, yo = _midpoint(profile, 30, out=+2.5)  # outside a counter-clockwise ring
    xi, yi = _midpoint(profile, 30, out=-1.5)  # inside
    out = geom.lookup([xo, xi], [yo, yi])
    np.testing.assert_allclose(out["track_offset_m"], [2.5, -1.5], atol=1e-9)
    # Both are still halfway along the same segment.
    np.testing.assert_allclose(out["track_s_m"], 0.5 * (profile.s[30] + profile.s[31]))


def test_s_is_continuous_along_the_lap_and_across_the_closing_segment(ring):
    profile, geom, _ = ring
    assert geom.closed
    assert geom.lap_length_m == pytest.approx(profile.lap_length_m)
    # 20 points along each segment, the closing one included.
    n = profile.s.size
    xs, ys, expected = [], [], []
    seg_len = profile.segment_lengths_m
    for row in range(n):
        a = profile.pos[row, :2]
        b = profile.pos[(row + 1) % n, :2]
        for f in np.linspace(0.0, 0.95, 20):
            p = a + f * (b - a)
            xs.append(p[0])
            ys.append(p[1])
            expected.append(profile.s[row] + f * seg_len[row])
    out = geom.lookup(xs, ys)
    np.testing.assert_allclose(out["track_s_m"], expected, atol=1e-6)
    np.testing.assert_allclose(out["track_offset_m"], 0.0, atol=1e-6)
    # On the closing segment the distance keeps growing towards the lap length.
    x, y = _midpoint(profile, n - 1)
    closing = geom.lookup([x], [y])["track_s_m"][0]
    assert closing == pytest.approx(0.5 * (profile.s[-1] + profile.lap_length_m))
    assert profile.s[-1] < closing < profile.lap_length_m


def test_nan_positions_get_nan_results(ring):
    profile, geom, _ = ring
    x, y = _midpoint(profile, 5)
    out = geom.lookup([x, np.nan, x, np.inf], [y, y, np.nan, y])
    assert out["track_node"].tolist()[1:] == [-1, -1, -1]
    assert out["segment_id"].tolist()[1:] == [-1, -1, -1]
    assert out["segment_kind"].tolist()[1:] == ["", "", ""]
    for key in (
        "track_s_m",
        "track_z_m",
        "track_heading_rad",
        "track_curvature_1_per_m",
        "track_radius_m",
        "track_slope_pct",
        "track_width_m",
        "track_offset_m",
    ):
        assert np.isfinite(out[key][0]), key
        assert np.isnan(out[key][1:]).all(), key
    assert out["segment_kind"][0] in {"straight", "left", "right"}
    assert out["track_node"].dtype == np.int64
    assert out["segment_id"].dtype == np.int64


def test_file_without_lap_length_is_treated_as_open(ring, tmp_path: Path):
    profile, _, csv_path = ring
    old = pd.read_csv(csv_path).drop(columns=list(NODE_TABLE_COLUMNS))
    old_path = tmp_path / "OLD_racing.csv"
    old.to_csv(old_path, index=False)
    geom = load_track_geometry("OLD", path=old_path)
    assert geom is not None
    assert not geom.closed
    assert geom.pth_node is None
    assert geom.lap_length_m == pytest.approx(float(profile.s[-1]))
    # Nothing is invented between the last row and the first one.
    x, y = _midpoint(profile, profile.s.size - 1)
    s = geom.lookup([x], [y])["track_s_m"][0]
    assert s in (pytest.approx(0.0), pytest.approx(float(profile.s[-1])))


def test_loaded_geometry_keeps_the_raw_node_ids(ring):
    _, geom, _ = ring
    assert geom.pth_node is not None
    assert geom.pth_node[0] == FINISH
    assert sorted(geom.pth_node.tolist()) == list(range(N))


# ---------------------------------------------------------------------------
# PTH-based enrichment (experimental.track_enrich) shares the projection
# ---------------------------------------------------------------------------


def test_track_index_query_measures_to_the_path():
    profile = _ring_profile()
    index = TrackIndex.from_profile(profile)
    x, y = _midpoint(profile, 10)
    node, dist = index.query(np.array([x, np.nan]), np.array([y, 0.0]))
    assert node[0] in (10, 11)
    assert dist[0] == pytest.approx(0.0, abs=1e-9)  # on the path, although 5 m from a node
    assert node[1] == -1 and np.isnan(dist[1])
    assert index.tree.n == profile.s.size


def test_pth_enrichment_interpolates_and_survives_nan_rows():
    profile = _ring_profile()
    x, y = _midpoint(profile, 10, out=+2.0)
    df = pd.DataFrame(
        {"pos_x": [x, np.nan, profile.pos[3, 0]], "pos_y": [y, 0.0, profile.pos[3, 1]]}
    )
    out = track_enrich.enrich_dataframe(df, profile)
    assert out["track_offset_m"].iloc[0] == pytest.approx(2.0, abs=1e-9)
    assert out["track_s_m"].iloc[0] == pytest.approx(0.5 * (profile.s[10] + profile.s[11]))
    assert out["drive_right_local"].iloc[0] == pytest.approx(5.0)
    assert out["track_node"].tolist()[1:] == [-1, 3]
    assert np.isnan(out["track_s_m"].iloc[1])
    assert np.isnan(out["radius_local"].iloc[1])
    assert out["track_offset_m"].iloc[2] == pytest.approx(0.0, abs=1e-9)
    assert out["track_s_m"].iloc[2] == pytest.approx(profile.s[3])
