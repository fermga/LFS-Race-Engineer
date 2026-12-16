"""Where and when each sample is: the accessors of ``LapTelemetry`` (ERR-13)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.lap import EDGE_REACH_M, LapProgress
from lfs_telemetry.telemetry.lap_position import RULER_COLUMN, TRAVELLED_COLUMN
from tests.lap_builders import LENGTH, as_lap, drive, flying_lap
from tests.synth import real_lap_csv


def test_the_run_from_the_grid_is_negative_in_position_and_in_time():
    # First lap of a race: from the grid, 70 m before the line, to a few
    # metres after the next crossing. LFS reports no travelled distance.
    lap = as_lap(drive(start_m=-70.0, end_m=LENGTH + 8.0, travelled="zero"))

    axis = lap.axis
    assert axis.available and axis.source == RULER_COLUMN
    assert axis.track_length_m == pytest.approx(LENGTH, abs=0.05)
    assert axis.position_m[0] == pytest.approx(-70.0)
    assert axis.position_m[-1] == pytest.approx(LENGTH + 8.0, abs=0.5)
    # The lap clock reads zero at the line, so the launch is before zero.
    on_the_line = int(np.argmin(np.abs(axis.position_m)))
    assert lap.time_s[on_the_line] == pytest.approx(0.0, abs=0.01)
    assert lap.time_s[0] < -2.0
    assert lap.time_s.shape == axis.position_m.shape


def test_two_cuts_of_one_lap_give_each_sample_the_same_position_and_time():
    run = flying_lap(margin_m=60.0)
    early = as_lap(run.iloc[:-200])  # contains the line: starts 60 m before it
    late_start = 700  # some 150 m after the line
    late = as_lap(run.iloc[late_start:])  # cut in the middle of the lap

    sample = 900  # a row of ``run`` that both files hold
    assert late.axis.position_m[sample - late_start] == pytest.approx(early.axis.position_m[sample])
    # ``late`` does not come near the line: its clock counts from its first row.
    assert late.time_s[0] == 0.0
    assert early.time_s[sample] > late.time_s[sample - late_start]


def test_a_file_cut_just_after_the_line_keeps_the_line_as_time_zero():
    # Accelerating gently over the line, as on a real start/finish straight.
    run = flying_lap(margin_m=60.0, speed=lambda s: 36.0 + 0.05 * min(max(s, 0.0), 100.0))
    whole = as_lap(run)
    first_after = int(np.flatnonzero(whole.axis.position_m > 7.0)[0])  # 7 m past the line
    cut = as_lap(run.iloc[first_after:])

    assert 7.0 < cut.axis.position_m[0] < 7.5
    # The first sample is not at time zero: the line was crossed a moment
    # before, and that moment is recovered from the pace of the first samples.
    assert cut.time_s[0] == pytest.approx(whole.time_s[first_after], abs=0.004)
    assert cut.time_s[0] > 0.15
    assert cut.lap_span == pytest.approx((0.0, LENGTH), abs=0.05)


def test_a_file_that_starts_far_from_the_line_is_not_extrapolated_back_to_it():
    # From 80 m after the line to 50 m before the next: no crossing in the file.
    lap = as_lap(drive(start_m=EDGE_REACH_M + 30.0, end_m=LENGTH - 50.0))

    assert lap.axis.track_length_m is None
    assert lap.time_s[0] == 0.0
    span = lap.lap_span
    assert span is not None
    assert span[0] == pytest.approx(lap.axis.position_m[0])
    assert np.isnan(lap.progress.time_at(0.0))


def test_standing_still_keeps_every_sample_on_the_time_axis():
    # The car stops for three seconds in the middle of the lap.
    frame = drive(start_m=-20.0, end_m=390.0, speed=lambda s: 30.0)
    standing = pd.concat([frame.iloc[[-1]]] * 300, ignore_index=True)
    standing["time_ms"] = frame["time_ms"].iloc[-1] + 10 * np.arange(1, 301)
    standing["speed_ms"] = 0.0
    rest = drive(start_m=390.3, end_m=900.0, speed=lambda s: 30.0, t0_ms=0)
    rest["time_ms"] += standing["time_ms"].iloc[-1] + 10 - rest["time_ms"].iloc[0]
    lap = as_lap(pd.concat([frame, standing, rest], ignore_index=True))

    n = len(lap.raw)
    assert lap.time_s.size == n, "no sample may be dropped from the time axis"
    assert np.all(np.diff(lap.time_s) > 0)
    assert lap.axis.position_m.size == n
    # Only the interpolation table skips the samples that add no distance.
    assert len(lap.progress) == n - 300
    assert np.all(np.diff(lap.progress.position_m) > 0)


def test_a_capture_without_position_still_has_a_time_axis():
    frame = drive(start_m=0.0, end_m=300.0, travelled=None).drop(columns=[RULER_COLUMN])
    frame[RULER_COLUMN] = np.nan  # basic OutSim: the column is written empty
    lap = as_lap(frame)

    assert not lap.axis.available
    assert lap.lap_span is None and not lap.progress.available
    assert lap.time_s[0] == 0.0
    assert lap.time_s[-1] == pytest.approx((len(frame) - 1) * 0.01)
    assert np.isnan(lap.axis.position_m).all()


def test_elapsed_time_counts_from_the_first_sample_wherever_the_file_starts():
    # The time axis of the charts and docks: 0 is the first sample, not the
    # line. From the grid, from just after the line, without any position.
    from_the_grid = as_lap(drive(start_m=-70.0, end_m=LENGTH + 8.0, travelled="zero"))
    after_the_line = as_lap(drive(start_m=7.0, end_m=LENGTH + 8.0))
    blind = as_lap(drive(start_m=0.0, end_m=300.0, travelled=None).assign(**{RULER_COLUMN: np.nan}))
    for lap in (from_the_grid, after_the_line, blind):
        elapsed = lap.elapsed_s
        assert elapsed.shape == lap.time_s.shape
        assert elapsed[0] == 0.0 and np.all(np.diff(elapsed) > 0)
        # The same clock as the lap's, set to zero somewhere else.
        np.testing.assert_allclose(elapsed - lap.time_s, -lap.time_s[0], atol=1e-9)
    assert from_the_grid.time_s[0] < -2.0 < 0.0 == from_the_grid.elapsed_s[0]
    assert after_the_line.time_s[0] > 0.15

    # A row without a time stamp has no elapsed time; the count starts at
    # the first row that has one.
    frame = drive(start_m=0.0, end_m=100.0)
    frame["time_ms"] = frame["time_ms"].astype(float)
    frame.loc[[0, 5], "time_ms"] = np.nan
    gappy = as_lap(frame)
    assert np.isnan(gappy.elapsed_s[[0, 5]]).all()
    assert gappy.elapsed_s[1] == 0.0 and gappy.elapsed_s[2] == pytest.approx(0.01)
    gappy.raw.loc[1, "time_ms"] = np.nan
    gappy.reset_cache()
    assert gappy.elapsed_s[2] == 0.0, "reset_cache forgets it with the rest"


def test_the_travelled_distance_is_only_used_when_there_is_no_ruler():
    both = drive(start_m=5.0, end_m=400.0, line_factor=1.05)
    assert as_lap(both).axis.source == RULER_COLUMN
    assert as_lap(both).axis.position_m[-1] == pytest.approx(400.0, abs=0.5)

    only_travelled = both.drop(columns=[RULER_COLUMN])
    lap = as_lap(only_travelled)
    assert lap.axis.source == TRAVELLED_COLUMN
    assert lap.axis.position_m[-1] == pytest.approx(400.0 * 1.05, abs=0.6)


def test_the_track_table_gives_the_length_when_the_file_has_no_crossing():
    # 600 m of Blackwood, nowhere near the line: nothing in the data says
    # how long the lap is, the track's own table does.
    frame = drive(start_m=500.0, end_m=1100.0, length_m=3296.5, speed=lambda s: 40.0, track="BL1")
    lap = as_lap(frame)
    assert lap.track == "BL1"
    assert lap.track_length_m == pytest.approx(3296.53, abs=0.05)
    assert lap.axis.track_length_m == lap.track_length_m
    assert lap.lap_span == pytest.approx((500.0, 1100.0), abs=0.5)

    unknown = as_lap(frame.assign(ctx_track="ZZ9"))
    assert unknown.track_length_m is None and unknown.axis.track_length_m is None
    assert as_lap(frame.drop(columns=["ctx_track"])).track is None


def test_lap_span_is_the_whole_lap_or_what_the_file_holds_of_it():
    assert as_lap(flying_lap()).lap_span == pytest.approx((0.0, LENGTH), abs=0.05)
    # A lap that the capture stopped half way: it ends where the file ends.
    half = as_lap(drive(start_m=-40.0, end_m=LENGTH + 5.0).iloc[:1500])
    span = half.lap_span
    assert span is not None and span[0] == 0.0
    assert span[1] == pytest.approx(half.axis.position_m[-1])
    # A file of several laps: the span is that of the lap the axis calls its body.
    session = as_lap(drive(start_m=-70.0, end_m=2 * LENGTH + 300.0))
    assert session.lap_span == pytest.approx((0.0, LENGTH), abs=0.05)
    body = session.axis.body
    assert (session.lap_window.start, session.lap_window.stop) == (0, body.stop)


def test_time_at_carries_the_pace_on_a_short_way_and_no_further():
    lap = as_lap(drive(start_m=8.0, end_m=500.0, speed=lambda s: 40.0))
    progress = lap.progress
    assert isinstance(progress, LapProgress)

    # 8 m at 40 m/s is 0.2 s: that is when the line was crossed.
    assert float(progress.time_at(8.0)) == pytest.approx(0.2, abs=1e-6)
    assert float(progress.time_at(0.0)) == pytest.approx(0.0, abs=1e-6)
    assert float(progress.time_at(-30.0)) == pytest.approx(-0.75, abs=1e-6)
    assert np.isnan(progress.time_at(8.0 - EDGE_REACH_M - 1.0))
    assert np.isnan(progress.time_at(8.0 - 1.0, reach_m=0.0))
    last = float(progress.position_m[-1])
    assert np.isnan(progress.time_at(last + EDGE_REACH_M + 1.0))
    # Arrays keep their shape; inside the data it is plain interpolation.
    asked = np.array([[100.0, 200.0], [300.0, 400.0]])
    np.testing.assert_allclose(progress.time_at(asked), asked / 40.0, atol=1e-6)
    np.testing.assert_allclose(progress.position_at(asked / 40.0), asked, atol=1e-6)


def test_a_car_standing_at_the_start_of_the_file_gives_no_pace_to_carry_on():
    still = pd.DataFrame(
        {
            "time_ms": np.arange(200) * 10,
            RULER_COLUMN: np.concatenate((np.full(100, 20.0), 20.0 + 0.3 * np.arange(100))),
        }
    )
    lap = as_lap(still)
    assert np.isnan(lap.progress.time_at(0.0))
    assert lap.time_s[0] == 0.0


def test_resample_reads_a_channel_at_positions_of_the_axis():
    frame = drive(start_m=-10.0, end_m=300.0, speed=lambda s: 25.0)
    frame["throttle"] = np.linspace(0.0, 1.0, len(frame))
    lap = as_lap(frame)
    lap._enriched_cache = lap.raw

    grid = np.array([0.0, 100.0, 200.0])
    values = lap.resample("throttle", grid)
    expected = np.interp(grid, lap.axis.position_m, frame["throttle"].to_numpy())
    np.testing.assert_allclose(values, expected, atol=1e-9)
    assert np.isnan(lap.resample("not_there", grid)).all()
    assert np.isnan(lap.resample("car", grid)).all()  # text is not a channel

    series = lap.channel_vs_distance("throttle", n_points=50)
    assert series.index.name == "distance_m" and series.size == 50
    assert series.index[0] == 0.0  # the grid starts at the line, not at the first sample


def test_reset_cache_forgets_everything_computed_from_the_table():
    lap = as_lap(drive(start_m=-20.0, end_m=300.0))
    assert lap.axis.position_m[0] == pytest.approx(-20.0)
    first_summary = lap.summary

    lap.raw = lap.raw.iloc[500:].reset_index(drop=True)
    lap.reset_cache()

    assert lap.axis.position_m[0] > 0.0
    assert lap.summary is not first_summary
    assert lap.summary["samples"] == len(lap.raw)
    assert lap.time_s.size == len(lap.raw)


def test_summary_distance_is_the_lap_on_the_ruler_not_the_metres_travelled():
    # The travelled distance is 3 % longer than the ruler: it is not the lap length.
    lap = as_lap(flying_lap(line_factor=1.03))
    assert lap.summary["distance_m"] == pytest.approx(LENGTH, abs=0.05)
    # First lap of a race: LFS reports 0 m travelled for the whole lap.
    first = as_lap(drive(start_m=-70.0, end_m=LENGTH + 8.0, travelled="zero"))
    assert first.summary["distance_m"] == pytest.approx(LENGTH, abs=0.05)


def test_real_capture_first_race_lap_has_positions_and_times():
    from lfs_telemetry.telemetry.lap import LapTelemetry

    first = LapTelemetry.from_csv(real_lap_csv("_lap00.csv"))
    flying = LapTelemetry.from_csv(real_lap_csv("_lap01.csv"))

    # LFS left the travelled distance at 0 for the whole first lap...
    assert not first.raw[TRAVELLED_COLUMN].to_numpy().any()
    # ... and the lap still has a position for every sample.
    assert first.axis.available and np.isfinite(first.axis.position_m).all()
    assert first.axis.position_m[0] == pytest.approx(-68.6, abs=0.5)
    assert first.time_s[0] == pytest.approx(-4.98, abs=0.05)
    assert first.lap_span == pytest.approx((0.0, 3296.53), abs=0.05)
    assert first.summary["distance_m"] == pytest.approx(3296.5, abs=0.1)
    # The flying lap starts 7.3 m after the ruler's origin, 0.2 s into the lap.
    assert flying.axis.position_m[0] == pytest.approx(7.29, abs=0.01)
    assert flying.time_s[0] == pytest.approx(0.199, abs=0.005)
    assert flying.lap_span == pytest.approx((0.0, 3296.53), abs=0.05)
    assert flying.summary["distance_m"] == pytest.approx(3296.5, abs=0.1)
