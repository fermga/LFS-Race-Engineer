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
    assert tracker.delta_ms(node=100, elapsed_ms=10_000) == 0


def test_invalid_lap_just_resets_buffer() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(0, 0), (100, 10_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(0)  # invalid
    assert tracker.best_lap_ms is None
    tracker.complete_lap(20_000)  # and nothing is left of it for the next one
    assert tracker.best_lap_ms is None


def test_the_first_time_at_each_node_is_the_one_that_counts() -> None:
    tracker = NodeDeltaTracker()
    # The car stands at node 42 and slides back before it goes on.
    for node, t in [(0, 0), (42, 1_000), (42, 1_200), (39, 1_900), (41, 2_500), (100, 8_000)]:
        tracker.record(node=node, elapsed_ms=t, speed_ms=t / 100)
    tracker.complete_lap(9_000)
    assert tracker.delta_ms(node=42, elapsed_ms=1_000) == 0
    assert tracker.speed_delta_ms(node=42, speed_ms=10.0) == 0.0
    assert tracker.delta_ms(node=71, elapsed_ms=4_500) == 0


def test_beyond_the_first_and_the_last_node_the_delta_keeps_theirs() -> None:
    tracker = NodeDeltaTracker()
    for node, t in [(4, 1_000), (90, 9_000)]:
        tracker.record(node=node, elapsed_ms=t)
    tracker.complete_lap(10_000)
    assert tracker.delta_ms(node=2, elapsed_ms=1_500) == 500
    assert tracker.delta_ms(node=95, elapsed_ms=8_500) == -500


def _nodes(tracker: NodeDeltaTracker, first: int, last: int, clock: int, step: int = 100) -> int:
    """Pass every node from ``first`` to ``last``, one each ``step`` ms; the clock after them."""
    for node in range(first, last + 1):
        tracker.record(node=node, elapsed_ms=clock, speed_ms=50.0)
        clock += step
    return clock


def test_a_lap_that_began_in_the_middle_is_not_a_reference() -> None:
    """The capture starts at node 300 of 500, and LFS then gives the time of the whole lap.

    The delta of the lap after it was the time driven before node 300.
    """
    tracker = NodeDeltaTracker()
    _nodes(tracker, 300, 499, 0)
    tracker.complete_lap(50_000)
    assert tracker.best_lap_ms is None
    assert tracker.delta_ms(node=100, elapsed_ms=10_000) is None

    _nodes(tracker, 0, 499, 0)
    tracker.complete_lap(50_000)
    assert tracker.best_lap_ms == 50_000
    assert tracker.delta_ms(node=100, elapsed_ms=10_300) == 300


def test_the_run_from_the_grid_to_the_line_is_not_the_end_of_the_lap() -> None:
    """The nodes before the line kept the times of the launch: the delta ended at a whole lap."""
    tracker = NodeDeltaTracker()
    clock = _nodes(tracker, 480, 499, 0, step=200)  # 4 s from the grid to the line
    clock = _nodes(tracker, 0, 499, clock)
    tracker.complete_lap(clock + 800)  # from the green light, before the car moved

    assert tracker.delta_ms(node=490, elapsed_ms=49_000) == 0
    # It counts from the line, as the delta by the ruler does.
    assert tracker.delta_ms(node=10, elapsed_ms=1_000) == 0


@pytest.mark.parametrize("late_ms", [0, 60, 250])
def test_the_two_packets_of_a_crossing_can_come_in_any_order(late_ms) -> None:
    """For a moment the delta was a whole lap: +75 s, or -75 s."""
    tracker = NodeDeltaTracker()
    _nodes(tracker, 0, 499, 0)
    tracker.complete_lap(50_000)
    assert tracker.delta_ms(node=20, elapsed_ms=2_100) == 100

    # The position crosses the line first and the IS_LAP comes later.
    _nodes(tracker, 0, 499, 100)
    tracker.record(node=0, elapsed_ms=50_100)
    assert abs(tracker.delta_ms(node=0, elapsed_ms=50_100)) <= 100
    tracker.record(node=1, elapsed_ms=50_100 + late_ms)
    assert abs(tracker.delta_ms(node=1, elapsed_ms=50_100 + late_ms)) <= 300

    # Or the IS_LAP comes first, and the position is still that of the lap before.
    before = tracker.delta_ms(node=1, elapsed_ms=50_100 + late_ms)
    tracker.complete_lap(50_300)
    tracker.record(node=499, elapsed_ms=late_ms)
    assert tracker.delta_ms(node=499, elapsed_ms=late_ms) == before
    tracker.record(node=20, elapsed_ms=2_050)
    assert tracker.delta_ms(node=20, elapsed_ms=2_050) == 50
