"""When something happened, from what comes of it late and unevenly."""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.clocks import ClockMap, EvenTimes


def test_a_reading_that_comes_late_is_still_of_its_own_moment():
    clock = ClockMap()
    late = [0.012, 0.003, 0.018, 0.0, 0.009, 0.015]
    ours = [clock.ours(n / 100, 700.0 + n / 100 + by) for n, by in enumerate(late)]
    # The least late one says how far apart the clocks are, from there on.
    assert ours == pytest.approx([700.012, 700.013, 700.023, 700.03, 700.04, 700.05])


def test_the_clocks_are_compared_again_after_the_other_one_stood_still():
    clock = ClockMap(broken_s=0.25)
    clock.ours(1.0, 501.0)
    assert clock.ours(1.1, 501.3) == pytest.approx(501.1)  # late, but not that late
    # The game was paused for five seconds: its clock was too.
    assert clock.ours(1.2, 506.2) == pytest.approx(506.2)
    assert clock.ours(1.3, 506.32) == pytest.approx(506.3)
    # LFS was started again, and counts from nothing.
    assert clock.ours(0.0, 520.0) == pytest.approx(520.0)


def test_a_clock_that_runs_a_little_slower_is_followed():
    """It is behind by a millisecond more each second. Only the last readings count."""
    clock = ClockMap(keep=100)
    for n in range(5000):
        real = 100.0 + n / 100
        ours = clock.ours(0.999 * n / 100, real)
    assert ours == pytest.approx(real, abs=0.0015)


def _heard(late: list[float], every_s: float = 0.1) -> list[float]:
    times = EvenTimes()
    return [times.heard(20.0 + n * every_s + by, every_s) for n, by in enumerate(late)]


def test_what_happens_at_even_times_is_put_back_at_them():
    ours = _heard([0.02, 0.0, 0.023, 0.011, 0.0, 0.019])
    assert ours == pytest.approx([20.02, 20.1, 20.2, 20.3, 20.4, 20.5])


def test_more_than_one_report_can_be_of_the_same_moment():
    times = EvenTimes()
    first = [times.heard(at, 0.1) for at in (5.0, 5.001, 5.002)]
    second = [times.heard(at, 0.1) for at in (5.115, 5.116)]
    assert first == pytest.approx([5.0, 5.0, 5.0]) and second == pytest.approx([5.1, 5.1])


def test_a_report_that_never_came_leaves_its_place_empty():
    times = EvenTimes()
    assert [times.heard(at, 0.1) for at in (5.0, 5.112, 5.318)] == pytest.approx([5.0, 5.1, 5.3])


def test_nothing_happened_later_than_we_heard_of_it():
    times = EvenTimes()
    times.heard(5.0, 0.1)
    # After a while the other clock is not where it was: here it is ahead.
    assert times.heard(5.085, 0.1) == 5.085


def test_the_moments_start_again_after_a_silence_or_with_another_interval():
    times = EvenTimes()
    times.heard(5.0, 0.1)
    assert times.heard(65.043, 0.1) == pytest.approx(65.043)
    assert times.heard(65.15, 0.1) == pytest.approx(65.143)
    assert times.heard(65.33, 0.2) == pytest.approx(65.33)
    assert times.heard(65.54, 0.2) == pytest.approx(65.53)


def test_without_an_interval_a_thing_happens_when_we_hear_of_it():
    times = EvenTimes()
    assert [times.heard(at, 0.0) for at in (5.0, 5.13, 5.2)] == [5.0, 5.13, 5.2]
