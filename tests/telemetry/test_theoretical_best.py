"""Sectors on the lap axis and the one theoretical-best computation (RED-05)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import StintTelemetry, lap_sectors
from lfs_telemetry.telemetry.sectors import (
    TheoreticalBest,
    insim_split_distances_m,
    theoretical_best,
)
from tests.lap_builders import LENGTH, as_lap, drive, flying_lap, row_at

THIRD = LENGTH / 3.0


def fast_in(sector: int, *, base: float = 30.0, boost: float = 1.2):
    """Speed profile of a lap that is quicker in one third of the track."""

    def speed(position_m: float) -> float:
        inside = (position_m % LENGTH) // THIRD == sector
        return base * (boost if inside else 1.0)

    return speed


def test_sectors_start_at_the_line_wherever_the_file_was_cut():
    run = flying_lap(margin_m=40.0, speed=lambda s: 40.0)
    whole = as_lap(run)
    cut = as_lap(run.iloc[row_at(run, 8.0) :])  # starts 8 m after the line

    for lap in (whole, cut):
        sectors = lap_sectors(lap, boundaries_m=[400.0, 800.0])
        assert [s.start_d_m for s in sectors] == pytest.approx([0.0, 400.0, 800.0])
        assert sectors[-1].end_d_m == pytest.approx(LENGTH, abs=0.05)
        assert [s.time_s for s in sectors] == pytest.approx([10.0, 10.0, 5.0], abs=0.002)
    # Uniform sectors are thirds of the lap, not of what the file holds.
    assert [s.end_d_m for s in lap_sectors(cut)] == pytest.approx(
        [THIRD, 2 * THIRD, LENGTH], abs=0.05
    )


def test_each_sector_goes_to_the_lap_that_was_quickest_there():
    laps = [as_lap(flying_lap(speed=fast_in(k))) for k in range(3)]
    best = theoretical_best(laps)

    assert isinstance(best, TheoreticalBest)
    assert best.n_sectors == 3 and best.n_laps_used == 3
    assert best.best_sector_lap.tolist() == [0, 1, 2]
    np.testing.assert_allclose(best.edges_m, [0.0, THIRD, 2 * THIRD, LENGTH], atol=0.05)
    # A boosted third takes 1000/3 / 36 s, a normal one 1000/3 / 30 s.
    quick, normal = THIRD / 36.0, THIRD / 30.0
    np.testing.assert_allclose(best.best_sector_s, [quick] * 3, atol=0.02)
    assert best.theoretical_best_s == pytest.approx(3 * quick, abs=0.05)
    assert best.actual_best_s == pytest.approx(quick + 2 * normal, abs=0.05)
    assert best.gap_s == pytest.approx(2 * (normal - quick), abs=0.05)


def test_the_trace_of_the_theoretical_best_is_on_the_lap_axis():
    laps = [as_lap(flying_lap(speed=fast_in(k))) for k in range(3)]
    best = theoretical_best(laps)
    assert best is not None

    # (position, time) of the lap made of the best sectors.
    np.testing.assert_allclose(best.position_m, best.edges_m)
    assert best.time_s[0] == 0.0
    np.testing.assert_allclose(np.diff(best.time_s), best.best_sector_s)
    assert best.time_s[-1] == pytest.approx(best.theoretical_best_s)
    # Against lap 0 it gains nothing in the first third and then pulls away.
    gap = best.gap_to(0)
    assert gap[0] == 0.0 and gap[1] == pytest.approx(0.0, abs=1e-9)
    assert gap[2] < -1.0 and gap[3] < gap[2]
    lap_time = float(np.sum(best.sector_times_s[0]))
    assert gap[-1] == pytest.approx(best.theoretical_best_s - lap_time)


def test_a_lap_cut_short_cannot_win_the_sectors_its_file_does_not_hold():
    whole = as_lap(flying_lap(speed=lambda s: 30.0))
    # A much quicker lap, but the capture stopped at 600 m.
    stopped = drive(start_m=-30.0, end_m=LENGTH + 30.0, speed=lambda s: 45.0)
    stopped = as_lap(stopped.iloc[: row_at(stopped, 600.0)])
    best = theoretical_best([whole, stopped], include=[True, True])
    assert best is not None

    # Sectors are still thirds of the lap, not of the shorter file.
    np.testing.assert_allclose(best.edges_m, [0.0, THIRD, 2 * THIRD, LENGTH], atol=0.05)
    assert np.isfinite(best.sector_times_s[1, 0])
    assert np.isnan(best.sector_times_s[1, 1:]).all()
    assert best.best_sector_lap.tolist() == [1, 0, 0]
    # ... and it is not the fastest lap driven: it is not a whole lap.
    assert best.actual_best_s == pytest.approx(LENGTH / 30.0, abs=0.05)


def test_a_launch_from_the_grid_does_not_compete_unless_told_to():
    # Standing start: two seconds on the grid, then a (too) quick lap.
    launch = drive(start_m=-60.0, end_m=LENGTH + 10.0, speed=lambda s: 50.0)
    parked = launch.iloc[[0] * 200].assign(speed_ms=0.0, vel_y=0.0)
    parked = parked.assign(time_ms=launch["time_ms"].iloc[0] - 10 * np.arange(200, 0, -1))
    first = as_lap(pd.concat([parked, launch], ignore_index=True))
    flying = as_lap(flying_lap(speed=lambda s: 30.0))
    assert first.is_race_start and not flying.is_race_start

    default = theoretical_best([first, flying])
    assert default is not None
    assert default.took_part.tolist() == [False, True]
    assert default.best_sector_lap.tolist() == [1, 1, 1]
    assert np.isfinite(default.sector_times_s[0]).all()  # still measured, just not competing

    forced = theoretical_best([first, flying], include=[True, True])
    assert forced is not None and forced.best_sector_lap.tolist() == [0, 0, 0]

    with pytest.raises(ValueError, match="one entry per lap"):
        theoretical_best([first, flying], include=[True])


def test_no_usable_lap_gives_no_result_instead_of_zeros():
    blind = as_lap(flying_lap().assign(indexed_distance_m=np.nan, current_lap_dist_m=np.nan))
    assert theoretical_best([]) is None
    assert theoretical_best([blind]) is None
    assert lap_sectors(blind) == []

    seeing = as_lap(flying_lap(speed=lambda s: 30.0))
    best = theoretical_best([blind, seeing])
    assert best is not None
    assert best.took_part.tolist() == [False, True]
    assert np.isnan(best.sector_times_s[0]).all()
    # Nobody takes part: every figure is NaN, none is 0.
    nobody = theoretical_best([seeing], include=[False])
    assert nobody is not None and nobody.n_laps_used == 0
    assert np.isnan(nobody.theoretical_best_s) and np.isnan(nobody.actual_best_s)
    assert nobody.best_sector_lap.tolist() == [-1, -1, -1]


def test_stint_summary_is_the_same_computation():
    laps = [as_lap(flying_lap(speed=fast_in(k))) for k in (0, 1, 2)]
    stint = StintTelemetry.from_laps(laps)
    best = theoretical_best(laps)
    assert best is not None

    summary = stint.theoretical_best_lap()
    assert summary["theoretical_best_s"] == pytest.approx(best.theoretical_best_s)
    assert summary["actual_best_s"] == pytest.approx(best.actual_best_s)
    assert summary["gap_s"] == pytest.approx(best.gap_s)
    assert summary["best_sector_lap"] == [1, 2, 3]
    assert summary["n_sectors"] == 3 and summary["n_laps_used"] == 3

    table = stint.sector_times_per_lap()
    assert list(table.index) == [1, 2, 3]
    np.testing.assert_allclose(
        table[["sector_1_s", "sector_2_s", "sector_3_s"]].to_numpy(), best.sector_times_s
    )


def test_splits_of_a_flying_lap_are_counted_from_the_line():
    lap = as_lap(
        flying_lap(speed=lambda s: 40.0).assign(
            ctx_view_last_split1_ms=10_000, ctx_view_last_split2_ms=20_000
        )
    )
    assert insim_split_distances_m(lap) == pytest.approx([400.0, 800.0], abs=0.5)


def test_splits_of_the_first_race_lap_are_counted_back_from_its_end():
    # LFS starts the clock of the first lap at the green light: here 3 s
    # before the capture's first sample, with the car 70 m short of the line.
    lap_time_ms = 3_000 + round((70.0 + LENGTH) / 40.0 * 1000.0)
    frame = drive(start_m=-70.0, end_m=LENGTH + 8.0, speed=lambda s: 40.0, travelled="zero")
    lap = as_lap(
        frame.assign(
            ctx_view_last_lap_ms=lap_time_ms,
            ctx_view_last_split1_ms=3_000 + round((70.0 + 400.0) / 40.0 * 1000.0),
            ctx_view_last_split2_ms=3_000 + round((70.0 + 800.0) / 40.0 * 1000.0),
        )
    )
    # Counted from the line they would land 190 m too far.
    assert insim_split_distances_m(lap) == pytest.approx([400.0, 800.0], abs=0.5)


def test_unusable_splits_are_left_out():
    base = flying_lap(speed=lambda s: 40.0)
    assert insim_split_distances_m(as_lap(base)) == []
    # A split after the end of the lap, an empty one and one that is not a number.
    odd = base.assign(
        ctx_view_last_split1_ms=10_000,
        ctx_view_last_split2_ms=90_000,
        ctx_view_last_split3_ms=np.nan,
    )
    assert insim_split_distances_m(as_lap(odd)) == pytest.approx([400.0], abs=0.5)
    blind = odd.assign(indexed_distance_m=np.nan, current_lap_dist_m=np.nan)
    assert insim_split_distances_m(as_lap(blind)) == []


def test_shared_split_positions_are_the_median_of_the_laps_that_most_agree_on():
    from lfs_telemetry.telemetry.sectors import shared_split_distances_m

    def lap(split1_ms: int, split2_ms: int | None):
        frame = flying_lap(speed=lambda s: 40.0).assign(ctx_view_last_split1_ms=split1_ms)
        if split2_ms is not None:
            frame = frame.assign(ctx_view_last_split2_ms=split2_ms)
        return as_lap(frame)

    laps = [lap(10_000, 20_000), lap(10_100, 20_100), lap(9_900, 19_900)]
    assert shared_split_distances_m(laps) == pytest.approx([400.0, 800.0], abs=0.5)
    # A lap without splits does not spoil it while most laps have them...
    no_splits = as_lap(flying_lap(speed=lambda s: 40.0))
    assert shared_split_distances_m([*laps, no_splits]) == pytest.approx([400.0, 800.0], abs=0.5)
    # ... nor does a lap that has fewer of them (one cut short before the
    # second split): the three that agree are most of the four.
    short = lap(10_000, None)
    assert shared_split_distances_m([*laps, short]) == pytest.approx([400.0, 800.0], abs=0.5)
    # Half is not most, whether the others have no splits or disagree.
    assert shared_split_distances_m([laps[0], no_splits]) is None
    assert shared_split_distances_m([laps[0], short]) is None
    assert shared_split_distances_m([laps[0], laps[1], short, lap(10_050, None)]) is None
    assert shared_split_distances_m([]) is None


def test_a_lap_time_that_is_another_laps_is_not_used_to_place_the_splits():
    # A file written at the end of the session carries the time of the last
    # lap (40 s) in every row; this lap took 25 s. Counting the split back
    # from an end that is not this lap's would put it before the start.
    lap = as_lap(
        flying_lap(speed=lambda s: 40.0).assign(
            ctx_view_last_lap_ms=40_000, ctx_view_last_split1_ms=10_000
        )
    )
    assert lap.facts.lap_time_source == "measured"
    assert insim_split_distances_m(lap) == pytest.approx([400.0], abs=0.5)
