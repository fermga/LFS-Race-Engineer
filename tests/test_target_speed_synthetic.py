"""Friction-limited target speed on synthetic profiles (no LFS needed)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfs_telemetry.telemetry.constants import GRAVITY
from lfs_telemetry.telemetry.track.pth import TrackProfile, compute_profile, parse_pth_bytes
from lfs_telemetry.telemetry.track.racing_line import compute_target_speed
from tests.track_builders import build_pth, circle_xyz, stadium_xyz, straight_xyz

MU_LAT = 1.4
MU_LONG = 1.2
V_CAP = 80.0
TWO_A = 2.0 * MU_LONG * GRAVITY

STRAIGHT_NODES = 50  # stadium_xyz(300, 30, 6): 50 nodes per straight
HAIRPIN_RADIUS = 30.0


def _stadium(finish: int | None) -> TrackProfile:
    """Counter-clockwise stadium: two 300 m straights and two 30 m hairpins."""
    xyz = stadium_xyz(straight_m=300.0, radius_m=HAIRPIN_RADIUS, step_m=6.0)
    return compute_profile(parse_pth_bytes(build_pth(xyz, finish_node=finish)))


def _speed(profile: TrackProfile, **kwargs) -> np.ndarray:
    return compute_target_speed(profile, mu_lat=MU_LAT, mu_long=MU_LONG, v_cap_ms=V_CAP, **kwargs)


def test_speed_is_continuous_across_a_finish_line_just_before_a_hairpin():
    """The last node of the lap brakes for the corner that follows row 0.

    The finish line is on the last node of a straight, the hairpin starts
    right after it. The sweeps used to stop at the ends of the array, so
    the node before the line kept the full straight-line speed (80 m/s)
    next to a first node already slowed for the hairpin.
    """
    prof = _stadium(finish=STRAIGHT_NODES - 1)
    assert prof.closed
    v = _speed(prof)
    closing = prof.lap_length_m - float(prof.s[-1])
    assert closing == pytest.approx(6.0, abs=0.05)
    # Neither braking nor traction over the closing segment exceeds mu_long * g.
    assert v[-1] ** 2 <= v[0] ** 2 + TWO_A * closing + 1e-6
    assert v[0] ** 2 <= v[-1] ** 2 + TWO_A * closing + 1e-6
    assert abs(v[0] - v[-1]) < 6.0
    # Both are well below the straight-line cap: the hairpin limit is ~20 m/s.
    v_hairpin = math.sqrt(MU_LAT * GRAVITY * HAIRPIN_RADIUS)
    assert v.min() == pytest.approx(v_hairpin, rel=0.02)
    assert v[-1] < 40.0
    assert v[0] < 40.0


def test_every_pair_of_neighbours_respects_the_limits_round_the_lap():
    prof = _stadium(finish=STRAIGHT_NODES - 1)
    v = _speed(prof)
    ds = prof.segment_lengths_m
    nxt = np.roll(v, -1)  # the node after the last one is row 0
    assert (np.abs(nxt**2 - v**2) <= TWO_A * ds * (1.0 + 1e-9) + 1e-6).all()
    v_corner = np.minimum(np.sqrt(MU_LAT * GRAVITY * np.abs(prof.radius_m)), V_CAP)
    assert (v <= v_corner + 1e-9).all()
    # 300 m is too short to reach the cap between two hairpins: the speed
    # peaks in the middle of each straight, where traction meets braking.
    peak = math.sqrt(MU_LAT * GRAVITY * HAIRPIN_RADIUS + TWO_A * 150.0)
    assert v.max() == pytest.approx(peak, rel=0.05)
    assert v.max() < V_CAP


def test_moving_the_finish_line_does_not_change_the_speed_of_any_node():
    by_node = {}
    for finish in (None, STRAIGHT_NODES - 1, 70, 110):
        prof = _stadium(finish=finish)
        by_node[finish] = _speed(prof)[np.argsort(prof.node_index)]
    for finish in (STRAIGHT_NODES - 1, 70, 110):
        np.testing.assert_allclose(by_node[finish], by_node[None], atol=1e-9)


def test_circle_runs_at_the_cornering_limit_everywhere():
    radius = 100.0
    prof = compute_profile(parse_pth_bytes(build_pth(circle_xyz(radius, 200), finish_node=77)))
    v = _speed(prof)
    np.testing.assert_allclose(v, math.sqrt(MU_LAT * GRAVITY * radius), rtol=1e-3)


def test_downforce_term_has_the_closed_form():
    radius, k = 100.0, 2.0e-4
    prof = compute_profile(parse_pth_bytes(build_pth(circle_xyz(radius, 200))))
    v = _speed(prof, mu_lat_aero_k=k)
    expected = math.sqrt(MU_LAT * GRAVITY * radius / (1.0 - k * GRAVITY * radius))
    np.testing.assert_allclose(v, expected, rtol=1e-3)
    assert expected > math.sqrt(MU_LAT * GRAVITY * radius)
    # Where grip grows faster than the demand only the cap is left.
    flat_out = _speed(prof, mu_lat_aero_k=2.0e-3)
    np.testing.assert_allclose(flat_out, V_CAP)


def test_open_path_does_not_couple_its_end_to_its_start():
    """A hairpin at the start of an open path does not slow its far end."""
    bend = circle_xyz(HAIRPIN_RADIUS, 32)[:9]  # a quarter of a 30 m circle
    tangent = np.array([-1.0, 0.0, 0.0])  # heading at the end of the quarter
    straight = straight_xyz(bend[-1], bend[-1] + 600.0 * tangent, 101)[1:]
    prof = compute_profile(parse_pth_bytes(build_pth(np.vstack([bend, straight]), loop=False)))
    assert not prof.closed
    v = _speed(prof)
    v_bend = math.sqrt(MU_LAT * GRAVITY * HAIRPIN_RADIUS)
    assert v[:8].min() == pytest.approx(v_bend, rel=0.02)
    assert v[-1] == pytest.approx(V_CAP)
    # Steady acceleration out of the bend up to the cap, nothing braking
    # for a corner "after" the end of the path.
    assert (np.diff(v[8:]) >= -1e-9).all()


def test_profiles_too_short_give_zeros():
    empty = compute_profile(parse_pth_bytes(build_pth(np.zeros((0, 3)), loop=False)))
    assert compute_target_speed(empty).size == 0
