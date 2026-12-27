"""The laps of a capture reduced on their own thread (``app.observer_laps_feed``)."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from lfs_telemetry.app.observer_laps_feed import READ_TRIES, LapsFeed
from lfs_telemetry.telemetry import LapTelemetry
from tests.lap_builders import LENGTH, as_lap, drive, flying_lap, row_at, wavy_speed

WAIT_S = 20.0


class Sink:
    """What the server would be told, in the order it is told."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []
        self.threads: set[int] = set()

    def set_lap(self, lap_id: int, document: dict[str, Any]) -> None:
        self.threads.add(threading.get_ident())
        self.calls.append(("lap", lap_id, document["lap"]))

    def set_laps(self, listing: dict[str, Any] | None) -> None:
        self.threads.add(threading.get_ident())
        self.calls.append(
            ("laps", None if listing is None else [entry["lap"] for entry in listing["laps"]])
        )

    @property
    def listed(self) -> list[int] | None:
        """The laps of the last list the server was given."""
        lists = [call[1] for call in self.calls if call[0] == "laps"]
        return lists[-1] if lists else None


def _timed(number: int, *, car: str = "XFG", scale: float = 1.0) -> LapTelemetry:
    """A whole lap that LFS timed."""
    frame = flying_lap(
        speed=lambda at: wavy_speed(at, scale=scale), t0_ms=5_000 + 100_000 * number, car=car
    )
    lap = as_lap(frame)
    reported = np.zeros(len(frame))
    reported[row_at(frame, LENGTH) :] = round(float(lap.facts.lap_time_s) * 1000.0)
    return as_lap(frame.assign(ctx_view_last_lap_ms=reported), name=f"s_lap{number:02d}.csv")


class Stint:
    """A folder of lap files and what each of them holds."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.laps: dict[str, LapTelemetry] = {}
        self.read: list[str] = []
        self.threads: set[int] = set()
        folder.mkdir(parents=True, exist_ok=True)

    def write(self, number: int, lap: LapTelemetry | None = None, *, name: str = "") -> Path:
        path = self.folder / (name or f"s_lap{number:02d}.csv")
        path.write_text("", encoding="utf-8")
        held = lap if lap is not None else _timed(number)
        held.source_path = path
        self.laps[path.name] = held
        return path

    def load(self, path: Path) -> LapTelemetry:
        self.threads.add(threading.get_ident())
        self.read.append(path.name)
        return self.laps[path.name]


@pytest.fixture
def stint(tmp_path):
    return Stint(tmp_path / "BL1" / "XFG" / "2026-12-27 10-15-30")


@pytest.fixture
def fed(stint):
    sink = Sink()
    feed = LapsFeed(sink, read=stint.load)
    yield feed, sink
    feed.close()


def test_a_lap_is_served_before_the_list_that_names_it_and_off_the_callers_thread(stint, fed):
    feed, sink = fed
    assert feed.revision == 0
    feed.offer(stint.write(1))
    assert feed.wait(WAIT_S)
    assert sink.calls == [("lap", 1, 1), ("laps", [1])]
    assert feed.revision > 0
    me = threading.get_ident()
    assert stint.threads and me not in stint.threads and me not in sink.threads


def test_the_revision_changes_with_every_lap_and_the_list_carries_it(stint):
    seen: list[int] = []

    class Revisions(Sink):
        def set_laps(self, listing):
            super().set_laps(listing)
            if listing is not None:
                seen.append(listing["revision"])

    feed = LapsFeed(Revisions(), read=stint.load)
    try:
        for number in (1, 2, 3):
            feed.offer(stint.write(number))
            assert feed.wait(WAIT_S)
        assert seen == sorted(set(seen)) and len(seen) == 3
        assert feed.revision == seen[-1]
    finally:
        feed.close()


def test_a_file_is_read_once_however_often_it_is_offered(stint, fed):
    feed, sink = fed
    path = stint.write(1)
    for _ in range(3):
        feed.offer(path)
        assert feed.wait(WAIT_S)
    second = stint.write(2)
    feed.offer(second)
    feed.offer(second)
    assert feed.wait(WAIT_S)
    assert sorted(stint.read) == ["s_lap01.csv", "s_lap02.csv"]
    assert sink.listed == [1, 2]


def test_the_laps_already_in_the_folder_are_taken_in_too_the_newest_first(stint, fed):
    """Engineer mode switched on in the middle of a stint, or two laps between two looks."""
    feed, sink = fed
    for number in (1, 2, 3):
        stint.write(number)
    (stint.folder / "s_lap04.csv.part").write_text("", encoding="utf-8")
    (stint.folder / "s_lap05.csv.tmp").write_text("", encoding="utf-8")
    (stint.folder / "notes.csv").write_text("", encoding="utf-8")
    feed.offer(stint.folder / "s_lap03.csv")
    assert feed.wait(WAIT_S)
    assert stint.read == ["s_lap03.csv", "s_lap02.csv", "s_lap01.csv"]
    assert sink.listed == [1, 2, 3]


def test_a_file_that_is_not_a_whole_lap_is_not_listed_and_not_read_again(stint, fed):
    feed, sink = fed
    cut_short = as_lap(drive(start_m=-30.0, end_m=600.0), name="s_lap01.csv")
    feed.offer(stint.write(1, cut_short))
    assert feed.wait(WAIT_S)
    assert sink.calls == [] and feed.revision == 0
    feed.offer(stint.write(2))
    assert feed.wait(WAIT_S)
    assert stint.read.count("s_lap01.csv") == 1
    assert sink.listed == [2]


def test_a_lap_of_another_car_starts_the_list_again(tmp_path, stint, fed):
    feed, sink = fed
    feed.offer(stint.write(1))
    assert feed.wait(WAIT_S)
    other = Stint(tmp_path / "BL1" / "FBM" / "2026-12-27 11-00-00")
    stint.laps.update(other.laps)
    path = other.write(1, _timed(1, car="FBM"))
    stint.laps[path.name] = other.laps[path.name]
    feed.offer(path)
    assert feed.wait(WAIT_S)
    assert sink.calls[-3:] == [("laps", None), ("lap", 1, 1), ("laps", [1])]
    assert len(sink.calls) == 5


def test_a_reset_forgets_the_laps_and_tells_the_server_at_once(stint, fed):
    feed, sink = fed
    feed.offer(stint.write(1))
    assert feed.wait(WAIT_S)
    feed.reset()
    assert sink.calls[-1] == ("laps", None) and feed.revision == 0
    feed.reset()  # nothing to forget: the server is not told again
    assert [call for call in sink.calls if call == ("laps", None)] == [("laps", None)]
    # The same file is a lap again for whoever comes next.
    feed.offer(stint.folder / "s_lap01.csv")
    assert feed.wait(WAIT_S)
    assert sink.calls[-2:] == [("lap", 1, 1), ("laps", [1])]


def test_a_lap_that_was_being_read_when_the_reset_came_is_not_served(stint):
    """The driver left the car while its last lap was being reduced."""
    reading, go_on = threading.Event(), threading.Event()

    def slow(path: Path) -> LapTelemetry:
        reading.set()
        assert go_on.wait(WAIT_S)
        return stint.load(path)

    sink = Sink()
    feed = LapsFeed(sink, read=slow)
    try:
        feed.offer(stint.write(1))
        assert reading.wait(WAIT_S)
        feed.reset()
        go_on.set()
        assert feed.wait(WAIT_S)
        assert sink.calls == [] and feed.revision == 0
    finally:
        go_on.set()
        feed.close()


def test_a_file_that_cannot_be_read_is_tried_again_and_does_not_stop_the_others(stint):
    failures = {"s_lap01.csv": 1, "s_lap02.csv": 99}
    tried: list[str] = []

    def flaky(path: Path) -> LapTelemetry:
        tried.append(path.name)
        if failures.get(path.name, 0) > 0:
            failures[path.name] -= 1
            raise PermissionError(path.name)
        return stint.load(path)

    sink = Sink()
    feed = LapsFeed(sink, read=flaky)
    try:
        stint.write(1)
        stint.write(2)
        for number in (3, 4, 5, 6):
            feed.offer(stint.write(number))
            assert feed.wait(WAIT_S)
        # The first is read at the second look; the second is given up after a few.
        assert sink.listed == [1, 3, 4, 5, 6]
        assert tried.count("s_lap01.csv") == 2
        assert tried.count("s_lap02.csv") == READ_TRIES
    finally:
        feed.close()


def test_a_closed_feed_takes_no_more_laps_and_its_thread_ends(stint):
    sink = Sink()
    feed = LapsFeed(sink, read=stint.load)
    feed.offer(stint.write(1))
    assert feed.wait(WAIT_S)
    thread = feed._thread
    assert thread is not None and thread.is_alive()
    feed.close()
    assert not thread.is_alive()
    before = list(sink.calls)
    feed.offer(stint.write(2))
    assert feed.wait(1.0) and sink.calls == before
    feed.close()  # twice is as good as once


def test_nothing_offered_means_no_thread_and_no_list(stint):
    sink = Sink()
    feed = LapsFeed(sink, read=stint.load)
    feed.offer(None)
    feed.offer("")
    assert feed._thread is None and feed.wait(0.0) and sink.calls == []
    feed.reset()
    assert sink.calls == []
    feed.close()


def test_the_feed_reads_a_real_lap_file_and_leaves_the_lap_cache_of_studio_alone(tmp_path):
    """Every lap of a race would push out of the cache a lap the user works on."""
    from lfs_telemetry.telemetry import lap_cache

    samples = Path(__file__).resolve().parents[1] / "assets"
    folder = tmp_path / "BL1" / "FBM" / "2026-12-27 10-15-30"
    folder.mkdir(parents=True)
    for number in (1, 2):
        source = samples / f"synthetic_BL1_FBM_lap{number:02d}.csv"
        (folder / f"stint_FBM_BL1_lap{number:02d}.csv").write_bytes(source.read_bytes())
    sink = Sink()
    feed = LapsFeed(sink)
    try:
        feed.offer(folder / "stint_FBM_BL1_lap02.csv")
        assert feed.wait(60.0)
        assert sink.listed == [1, 2]
        assert lap_cache.total_bytes() == 0
    finally:
        feed.close()
