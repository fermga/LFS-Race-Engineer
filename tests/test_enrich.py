"""Tests for the spatial-join / segment enrichment pipeline."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.derived import enrich_dataframe
from lfs_telemetry.telemetry.observables import CarSpec
from lfs_telemetry.telemetry.track.loader import load_track_geometry
from lfs_telemetry.telemetry.track.projection import PathProjector
from lfs_telemetry.telemetry.track.pth import compute_profile, parse_pth
from lfs_telemetry.telemetry.track.segments import segment_track
from tests.real_files import LFS_PTH_DIR


@pytest.fixture(scope="module")
def bl1():
    geometry = load_track_geometry("BL1")
    assert geometry is not None, "the bundled BL1 table is missing"
    return geometry


@pytest.fixture(scope="module")
def smx():
    if not LFS_PTH_DIR.exists():
        pytest.skip("Optional PTH files unavailable")
    return LFS_PTH_DIR


def test_kdtree_recovers_node_indices(bl1):
    projected = PathProjector(bl1.xy, closed=bl1.closed).project(*bl1.xy.T)
    # Querying with the centerline coordinates must return the same nodes
    # exactly, with zero distance.
    np.testing.assert_array_equal(projected.node, np.arange(bl1.num_nodes))
    np.testing.assert_allclose(projected.distance_m, 0.0, atol=1e-6)


def test_enrich_dataframe_adds_columns(bl1):
    # Build a fake CSV: car driving along the centerline of BL1.
    sub = pd.DataFrame(
        {
            "ctx_track": "BL1",
            "pos_x": bl1.xy[::10, 0],
            "pos_y": bl1.xy[::10, 1],
        }
    )
    enr = enrich_dataframe(sub, CarSpec())
    for col in (
        "track_node",
        "track_s_m",
        "track_slope_pct",
        "track_radius_m",
        "track_width_m",
        "track_offset_m",
    ):
        assert col in enr.columns
    # Driving on the centerline → offset is ~0.
    np.testing.assert_allclose(enr["track_offset_m"], 0.0, atol=1e-6)
    # s must be monotonically non-decreasing along the path.
    assert enr["track_s_m"].is_monotonic_increasing


def test_segment_track_produces_meaningful_segments(smx):
    prof = compute_profile(parse_pth(smx / "BL1.pth"))
    segs = segment_track(prof, straight_radius_m=250.0, min_segment_m=25.0)
    assert len(segs) >= 4, f"BL1 should have at least 4 segments, got {len(segs)}"
    # Total covered length matches the profile.
    # Sum of segment lengths is close to the lap length (small gaps where
    # consecutive segments share a node are expected).
    total = sum(s.length_m for s in segs)
    assert total >= 0.9 * prof.total_length_m
    assert total <= prof.total_length_m
    # We expect both straights and turns.
    kinds = {s.kind for s in segs}
    assert "straight" in kinds
    assert ("left" in kinds) or ("right" in kinds)


def test_segment_labels_round_trip(bl1):
    sub = pd.DataFrame(
        {
            "ctx_track": "BL1",
            "pos_x": bl1.xy[:, 0],
            "pos_y": bl1.xy[:, 1],
        }
    )
    enr = enrich_dataframe(sub, CarSpec())
    np.testing.assert_array_equal(enr["segment_id"], bl1.segment_id)
    np.testing.assert_array_equal(enr["segment_kind"], bl1.segment_kind)
    assert (enr["segment_id"] >= 0).all()


def test_track_selection_uses_the_most_common_nonempty_code(bl1):
    df = pd.DataFrame(
        {
            "ctx_track": [" bl1 ", "bl1", None, "", "SO1"],
            "pos_x": bl1.xy[:5, 0],
            "pos_y": bl1.xy[:5, 1],
        }
    )
    np.testing.assert_allclose(enrich_dataframe(df, CarSpec())["track_s_m"], bl1.s_m[:5], atol=1e-6)


def test_positions_alone_do_not_select_a_layout(bl1):
    df = pd.DataFrame({"pos_x": bl1.xy[:, 0], "pos_y": bl1.xy[:, 1]})
    assert "track_s_m" not in enrich_dataframe(df, CarSpec())


def test_zero_positions_have_no_track_coordinates():
    df = pd.DataFrame({"ctx_track": "BL1", "pos_x": [0.0] * 10, "pos_y": [0.0] * 10})
    out = enrich_dataframe(df, CarSpec())
    assert "track_s_m" not in out
    assert "track_node" not in out


def test_no_real_layout_has_repeated_or_short_segments(smx):
    """Merging runs until stable on every shipped path, round the lap.

    In the committed data 70 of 95 tracks had two neighbouring segments of
    the same kind, and 79 split the start/finish straight in two.
    """
    from lfs_telemetry.telemetry.track.pth import list_path_files

    checked = 0
    for pth_file in list_path_files(smx):
        prof = compute_profile(parse_pth(pth_file))
        if prof.s.size < 2:
            continue
        segs = segment_track(prof, straight_radius_m=250.0, min_segment_m=25.0)
        nodes = np.concatenate([seg.node_indices() for seg in segs])
        assert sorted(nodes.tolist()) == list(range(prof.s.size)), pth_file.stem
        kinds = [seg.kind for seg in segs]
        neighbours = kinds[1:] + (kinds[:1] if prof.closed else [])
        if len(segs) > 1:
            assert all(a != b for a, b in zip(kinds, neighbours, strict=False)), pth_file.stem
            assert min(seg.length_m for seg in segs) >= 25.0, pth_file.stem
        assert 0 in segs[0].node_indices(), pth_file.stem
        checked += 1
    assert checked >= 80
