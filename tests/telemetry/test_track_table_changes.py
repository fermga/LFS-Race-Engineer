"""A track table that is replaced, or added, while the program runs.

The table was read once per path and kept until the program closed, while the
cache of laps signs what it stores with the date and size of the file: a lap
opened after the change was enriched with the old table and kept as if it came
from the new one, also after a restart. The gaps and the maps had memories of
their own, by track code, which no change ever reached.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry import user_dirs
from lfs_telemetry.telemetry.lap import LapTelemetry
from lfs_telemetry.telemetry.track import loader, table_cache
from lfs_telemetry.telemetry.track.loader import cached_theoretical_line, cached_track_geometry
from lfs_telemetry.telemetry.track.proximity import cached_proximity
from tests.lap_builders import write_capture
from tests.track_scenes import make_lap, make_track


@pytest.fixture
def tables(monkeypatch) -> Path:
    """The folder of the user's own tables, and no wait before looking at them again."""
    monkeypatch.setattr(table_cache, "LOOK_AGAIN_S", 0.0)
    folder = user_dirs.data_dir() / "racing_lines"
    folder.mkdir(parents=True)
    return folder


def _write(folder: Path, *, half_width: float = 5.0, radius: float = 100.0, age_s: int = 0) -> Path:
    path = make_track(folder, "XX1", half_width=half_width, radius=radius).table_path
    # The date of a file has the resolution of its disk: make sure it differs.
    stamp = path.stat().st_mtime - 100 + age_s
    os.utime(path, (stamp, stamp))
    return path


def test_a_table_that_is_replaced_is_read_again_and_an_unchanged_one_is_not(tables):
    _write(tables)
    first = cached_track_geometry("XX1")
    assert first is not None and cached_track_geometry("XX1") is first

    _write(tables, half_width=8.0, age_s=10)

    second = cached_track_geometry("XX1")
    assert second is not None and second is not first
    assert np.nanmax(second.width_m) > np.nanmax(first.width_m) + 1.0
    assert cached_track_geometry("XX1") is second


def test_a_table_that_is_taken_away_leaves_no_geometry_behind(tables):
    path = _write(tables)
    assert cached_track_geometry("XX1") is not None

    path.unlink()

    assert cached_track_geometry("XX1") is None


def test_a_lap_opened_after_the_change_is_enriched_and_kept_with_the_new_table(tables, tmp_path):
    _write(tables)
    lap = make_lap(make_track(tmp_path / "scene", "XX1"), track_name="XX1")
    capture = write_capture(tmp_path / "stint_XFG_lap01.csv", lap.raw)

    def width() -> float:
        return float(np.nanmedian(LapTelemetry.from_csv(capture).enriched["track_width_m"]))

    assert width() == pytest.approx(10.0, abs=0.5)
    _write(tables, half_width=8.0, age_s=10)

    assert width() == pytest.approx(16.0, abs=0.5)
    # And what was kept of the lap on disk is that, for the next time it is opened.
    loader._CACHE.clear()
    assert width() == pytest.approx(16.0, abs=0.5)


def test_what_is_drawn_from_a_table_follows_it_when_it_is_added_or_replaced(tables):
    from lfs_telemetry.telemetry.map_markers import map_split_rows, map_splits

    nodes = [70, 100]
    assert cached_proximity("XX1") is None and cached_theoretical_line("XX1") is None
    assert map_split_rows("XX1", nodes) == () and map_splits("XX1", nodes) == ()

    _write(tables)

    small, line = cached_proximity("XX1"), cached_theoretical_line("XX1")
    splits = map_splits("XX1", nodes)
    assert small is not None and line is not None and len(splits) == 2
    assert cached_proximity("XX1") is small, "worked out once while the table is the same"

    _write(tables, radius=200.0, age_s=10)

    assert cached_proximity("XX1") is not small
    assert cached_theoretical_line("XX1") is not line
    assert map_splits("XX1", nodes)[0].x == pytest.approx(2 * splits[0].x, abs=0.5)


def test_what_is_drawn_many_times_a_second_does_not_look_at_the_disk_each_time(monkeypatch):
    looked = []
    monkeypatch.setattr(loader, "cached_track_geometry", lambda track: looked.append(track))
    clock = iter([10.0, 10.2, 10.9, 11.1, 9.0]).__next__
    monkeypatch.setattr(table_cache, "_now", clock)
    kept = table_cache.per_table(4)(lambda track: object())

    first = kept("ZZ9")
    assert kept("ZZ9") is first and kept("ZZ9") is first
    assert looked == ["ZZ9"]
    kept("ZZ9")  # more than a second later
    kept("ZZ9")  # and a clock that goes back is not trusted
    assert looked == ["ZZ9"] * 3


def test_the_memory_of_the_drawings_does_not_grow_without_end():
    made = []

    @table_cache.per_table(3)
    def kept(track: str, corner: int = 0) -> tuple[str, int]:
        made.append((track, corner))
        return track, corner

    for corner in range(3):
        assert kept("ZZ9", corner) == ("ZZ9", corner)
    assert kept("ZZ9", 0) == ("ZZ9", 0) and len(made) == 3
    kept("ZZ9", 3)
    assert len(kept._kept) <= 3
    kept.cache_clear()
    assert kept._kept == {}
