"""Node-anchored proximity in world metres, including the finish seam."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

from lfs_telemetry.telemetry.track import proximity
from lfs_telemetry.telemetry.track.loader import TrackGeometry, cached_track_geometry
from lfs_telemetry.telemetry.track.projection import PathProjector
from lfs_telemetry.telemetry.track.proximity import TrackProximity, cached_proximity


def _path(points, ids, *, closed=False) -> TrackGeometry:
    xy = np.asarray(points, dtype=float)
    segments = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    s = np.r_[0.0, np.cumsum(segments)]
    closing = np.linalg.norm(xy[-1] - xy[0]) if closed else 0
    zeros = np.zeros(len(xy))
    return TrackGeometry(
        track="TEST",
        xy=xy,
        s_m=s,
        pth_node=np.asarray(ids),
        closed=closed,
        lap_length_m=float(s[-1] + closing),
        z_m=zeros,
        heading_rad=zeros,
        curvature_1_per_m=zeros,
        radius_m=zeros,
        slope_pct=zeros,
        width_m=zeros,
        segment_id=zeros.astype(int),
        segment_kind=np.full(len(xy), "", dtype=object),
        _projector=PathProjector(xy, closed=closed),
    )


@pytest.fixture
def circuit():
    return _path([(0, 0), (10, 0), (10, 10), (0, 10)], [2, 3, 0, 1], closed=True)


def test_raw_node_not_row_and_finer_than_a_node(circuit):
    p = TrackProximity(circuit)
    assert p.position(0, None, None) == 20
    assert p.position(3, None, 2) == 10
    assert p.position(3, 8, 0.5) == pytest.approx(8)
    assert p.position(3, 9.5, 2) == pytest.approx(12)
    assert p.position(3, 8, 2) == pytest.approx(12)  # tied, prefer the outgoing segment


def test_finish_seam_and_half_lap_ties(circuit):
    p = TrackProximity(circuit)
    assert p.position(1, 0, 0) == 0
    assert p.position(1, 0.5, 2.5) == p.position(2, 0.5, 2.5) == 37.5
    assert p.offset(37.5, 1.0) == 3.5
    assert p.offset(1.0, 37.5) == -3.5
    assert p.offset(4.0, 4.0) == 0
    assert p.offset(2.0, 22.0) == 20
    assert p.offset(22.0, 2.0) == -20
    assert math.isnan(p.offset(math.inf, 0))


def test_open_path_does_not_wrap_or_project_past_the_ends():
    g = _path([(0, 0), (10, 0), (20, 0)], [11, 12, 13])
    p = TrackProximity(replace(g, s_m=np.array([0.0, 12.0, 22.0]), lap_length_m=22.0))
    assert p.position(11, -1, 0) == 0
    assert p.position(11, 5, 3) == 6  # distance along the slope, not the horizontal chord
    assert p.position(13, 30, 0) == 22
    assert p.offset(22, 1) == -21


def test_hairpin_does_not_select_the_nearer_return_path():
    p = TrackProximity(_path([(0, 0), (10, 0), (20, 0), (20, 2), (10, 2), (0, 2)], range(6)))
    assert p.position(1, 11, 1.9) == pytest.approx(11)
    assert p.position(4, 11, 1.9) == pytest.approx(31)


def test_bridge_crossing_can_have_two_distinct_distances_at_identical_xy():
    points = [(-10, 0), (0, 0), (10, 0), (10, -10), (0, -10), (0, 0), (0, 10)]
    p = TrackProximity(_path(points, range(7)))
    assert p.position(1, 0, 0) == 10
    assert p.position(5, 0, 0) == 50


def test_invalid_inputs_are_not_replaced_by_a_global_projection(circuit):
    p = TrackProximity(circuit)
    for bad in (None, -1, 5, True, 2.1, "2", [], math.nan):
        assert p.position(bad, 0, 0) is None
    for bad in (math.inf, math.nan, "2", True, 10**400):
        assert p.position(2, bad, 0) is None
        assert p.position(2, None, bad) is None
    for bad_geometry in (
        replace(circuit, pth_node=None),
        replace(circuit, pth_node=np.array([2, 3, 0, 0])),
        replace(circuit, s_m=np.array([0, 10, 9, 30])),
        replace(circuit, lap_length_m=30),
    ):
        assert TrackProximity(bad_geometry).position(2, 0, 0) is None


@pytest.mark.parametrize(("code", "finish"), [("BL1", 364), ("BL1R", 36)])
def test_blackwood_catalogue_in_both_directions(code, finish):
    geometry = cached_track_geometry(code)
    p = cached_proximity(code)
    assert geometry is not None and geometry.closed and p is not None
    assert p.position(finish, None, None) == 0
    before = p.position(finish, *((geometry.xy[-1] + geometry.xy[0]) / 2))
    after = p.position(finish, *((geometry.xy[0] + geometry.xy[1]) / 2))
    assert before == pytest.approx((geometry.lap_length_m + geometry.s_m[-1]) / 2)
    assert after == pytest.approx(geometry.s_m[1] / 2)
    assert p.offset(before, after) == pytest.approx(
        (geometry.lap_length_m - geometry.s_m[-1] + geometry.s_m[1]) / 2
    )


def test_cache_normalises_track_codes_and_declines_missing_node_tables(circuit, monkeypatch):
    calls = []

    def geometry(code):
        calls.append(code)
        if code == "TEST1":
            return circuit
        if code == "TEST2":
            return replace(circuit, pth_node=None)
        return None

    monkeypatch.setattr(proximity, "cached_track_geometry", geometry)
    try:
        p = cached_proximity(" test1 ")
        assert p is not None and cached_proximity("TEST1") is p
        assert cached_proximity("TEST2") is None
        assert cached_proximity("TEST3") is None
        assert cached_proximity("") is None
        assert calls == ["TEST1", "TEST2", "TEST3"]
    finally:
        proximity._for_track.cache_clear()
