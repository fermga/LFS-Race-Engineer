"""Tests for the multi-mode lap-average helper."""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.lap_averages import (
    CLEAN_THRESHOLD,
    clean_lap_numbers,
    compute_lap_averages,
    lap_trend,
    mean_lap_time,
    pit_lap_numbers,
    stint_lap_numbers,
)


def test_empty_returns_none_triplet() -> None:
    out = compute_lap_averages([])
    assert out == {"stint": None, "clean": None, "total": None}


def test_total_is_arithmetic_mean() -> None:
    out = compute_lap_averages([90_000, 92_000, 91_000])
    assert out["total"] == 91_000


def test_clean_excludes_laps_above_103pct() -> None:
    best = 90_000
    slow = int(best * CLEAN_THRESHOLD) + 500  # outside threshold
    keep = int(best * CLEAN_THRESHOLD) - 500  # inside threshold
    out = compute_lap_averages([best, keep, slow, best])
    # slow lap excluded → mean of [best, keep, best]
    expected = round((best + keep + best) / 3)
    assert out["clean"] == expected


def test_stint_excludes_lap1_pit_in_and_outlap() -> None:
    # 6 laps: L1 out-lap, L2 flying, L3 flying, L4 in-lap (pit),
    # L5 out-lap (post-pit), L6 flying.
    laps = [95_000, 90_000, 90_500, 96_000, 95_500, 90_200]
    out = compute_lap_averages(laps, pit_laps=[4, 5])
    # stint keeps L2, L3, L6
    expected = round((90_000 + 90_500 + 90_200) / 3)
    assert out["stint"] == expected
    # total includes everything
    assert out["total"] == round(sum(laps) / len(laps))


def test_stint_none_when_only_lap1() -> None:
    out = compute_lap_averages([90_000])
    assert out["stint"] is None
    assert out["total"] == 90_000
    assert out["clean"] == 90_000


def test_a_lap_without_a_time_is_skipped_but_keeps_its_number() -> None:
    # Laps 1 and 2 have no usable time. They are left out of the means, and
    # laps 3 and 4 are still laps 3 and 4 (this test used to pin the
    # opposite: the remaining laps were renumbered, so lap 3 was dropped
    # from the stint as if it were lap 1).
    out = compute_lap_averages([0, -5, 90_000, 91_000])
    assert out["total"] == 90_500
    assert out["stint"] == 90_500
    assert out["clean"] == 90_500


def test_pit_lap_numbers_point_at_the_right_laps_when_a_time_is_missing() -> None:
    # Lap 2 has no time; the stop was at the end of lap 4.
    laps = [95_000, 0, 90_000, 97_000, 96_000, 90_400]
    out = compute_lap_averages(laps, pit_laps=[4, 5])
    assert out["stint"] == round((90_000 + 90_400) / 2)  # laps 3 and 6


def test_stint_laps_are_all_but_out_laps_and_pit_laps() -> None:
    assert stint_lap_numbers(6, out_laps=[1], pit_laps=[4, 5]) == [2, 3, 6]
    assert stint_lap_numbers(3) == [1, 2, 3]
    assert stint_lap_numbers(0) == []
    # A drive-through takes one lap alone, and a lap beyond the last is nobody's.
    assert stint_lap_numbers(6, out_laps=[1], pit_laps=[3, 6, 7]) == [2, 4, 5]


def test_the_laps_of_a_stop_are_the_lap_into_the_pits_and_the_lap_out_of_them() -> None:
    """Which two they are depends on the side of the finish line the box is on.

    The stop was taken for the end of a lap in the files and for its start
    in the live data: each was right on one side of the line only.
    """
    # Box before the line: the stop ends lap 4, and lap 5 starts in the pit lane.
    assert pit_lap_numbers({4: 0.97}) == {4, 5}
    # Box after the line: lap 3 ended in the pit lane, and the stop opens lap 4.
    assert pit_lap_numbers({4: 0.03}) == {3, 4}
    assert pit_lap_numbers({4: None}) == {4, 5}, "as before, where the place is not known"
    assert pit_lap_numbers({2: 0.9, 6: 0.1}) == {2, 3, 5, 6}
    assert pit_lap_numbers({}) == set()


def test_a_lap_that_does_not_follow_on_is_not_the_other_lap_of_a_stop() -> None:
    """Laps 3, 7 and 8 of a session ticked by hand: the stop of lap 3 took lap 7 with it."""
    assert pit_lap_numbers({1: 0.97}, [3, 7, 8]) == {1}
    assert pit_lap_numbers({2: 0.03}, [3, 7, 8]) == {2}
    assert pit_lap_numbers({2: 0.97}, [3, 7, 8]) == {2, 3}
    assert pit_lap_numbers({2: 0.97}, [None, None, None]) == {2, 3}
    assert pit_lap_numbers({3: 0.97}, [3, 7, 8]) == {3}, "no lap after the last"


def test_clean_laps_are_within_103_percent_of_the_best_lap_left_in() -> None:
    times = [90.0, 92.0, 93.5, None, float("nan"), 91.0]
    assert clean_lap_numbers(times) == [1, 2, 6]  # 93.5 is 3.9 % off
    # Without lap 1 the best is 91.0, and 93.5 is within 103 % of it.
    assert clean_lap_numbers(times, excluded=[1]) == [2, 3, 6]
    assert clean_lap_numbers([None, 0.0]) == []
    assert clean_lap_numbers([]) == []


def test_mean_lap_time_ignores_laps_without_a_time() -> None:
    times = [90.0, None, 94.0]
    assert mean_lap_time(times, [1, 2, 3]) == 92.0
    assert mean_lap_time(times, [2]) is None
    assert mean_lap_time(times, [7]) is None


@pytest.mark.parametrize(
    ("times", "trend"),
    [
        ((90.0, 90.2, 90.4, 90.6, 90.8), 0.2),
        ((90.8, 90.6, 90.4, 90.2), -0.2),
        # Only the last five count, whatever the stint was like before.
        ((95.0, 94.0, 90.0, 90.0, 90.0, 90.0, 90.0), 0.0),
        # A spoilt lap is left out, and the others keep their numbers.
        ((90.0, 90.2, 120.0, 90.6, 90.8), 0.2),
        ((90.0, 90.2, 120.0, 90.6, 120.0), None),
        ((90.0, 90.2, 90.4), None),
        ((), None),
    ],
)
def test_the_trend_is_the_slope_of_the_last_clean_laps(times, trend) -> None:
    found = lap_trend(list(enumerate(times, start=7)))
    assert found == (None if trend is None else pytest.approx(trend))


def test_the_trend_starts_again_after_a_stop() -> None:
    before = [(n, 95.0 + n) for n in range(1, 9)]
    after = [(n, 90.0 + 0.1 * n) for n in range(11, 15)]
    assert lap_trend(before + after[:3]) is None
    assert lap_trend(before + after) == pytest.approx(0.1)
