"""The capture catalog: what the workspace browser says about each file.

ERR-13 (lap length on the track ruler), ERR-24 (sessions and partial laps
are not laps; the lap time is the one LFS reported; chronological order)
and OPT-10 (a listing reads the preamble or the index, not the files).
"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import pandas as pd
import pytest

from lfs_telemetry import user_dirs
from lfs_telemetry.telemetry import catalog
from lfs_telemetry.telemetry.catalog import (
    CaptureInfo,
    discover_captures,
    index_captures,
    inspect_capture,
    scan_captures,
    sort_captures,
)
from lfs_telemetry.telemetry.csv_meta import format_meta_line
from tests.lap_builders import LENGTH, as_lap, drive, flying_lap, row_at, write_capture
from tests.synth import real_lap_csv, real_session_csv


@pytest.fixture
def body_reads(monkeypatch) -> list[Path]:
    """Record every capture whose samples the catalog reads."""
    read: list[Path] = []
    real = catalog._read_scan_columns

    def spy(path: Path):
        read.append(Path(path))
        return real(path)

    monkeypatch.setattr(catalog, "_read_scan_columns", spy)
    return read


def _forget_in_memory_index() -> None:
    """What a new process starts with: only what is on disk."""
    catalog.flush_index()
    catalog._index_instance = None


# ---------------------------------------------------------------------------
# What a file is
# ---------------------------------------------------------------------------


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


def test_a_folder_of_a_capture_is_one_session_and_its_laps(tmp_path: Path):
    # Blackwood, whose ruler length the track table knows: that is what
    # tells a lap the capture stopped in the middle of from a whole one.
    bl1 = 3296.5319

    def blackwood(start_m: float, end_m: float, **kwargs):
        return drive(
            start_m=start_m,
            end_m=end_m,
            length_m=bl1,
            speed=lambda s: 55.0,
            dt_s=0.02,
            track="BL1",
            **kwargs,
        )

    whole = blackwood(-70.0, 2 * bl1 + 300.0, travelled="zero")
    lap0 = whole.iloc[: row_at(whole, bl1 + 7.0)]
    lap1 = whole.iloc[row_at(whole, bl1 + 7.0) : row_at(whole, 2 * bl1 + 7.0)]
    # Only on the first lap does LFS not move it.
    lap1 = lap1.assign(current_lap_dist_m=lap1["indexed_distance_m"])
    lap1_time = float(as_lap(lap1).progress.time_at(bl1))
    lap2 = whole.iloc[row_at(whole, 2 * bl1 + 7.0) :]  # the capture stopped 300 m in
    write_capture(tmp_path / "stint_1.csv", whole)
    write_capture(tmp_path / "stint_1_XFG_lap00.csv", lap0)
    write_capture(
        tmp_path / "stint_1_XFG_lap01.csv",
        lap1.assign(ctx_view_last_lap_ms=round(lap1_time * 1000) + 12),
    )
    write_capture(tmp_path / "stint_1_XFG_lap02.csv", lap2)

    infos = {info.path.name: info for info in discover_captures(tmp_path)}
    session, first, flying, cut = (
        infos["stint_1.csv"],
        infos["stint_1_XFG_lap00.csv"],
        infos["stint_1_XFG_lap01.csv"],
        infos["stint_1_XFG_lap02.csv"],
    )

    assert session.kind == "session" and session.is_session and session.laps == 2
    assert session.lap_time_s is None and not session.counts_as_lap
    assert session.distance_m == pytest.approx(2 * bl1 + 370.0, abs=2.0)
    assert session.duration_s == pytest.approx(len(whole) * 0.02, abs=1e-6)

    assert (first.kind, first.lap_index, first.race_start) == ("lap", 0, True)
    assert first.complete and first.distance_m == pytest.approx(bl1, abs=0.05)

    assert (flying.kind, flying.lap_index, flying.race_start) == ("lap", 1, False)
    assert flying.counts_as_lap and flying.lap_time_official
    assert flying.lap_time_s == pytest.approx(lap1_time + 0.012, abs=0.001)
    assert flying.distance_m == pytest.approx(bl1, abs=0.05)

    assert (cut.kind, cut.lap_index, cut.complete) == ("lap", 2, False)
    assert cut.lap_time_s is None and not cut.counts_as_lap
    assert cut.distance_m == pytest.approx(300.0, abs=8.0)
    assert all(info.track == "BL1" for info in infos.values())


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
    assert not info.counts_as_lap

    empty = tmp_path / "empty.csv"
    empty.write_bytes(b"")
    assert inspect_capture(empty) is None
    assert inspect_capture(tmp_path / "missing.csv") is None
    assert inspect_capture(tmp_path) is None  # a folder


# ---------------------------------------------------------------------------
# The preamble says it all
# ---------------------------------------------------------------------------


def test_a_capture_with_a_meta_line_is_not_read_beyond_its_preamble(
    tmp_path: Path, body_reads: list[Path]
):
    frame = flying_lap()
    lap = write_capture(
        tmp_path / "s_XFG_BL1_lap04.csv",
        frame,
        meta_line=format_meta_line(
            {
                "kind": "lap",
                "samples": len(frame),
                "car": "XFG",
                "track": "BL1",
                "lap_index": 4,
                "lap_time_ms": 106_582,
                "complete": True,
                "duration_s": 106.59,
                "created_utc": "2026-07-05T08:59:53+00:00",
            }
        ),
    )
    session = write_capture(
        tmp_path / "s.csv",
        frame,
        meta_line=format_meta_line({"kind": "session", "car": "XFG", "track": "BL1"}),
    )
    out_lap = write_capture(
        tmp_path / "s_XFG_BL1_lap00.csv",
        frame,
        meta_line=format_meta_line({"kind": "lap", "complete": False, "lap_index": 0}),
    )

    info = inspect_capture(lap)
    assert info is not None
    assert (info.kind, info.lap_index, info.car, info.track) == ("lap", 4, "XFG", "BL1")
    assert info.samples == len(frame)
    assert info.lap_time_s == pytest.approx(106.582) and info.lap_time_official
    assert info.complete and info.counts_as_lap and not info.pending
    # A whole lap is as long as its track: Blackwood's ruler.
    assert info.distance_m == pytest.approx(3296.53, abs=0.05)
    assert info.created == pytest.approx(1_783_241_993.0, abs=1.0)

    info = inspect_capture(session)
    assert info is not None and info.is_session
    assert info.lap_time_s is None and info.samples == 0  # the writer did not know yet

    info = inspect_capture(out_lap)
    assert info is not None and not info.complete and not info.counts_as_lap
    assert info.lap_time_s is None and info.distance_m is None

    scan = scan_captures(tmp_path)
    assert len(scan.captures) == 3 and scan.pending == []
    assert body_reads == []


@pytest.mark.parametrize(
    ("official_ms", "rows_s", "start"),
    [
        (114_950, 112.43, True),  # the first lap of a race, from the green light
        (83_515, 80.08, True),
        (106_582, 106.58, False),
        (75_610, 75.60, False),
        (75_610, 75.75, False),  # the packet of the lap came late
    ],
)
def test_the_first_lap_of_a_race_is_told_by_its_meta_line(
    tmp_path: Path, body_reads: list[Path], official_ms, rows_s, start
):
    """The list never said "(start)" of a lap recorded by a version that writes that line."""
    meta = {"kind": "lap", "lap_index": 1, "samples": 100, "complete": True}
    path = write_capture(
        tmp_path / "x_lap01.csv",
        flying_lap(),
        meta_line=format_meta_line(meta | {"lap_time_ms": official_ms, "duration_s": rows_s}),
    )
    info = inspect_capture(path)
    assert info is not None and info.race_start is start
    assert body_reads == []


def test_a_piece_of_a_lap_is_never_the_first_lap_of_a_race(tmp_path: Path):
    meta = {"kind": "lap", "complete": False, "lap_time_ms": 90_000, "duration_s": 40.0}
    path = write_capture(tmp_path / "x.csv", flying_lap(), meta_line=format_meta_line(meta))
    info = inspect_capture(path)
    assert info is not None and not info.race_start


def test_a_lap_without_lfs_time_in_its_meta_line_shows_the_time_it_covers(
    tmp_path: Path, body_reads: list[Path]
):
    path = write_capture(
        tmp_path / "x_lap01.csv",
        flying_lap(),
        meta_line=format_meta_line({"kind": "lap", "complete": True, "duration_s": 41.25}),
    )
    info = inspect_capture(path)
    assert info is not None
    assert info.lap_time_s == 41.25 and not info.lap_time_official
    assert info.lap_index == 1  # from the file name
    assert body_reads == []


# ---------------------------------------------------------------------------
# The index
# ---------------------------------------------------------------------------


def test_a_capture_is_read_once_and_then_comes_from_the_index(
    tmp_path: Path, body_reads: list[Path]
):
    first = write_capture(tmp_path / "a_lap01.csv", flying_lap())
    second = write_capture(tmp_path / "a_lap02.csv", flying_lap(speed=lambda s: 33.0))

    found = discover_captures(tmp_path)
    assert sorted(body_reads) == [first, second]
    index_file = user_dirs.cache_dir() / "capture_index.json"
    assert index_file.is_file(), "the index is kept under the user's cache folder"

    body_reads.clear()
    assert discover_captures(tmp_path) == found
    # A new process only has the file on disk to go by.
    _forget_in_memory_index()
    again = discover_captures(tmp_path)
    assert again == found
    assert scan_captures(tmp_path).pending == []
    assert body_reads == []


def test_a_capture_that_changed_is_read_again(tmp_path: Path, body_reads: list[Path]):
    path = write_capture(tmp_path / "a_lap01.csv", flying_lap())
    before = inspect_capture(path)
    assert before is not None

    longer = flying_lap(margin_m=60.0)
    write_capture(path, longer)
    later = path.stat().st_mtime_ns + 5_000_000_000
    os.utime(path, ns=(later, later))
    after = inspect_capture(path)

    assert after is not None and after.samples == len(longer) != before.samples
    assert body_reads == [path, path]


def test_a_file_that_is_not_a_capture_is_remembered_as_such(tmp_path: Path, body_reads: list[Path]):
    pd.DataFrame({"lap": [1, 2], "note": ["a", "b"]}).to_csv(tmp_path / "notes.csv", index=False)
    write_capture(tmp_path / "a_lap01.csv", flying_lap())

    assert [info.path.name for info in discover_captures(tmp_path)] == ["a_lap01.csv"]
    assert len(body_reads) == 2
    _forget_in_memory_index()
    assert [info.path.name for info in discover_captures(tmp_path)] == ["a_lap01.csv"]
    assert len(body_reads) == 2, "notes.csv must not be opened on every listing"


def test_an_unreadable_index_file_only_costs_a_new_reading(tmp_path: Path, body_reads: list[Path]):
    write_capture(tmp_path / "a_lap01.csv", flying_lap())
    discover_captures(tmp_path)
    _forget_in_memory_index()
    (user_dirs.cache_dir() / "capture_index.json").write_text("{ not json", encoding="utf-8")

    assert len(discover_captures(tmp_path)) == 1
    assert len(body_reads) == 2


def test_scan_never_reads_a_capture_and_says_which_ones_are_left(
    tmp_path: Path, body_reads: list[Path]
):
    old = write_capture(tmp_path / "old_lap01.csv", flying_lap())
    new = write_capture(
        tmp_path / "new_lap02.csv",
        flying_lap(),
        meta_line=format_meta_line({"kind": "lap", "car": "XFG", "lap_time_ms": 40_000}),
    )
    (tmp_path / "legacy_no_schema_line.csv").write_text("time_ms,car\n0,XFG\n10,XFG\n")
    (tmp_path / "notes.csv").write_text("lap,note\n1,a\n")

    scan = scan_captures(tmp_path)

    assert body_reads == []
    by_name = {info.path.name: info for info in scan.captures}
    # The capture with a meta line is complete; the old one is listed now
    # and filled in later; files that may not be captures are not listed.
    assert set(by_name) == {"old_lap01.csv", "new_lap02.csv"}
    assert not by_name["new_lap02.csv"].pending and by_name["new_lap02.csv"].lap_time_s == 40.0
    placeholder = by_name["old_lap01.csv"]
    assert placeholder.pending and not placeholder.counts_as_lap
    assert placeholder.lap_index == 1 and placeholder.file_size_bytes == old.stat().st_size
    assert sorted(p.name for p in scan.pending) == [
        "legacy_no_schema_line.csv",
        "notes.csv",
        "old_lap01.csv",
    ]

    results: dict[str, CaptureInfo | None] = {}
    read = index_captures(scan.pending, on_result=lambda p, info: results.update({p.name: info}))
    assert sorted(info.path.name for info in read) == ["legacy_no_schema_line.csv", "old_lap01.csv"]
    assert results["notes.csv"] is None
    filled = results["old_lap01.csv"]
    assert filled is not None and not filled.pending and filled.counts_as_lap
    assert filled.distance_m == pytest.approx(LENGTH, abs=0.05)
    assert results["legacy_no_schema_line.csv"].samples == 2  # a capture without the schema line

    # Nothing is left to read, and nothing was read on the "GUI" side.
    assert scan_captures(tmp_path).pending == []
    assert new not in body_reads


def test_reading_in_the_background_can_be_stopped(tmp_path: Path, body_reads: list[Path]):
    paths = [write_capture(tmp_path / f"a_lap{i:02d}.csv", flying_lap()) for i in range(5)]
    stop = threading.Event()

    def on_result(path: Path, info: CaptureInfo | None) -> None:
        if len(body_reads) == 2:
            stop.set()

    read = index_captures(paths, on_result=on_result, should_stop=stop.is_set)
    assert len(read) == 2 and len(body_reads) == 2
    # What was read is kept: the next run only does the rest.
    assert len(scan_captures(tmp_path).pending) == 3


def test_listing_300_indexed_laps_takes_well_under_200_ms(tmp_path: Path, body_reads: list[Path]):
    lap = drive(start_m=0.0, end_m=12.0)  # small files: the cost measured is per file
    for i in range(300):
        write_capture(tmp_path / f"session_{i // 30:02d}" / f"s_XFG_BL1_lap{i % 30:02d}.csv", lap)
    assert len(discover_captures(tmp_path, recursive=True)) == 300
    assert len(body_reads) == 300
    _forget_in_memory_index()
    body_reads.clear()

    timings = []
    for _ in range(3):
        started = time.perf_counter()
        scan = scan_captures(tmp_path, recursive=True)
        timings.append(time.perf_counter() - started)

    assert len(scan.captures) == 300 and scan.pending == []
    assert not any(info.pending for info in scan.captures)
    assert body_reads == []
    # The target is 200 ms; a warm listing is a few milliseconds of stat calls.
    assert min(timings) < 0.2, f"listing took {min(timings) * 1000:.0f} ms"


def test_two_saves_of_the_index_do_not_write_its_file_at_once(tmp_path: Path, monkeypatch):
    # The window lists while a worker reads: both end by saving the index,
    # and both go through the same temporary file.
    index = catalog._CaptureIndex(tmp_path / "capture_index.json")
    st = tmp_path.stat()
    writing = threading.Event()
    writers: list[int] = []
    most_at_once: list[int] = []
    real_replace = os.replace

    def slow_replace(src, dst):
        writers.append(1)
        most_at_once.append(len(writers))
        writing.set()
        time.sleep(0.2)
        try:
            real_replace(src, dst)
        finally:
            writers.pop()

    monkeypatch.setattr(catalog.os, "replace", slow_replace)
    index.store(tmp_path / "a.csv", st, None)
    first = threading.Thread(target=index.save)
    first.start()
    assert writing.wait(5.0)
    index.store(tmp_path / "b.csv", st, None)
    index.save()  # while the other save is still writing
    first.join(5.0)

    assert not first.is_alive() and most_at_once == [1, 1]
    on_disk = catalog._CaptureIndex(index.file)
    assert all(on_disk.lookup(tmp_path / name, st)[0] for name in ("a.csv", "b.csv"))


# ---------------------------------------------------------------------------
# Order
# ---------------------------------------------------------------------------


def _info(path: str, *, created: float, start_ms: float | None, lap_index: int | None = None):
    return CaptureInfo(
        path=Path(path),
        schema_version="1.1",
        car="XFG",
        track="BL1",
        samples=100,
        lap_time_s=60.0,
        distance_m=1000.0,
        file_size_bytes=1,
        mtime=created,
        lap_index=lap_index,
        start_time_ms=start_ms,
        created=created,
    )


def test_captures_are_ordered_by_when_they_were_driven():
    # Two sessions. The files of the older one were all written when it was
    # stopped (same time); those of the newer one as each lap ended.
    older = [
        _info(f"ws/a/stint_a_XFG_lap{i:02d}.csv", created=1000.0, start_ms=ms, lap_index=i)
        for i, ms in ((0, 5_000.0), (1, 70_000.0), (2, 131_000.0))
    ]
    newer = [
        _info(f"ws/b/stint_b_XFG_lap{i:02d}.csv", created=5000.0 + 60 * i, start_ms=ms, lap_index=i)
        for i, ms in ((0, 2_000.0), (1, 64_000.0))
    ]
    shuffled = [newer[1], older[2], older[0], newer[0], older[1]]
    assert sort_captures(shuffled) == [*older, *newer]


def test_laps_without_a_clock_go_by_number_and_then_by_name():
    by_number = [
        _info(f"ws/s_lap{i}.csv", created=10.0, start_ms=None, lap_index=i) for i in (10, 2, 1)
    ]
    assert [c.lap_index for c in sort_captures(by_number)] == [1, 2, 10]
    by_name = [_info(f"ws/run{i}.csv", created=10.0, start_ms=None) for i in (10, 9, 100)]
    assert [c.path.name for c in sort_captures(by_name)] == ["run9.csv", "run10.csv", "run100.csv"]


def test_real_capture_folder_shows_one_session_and_two_laps():
    folder = real_session_csv().parent
    assert real_lap_csv("_lap00.csv").parent == real_lap_csv("_lap01.csv").parent == folder
    infos = sort_captures(discover_captures(folder))

    kinds = [(info.kind, info.lap_index) for info in infos]
    assert sorted(kinds, key=str) == sorted([("session", None), ("lap", 0), ("lap", 1)], key=str)
    laps = {info.lap_index: info for info in infos if info.kind == "lap"}
    session = next(info for info in infos if info.is_session)
    # The laps, in the order they were driven, with their true length and
    # the times LFS gave them.
    assert [info.lap_index for info in infos if info.kind == "lap"] == [0, 1]
    for info in laps.values():
        assert info.distance_m == pytest.approx(3296.5, abs=0.1)
        assert (info.car, info.track) == ("XFG", "BL1")
        assert info.complete and info.lap_time_official
    assert laps[0].lap_time_s == pytest.approx(114.950) and laps[0].race_start
    assert laps[1].lap_time_s == pytest.approx(106.582) and not laps[1].race_start
    # The session file is not a 242 s lap of 632 m.
    assert session.lap_time_s is None and session.laps == 2
    assert session.samples == 24188
    assert session.distance_m == pytest.approx(7281.6, abs=1.0)
