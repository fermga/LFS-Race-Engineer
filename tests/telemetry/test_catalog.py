"""The capture catalog: what the workspace browser says about each file."""

from __future__ import annotations

from pathlib import Path

import pytest

from lfs_telemetry.telemetry.catalog import discover_captures, inspect_capture
from tests.lap_builders import LENGTH, drive, flying_lap, row_at, write_capture
from tests.synth import real_lap_csv


def test_distance_is_the_lap_on_the_ruler_wherever_the_file_was_cut(tmp_path: Path):
    run = flying_lap(margin_m=40.0, line_factor=1.03)
    # Cut a few metres after each crossing, as a capture does: the file
    # starts at ~7 m of travelled distance and wraps to ~0 near its end.
    write_capture(tmp_path / "cut_after_the_line.csv", run.iloc[row_at(run, 7.0) :])
    # The first lap of a race: LFS reports 0 m travelled all the way.
    first = drive(start_m=-70.0, end_m=LENGTH + 8.0, travelled="zero")
    write_capture(tmp_path / "first_race_lap.csv", first)

    infos = {info.path.name: info for info in discover_captures(tmp_path)}

    assert infos["cut_after_the_line.csv"].distance_m == pytest.approx(LENGTH, abs=0.05)
    assert infos["first_race_lap.csv"].distance_m == pytest.approx(LENGTH, abs=0.05)
    assert infos["first_race_lap.csv"].samples == len(first)


def test_car_and_track_are_read_as_text(tmp_path: Path):
    # Mod cars have six hexadecimal digits: these two look like numbers.
    for car in ("012345", "12e345"):
        frame = drive(start_m=0.0, end_m=50.0, car=car, track="BL1")
        info = inspect_capture(write_capture(tmp_path / f"{car}.csv", frame))
        assert info is not None
        assert info.car == car
        assert info.track == "BL1"


def test_header_only_and_empty_files(tmp_path: Path):
    header_only = write_capture(tmp_path / "header.csv", drive(start_m=0.0, end_m=5.0).iloc[:0])
    info = inspect_capture(header_only)
    assert info is not None
    assert info.samples == 0 and info.lap_time_s is None and info.distance_m is None

    empty = tmp_path / "empty.csv"
    empty.write_bytes(b"")
    assert inspect_capture(empty) is None


def test_real_capture_laps_have_their_true_length():
    folder = real_lap_csv("_lap01.csv").parent
    infos = {info.path.name: info for info in discover_captures(folder)}
    laps = {name: info for name, info in infos.items() if "_lap0" in name}
    assert len(laps) == 2
    for info in laps.values():
        assert info.distance_m == pytest.approx(3296.5, abs=0.1)
        assert (info.car, info.track) == ("XFG", "BL1")
