"""What Studio writes down of a session of LFS, and what an assistant is told of it."""

from __future__ import annotations

import copy
import logging
import time

import pytest

from lfs_telemetry.app import assistant_book, assistant_race
from lfs_telemetry.app import assistant_link as link
from lfs_telemetry.app.assistant_book import SessionBook
from lfs_telemetry.app.assistant_protocol import ToolError
from tests._assistant import MOST_CHARACTERS, allow, ask, rows
from tests._shared import wait_until
from tests.studio._live_fixtures import real_snapshot

#: The driver at the wheel in the sample, eleventh and last.
ME = "unnamed"


class Race:
    """The race of the sample, driven by the tests. The book sees a snapshot each second."""

    def __init__(self) -> None:
        self.snap = real_snapshot(insim_connected=True, ts=0.0)
        self.clock, self.wall = 1000.0, time.time() - 3600.0
        self.open()

    def open(self) -> None:
        self.book = SessionBook(clock=lambda: self.clock, now=lambda: self.wall)

    def __getitem__(self, name: str) -> dict:
        return next(row for row in self.snap["standings"] if row["name"] == name)

    def tick(self, seconds: float = 1.0) -> None:
        """Let time go by, and the book look at how things are."""
        self.clock += seconds
        self.wall += seconds
        self.snap["ts"] = self.clock
        self.book.watch(copy.deepcopy(self.snap))
        wait_until(lambda: link.read(link.NOW).get("at") == self.wall, 5, "the book")

    def lap(self, name: str, ms: int, *, counted: bool = True) -> None:
        """*name* finishes a lap. LFS may give its time before it counts the lap."""
        row = self[name]
        row["last_lap_ms"], row["best_lap_ms"] = ms, min(ms, row["best_lap_ms"])
        row["lap"] += counted
        self.tick()
        if not counted:
            row["lap"] += 1
            self.tick()

    def now(self) -> dict:
        return link.read(link.NOW)


@pytest.fixture
def race(monkeypatch, tmp_path):
    monkeypatch.setattr(assistant_book, "_WRITE_S", 0.0)
    allow(tmp_path)
    race = Race()
    race.tick()
    yield race
    race.book.close()


# ----- What is written down -----------------------------------------


def test_each_lap_of_every_driver_is_kept_with_its_place_and_its_gap(race):
    race.lap("AI 6", 101_000)
    race["AI 6"]["gap_to_leader_s"] = 2.5
    race.lap("AI 6", 101_500)
    race.lap(ME, 105_000)
    cars = race.now()["cars"]
    assert cars["7 AI 6"]["laps"] == [[3, 101_000, 2, 0.71, 0, 0], [4, 101_500, 2, 2.5, 0, 0]]
    assert [lap[:3] for lap in cars[f"1 {ME}"]["laps"]] == [[3, 105_000, 11]]
    assert cars["2 AI 1"]["laps"] == []


def test_a_lap_whose_time_came_before_its_number_is_the_one_after_the_last(race):
    race.lap("AI 6", 101_000)
    race.lap("AI 6", 101_500, counted=False)
    race.lap("AI 6", 101_400)
    assert [lap[0] for lap in race.now()["cars"]["7 AI 6"]["laps"]] == [3, 4, 5]


def test_a_contact_of_two_cars_is_one_thing_that_happened(race):
    hit = {"incident": "contact", "impact": "medium", "closing_kmh": 12.0}
    race["AI 6"]["events"] = race["AI 3"]["events"] = hit
    race["AI 9"]["events"] = {"incident": "wall"}
    race.tick()
    log = race.now()["log"]
    assert sorted(line["kind"] for line in log) == ["contact", "wall"]
    contact = next(line for line in log if line["kind"] == "contact")
    assert {contact["name"], contact["with"]} == {"AI 6", "AI 3"}
    # And it is one of the things that happened to either of them.
    for driver in ("AI 6", "AI 3"):
        (told,) = rows(ask("driver_report", driver=driver)["what_happened"])
        assert "medium 12 km/h" in told["detail"]
    assert rows(ask("driver_report", driver="AI 1")["what_happened"]) == []


def test_leaving_the_road_is_counted_and_does_not_fill_the_log(race):
    for _time in range(2):
        race["AI 6"]["off_path"] = True
        race["AI 6"]["events"] = {"off_path": True}
        race.tick()
        race["AI 6"]["off_path"] = False
        race["AI 6"]["events"] = {}
        race.tick()
    assert race.now()["cars"]["7 AI 6"]["off_road"] == 2 and race.now()["log"] == []


def test_the_newest_things_stay_when_there_are_too_many(race, monkeypatch):
    monkeypatch.setattr(assistant_book, "_LINES", 3)
    for stops in range(1, 6):
        race["AI 6"]["pit_stops"] = stops
        race.tick()
    assert [line["value"] for line in race.now()["log"]] == [5, 4, 3]


def test_a_session_that_ends_is_kept_and_one_that_nobody_drove_is_not(race):
    race.lap("AI 6", 101_000)
    for row in race.snap["standings"]:
        row["last_lap_ms"] = row["best_lap_ms"] = None
    race.snap["session_generation"] = 2  # A restart on the grid ...
    race.tick()
    race.snap["session_generation"] = 3  # ... and another one at once.
    race.tick()
    assert race.now()["cars"]["7 AI 6"]["laps"] == []
    (before,) = link.read(link.BOOK)["sessions"]
    assert before["cars"]["7 AI 6"]["laps"] == [[3, 101_000, 2, 0.71, 0, 0]]


def test_another_capture_puts_away_the_last_session_of_the_one_before(race):
    race.lap("AI 6", 101_000)
    race.book.close()
    race.open()
    race.tick()
    assert race.now()["cars"]["7 AI 6"]["laps"] == []
    (before,) = link.read(link.BOOK)["sessions"]
    assert len(before["cars"]["7 AI 6"]["laps"]) == 1


def test_only_so_many_sessions_are_kept(race, monkeypatch):
    monkeypatch.setattr(assistant_book, "_KEPT", 2)
    began = []
    for generation in range(1, 5):
        race.snap["session_generation"] = generation
        race.tick()
        began.append(race.now()["began"])
    kept = [session["began"] for session in link.read(link.BOOK)["sessions"]]
    assert kept == [began[2], began[1]]


def test_what_is_not_understood_does_not_end_the_book_and_is_said_once(race, caplog, monkeypatch):
    good = assistant_book.observer_state

    def broken(*_args):
        raise KeyError("no such thing")

    monkeypatch.setattr(assistant_book, "observer_state", broken)
    with caplog.at_level(logging.ERROR):
        for _time in range(3):
            race.clock += 1.0
            race.book.watch(copy.deepcopy(race.snap))
        wait_until(race.book._work.empty, 5, "the book")
        monkeypatch.setattr(assistant_book, "observer_state", good)
        race.tick()
    assert len(caplog.records) == 1


def _lap_of(time_ms: int, lowest: float, **more) -> dict:
    corner = {"n": 1, "time_ms": 5000, "entry_kmh": 120.0, "min_kmh": lowest, "exit_kmh": 110.0}
    return {"lap": 3, "time_ms": time_ms, "corners": [{**corner, "slows_m": 80.0}, None], **more}


def test_the_best_lap_of_a_driver_is_told_beside_the_one_of_the_user(race):
    race.book.set_lap(1, _lap_of(105_000, 81.0))
    race.book.set_lap(2, _lap_of(106_000, 70.0))  # Slower: not the best one.
    race.book.set_lap("r7", _lap_of(101_000, 88.0, driver="AI 6"))
    race.tick()
    assert "best_lap_corner_by_corner" not in ask("driver_report", driver="AI 6")
    # A lap that he drove in another session is not the best one of this.
    race.lap("AI 6", 101_000)
    told = ask("driver_report", driver="AI 6")["best_lap_corner_by_corner"]
    assert (told["time_s"], told["your_best_recorded_lap_s"]) == (101.0, 105.0)
    (corner,) = rows(told["corners"])
    assert (corner["lowest_kmh"], corner["your_lowest_kmh"]) == (88.0, 81.0)
    # The lap of the user has nothing beside it.
    race.lap(ME, 105_000)
    told = ask("driver_report")["best_lap_corner_by_corner"]
    assert told["your_best_recorded_lap_s"] is None
    assert "your_lowest_kmh" not in told["corners"]["columns"]
    # And the laps of a track that was left are forgotten.
    race.book.set_laps(None)
    race.snap["session_generation"] = 2
    race.tick()
    assert race.now()["own_best"] is None


# ----- What is told -------------------------------------------------


@pytest.mark.parametrize("tool", ["live_session", "session_history", "driver_report"])
def test_before_any_session_there_is_nothing_to_tell(tmp_path, tool):
    allow(tmp_path)
    with pytest.raises(ToolError, match="No session of LFS has been written down"):
        ask(tool)
    assert ask("studio_context")["live_data"] is False


def test_the_session_of_the_moment_is_the_one_of_the_observer(race, monkeypatch):
    race.wall = time.time()
    race.tick()
    said = ask("live_session")
    assert (said["live"], said["kind"], said["track"], said["cars"]) == (True, "race", "BL1", 11)
    assert ask("studio_context")["live_data"] is True
    table = rows(said["standings"])
    assert [row["position"] for row in table] == list(range(1, 12))
    assert table[1]["gap_to_first_s"] == 0.7
    own = said["car_on_screen"]
    assert (own["position"], own["ahead"]["driver"], own["behind"]) == (11, "AI 10", None)
    assert own["ahead"]["gap_s"] == 2.0  # What Observer shows: one decimal.
    assert (own["fuel_pct"], own["laps_of_fuel_left"]) == (47.3, 38.3)
    assert [row["wheel"] for row in rows(own["tyres"])] == ["FL", "FR", "RL", "RR"]
    assert "standings" not in ask("live_session", standings=False)


def test_the_user_is_told_apart_from_a_driver_they_watch(race):
    """Which one they are is still known when the race is over and they look at another one."""
    assert ask("live_session")["the_user_drives_as"] is None
    race.snap["view_local_driver"] = True
    race.tick()
    race.snap["view_local_driver"] = race[ME]["view"] = False
    race["AI 6"]["view"] = True
    race.tick()
    said = ask("live_session")
    assert (said["the_user_drives_as"], said["car_on_screen"]["driver"]) == (ME, "AI 6")
    assert ask("session_history")["the_user_drives_as"] == ME
    assert ask("driver_report")["the_user_drives_as"] == ME
    race.snap["session_generation"] = 2
    race.tick()
    assert ask("live_session")["the_user_drives_as"] is None
    assert ask("session_history", session=2)["the_user_drives_as"] == ME


def test_when_nothing_arrives_the_last_picture_is_told_with_its_time(race):
    said = ask("live_session")
    assert said["live"] is False and len(said["standings"]["rows"]) == 11
    assert said["as_of"] == time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(race.wall))


def test_how_the_gap_changes_is_known_at_the_first_question(race):
    """Studio has been looking all along: nobody had to ask before."""

    def drive(lap: int, node: int, gap: float) -> None:
        for row in race.snap["standings"]:
            row["lap"], row["node"] = lap, node
        race[ME]["interval_s"] = gap
        race.tick()

    drive(3, 42, 2.04)
    drive(4, 1, 1.80)
    drive(4, 42, 1.54)
    own = ask("live_session")["car_on_screen"]
    assert own["ahead"]["gap_change_over_the_last_lap_s"] == -0.5


def test_the_tyres_of_the_car_on_screen_are_told_lap_by_lap(race):
    each = dict.fromkeys(("FL", "FR", "RL", "RR"), 71.6)
    race.snap["tyre_trend"] = {
        "laps": [{"lap": 2, "grip_pct": each, "sectors_c": [each, {**each, "RR": 80.2}]}]
    }
    race.tick()
    (lap,) = rows(ask("live_session")["car_on_screen"]["tyres_lap_by_lap"])
    assert (lap["lap"], lap["FL_grip_in_hand_pct"], lap["RR_air_c_in_the_last_sector"]) == (
        2,
        72,
        80,
    )


def test_a_race_is_gone_over_when_it_is_over(race):
    race["AI 6"]["in_pit"] = True
    race.tick()
    race["AI 6"]["pit_stops"] = 1
    race["AI 6"]["in_pit"] = False
    race.lap("AI 6", 99_000)  # The fastest lap of all.
    race.lap("AI 6", 100_000)
    race.lap("AI 6", 104_000)
    race["AI 6"]["finished"] = True
    race.tick()
    race.snap["session_generation"] = 2
    race.tick()
    with pytest.raises(ToolError, match="kept 2 sessions"):
        ask("session_history", session=3)
    said = ask("session_history", session=2)
    assert (said["live"], said["sessions_kept"]) == (False, 2)
    told = [(line["driver"], line["what"], line["detail"]) for line in rows(said["what_happened"])]
    assert [what for _driver, what, _detail in told] == [
        "takes the chequered flag (position)",
        "fastest lap of the session (s)",
        "pit stop (its number)",
        "goes into the pits",
    ]
    assert told[1] == ("AI 6", "fastest lap of the session (s)", 99.0)
    second = rows(said["standings"])[1]
    assert (second["driver"], second["stops"], second["finished"]) == ("AI 6", 1, True)
    assert (second["laps_written_down"], second["median_of_those_s"]) == (3, 100.0)
    assert rows(ask("session_history")["what_happened"]) == []


def test_a_driver_is_found_by_name_by_a_part_of_it_or_by_position(race):
    race["AI 7"]["name"] = "Somebody Else"
    race["AI 8"]["name"] = "Somebody"
    race.tick()
    assert ask("driver_report")["driver"] == ME
    assert ask("driver_report", driver="ai 6")["position"] == 2
    assert ask("driver_report", driver="P2")["driver"] == "AI 6"
    assert ask("driver_report", driver="somebody")["driver"] == "Somebody"
    assert ask("driver_report", driver="else")["driver"] == "Somebody Else"
    with pytest.raises(ToolError, match=r"Several drivers .*'AI 1' \(position 1\)"):
        ask("driver_report", driver="ai ")
    with pytest.raises(ToolError, match=r"no such driver.*'AI 6'"):
        ask("driver_report", driver="Nobody")
    for row in race.snap["standings"]:
        row["view"] = False
    race.tick()
    assert ask("live_session")["car_on_screen"] is None
    with pytest.raises(ToolError, match="no car on screen"):
        ask("driver_report")


def test_two_drivers_with_one_name_are_told_apart_by_their_position(race):
    race["AI 7"]["name"] = "AI 6"
    race.lap("AI 6", 101_000)
    with pytest.raises(ToolError, match="Several drivers"):
        ask("driver_report", driver="AI 6")
    assert len(ask("driver_report", driver="2")["laps"]["rows"]) == 1
    assert ask("driver_report", driver="8")["laps"]["rows"] == []


def test_a_driver_who_left_can_still_be_asked_about(race):
    race.lap("AI 6", 101_000)
    race.snap["standings"].remove(race["AI 6"])
    race.tick()
    assert ask("session_history")["drivers_who_left"] == ["AI 6"]
    told = ask("driver_report", driver="AI 6")
    assert told["still_there"] is False and "position" not in told
    assert [lap["time_s"] for lap in rows(told["laps"])] == [101.0]


def test_the_answers_about_a_long_race_of_forty_cars_fit(race):
    """A client cuts a longer answer, or puts it away in a file."""
    one = race["AI 6"]
    race.snap["standings"] = [
        {**one, "pos": n, "plid": n, "name": f"Driver of a long name {n}", "view": n == 1}
        for n in range(1, 41)
    ]
    race.tick()
    book = race.now()
    corners = [[n, 5000, 120.0, 80.0, 110.0, 80.0] for n in range(1, 21)]
    for car in book["cars"].values():
        car["laps"] = [[n, 101_000 + n, 1, 12.3, 0, 1] for n in range(1, 301)]
        car["best"] = {"lap": 7, "time_ms": 101_007, "corners": corners}
    book["own_best"] = {"lap": 7, "time_ms": 101_000, "corners": corners}
    line = {"name": "Driver of a long name 1", "lap": 100, "kind": "contact", "at": book["at"]}
    line |= {"with": "Driver of a long name 2", "impact": "medium", "closing_kmh": 12.0}
    book["log"] = [line] * 400
    link.write(link.NOW, book)
    for tool in ("live_session", "session_history", "driver_report"):
        assert len(str(ask(tool))) < MOST_CHARACTERS
    told = ask("driver_report")
    assert told["laps_left_out"] == 300 - assistant_race._MOST_LAPS
    assert told["laps"]["rows"][-1][0] == 300
    assert ask("session_history")["earlier_things_left_out"] == 400 - assistant_race._MOST_LINES
