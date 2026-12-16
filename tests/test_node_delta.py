"""Unit tests for :mod:`lfs_telemetry.telemetry.node_delta`."""

from __future__ import annotations

import itertools
import math

import pytest

from lfs_telemetry.telemetry.node_delta import LapDeltaTracker, NodeDeltaTracker

# ---------------------------------------------------------------------------
# By the track ruler (the car that sends OutSim)
# ---------------------------------------------------------------------------

TRACK_M = 3300.0


def _lap(slow_by: float = 1.0, *, hz: int = 100) -> list[tuple[float, float, float]]:
    """``(position m, time ms, speed m/s)`` of a lap with fast and slow parts.

    The speed swings between 12 and 60 m/s along the lap (a slow corner
    every 825 m) and is divided by ``slow_by``. One sample every
    ``1 / hz`` seconds, the first one a little after the line.
    """
    samples = []
    position, time_ms, dt = 0.3, 0.0, 1.0 / hz
    while position < TRACK_M:
        speed = (36.0 + 24.0 * math.cos(position / TRACK_M * 8.0 * math.pi)) / slow_by
        samples.append((position, time_ms, speed))
        position += speed * dt
        time_ms += dt * 1000.0
    return samples


def _drive(tracker: LapDeltaTracker, lap: int, samples, *, t0: float = 0.0) -> None:
    for position, time_ms, speed in samples:
        tracker.record(lap, position, t0 + time_ms, speed)


def test_replaying_the_best_lap_at_10_hz_gives_no_delta_anywhere() -> None:
    """The acceptance of ERR-15: no sawtooth between two points of the reference."""
    best = _lap()
    tracker = LapDeltaTracker()
    _drive(tracker, 1, best)
    assert tracker.end_lap(1, 110_000, complete=True)

    replay = best[::10]  # the same lap, seen ten times a second
    t0 = 500_000.0
    deltas = []
    for position, time_ms, speed in replay:
        tracker.record(2, position, t0 + time_ms, speed)
        deltas.append(tracker.delta_ms(2, position, t0 + time_ms))

    assert len(deltas) > 900
    assert set(deltas) == {0}
    assert tracker.speed_delta_ms(replay[400][0], replay[400][2]) == pytest.approx(0.0)


def test_the_delta_is_exact_between_two_samples_of_the_reference() -> None:
    """A replay that never lands on a sample of the best lap still reads 0."""
    best = _lap()
    tracker = LapDeltaTracker()
    _drive(tracker, 1, best)
    tracker.end_lap(1, 110_000, complete=True)

    # The same drive seen at other instants: 40 % of the way from one
    # sample of the best lap to the next, about seven times a second.
    deltas = []
    for (p0, t0, v0), (p1, t1, _v1) in zip(best[::14], best[1::14], strict=False):
        position, time_ms = p0 + 0.4 * (p1 - p0), t0 + 0.4 * (t1 - t0)
        tracker.record(2, position, time_ms, v0)
        deltas.append(tracker.delta_ms(2, position, time_ms))

    assert len(deltas) > 600
    assert set(deltas) == {0}


def test_a_slower_lap_loses_time_steadily() -> None:
    tracker = LapDeltaTracker()
    _drive(tracker, 1, _lap())
    tracker.end_lap(1, 110_000, complete=True)

    slower = _lap(slow_by=1.02)
    seen = []
    for position, time_ms, speed in slower:
        tracker.record(2, position, time_ms, speed)
        seen.append(tracker.delta_ms(2, position, time_ms))

    assert seen[0] == 0
    assert all(b >= a - 1 for a, b in itertools.pairwise(seen)), "never a step back"
    assert seen[-1] == pytest.approx(0.02 * slower[-1][1] / 1.02, abs=15)


def test_no_delta_before_a_complete_lap() -> None:
    tracker = LapDeltaTracker()
    _drive(tracker, 1, _lap()[:500])

    assert tracker.delta_ms(1, 100.0, 5_000.0) is None
    assert not tracker.has_reference


def test_a_lap_that_is_not_complete_is_never_the_reference() -> None:
    """A lap cut short, or with a hole, has no time for part of the track."""
    tracker = LapDeltaTracker()
    _drive(tracker, 1, _lap()[:3000])

    assert tracker.end_lap(1, 30_000, complete=False) is False
    assert not tracker.has_reference
    assert tracker.best_lap_ms is None


def test_only_a_faster_lap_replaces_the_reference() -> None:
    tracker = LapDeltaTracker()
    _drive(tracker, 1, _lap())
    assert tracker.end_lap(1, 110_000, complete=True)
    _drive(tracker, 2, _lap(slow_by=1.05))
    assert tracker.end_lap(2, 115_500, complete=True) is False
    _drive(tracker, 3, _lap(slow_by=0.97))
    assert tracker.end_lap(3, 106_700, complete=True)

    assert tracker.best_lap_ms == 106_700


def test_without_an_official_time_the_laps_are_ranked_by_what_they_took() -> None:
    """A capture without InSim has no IS_LAP: the samples say how long the lap was."""
    tracker = LapDeltaTracker()
    slow = _lap(slow_by=1.05)
    _drive(tracker, 1, slow)
    assert tracker.end_lap(1, None, complete=True)
    assert tracker.best_lap_ms == round(slow[-1][1])
    fast = _lap()
    _drive(tracker, 2, fast)
    assert tracker.end_lap(2, None, complete=True)
    assert tracker.best_lap_ms == round(fast[-1][1])


def test_standing_still_or_reversing_keeps_the_first_time_at_each_point() -> None:
    tracker = LapDeltaTracker()
    tracker.record(1, 10.0, 1_000.0)
    tracker.record(1, 20.0, 2_000.0)
    tracker.record(1, 20.0, 3_000.0)  # stopped
    tracker.record(1, 15.0, 4_000.0)  # rolled back
    tracker.record(1, 30.0, 5_000.0)
    tracker.end_lap(1, 60_000, complete=True)

    tracker.record(2, 10.0, 0.0)
    assert tracker.delta_ms(2, 20.0, 1_000.0) == 0
    assert tracker.delta_ms(2, 25.0, 2_500.0) == 0  # half way from 2.0 s to 5.0 s


def test_a_discarded_lap_leaves_nothing_behind() -> None:
    tracker = LapDeltaTracker()
    _drive(tracker, 1, _lap()[:100])
    tracker.discard(1)

    assert tracker.end_lap(1, 110_000, complete=True) is False


# ---------------------------------------------------------------------------
# By path node (a capture without the ruler)
# ---------------------------------------------------------------------------


def test_no_delta_before_first_complete_lap() -> None:
    tracker = NodeDeltaTracker()
    tracker.record(node=10, elapsed_ms=1_000)
    tracker.record(node=20, elapsed_ms=2_000)
    assert tracker.delta_ms(node=15, elapsed_ms=1_500) is None


def test_delta_zero_on_pb_lap_replay() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(0, 0), (50, 5_000), (100, 10_000), (150, 15_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(15_000)
    # Re-driving at exactly the same pace → zero delta at known nodes
    # and at interpolated nodes.
    assert tracker.delta_ms(node=50, elapsed_ms=5_000) == 0
    # Halfway between node 50 (5s) and node 100 (10s): expect 7.5s.
    assert tracker.delta_ms(node=75, elapsed_ms=7_500) == 0


def test_positive_delta_when_slower() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(0, 0), (100, 10_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(20_000)
    # On lap 2 we are 300 ms slower at node 50 (best interpolated 5s).
    assert tracker.delta_ms(node=50, elapsed_ms=5_300) == 300


def test_negative_delta_when_faster() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(0, 0), (100, 10_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(20_000)
    assert tracker.delta_ms(node=50, elapsed_ms=4_700) == -300


def test_pb_only_replaced_when_faster() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(0, 0), (100, 10_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(20_000)
    # Slower lap: PB stays.
    for node, t in [(0, 0), (100, 11_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(22_000)
    assert tracker.best_lap_ms == 20_000
    assert tracker.best_node_to_ms[100] == 10_000


def test_invalid_lap_just_resets_buffer() -> None:
    tracker = NodeDeltaTracker()
    tracker.record(node=10, elapsed_ms=500)
    tracker.complete_lap(0)  # invalid
    assert tracker.best_lap_ms is None
    assert tracker._cur_node_to_ms == {}


def test_record_keeps_minimum_elapsed_per_node() -> None:
    tracker = NodeDeltaTracker()
    tracker.record(node=42, elapsed_ms=1_000)
    tracker.record(node=42, elapsed_ms=1_200)  # later tick same node
    tracker.complete_lap(2_000)
    assert tracker.best_node_to_ms[42] == 1_000


def test_delta_extrapolates_with_endpoints() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(10, 1_000), (90, 9_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(10_000)
    # Node 5 < first known key 10 → use endpoint 1_000.
    assert tracker.delta_ms(node=5, elapsed_ms=1_500) == 500
    # Node 95 > last known key 90 → use endpoint 9_000.
    assert tracker.delta_ms(node=95, elapsed_ms=8_500) == -500


def test_ghost_node_returns_none_before_first_lap() -> None:
    tracker = NodeDeltaTracker()
    assert tracker.ghost_node_at(elapsed_ms=1_000) is None


def test_ghost_node_finds_closest_pb_node() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(0, 0), (50, 5_000), (100, 10_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(10_000)
    # Exact match.
    assert tracker.ghost_node_at(elapsed_ms=5_000) == 50
    # Closer to node 50 than to node 100.
    assert tracker.ghost_node_at(elapsed_ms=6_000) == 50
    # Closer to node 100.
    assert tracker.ghost_node_at(elapsed_ms=9_500) == 100


def test_ghost_node_negative_elapsed_returns_none() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(0, 0), (10, 1_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(1_000)
    assert tracker.ghost_node_at(elapsed_ms=-1) is None
