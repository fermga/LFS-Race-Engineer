"""What a capture is: lap or session, whole or not, and its lap time (ERR-24)."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.lap import (
    LAP_TIME_DURATION,
    LAP_TIME_MEASURED,
    LAP_TIME_OFFICIAL,
    LapTelemetry,
    lap_index_from_name,
)
from tests.lap_builders import LENGTH, as_lap, drive, flying_lap, row_at, write_capture
from tests.synth import real_lap_csv, real_session_csv


def _line_to_line_s(frame: pd.DataFrame) -> float:
    lap = as_lap(frame)
    return float(lap.progress.time_at(lap.axis.track_length_m))


def test_a_whole_lap_started_at_speed_is_a_flying_lap():
    frame = flying_lap()
    facts = as_lap(frame, name="stint_XFG_BL1_lap03.csv").facts

    assert (facts.kind, facts.lap_index, facts.laps) == ("lap", 3, 1)
    assert facts.complete and not facts.is_race_start and facts.is_flying
    # No lap time from LFS in the file: it is measured between the crossings.
    assert facts.lap_time_source == LAP_TIME_MEASURED
    assert facts.lap_time_s == pytest.approx(_line_to_line_s(frame), abs=1e-9)
    assert facts.distance_m == pytest.approx(LENGTH, abs=0.05)
    assert facts.samples == len(frame) and facts.car == "XFG"
    assert facts.start_time_ms == frame["time_ms"].iloc[0]


def test_the_lap_time_lfs_reported_is_used_when_it_is_this_laps():
    frame = flying_lap()
    measured = _line_to_line_s(frame)

    official = as_lap(frame.assign(ctx_view_last_lap_ms=round(measured * 1000) + 15)).facts
    assert official.lap_time_source == LAP_TIME_OFFICIAL
    assert official.lap_time_s == pytest.approx(measured + 0.015, abs=0.001)

    # A file written at the end of the session carries the time of the last
    # lap in every row: three seconds off what this file shows, it is not
    # this lap's.
    stale = as_lap(frame.assign(ctx_view_last_lap_ms=round(measured * 1000) + 3000)).facts
    assert stale.lap_time_source == LAP_TIME_MEASURED
    assert stale.lap_time_s == pytest.approx(measured, abs=1e-9)


def test_the_first_lap_of_a_race_is_timed_from_the_green_light():
    # From the grid, 70 m before the line; LFS reports 0 m travelled.
    frame = drive(start_m=-70.0, end_m=LENGTH + 8.0, travelled="zero")
    line_to_line = _line_to_line_s(frame)
    lap = as_lap(frame.assign(ctx_view_last_lap_ms=round((line_to_line + 7.5) * 1000)))

    facts = lap.facts
    assert facts.is_race_start and lap.is_race_start
    assert facts.complete and not facts.is_flying
    assert facts.lap_time_source == LAP_TIME_OFFICIAL
    assert facts.lap_time_s == pytest.approx(line_to_line + 7.5, abs=0.001)
    assert lap.summary["lap_time_s"] == facts.lap_time_s
    assert lap.summary["is_race_start"] is True


@pytest.mark.parametrize("left_at_m", [0.0, 2067.3, 3274.4])
def test_the_distance_that_lfs_does_not_move_on_the_first_lap_of_a_race(left_at_m):
    """It was taken to be 0, as in the first race after LFS starts.

    After a restart, or in a second race, it keeps what it read last: two real
    first laps (XFG and FBM at Blackwood) read 3274.4 m and 2067.3 m all the way
    round. They passed for flying laps, 8 s slower than the others, and went
    into the averages and the trend of the stint.
    """
    frame = flying_lap(travelled="zero").assign(current_lap_dist_m=left_at_m)
    timed = round(_line_to_line_s(frame) * 1000) + 3500
    lap = as_lap(frame.assign(ctx_view_last_lap_ms=timed), name="race_lap01.csv")

    assert lap.is_race_start and not lap.is_flying
    assert lap.facts.lap_time_s == pytest.approx(timed / 1000)
    # And with the few metres of the next lap that a file can end with.
    ahead = as_lap(frame).axis.position_m - (LENGTH - 6.0)
    frame["current_lap_dist_m"] = np.where(ahead > 0, ahead, left_at_m)
    assert as_lap(frame, name="race_lap01.csv").is_race_start


def test_a_flying_lap_that_starts_with_the_distance_of_the_one_before_is_still_one():
    """LFS starts the distance again some samples after the ruler wraps."""
    frame = flying_lap()
    late = np.arange(len(frame)) < 40
    frame["current_lap_dist_m"] = np.where(late, 1010.0, frame["current_lap_dist_m"])
    assert as_lap(frame, name="race_lap02.csv").is_flying


def test_a_car_that_stands_on_the_track_has_no_first_lap_of_a_race():
    frame = flying_lap(travelled="zero").iloc[:300].assign(current_lap_dist_m=812.5)
    frame["indexed_distance_m"] = 400.0
    assert not as_lap(frame).facts.is_race_start


def test_the_timing_line_can_come_before_the_ruler_wraps():
    # Already moving at the first crossing. LFS starts counting distance
    # for the next lap a few metres before the file ends.
    frame = flying_lap(travelled="zero")
    frame["current_lap_dist_m"] = np.maximum(as_lap(frame).axis.position_m - (LENGTH - 6.0), 0)
    timed = round(_line_to_line_s(frame) * 1000) + 1500
    lap = as_lap(frame.assign(ctx_view_last_lap_ms=timed), name="race_lap01.csv")

    assert lap.facts.complete and lap.is_race_start and not lap.is_flying
    assert lap.facts.lap_time_s == pytest.approx(timed / 1000)
    assert lap.facts.lap_time_source == LAP_TIME_OFFICIAL


def test_a_flying_lap_can_start_with_a_few_metres_of_zero_travel():
    frame = flying_lap()
    frame["current_lap_dist_m"] = (frame.indexed_distance_m - 7.0).clip(lower=0)
    assert as_lap(frame, name="race_lap01.csv").is_flying


@pytest.mark.parametrize("start, end", [(0, 100), (100, 900), (900, 1000)])
def test_zero_readings_must_cover_the_lap_to_establish_a_grid_start(start, end):
    frame = flying_lap(travelled="zero")
    frame.loc[frame.indexed_distance_m.between(start, end), "current_lap_dist_m"] = np.nan
    assert as_lap(frame).is_flying


def test_a_nonzero_reading_inside_the_lap_rules_out_a_grid_start():
    frame = flying_lap(travelled="zero")
    frame.loc[row_at(frame, 500), "current_lap_dist_m"] = 1.0
    assert as_lap(frame).is_flying


@pytest.mark.parametrize("position, distance", [(500.0, 1.0), (995.0, 990.0)])
def test_nonzero_travel_must_be_a_short_run_at_the_finish(position, distance):
    frame = flying_lap(travelled="zero")
    frame.loc[row_at(frame, position) :, "current_lap_dist_m"] = distance
    assert as_lap(frame).is_flying


def test_a_lap_cut_short_is_not_whole_and_has_no_lap_time():
    run = flying_lap()
    stopped = as_lap(run.iloc[: row_at(run, 600.0)].assign(ctx_view_last_lap_ms=30_000)).facts
    assert stopped.kind == "lap" and not stopped.complete and not stopped.is_flying
    assert stopped.lap_time_s is None and stopped.lap_time_source is None
    assert stopped.distance_m == pytest.approx(600.0, abs=0.5)
    assert stopped.duration_s == pytest.approx(600.0 / 30.0, rel=0.25)

    # An out-lap: the car joins the track 200 m after the line.
    out_lap = as_lap(run.iloc[row_at(run, 200.0) :]).facts
    assert not out_lap.complete and out_lap.lap_time_s is None
    assert out_lap.distance_m == pytest.approx(LENGTH - 200.0, abs=0.5)


def test_a_file_with_several_laps_is_a_session():
    frame = drive(start_m=-70.0, end_m=2 * LENGTH + 300.0)
    lap = as_lap(frame, name="stint_20260705-105621.csv")
    facts = lap.facts

    assert facts.kind == "session" and facts.is_session
    assert facts.laps == 2
    assert facts.lap_time_s is None and not facts.complete and not facts.is_flying
    assert facts.distance_m == pytest.approx(2 * LENGTH + 370.0, abs=1.0)
    assert facts.duration_s == pytest.approx(len(frame) * 0.01, abs=1e-6)
    assert "lap_time_s" not in lap.summary
    assert lap.summary["kind"] == "session"


def test_one_lap_with_a_lot_around_it_is_a_session_unless_named_as_a_lap():
    # 400 m before the line and 400 m after the next: 80 % of a lap extra.
    frame = drive(start_m=-400.0, end_m=LENGTH + 400.0)
    assert as_lap(frame, name="practice.csv").facts.kind == "session"
    assert as_lap(frame, name="practice_lap02.csv").facts.kind == "lap"
    # A grid start has only the short run to the line before the lap.
    assert as_lap(drive(start_m=-150.0, end_m=LENGTH + 10.0), name="race.csv").facts.kind == "lap"


def test_locked_wheels_are_not_a_standing_start():
    frame = flying_lap(speed=lambda s: 35.0)
    # Braking with the wheels locked two seconds into the file: the
    # speedometer drops to zero, the car still moves at 35 m/s.
    frame.loc[200:260, "speed_ms"] = 0.0
    frame.loc[900:1000, "speed_ms"] = 41.0  # wheel spin: the speedometer over-reads
    lap = as_lap(frame)
    assert not lap.is_race_start and lap.is_flying
    assert lap.summary["top_speed_kmh"] == pytest.approx(35.0 * 3.6)

    # The car itself standing: that is a start.
    standing = flying_lap(speed=lambda s: 35.0)
    standing.loc[:50, ["vel_y", "speed_ms"]] = 0.0
    assert as_lap(standing).is_race_start


def test_the_speedometer_is_used_when_there_is_no_outsim_velocity():
    frame = flying_lap(speed=lambda s: 35.0).drop(columns=["vel_x", "vel_y", "vel_z"])
    assert as_lap(frame).summary["top_speed_kmh"] == pytest.approx(35.0 * 3.6)
    frame.loc[:50, "speed_ms"] = 0.0
    assert as_lap(frame).is_race_start


def test_what_the_preamble_declares_wins_over_what_the_samples_suggest():
    frame = flying_lap()
    declared = LapTelemetry(
        raw=frame,
        car=CarSpec(),
        source_path=Path("anything.csv"),
        meta={
            "kind": "lap",
            "lap_index": 12,
            "lap_time_ms": 61_234,
            "complete": True,
            "car": "FZ5",
            "track": "as7",
            "duration_s": 61.5,
            "created_utc": "2026-07-05T08:59:53+00:00",
        },
    )
    facts = declared.facts
    assert (facts.kind, facts.lap_index, facts.car, facts.track) == ("lap", 12, "FZ5", "AS7")
    assert facts.lap_time_s == pytest.approx(61.234)
    assert facts.lap_time_source == LAP_TIME_OFFICIAL
    assert facts.duration_s == 61.5
    assert declared.written_at == datetime(2026, 7, 5, 8, 59, 53, tzinfo=UTC).timestamp()

    as_session = LapTelemetry(raw=frame, car=CarSpec(), meta={"kind": "session"})
    assert as_session.facts.is_session and as_session.facts.lap_time_s is None
    cut = LapTelemetry(raw=frame, car=CarSpec(), meta={"complete": False})
    assert not cut.facts.complete and not cut.is_flying and cut.facts.lap_time_s is None
    # Values of the wrong type are ignored, not trusted.
    odd = LapTelemetry(
        raw=frame,
        car=CarSpec(),
        meta={"kind": "banana", "lap_index": "7", "lap_time_ms": True, "complete": "yes"},
    )
    assert odd.facts.kind == "lap" and odd.facts.lap_index is None
    assert odd.facts.complete and odd.facts.lap_time_source == LAP_TIME_MEASURED


def test_written_at_is_the_file_time_when_the_preamble_has_no_date(tmp_path: Path):
    path = write_capture(tmp_path / "x_lap01.csv", drive(start_m=0.0, end_m=20.0))
    os.utime(path, (1_700_000_000, 1_700_000_000))
    assert LapTelemetry.from_csv(path).written_at == pytest.approx(1_700_000_000, abs=1.0)
    assert as_lap(drive(start_m=0.0, end_m=20.0)).written_at is None


def test_a_capture_without_position_is_taken_as_a_lap_of_the_time_it_covers():
    frame = flying_lap().assign(indexed_distance_m=np.nan, current_lap_dist_m=np.nan)
    facts = as_lap(frame).facts
    assert facts.kind == "lap" and facts.complete
    assert facts.distance_m is None
    assert facts.lap_time_source == LAP_TIME_DURATION
    # Every row stands for one sample period, the last one too.
    assert facts.lap_time_s == pytest.approx(len(frame) * 0.01, abs=1e-6)

    # With a lap time from LFS that fits the file, that one is used.
    timed = as_lap(frame.assign(ctx_view_last_lap_ms=round(len(frame) * 10) - 400)).facts
    assert timed.lap_time_source == LAP_TIME_OFFICIAL
    assert timed.lap_time_s == pytest.approx(len(frame) * 0.01 - 0.4)


def test_an_empty_table_is_nothing_to_average():
    empty = as_lap(flying_lap().iloc[:0])
    facts = empty.facts
    assert facts.samples == 0 and not facts.complete and not facts.is_flying
    assert facts.lap_time_s is None and facts.duration_s is None
    assert empty.summary["samples"] == 0 and empty.summary["car"] is None


def test_lap_number_in_the_file_name():
    assert lap_index_from_name("stint_20260705-105621_20260705-105953_XFG_BL1_lap00.csv") == 0
    assert lap_index_from_name(Path("a/b/raf_Tester_BL1_FBM_LAP117.CSV")) == 117
    assert lap_index_from_name("stint_20260705-105621.csv") is None
    assert lap_index_from_name("lap_times.csv") is None
    assert lap_index_from_name(None) is None


def test_real_capture_is_one_session_and_two_laps():
    first = LapTelemetry.from_csv(real_lap_csv("_lap00.csv"))
    flying = LapTelemetry.from_csv(real_lap_csv("_lap01.csv"))
    session = LapTelemetry.from_csv(real_session_csv())

    assert (first.facts.kind, first.facts.lap_index) == ("lap", 0)
    assert first.facts.is_race_start and first.facts.complete and not first.is_flying
    assert first.facts.lap_time_s == pytest.approx(114.950)  # from the green light
    assert first.facts.lap_time_source == LAP_TIME_OFFICIAL

    assert (flying.facts.kind, flying.facts.lap_index) == ("lap", 1)
    assert flying.is_flying
    assert flying.facts.lap_time_s == pytest.approx(106.582)
    assert flying.facts.lap_time_source == LAP_TIME_OFFICIAL
    assert flying.facts.distance_m == pytest.approx(3296.5, abs=0.1)
    # The speedometer says 181.4 km/h; the car did 179.6.
    assert flying.summary["top_speed_kmh"] == pytest.approx(179.6, abs=0.1)

    assert session.facts.is_session and session.facts.laps == 2
    assert session.facts.lap_time_s is None
    assert session.facts.distance_m == pytest.approx(7281.6, abs=1.0)
    assert session.facts.duration_s == pytest.approx(242.36, abs=0.02)
