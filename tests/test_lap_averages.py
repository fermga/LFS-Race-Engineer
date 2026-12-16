"""Tests for the multi-mode lap-average helper."""

from __future__ import annotations

from lfs_telemetry.telemetry.lap_averages import (
    CLEAN_THRESHOLD,
    clean_lap_numbers,
    compute_lap_averages,
    mean_lap_time,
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
    out = compute_lap_averages(laps, pit_in_laps=[4])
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
    out = compute_lap_averages(laps, pit_in_laps=[4])
    assert out["stint"] == round((90_000 + 90_400) / 2)  # laps 3 and 6


def test_stint_laps_are_all_but_out_laps_and_in_laps() -> None:
    assert stint_lap_numbers(6, out_laps=[1], pit_in_laps=[4]) == [2, 3, 6]
    assert stint_lap_numbers(3) == [1, 2, 3]
    assert stint_lap_numbers(0) == []
    # Two stops in a row, and a stop on the last lap.
    assert stint_lap_numbers(6, out_laps=[1], pit_in_laps=[2, 3, 6]) == [5]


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
