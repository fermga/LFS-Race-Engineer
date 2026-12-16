"""The single definition of "where on the lap" (RED-05, ERR-13)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.lap_position import (
    RULER_COLUMN,
    TRAVELLED_COLUMN,
    estimate_track_length,
    finish_crossings,
    lap_axis,
    lap_axis_from_frame,
)

LENGTH = 3000.0


def ruler(start_m: float, travelled_m: float, step_m: float = 0.5) -> np.ndarray:
    """Ruler values of a car that starts at ``start_m`` and drives ``travelled_m``."""
    return np.mod(start_m + np.arange(0.0, travelled_m + step_m / 2, step_m), LENGTH)


def test_a_lap_from_the_grid_has_negative_positions_before_the_line():
    pos = ruler(LENGTH - 70.0, 70.0 + LENGTH + 10.0)  # grid, a full lap, 10 m more
    axis = lap_axis(pos)

    assert axis.available
    assert axis.track_length_m == pytest.approx(LENGTH, abs=0.01)
    assert axis.crossings.tolist() == [140, 140 + 6000]
    assert (axis.body.start, axis.body.stop) == (140, 6140)
    # Inside the body the axis is the ruler itself ...
    np.testing.assert_allclose(axis.position_m[axis.body], pos[axis.body])
    # ... and it carries on without wrapping on both sides.
    assert axis.position_m[0] == pytest.approx(-70.0)
    assert axis.position_m[-1] == pytest.approx(LENGTH + 10.0)
    assert np.all(np.diff(axis.position_m) > 0)


def test_the_same_lap_cut_at_two_places_gets_the_same_positions():
    full = ruler(LENGTH - 200.0, 200.0 + LENGTH + 200.0)
    early = lap_axis(full[:-300])  # starts 200 m before the line
    late = lap_axis(full[250:])  # starts 75 m before the line
    # Sample 1000 of ``full`` is sample 1000 of ``early`` and 750 of ``late``.
    assert early.position_m[1000] == pytest.approx(late.position_m[750])
    assert early.position_m[1000] == pytest.approx(300.0)


def test_no_crossing_means_the_ruler_is_used_as_it_is():
    pos = ruler(500.0, 800.0)
    axis = lap_axis(pos)
    np.testing.assert_allclose(axis.position_m, pos)
    assert axis.track_length_m is None
    assert axis.crossings.size == 0
    assert finish_crossings(pos).size == 0
    assert estimate_track_length(pos) is None


def test_a_known_length_is_used_instead_of_the_measured_one():
    pos = ruler(LENGTH - 50.0, 400.0)
    axis = lap_axis(pos, track_length_m=LENGTH)
    assert axis.track_length_m == LENGTH
    assert axis.position_m[0] == pytest.approx(-50.0)


def test_reversing_over_the_line_goes_back_instead_of_adding_a_lap():
    forwards = ruler(LENGTH - 30.0, 60.0)  # crosses the line, ends at 30 m
    pos = np.concatenate((forwards, forwards[::-1], forwards))
    axis = lap_axis(pos, track_length_m=LENGTH)
    assert axis.crossings.size == 2  # two forward crossings, one backward
    assert np.nanmax(np.abs(np.diff(axis.position_m))) <= 0.5 + 1e-9
    assert axis.position_m[-1] - axis.position_m[0] == pytest.approx(60.0)


def test_spins_and_small_steps_back_are_not_crossings():
    pos = ruler(100.0, 600.0)
    pos[400:420] -= np.linspace(0.0, 40.0, 20)  # the car slides back 40 m
    assert finish_crossings(pos, track_length_m=LENGTH).size == 0
    assert finish_crossings(pos).size == 0


def test_a_jump_back_much_shorter_than_the_track_is_not_a_crossing():
    # Two real wraps fix the length; a 300 m jump back (a reset to the pits)
    # must not count as a third lap.
    pos = ruler(LENGTH - 20.0, LENGTH + 500.0)  # crosses the line twice
    teleported = np.concatenate((pos, pos[-1] - 300.0 + np.arange(0, 50, 0.5)))
    assert finish_crossings(teleported).size == 2


def test_missing_samples_stay_missing_and_do_not_break_the_unwrap():
    pos = ruler(LENGTH - 70.0, 400.0)
    pos[[3, 139, 140, 141, 300]] = np.nan  # including the samples at the line
    axis = lap_axis(pos, track_length_m=LENGTH)
    assert np.isnan(axis.position_m[[3, 139, 140, 141, 300]]).all()
    finite = axis.position_m[np.isfinite(axis.position_m)]
    assert np.all(np.diff(finite) > 0)
    assert finite[0] == pytest.approx(-70.0)


@pytest.mark.parametrize("values", [[], [np.nan, np.nan], [0.0, 0.0, 0.0]])
def test_no_usable_position(values):
    axis = lap_axis(values)
    assert not axis.available
    assert axis.position_m.shape == (len(values),)
    assert axis.crossings.size == 0


def test_the_frame_helper_prefers_the_ruler_and_falls_back_to_distance_travelled():
    pos = ruler(LENGTH - 70.0, 500.0)
    both = pd.DataFrame({RULER_COLUMN: pos, TRAVELLED_COLUMN: np.zeros_like(pos)})
    axis = lap_axis_from_frame(both)
    assert axis.source == RULER_COLUMN
    assert axis.position_m[0] == pytest.approx(-70.0)

    # First race lap as LFS reports it: the travelled distance is all zeros.
    assert lap_axis_from_frame(both[[TRAVELLED_COLUMN]]).available is False

    # A file with no ruler at all (third-party CSV) uses the travelled distance.
    only_travelled = pd.DataFrame({TRAVELLED_COLUMN: np.arange(1.0, 400.0)})
    axis = lap_axis_from_frame(only_travelled)
    assert axis.source == TRAVELLED_COLUMN and axis.available

    # Text that is not a number is a missing sample, not an error.
    messy = pd.DataFrame({RULER_COLUMN: ["10.5", "x", "11.5"]})
    assert np.isnan(lap_axis_from_frame(messy).position_m[1])

    assert lap_axis_from_frame(pd.DataFrame({"time_ms": [1, 2]})).available is False


REAL = Path(r"c:\lfs-race-engineer\captures\stint_20260705-105621")


@pytest.mark.skipif(not REAL.is_dir(), reason="needs the real capture")
def test_real_capture_first_race_lap_and_flying_lap_share_one_axis():
    from lfs_telemetry.telemetry.replay import read_csv_dataframe

    first = read_csv_dataframe(next(REAL.glob("*_lap00.csv")))
    flying = read_csv_dataframe(next(REAL.glob("*_lap01.csv")))
    a0 = lap_axis_from_frame(first)
    a1 = lap_axis_from_frame(flying)

    assert a0.source == RULER_COLUMN and a1.source == RULER_COLUMN
    assert a0.track_length_m == pytest.approx(3296.6, abs=0.3)
    assert a1.track_length_m == pytest.approx(a0.track_length_m, abs=0.3)
    # The first race lap starts on the grid, 68.6 m before the line.
    assert a0.position_m[0] == pytest.approx(-68.6, abs=0.5)
    assert a0.crossings.size == 2 and a1.crossings.size == 1
    assert np.all(np.diff(a0.position_m) >= 0) and np.all(np.diff(a1.position_m) >= 0)
    # The flying lap starts 7.3 m after the line and ends 7.5 m after the next.
    assert a1.position_m[0] == pytest.approx(7.29, abs=0.01)
    assert a1.position_m[-1] == pytest.approx(a1.track_length_m + 7.5, abs=0.3)
