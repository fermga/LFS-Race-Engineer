"""Tests for :mod:`lfs_telemetry.telemetry.fuel_tracker`."""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.fuel_tracker import FuelTracker


def _drive(ft: FuelTracker, start_pct: float, end_pct: float, readings: int = 50) -> None:
    """Readings of a stretch of driving, the level falling evenly."""
    for i in range(1, readings + 1):
        ft.observe_fuel(start_pct + (end_pct - start_pct) * i / readings)


def test_no_estimate_before_first_lap():
    ft = FuelTracker()
    ft.observe_fuel(50.0)
    assert ft.avg_burn_pct_per_lap is None
    assert ft.laps_remaining(50.0) is None


def test_burn_per_lap_simple():
    ft = FuelTracker(window=3)
    ft.observe_lap(50.0)  # initial
    ft.observe_lap(48.0)  # 2.0 burn
    ft.observe_lap(46.0)  # 2.0 burn
    assert abs(ft.avg_burn_pct_per_lap - 2.0) < 1e-9
    assert abs(ft.laps_remaining(46.0) - 23.0) < 1e-9


def test_window_limits_history():
    ft = FuelTracker(window=2)
    ft.observe_lap(60.0)
    ft.observe_lap(58.0)  # 2
    ft.observe_lap(54.0)  # 4
    ft.observe_lap(50.0)  # 4
    # window=2 → average over last two: (4+4)/2 = 4
    assert abs(ft.avg_burn_pct_per_lap - 4.0) < 1e-9


def test_the_stretch_before_the_first_crossing_is_not_a_lap():
    """ERR-23: joining at 70 % of a lap, its last 30 % counted as a whole lap.

    4 % per lap and 1.2 % burnt before the line: the range was 3.3 times
    too long after the first crossing.
    """
    ft = FuelTracker()
    ft.observe_fuel(50.0)  # the capture starts here, somewhere on the track
    _drive(ft, 50.0, 48.8)
    ft.observe_lap(48.8)  # the first finish crossing

    assert ft.avg_burn_pct_per_lap is None, "1.2 % is not the burn of a lap"
    assert ft.laps_remaining(48.8) is None

    _drive(ft, 48.8, 44.8)
    ft.observe_lap(44.8)

    assert ft.avg_burn_pct_per_lap == pytest.approx(4.0)
    assert ft.laps_remaining(44.8) == pytest.approx(11.2)


def test_a_lap_with_a_refuel_is_left_out_of_the_mean():
    """ERR-23: it used to enter the mean as no burn at all, or as a small one."""
    ft = FuelTracker()
    ft.observe_lap(40.0)
    _drive(ft, 40.0, 38.0)
    ft.observe_lap(38.0)  # 2 burn
    _drive(ft, 38.0, 37.0)
    ft.observe_fuel(38.5)  # a pit stop: 1.5 % go in, less than the lap burns
    _drive(ft, 38.5, 37.5)
    ft.observe_lap(37.5)  # 0.5 % less than a lap ago, which is not its burn
    _drive(ft, 37.5, 35.5)
    ft.observe_lap(35.5)  # 2 burn

    assert ft.avg_burn_pct_per_lap == pytest.approx(2.0)
    assert list(ft._per_lap_burn_pct) == pytest.approx([2.0, 2.0])


def test_refuel_seen_only_at_the_line_is_left_out_too():
    ft = FuelTracker()
    ft.observe_lap(40.0)
    ft.observe_lap(38.0)  # 2 burn
    ft.observe_lap(80.0)  # refuel → ignore
    ft.observe_lap(78.0)  # 2 burn
    assert abs(ft.avg_burn_pct_per_lap - 2.0) < 1e-9


def test_a_jump_down_of_the_level_is_not_consumption():
    """Another setup loaded in the garage, with less fuel."""
    ft = FuelTracker()
    ft.observe_lap(60.0)
    _drive(ft, 60.0, 59.0)
    ft.observe_fuel(20.0)
    _drive(ft, 20.0, 19.0)
    ft.observe_lap(19.0)

    assert ft.avg_burn_pct_per_lap is None


def test_a_lap_that_was_not_driven_whole_only_moves_the_reference():
    ft = FuelTracker()
    ft.observe_lap(50.0)
    ft.observe_lap(49.5, complete=False)  # a lap with a hole in it
    assert ft.avg_burn_pct_per_lap is None
    ft.observe_lap(47.5)
    assert ft.avg_burn_pct_per_lap == pytest.approx(2.0)


def test_reset_starts_again_from_nothing():
    """ERR-23: a new session used to burn "old fuel minus new fuel" in its first lap."""
    ft = FuelTracker()
    ft.observe_lap(30.0)
    ft.observe_lap(27.0)
    assert ft.avg_burn_pct_per_lap == pytest.approx(3.0)

    ft.reset()

    assert ft.avg_burn_pct_per_lap is None
    assert ft.laps_remaining(90.0) is None
    ft.observe_fuel(90.0)  # the new session, with a full tank
    ft.observe_lap(89.0)  # its first crossing: a reference, not a burn of -59
    assert ft.avg_burn_pct_per_lap is None
    ft.observe_lap(87.0)
    assert ft.avg_burn_pct_per_lap == pytest.approx(2.0)


def test_hidden_fuel_is_unknown_not_a_level():
    """A host that hides the fuel: the reading is ``None``."""
    ft = FuelTracker()
    ft.observe_lap(50.0)
    ft.observe_lap(None)
    ft.observe_lap(46.0)  # two laps since the last known level
    assert ft.avg_burn_pct_per_lap is None
    ft.observe_fuel(45.0)
    ft.observe_fuel(None)
    ft.observe_fuel(44.5)
    ft.observe_lap(44.0)  # the level was unknown for part of this lap
    assert ft.avg_burn_pct_per_lap is None
    ft.observe_lap(42.0)
    assert ft.avg_burn_pct_per_lap == pytest.approx(2.0)
    assert ft.laps_remaining(None) is None


def test_laps_remaining_zero_burn_safe():
    ft = FuelTracker()
    ft.observe_lap(50.0)
    ft.observe_lap(50.0)  # zero burn → not added
    assert ft.avg_burn_pct_per_lap is None
    assert ft.laps_remaining(50.0) is None


def test_the_margin_of_a_race_is_reckoned_from_the_last_crossing():
    ft = FuelTracker()
    assert ft.margin_laps(3) is None  # nothing is known yet
    ft.observe_lap(50.0)  # the first crossing
    assert ft.margin_laps(3) is None  # no burn of a whole lap yet
    ft.observe_fuel(49.0)
    ft.observe_lap(48.0)  # 2 % a lap, 48 % on board: fuel for 24 laps
    assert ft.margin_laps(4) == pytest.approx(20.0)
    assert ft.margin_laps(30) == pytest.approx(-6.0)  # six laps short
    assert ft.margin_laps(None) is None  # not a race over a number of laps

    # Along the lap the fuel falls and the laps to go do not: the margin
    # stays where it was at the line instead of sinking and jumping back.
    ft.observe_fuel(47.2)
    assert ft.laps_remaining(47.2) == pytest.approx(23.6)
    assert ft.margin_laps(4) == pytest.approx(20.0)


def test_no_margin_in_a_lap_in_which_fuel_went_in():
    ft = FuelTracker()
    ft.observe_lap(50.0)
    ft.observe_lap(48.0)
    ft.observe_fuel(47.0)
    ft.observe_fuel(80.0)  # a pit stop: the reading of the line is of another tank
    assert ft.margin_laps(10) is None
    ft.observe_lap(79.0)
    assert ft.margin_laps(10) == pytest.approx(79.0 / 2.0 - 10)
