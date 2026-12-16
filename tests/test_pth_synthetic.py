"""PTH header parsing and profile computation on synthetic files (no LFS needed)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfs_telemetry.telemetry.track.pth import (
    NF_WALLED,
    PATHF_ALLOW_FLIP,
    PATHF_LOOP,
    PATHF_ROUTE,
    PthPath,
    compute_profile,
    parse_pth,
    parse_pth_bytes,
)
from lfs_telemetry.telemetry.track_map import TrackMap
from tests.track_builders import (
    PTH_NODE_BYTES,
    build_pth,
    circle_xyz,
    stadium_xyz,
    straight_xyz,
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------


def test_header_fields_are_parsed():
    main = circle_xyz(60.0, 90)
    pit0 = straight_xyz((300.0, 0.0, 0.0), (300.0, 90.0, 0.0), 10)
    pit1 = straight_xyz((400.0, 0.0, 0.0), (400.0, 40.0, 0.0), 5)
    flags = np.zeros(105, dtype=int)
    flags[3] = NF_WALLED
    data = build_pth(
        main,
        pit0_xyz=pit0,
        pit1_xyz=pit1,
        extra_flags=PATHF_ROUTE | PATHF_ALLOW_FLIP,
        finish_node=17,
        split_nodes=(40, 70),
        node_flags=flags,
        start_pos=(12.5, -3.25, 2.0),
        start_heading=1.25,
    )
    path = parse_pth_bytes(data, name="RING")
    assert isinstance(path, PthPath)
    # Byte 6 is the version and byte 7 the revision (not the other way round).
    assert (path.version, path.revision, path.mini_rev) == (0, 252, 9)
    assert path.flags == PATHF_LOOP | PATHF_ROUTE | PATHF_ALLOW_FLIP
    assert path.is_loop
    assert (path.num_main_nodes, path.num_pit0_nodes, path.num_pit1_nodes) == (90, 10, 5)
    assert path.num_nodes == 105
    assert (path.main_slice, path.pit0_slice, path.pit1_slice) == (
        slice(0, 90),
        slice(90, 100),
        slice(100, 105),
    )
    np.testing.assert_allclose(path.pos[path.pit1_slice], pit1, atol=1.0 / 65536)
    assert path.finish_line_node == 17
    assert path.split_nodes == (40, 70)
    assert path.start_pos == pytest.approx((12.5, -3.25, 2.0))
    assert path.start_heading_rad == pytest.approx(1.25)
    assert path.node_flags[3] == NF_WALLED
    assert int(path.node_flags.sum()) == NF_WALLED


def test_split_nodes_must_be_on_the_main_path():
    main = circle_xyz(60.0, 90)
    pit0 = straight_xyz((300.0, 0.0, 0.0), (300.0, 90.0, 0.0), 10)
    # 95 is a pit node: not a valid finish line for the main path.
    path = parse_pth_bytes(build_pth(main, pit0_xyz=pit0, finish_node=95, split_nodes=(97, 20)))
    assert path.finish_line_node is None
    assert path.split_nodes == (20,)


def test_counts_that_do_not_add_up_are_rejected():
    data = build_pth(circle_xyz(50.0, 40))
    # A file cut exactly at a node boundary still has a whole number of
    # nodes; only the header counts reveal that some are missing.
    with pytest.raises(ValueError, match="do not add up"):
        parse_pth_bytes(data[:-PTH_NODE_BYTES])
    with pytest.raises(ValueError, match="do not add up"):
        parse_pth_bytes(build_pth(circle_xyz(50.0, 40), counts=(40, 5, 0)))


@pytest.mark.parametrize("kwargs", [{"revision": 253}, {"version": 1}])
def test_newer_version_or_revision_warns_but_parses(kwargs, caplog):
    data = build_pth(circle_xyz(50.0, 40), **kwargs)
    with caplog.at_level("WARNING"):
        path = parse_pth_bytes(data, name="NEW1")
    assert path.num_main_nodes == 40
    assert any("newer than" in r.message and "NEW1" in r.message for r in caplog.records)


def test_current_version_does_not_warn(caplog):
    with caplog.at_level("WARNING"):
        parse_pth_bytes(build_pth(circle_xyz(50.0, 40)))
    assert not caplog.records


def test_non_finite_direction_or_limit_is_rejected():
    xyz = circle_xyz(50.0, 40)
    direction = np.tile([1.0, 0.0, 0.0], (40, 1))
    direction[7, 1] = np.nan
    with pytest.raises(ValueError, match="node 7 has a non-finite"):
        parse_pth_bytes(build_pth(xyz, direction=direction))
    drive_right = np.full(40, 5.0)
    drive_right[11] = np.inf
    with pytest.raises(ValueError, match="node 11 has a non-finite"):
        parse_pth_bytes(build_pth(xyz, drive_right=drive_right))


def test_header_only_file_gives_an_empty_profile():
    path = parse_pth_bytes(build_pth(np.zeros((0, 3)), loop=False), name="EMPTY")
    assert path.num_nodes == 0
    profile = compute_profile(path)
    assert profile.s.size == 0
    assert profile.lap_length_m == 0.0
    assert profile.total_length_m == 0.0
    assert profile.finish_index is None


# ---------------------------------------------------------------------------
# Profile: main nodes only, loop flag, lap length, raw node ids
# ---------------------------------------------------------------------------


def test_pit_lane_10_m_after_the_last_main_node_is_not_part_of_the_profile():
    """The pit path is cut by the header count, not by a distance guess.

    The first pit node is only 10 m from the last main node, well under
    the 50 m jump the old heuristic looked for (six real reversed layouts
    are like that), so the heuristic kept all 135 nodes.
    """
    radius, n_main = 100.0, 120
    main = circle_xyz(radius, n_main)
    last = main[-1]
    outward = last / np.linalg.norm(last)
    pit0 = last + outward * (10.0 + 6.0 * np.arange(15))[:, None]
    path = parse_pth_bytes(build_pth(main, pit0_xyz=pit0, finish_node=30))
    assert path.num_nodes == 135
    profile = compute_profile(path)
    assert profile.s.size == n_main
    assert set(profile.node_index.tolist()) == set(range(n_main))
    # Rolled to the finish line: row 0 is raw node 30, the last row node 29.
    assert profile.node_index[0] == 30
    assert profile.node_index[-1] == 29
    np.testing.assert_allclose(profile.pos[0], main[30], atol=1.0 / 65536)
    assert profile.finish_node == 30
    assert profile.finish_index == 0
    assert profile.lap_length_m == pytest.approx(2.0 * math.pi * radius, rel=1e-3)
    # No pit node leaked in: every row is on the circle.
    np.testing.assert_allclose(np.linalg.norm(profile.pos[:, :2], axis=1), radius, atol=1e-3)


def test_circle_lap_length_is_two_pi_r():
    radius = 150.0
    profile = compute_profile(parse_pth_bytes(build_pth(circle_xyz(radius, 360))))
    assert profile.closed
    assert profile.lap_length_m == pytest.approx(2.0 * math.pi * radius, rel=1e-4)
    # The old length stopped at the last node, one segment short of the lap.
    assert profile.s[-1] < profile.lap_length_m
    assert profile.total_length_m == profile.lap_length_m
    seg = profile.segment_lengths_m
    assert seg.shape == profile.s.shape
    assert float(seg.sum()) == pytest.approx(profile.lap_length_m)
    np.testing.assert_allclose(seg, seg[0], rtol=1e-4)  # the closing one included


def test_open_path_keeps_file_order_and_has_no_closing_segment():
    xyz = straight_xyz((0.0, 0.0, 0.0), (490.0, 0.0, 0.0), 50)
    path = parse_pth_bytes(build_pth(xyz, loop=False, finish_node=10))
    profile = compute_profile(path)
    assert not profile.closed
    np.testing.assert_array_equal(profile.node_index, np.arange(50))
    assert profile.lap_length_m == pytest.approx(490.0)
    assert profile.lap_length_m == pytest.approx(float(profile.s[-1]))
    assert profile.segment_lengths_m[-1] == 0.0
    # The finish line of an open path stays where the file puts it.
    assert profile.finish_node == 10
    assert profile.finish_index == 10


def test_loop_without_a_finish_node_is_closed_but_not_rolled():
    profile = compute_profile(parse_pth_bytes(build_pth(circle_xyz(80.0, 100))))
    assert profile.closed
    assert profile.finish_node is None
    assert profile.finish_index is None
    np.testing.assert_array_equal(profile.node_index, np.arange(100))


def _stadium_with_hill() -> np.ndarray:
    xyz = stadium_xyz(straight_m=300.0, radius_m=30.0, step_m=6.0)
    ang = 2.0 * np.pi * np.arange(xyz.shape[0]) / xyz.shape[0]
    xyz[:, 2] = 4.0 * np.sin(ang) + 1.5 * np.cos(3.0 * ang)
    return xyz


def test_moving_the_finish_line_does_not_change_any_node():
    """Slope and curvature are differenced across the join of a closed lap.

    With one-sided differences at the two ends of the array, the nodes
    next to the finish line got a different slope and curvature depending
    on where the line was.
    """
    xyz = _stadium_with_hill()
    n = xyz.shape[0]
    by_node = {}
    for finish in (0, 37, n - 1):
        profile = compute_profile(parse_pth_bytes(build_pth(xyz, finish_node=finish)))
        assert profile.node_index[0] == finish
        order = np.argsort(profile.node_index)
        by_node[finish] = (
            profile.curvature_1_per_m[order],
            profile.slope_pct[order],
            profile.heading_rad[order],
        )
    for finish in (37, n - 1):
        for got, ref in zip(by_node[finish], by_node[0], strict=True):
            np.testing.assert_allclose(got, ref, atol=1e-9)


def test_slope_is_rise_over_horizontal_run_all_the_way_round():
    radius, n = 100.0, 200
    xyz = circle_xyz(radius, n)
    ang = 2.0 * np.pi * np.arange(n) / n
    xyz[:, 2] = 20.0 * np.sin(ang)  # up to a 20 % grade
    profile = compute_profile(parse_pth_bytes(build_pth(xyz, finish_node=50)))
    ang_rows = ang[profile.node_index]
    expected_pct = 100.0 * 20.0 * np.cos(ang_rows) / radius
    # Central differences everywhere, the first and last rows included.
    np.testing.assert_allclose(profile.slope_pct, expected_pct, atol=0.01)
    assert abs(profile.slope_pct).max() == pytest.approx(20.0, abs=0.01)


def test_total_climb_counts_the_closing_segment():
    xyz = circle_xyz(100.0, 4)
    xyz[:, 2] = [10.0, 0.0, 0.0, 0.0]  # the only climb is from the last node to the first
    profile = compute_profile(parse_pth_bytes(build_pth(xyz)))
    assert profile.total_climb_m == pytest.approx(10.0)


def test_rows_of_nodes_maps_raw_ids_to_rows():
    profile = compute_profile(parse_pth_bytes(build_pth(circle_xyz(80.0, 100), finish_node=40)))
    rows = profile.rows_of_nodes([40, 41, 39, 0, 99])
    np.testing.assert_array_equal(rows, [0, 1, 99, 60, 59])
    np.testing.assert_array_equal(profile.node_index[rows], [40, 41, 39, 0, 99])
    with pytest.raises(ValueError, match="out of range"):
        profile.rows_of_nodes([100])
    with pytest.raises(ValueError, match="out of range"):
        profile.rows_of_nodes([-1])


def test_compute_profile_refuses_a_file_path(tmp_path):
    """Passing the file instead of the parsed path used to fail silently."""
    pth_file = tmp_path / "XX1.pth"
    pth_file.write_bytes(build_pth(circle_xyz(80.0, 100)))
    with pytest.raises(TypeError, match="parse_pth"):
        compute_profile(pth_file)  # type: ignore[arg-type]
    assert compute_profile(parse_pth(pth_file)).name == "XX1"


# ---------------------------------------------------------------------------
# TrackMap.from_pth
# ---------------------------------------------------------------------------


def test_track_map_from_pth_closes_the_lap(tmp_path):
    radius = 120.0
    (tmp_path / "XX1.pth").write_bytes(build_pth(circle_xyz(radius, 240), finish_node=60))
    tmap = TrackMap.from_pth("xx1", smx_dir=tmp_path)
    assert tmap.track == "XX1"
    assert tmap.length_m == pytest.approx(2.0 * math.pi * radius, rel=1e-4)
    assert (tmap.x_m[0], tmap.y_m[0]) == (tmap.x_m[-1], tmap.y_m[-1])
    # Distance 0 is the finish line (raw node 60 = the top of the circle).
    assert tmap.xy_at_distance(0.0) == pytest.approx((0.0, radius), abs=1e-3)
    resampled = TrackMap.from_pth(tmp_path / "XX1.pth", n_points=50)
    assert resampled.n_points == 50
    assert resampled.length_m == pytest.approx(tmap.length_m)


def test_track_map_from_pth_open_path_is_not_closed(tmp_path):
    xyz = straight_xyz((0.0, 0.0, 0.0), (490.0, 0.0, 0.0), 50)
    (tmp_path / "XX2.pth").write_bytes(build_pth(xyz, loop=False))
    tmap = TrackMap.from_pth("XX2", smx_dir=tmp_path)
    assert tmap.n_points == 50
    assert tmap.length_m == pytest.approx(490.0)
