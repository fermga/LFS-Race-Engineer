"""Lap comparison on the lap axis (ERR-13)."""

from __future__ import annotations

import numpy as np
import pytest

from lfs_telemetry.telemetry import LapComparison, LapTelemetry
from tests.lap_builders import LENGTH, as_lap, drive, flying_lap, row_at, wavy_speed
from tests.synth import real_lap_csv


def test_two_copies_of_a_lap_trimmed_differently_give_delta_zero_everywhere():
    # One lap, with 80 m of track on each side. Speed varies a lot along it.
    run = flying_lap(margin_m=80.0)
    before_the_line = as_lap(run.iloc[row_at(run, -65.0) : -10])
    after_the_line = as_lap(run.iloc[row_at(run, 10.0) : row_at(run, LENGTH + 35.0)])
    assert before_the_line.axis.position_m[0] == pytest.approx(-65.0, abs=0.5)
    assert after_the_line.axis.position_m[0] == pytest.approx(10.0, abs=0.5)

    for ref, cand in ((before_the_line, after_the_line), (after_the_line, before_the_line)):
        cmp = LapComparison.from_laps(ref, cand, n_points=2000)
        grid = cmp.distance_grid_m
        assert grid.size == 2000
        # The grid is the stretch both files hold, inside the lap.
        assert grid[0] == pytest.approx(after_the_line.axis.position_m[0])
        assert grid[-1] == pytest.approx(LENGTH, abs=0.05)
        np.testing.assert_allclose(cmp.delta_time_s, 0.0, atol=1e-9)
        assert cmp.total_delta_s == pytest.approx(0.0, abs=1e-9)


def test_laps_are_aligned_on_the_ruler_not_on_the_metres_travelled():
    # Same lap; in the second file the car "travelled" 4 % further (a wider
    # line): at every point of the track it is still at the same time.
    tidy = as_lap(flying_lap(line_factor=1.0))
    wide = as_lap(flying_lap(line_factor=1.04))
    cmp = LapComparison.from_laps(tidy, wide)
    np.testing.assert_allclose(cmp.delta_time_s, 0.0, atol=1e-9)
    assert cmp.distance_grid_m[-1] == pytest.approx(LENGTH, abs=0.05)


def test_a_slower_lap_loses_time_all_along_and_ends_at_the_lap_time_gap():
    fast = as_lap(flying_lap())
    slow = as_lap(flying_lap(speed=lambda s: wavy_speed(s, scale=0.95)))
    cmp = LapComparison.from_laps(fast, slow, n_points=500)

    delta = cmp.delta_time_s
    assert delta[0] == 0.0 and np.all(np.diff(delta) > 0)
    line = cmp.distance_grid_m[-1]  # the next crossing of the line
    assert line == pytest.approx(LENGTH, abs=0.05)
    fast_time = float(fast.progress.time_at(line))
    slow_time = float(slow.progress.time_at(line))
    assert cmp.total_delta_s == pytest.approx(slow_time - fast_time, abs=1e-9)
    assert cmp.total_delta_s == pytest.approx(fast_time * (1 / 0.95 - 1), rel=0.01)
    assert cmp.summary["max_loss_s"] == pytest.approx(cmp.total_delta_s)


def test_the_grid_is_the_lap_unless_asked_for_the_stretches_around_it():
    a = as_lap(flying_lap(margin_m=60.0))
    b = as_lap(flying_lap(margin_m=40.0))

    lap_only = LapComparison.from_laps(a, b).distance_grid_m
    assert lap_only[0] == 0.0
    assert lap_only[-1] == pytest.approx(LENGTH, abs=0.05)

    everything = LapComparison.from_laps(a, b, restrict_post_line=False).distance_grid_m
    assert everything[0] == pytest.approx(-40.0, abs=0.5)
    assert everything[-1] == pytest.approx(LENGTH + 40.0, abs=0.5)


def test_the_first_lap_of_a_race_compares_with_a_flying_lap():
    # The same drive stored twice: as the first lap of a race (from the grid,
    # with the travelled distance at 0, as LFS reports it) and as a flying lap
    # that starts 20 m before the line.
    run = drive(start_m=-70.0, end_m=LENGTH + 30.0)
    first = as_lap(run.iloc[: row_at(run, LENGTH + 8.0)].assign(current_lap_dist_m=0.0))
    flying = as_lap(run.iloc[row_at(run, -20.0) :])
    assert not first.raw["current_lap_dist_m"].any() and first.axis.available
    cmp = LapComparison.from_laps(first, flying)

    assert cmp.distance_grid_m.size == cmp.n_points
    assert cmp.distance_grid_m[0] == 0.0  # the launch from the grid is not part of the lap
    assert cmp.distance_grid_m[-1] == pytest.approx(LENGTH, abs=0.05)
    np.testing.assert_allclose(cmp.delta_time_s, 0.0, atol=1e-9)


def test_channels_of_both_laps_are_read_at_the_same_points_of_the_track():
    a_frame = flying_lap(margin_m=50.0)
    b_frame = flying_lap(margin_m=20.0)
    for frame in (a_frame, b_frame):
        frame["marker"] = np.mod(frame["indexed_distance_m"], LENGTH)  # a channel = the position
    a, b = as_lap(a_frame), as_lap(b_frame)
    a._enriched_cache, b._enriched_cache = a.raw, b.raw

    overlay = LapComparison.from_laps(a, b, n_points=200).channel("marker")
    inside = (overlay.index > 1.0) & (overlay.index < LENGTH - 1.0)
    np.testing.assert_allclose(overlay["reference"][inside], overlay.index[inside], atol=1e-6)
    np.testing.assert_allclose(overlay["candidate"][inside], overlay.index[inside], atol=1e-6)


def test_no_position_means_no_comparison_instead_of_an_error():
    with_position = as_lap(flying_lap())
    without = as_lap(flying_lap().assign(indexed_distance_m=np.nan, current_lap_dist_m=np.nan))
    cmp = LapComparison.from_laps(with_position, without)
    assert cmp.distance_grid_m.size == 0
    assert cmp.delta_time_s.size == 0
    assert np.isnan(cmp.total_delta_s)
    assert cmp.channel("speed_ms", enriched=False).empty


def test_real_capture_lap_inside_the_session_file_matches_its_own_file():
    """The flying lap exists twice: as a file and inside the session file."""
    flying = LapTelemetry.from_csv(real_lap_csv("_lap01.csv"))
    session_path = next(
        p for p in real_lap_csv("_lap01.csv").parent.glob("*.csv") if "_lap" not in p.name
    )
    session = LapTelemetry.from_csv(session_path)

    cmp = LapComparison.from_laps(flying, session)
    assert cmp.distance_grid_m[0] == pytest.approx(7.29, abs=0.01)
    assert cmp.distance_grid_m[-1] == pytest.approx(3296.53, abs=0.05)
    np.testing.assert_allclose(cmp.delta_time_s, 0.0, atol=1e-6)


def test_real_capture_first_race_lap_against_the_flying_lap():
    first = LapTelemetry.from_csv(real_lap_csv("_lap00.csv"))
    flying = LapTelemetry.from_csv(real_lap_csv("_lap01.csv"))
    cmp = LapComparison.from_laps(first, flying)
    assert cmp.distance_grid_m.size == cmp.n_points
    assert np.isfinite(cmp.delta_time_s).all()
    # Line to line the flying lap was 0.59 s quicker over the common stretch.
    assert cmp.total_delta_s == pytest.approx(-0.586, abs=0.02)
