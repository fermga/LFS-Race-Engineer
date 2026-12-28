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
from tests.telemetry.test_car_laps import Race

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


# ---------------------------------------------------------------------------
# The other cars: the best lap of each, from the snapshots of the capture
# ---------------------------------------------------------------------------

SAMPLES = Path(__file__).resolve().parents[1] / "assets"


class Told(Sink):
    """A sink that keeps what it is given: each lap whole and every list."""

    def __init__(self) -> None:
        super().__init__()
        self.documents: dict[Any, dict[str, Any]] = {}
        self.lists: list[dict[str, Any] | None] = []

    def set_lap(self, lap_id, document) -> None:
        super().set_lap(lap_id, document)
        self.documents[lap_id] = document

    def set_laps(self, listing) -> None:
        super().set_laps(listing)
        self.lists.append(listing)

    @property
    def rivals(self) -> list[tuple[str, str, int]]:
        return [(row["id"], row["driver"], row["lap"]) for row in self.lists[-1]["rivals"]]


def _own(folder: Path, number: int = 1, *, car: str = "FBM") -> Path:
    """A lap of the driver on Blackwood, as the capture writes it; in another car, if asked."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"stint_{car}_BL1_lap{number:02d}.csv"
    lap = (SAMPLES / f"synthetic_BL1_FBM_lap{number:02d}.csv").read_bytes()
    path.write_bytes(lap.replace(b"FBM", car.encode("ascii")))
    return path


@pytest.fixture
def raced(tmp_path, stint):
    """Three cars on Blackwood, the driver's among them, and a feed that is told of them.

    It reads the laps of Blackwood from their files, and those of ``stint`` as that holds them.
    """
    sink = Told()

    def read(path: Path) -> LapTelemetry:
        if path.name in stint.laps:
            return stint.load(path)
        return LapTelemetry.from_csv(path, cache=False)

    feed = LapsFeed(sink, read=read)
    race = Race({3: 1.0, 5: 1.0, 9: 0.9})
    race.viewed = 5
    race.take = feed.watch
    yield race, feed, sink, tmp_path / "BL1" / "FBM" / "2026-12-27 10-15-30"
    feed.close()


def test_the_best_lap_of_each_other_car_is_served_once_the_driver_has_a_lap(raced, caplog):
    race, feed, sink, folder = raced
    race.until(9, 2)
    assert feed.wait(WAIT_S)
    # The cars have each driven a whole lap, and there is no lap of the driver to set
    # them beside: nothing is served and there is no list.
    assert sink.calls == [] and feed.revision == 0 and not caplog.records
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    # His lap, then theirs, then the list that names them all: the quickest car first,
    # and not his own.
    assert [call[:2] for call in sink.calls] == [
        ("lap", 1),
        ("lap", "r3"),
        ("lap", "r9"),
        ("laps", [1]),
    ]
    assert sink.rivals == [("r3", "Driver 3", 2), ("r9", "Driver 9", 2)]
    listing = sink.lists[-1]
    assert listing["revision"] == feed.revision > 0
    assert [row["time_ms"] for row in listing["rivals"]] == sorted(
        row["time_ms"] for row in listing["rivals"]
    )
    # Each is a lap read where his is, with the name the list gives it.
    own, rival = sink.documents[1], sink.documents["r3"]
    assert rival["id"] == "r3" and rival["driver"] == "Driver 3"
    assert rival["points"] == own["points"] and rival["length_m"] == own["length_m"]
    assert len(rival["corners"]) == len(own["corners"]) == len(listing["corners"])
    assert rival["time_ms"] == listing["rivals"][0]["time_ms"]
    me = threading.get_ident()
    assert sink.threads and me not in sink.threads


def test_a_car_that_betters_its_lap_is_served_again_and_nothing_else_is(raced):
    race, feed, sink, folder = raced
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    told, revision = len(sink.calls), feed.revision
    # Slower laps of both: nothing changes, so nothing is said.
    race.paces[3], race.paces[9] = 0.95, 0.85
    race.until(9, 3)
    assert feed.wait(WAIT_S)
    assert len(sink.calls) == told and feed.revision == revision
    # Car 9 betters its lap, twice: that lap again each time, and a list with a newer
    # revision. It is the quicker of the two now, and comes first.
    race.paces[9] = 1.05
    race.until(9, 5)
    assert feed.wait(WAIT_S)
    assert [call[:2] for call in sink.calls[told:]] == [("lap", "r9"), ("laps", [1])] * 2
    assert feed.revision == sink.lists[-1]["revision"] > revision
    assert sink.rivals == [("r9", "Driver 9", 5), ("r3", "Driver 3", 2)]
    assert sink.documents["r9"]["lap"] == 5
    # Another lap of the driver names the same cars and does not send their laps again.
    told = len(sink.calls)
    feed.offer(_own(folder, 2))
    assert feed.wait(WAIT_S)
    assert [call[:2] for call in sink.calls[told:]] == [("lap", 2), ("laps", [1, 2])]
    assert sink.rivals == [("r9", "Driver 9", 5), ("r3", "Driver 3", 2)]


def test_the_car_of_the_driver_is_not_one_of_the_others_whichever_it_is(raced):
    race, feed, sink, folder = raced
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert [name for name, _driver, _lap in sink.rivals] == ["r3", "r9"]
    # Another car is his from now on: the one that was his is a car like the rest.
    race.viewed = 3
    race.drive(0.2)
    assert feed.wait(WAIT_S)
    assert [name for name, _driver, _lap in sink.rivals] == ["r5", "r9"]
    assert sink.calls[-2][:2] == ("lap", "r5") and sink.calls[-1] == ("laps", [1])
    # No car of his: every car is another.
    race.viewed = None
    race.drive(0.2)
    assert feed.wait(WAIT_S)
    assert sorted(name for name, _driver, _lap in sink.rivals) == ["r3", "r5", "r9"]


def test_the_other_cars_are_compared_only_on_the_track_of_the_laps_of_the_driver(raced, stint):
    race, feed, sink, _folder = raced
    race.until(9, 2)
    # His laps are of another track, 1000 m long: the cars of Blackwood are not set beside them.
    feed.offer(stint.write(1))
    assert feed.wait(WAIT_S)
    assert sink.calls == [("lap", 1, 1), ("laps", [1])]
    assert sink.lists[-1]["rivals"] == []


def test_a_track_as_long_as_another_is_not_that_track(raced, monkeypatch):
    from lfs_telemetry.app import observer_laps_feed

    race, feed, sink, folder = raced
    # The snapshots say another track, whose table happens to be the one of Blackwood.
    route = observer_laps_feed.cached_proximity("BL1")
    monkeypatch.setattr(observer_laps_feed, "cached_proximity", lambda _track: route)
    race.track = "XY1"
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert sink.listed == [1] and sink.lists[-1]["rivals"] == []
    # And a table that is not as long as his laps is not the track they were driven on.
    race.track = "BL1"

    class Longer:
        lap_m = route.lap_m + 2.0
        position = staticmethod(route.position)

    monkeypatch.setattr(observer_laps_feed, "cached_proximity", lambda _track: Longer)
    race.until(9, 5)
    assert feed.wait(WAIT_S)
    assert sink.lists[-1]["rivals"] == []


def test_a_reset_forgets_the_other_cars_with_the_laps_of_the_driver(raced):
    race, feed, sink, folder = raced
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert sink.rivals
    feed.reset()
    assert sink.lists[-1] is None and feed.revision == 0
    # What the cars did before is gone: his next lap comes alone, until they drive another.
    race.drive(1.0)
    feed.offer(_own(folder, 2))
    assert feed.wait(WAIT_S)
    assert sink.lists[-1]["rivals"] == []
    race.until(9, 4)
    assert feed.wait(WAIT_S)
    assert [name for name, _driver, _lap in sink.rivals] == ["r3", "r9"]
    # Snapshots alone are something to forget, too: the cars drive whole laps while he has
    # none, which is nothing to make a list of, and a reset before his first one leaves
    # it alone.
    feed.reset()
    race.until(9, 7)
    assert feed.wait(WAIT_S)
    assert sink.lists[-1] is None and feed.revision == 0
    feed.reset()
    # With nothing taken in since, another reset has nothing to do.
    epoch = feed._epoch
    feed.reset()
    assert feed._epoch == epoch
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert sink.listed == [1, 2] and sink.lists[-1]["rivals"] == []


def test_when_the_laps_of_the_driver_start_again_the_other_cars_are_served_again(raced, stint):
    race, feed, sink, folder = raced
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert sink.rivals
    # A lap of another track: the list starts again, and the cars cannot be set beside it.
    told = len(sink.calls)
    feed.offer(stint.write(1))
    assert feed.wait(WAIT_S)
    assert sink.calls[told:] == [("laps", None), ("lap", 1, 1), ("laps", [1])]
    assert sink.lists[-1]["rivals"] == []
    # Back on Blackwood: his lap and theirs, which the server had forgotten with the rest.
    told = len(sink.calls)
    feed.offer(_own(folder, 2))
    assert feed.wait(WAIT_S)
    assert [call[:2] for call in sink.calls[told:]] == [
        ("laps", None),
        ("lap", 1),
        ("lap", "r3"),
        ("lap", "r9"),
        ("laps", [2]),
    ]


def test_a_car_whose_place_another_takes_is_named_no_more(raced):
    race, feed, sink, folder = raced
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    told, revision = len(sink.calls), feed.revision
    race.entries[9] = 500
    race.drive(0.2)
    assert feed.wait(WAIT_S)
    # No lap is sent: a newer list, which names one car fewer.
    assert sink.calls[told:] == [("laps", [1])]
    assert sink.rivals == [("r3", "Driver 3", 2)] and feed.revision > revision


def test_the_laps_of_another_car_of_his_on_the_same_track_come_with_the_others_again(raced):
    race, feed, sink, folder = raced
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert sink.rivals
    # He takes another car: his list starts again, and the server forgets every lap. The
    # other cars are what they were, and their laps go to it once more.
    told = len(sink.calls)
    feed.offer(_own(folder.parent.parent / "XFG" / folder.name, 2, car="XFG"))
    assert feed.wait(WAIT_S)
    assert [call[:2] for call in sink.calls[told:]] == [
        ("laps", None),
        ("lap", 1),
        ("lap", "r3"),
        ("lap", "r9"),
        ("laps", [2]),
    ]
    assert sink.lists[-1]["car"] == "XFG"


def test_a_closed_feed_takes_no_more_snapshots(raced):
    race, feed, sink, _folder = raced
    race.drive(0.2)
    assert feed._thread is not None
    feed.close()
    race.until(9, 2)
    assert sink.calls == [] and feed._thread is None


def test_snapshots_alone_start_the_thread_and_a_strange_one_is_gone_through(raced, caplog):
    race, feed, sink, folder = raced
    assert feed._thread is None
    feed.watch({"ts": "soon", "standings": 7, "track": 3})
    feed.watch({})
    feed.watch(
        {"ts": 1.0, "cars_age_s": 0.0, "track": "BL1", "standings": [None, 5, {"view": True}]}
    )
    assert feed._thread is not None and feed.wait(WAIT_S)
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert [name for name, _driver, _lap in sink.rivals] == ["r3", "r9"]
    assert not caplog.records


def test_on_a_track_without_a_table_there_are_laps_of_the_driver_and_of_nobody_else(
    raced, stint, caplog
):
    race, feed, sink, _folder = raced
    race.track = "XY1"
    race.drive(1.0)
    frame = flying_lap(speed=wavy_speed, track="XY1")
    reported = np.zeros(len(frame))
    reported[row_at(frame, LENGTH) :] = round(float(as_lap(frame).facts.lap_time_s) * 1000.0)
    lap = as_lap(frame.assign(ctx_view_last_lap_ms=reported), name="s_lap01.csv")
    assert lap.track == "XY1"
    feed.offer(stint.write(1, lap))
    assert feed.wait(WAIT_S)
    race.drive(1.0)
    assert feed.wait(WAIT_S)
    assert sink.listed == [1] and sink.lists[-1]["track"] == "XY1"
    assert sink.lists[-1]["rivals"] == [] and not caplog.records


def test_a_reset_forgets_what_was_last_seen_of_the_other_cars(raced):
    """The count of what the cars have done starts again with them.

    The same count on the same track, with the same car on screen, is news
    after a reset, and it was taken for what had been seen before it.
    """
    race, feed, _sink, folder = raced
    race.until(9, 2)
    feed.offer(_own(folder))
    assert feed.wait(WAIT_S)
    assert feed._cars_seen is not None
    feed.reset()
    assert feed._cars_seen is None
