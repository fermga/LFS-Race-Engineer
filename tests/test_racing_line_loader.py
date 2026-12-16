"""Tests for :mod:`lfs_telemetry.studio.widgets.racing_line_loader`."""

from __future__ import annotations

from pathlib import Path

from lfs_telemetry.studio.widgets.racing_line_loader import load_racing_line


def test_missing_file_returns_empty(tmp_path: Path):
    line = load_racing_line(tmp_path / "does_not_exist.csv")
    assert line.is_empty
    assert line.points == []


def test_load_basic_csv(tmp_path: Path):
    f = tmp_path / "TEST_racing.csv"
    f.write_text(
        "x_center_m,y_center_m\n0,0\n10,0\n10,5\n0,5\n",
        encoding="utf-8",
    )
    line = load_racing_line(f)
    assert not line.is_empty
    assert len(line.points) == 4
    assert line.points == [(0.0, 0.0), (10.0, 0.0), (10.0, 5.0), (0.0, 5.0)]
    assert line.values == []


def test_skip_invalid_rows(tmp_path: Path):
    f = tmp_path / "TEST_racing.csv"
    f.write_text(
        "x_center_m,y_center_m\n0,0\nbad,row\n5,5\n",
        encoding="utf-8",
    )
    line = load_racing_line(f)
    assert len(line.points) == 2


def test_the_value_column_is_aligned_with_the_points(tmp_path: Path):
    f = tmp_path / "TEST_racing.csv"
    f.write_text(
        "x_line_m,y_line_m,v_target_kmh\n0,0,100\n,1,90\n2,2,\n3,3,80\n",
        encoding="utf-8",
    )
    line = load_racing_line(f, x_col="x_line_m", y_col="y_line_m", value_col="v_target_kmh")
    assert line.points == [(0.0, 0.0), (2.0, 2.0), (3.0, 3.0)]
    assert line.values[0] == 100.0 and line.values[2] == 80.0
    assert line.values[1] != line.values[1]  # NaN: the cell is empty


def test_a_file_without_the_value_column_gives_nan_values(tmp_path: Path):
    f = tmp_path / "TEST_racing.csv"
    f.write_text("x_center_m,y_center_m\n0,0\n1,1\n", encoding="utf-8")
    line = load_racing_line(f, value_col="v_target_kmh")
    assert len(line.points) == 2
    assert all(v != v for v in line.values) and len(line.values) == 2


def test_a_file_that_is_not_a_table_gives_an_empty_line(tmp_path: Path):
    f = tmp_path / "TEST_racing.csv"
    f.write_bytes(b"")
    assert load_racing_line(f).is_empty
    f.write_text("nothing,useful\n1,2\n", encoding="utf-8")
    assert load_racing_line(f).is_empty
