"""The best lap of every car, from the places the live snapshot gives of them.

Cars drive round Blackwood along the path of its table, quick on the
straights and slow in the corners. A snapshot comes ten times a second
with where each one is, as the capture writes it, and LFS counts each lap
and times it a moment after it ends. What each car did through every
corner is known from how it was made to drive.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from lfs_telemetry.telemetry.car_laps import FORGET_S, CarLaps
from lfs_telemetry.telemetry.corners import track_corners
from lfs_telemetry.telemetry.session_laps import lap_grid, rival_document
from lfs_telemetry.telemetry.track.loader import cached_track_geometry
from lfs_telemetry.telemetry.track.proximity import cached_proximity

GEOMETRY = cached_track_geometry("BL1")
ROUTE = cached_proximity("BL1")
LAP_M = ROUTE.lap_m
CORNERS = sorted(track_corners("BL1"), key=lambda corner: corner.start_m)
#: The path closed on itself, to place a car anywhere along the lap.
_S = np.append(GEOMETRY.s_m, LAP_M)
_X = np.append(GEOMETRY.xy[:, 0], GEOMETRY.xy[0, 0])
_Y = np.append(GEOMETRY.xy[:, 1], GEOMETRY.xy[0, 1])
FAST_MS, SLOW_MS, BRAKING_M, PULLING_M = 60.0, 25.0, 120.0, 150.0
TICK_S = 0.01


def _speed_ms(s_m: float) -> float:
    """Flat out, down to the speed of each corner over the metres before it, and up again."""
    speed = FAST_MS
    for corner in CORNERS:
        into, out = s_m - corner.start_m, s_m - corner.end_m
        if -BRAKING_M <= into < 0.0:
            speed = min(speed, SLOW_MS + (FAST_MS - SLOW_MS) * -into / BRAKING_M)
        elif into >= 0.0 and out <= 0.0:
            speed = min(speed, SLOW_MS)
        elif 0.0 < out <= PULLING_M:
            speed = min(speed, SLOW_MS + (FAST_MS - SLOW_MS) * out / PULLING_M)
    return speed


class Race:
    """Cars that drive, and the snapshots the capture writes of them."""

    def __init__(self, paces: dict[int, float], *, behind_line_m: float = 50.0):
        self.now = 500.0
        self.laps = CarLaps()
        self.paces = dict(paces)
        #: Metres driven by each car: the line is at every whole lap.
        self.raced = dict.fromkeys(paces, LAP_M - behind_line_m)
        self.clock = 0.0
        #: When each car was where, exactly: (seconds, metres) every hundredth.
        self.passed: dict[int, list[tuple[float, float]]] = {plid: [] for plid in paces}
        self.crossed: dict[int, list[float]] = {plid: [] for plid in paces}
        #: Laps LFS has counted of each car, and the time it gave the last.
        self.done = dict.fromkeys(paces, 0)
        self.last_ms: dict[int, int] = {}
        #: LFS tells the time of each lap it counts, and each car has a driver with a name.
        self.timed = True
        self.names: dict[int, object] = {}
        self.due: list[tuple[float, int, int]] = []
        self.away: dict[int, float] = {}  # metres a car is reported away from where it is
        self.pits: set[int] = set()
        self.viewed: int | None = None
        self.entries = {plid: 100 + plid for plid in paces}
        #: Who is handed every snapshot: the laps of these tests, unless another asks for them.
        self.take = lambda snapshot: self.laps.update(snapshot, route=self.route)
        self.generation, self.track, self.pace = 1, "BL1", 1.0
        #: LFS has its timing line this many metres after the line of the table (before it,
        #: when it is less than nothing), tells of a lap this long after the car is over it,
        #: and the capture hears of its time this many snapshots after it hears of the count.
        self.timing_m = 0.0
        self.lap_delay_s = 0.05
        self.time_lags = 0
        self._lagging: list[list[int]] = []
        #: How old the places of the cars are in each snapshot, one after another.
        self.ages = [0.03]
        self.route = ROUTE
        self._ticks = 0
        self._sent = 0

    # -- the cars ---------------------------------------------------------------

    def exact_s(self, plid: int, metres: float) -> float:
        """When the car had driven ``metres``."""
        times, places = zip(*self.passed[plid], strict=True)
        return float(np.interp(metres, places, times))

    def rows(self) -> list[dict]:
        rows = []
        for place, plid in enumerate(self.paces, 1):
            metres = (self.raced[plid] + self.away.get(plid, 0.0)) % LAP_M
            node = min(
                int(np.searchsorted(GEOMETRY.s_m, metres, side="right")) - 1, len(GEOMETRY.s_m) - 1
            )
            speed = _speed_ms(self.raced[plid] % LAP_M) * self.paces[plid]
            rows.append(
                {
                    "plid": plid,
                    "entry_id": self.entries[plid],
                    "pos": place,
                    "name": self.names.get(plid, f"Driver {plid}"),
                    "x": round(float(np.interp(metres, _S, _X)), 2),
                    "y": round(float(np.interp(metres, _S, _Y)), 2),
                    "node": int(GEOMETRY.pth_node[node]),
                    "speed_kmh": round(speed * 3.6, 1),
                    "lap": self.done[plid] + 1,
                    "last_lap_ms": self.last_ms.get(plid),
                    "in_pit": plid in self.pits,
                    "view": plid == self.viewed,
                }
            )
        return rows

    def snapshot(self, **changes) -> dict:
        """What the capture writes now; the places of the cars are a moment old."""
        age = self.ages[self._sent % len(self.ages)]
        self._sent += 1
        snapshot = {
            "ts": round(self.now + age, 3),
            "cars_age_s": age,
            "game_pace": self.pace,
            "session_generation": self.generation,
            "track": self.track,
            "standings": self.rows(),
            **changes,
        }
        if self.pace is None:
            del snapshot["game_pace"]  # a capture that does not say goes at the pace of the clock
        return snapshot

    def send(self, **changes) -> None:
        self.take(self.snapshot(**changes))
        for item in self._lagging:
            item[0] -= 1
        for _left, plid, time_ms in [item for item in self._lagging if item[0] <= 0]:
            self.last_ms[plid] = time_ms
        self._lagging = [item for item in self._lagging if item[0] > 0]

    def drive(self, seconds: float, *, positions: bool = True) -> None:
        for _ in range(round(seconds / TICK_S)):
            for plid, pace in self.paces.items():
                before = self.raced[plid]
                self.passed[plid].append((self.clock, before))
                self.raced[plid] = before + _speed_ms(before % LAP_M) * pace * TICK_S
                if (self.raced[plid] - self.timing_m) // LAP_M > (before - self.timing_m) // LAP_M:
                    line = ((self.raced[plid] - self.timing_m) // LAP_M) * LAP_M + self.timing_m
                    at = self.clock + TICK_S * (line - before) / (self.raced[plid] - before)
                    self.crossed[plid].append(at)
                    # LFS times no lap at the first crossing after a standing start.
                    if len(self.crossed[plid]) > 1:
                        first = len(self.crossed[plid]) == 2
                        lap_s = at if first else at - self.crossed[plid][-2]
                        self.due.append((at + self.lap_delay_s, plid, round(lap_s * 1000.0)))
            self.clock += TICK_S
            self.now += TICK_S
            self._ticks += 1
            for item in [item for item in self.due if item[0] <= self.clock]:
                self.due.remove(item)
                _at, plid, time_ms = item
                self.done[plid] += 1
                if not self.timed:
                    continue
                if self.time_lags:
                    self._lagging.append([self.time_lags, plid, time_ms])
                else:
                    self.last_ms[plid] = time_ms
            if positions and self._ticks % 10 == 0:
                self.send()

    def until(self, plid: int, done: int, more_s: float = 1.0) -> None:
        """Drive until LFS has counted ``done`` laps of the car, and a little more."""
        while self.done[plid] < done or self.due:
            self.drive(0.5)
        self.drive(more_s)

    def lap_s(self, plid: int, number: int) -> float:
        """How long the car took over the lap LFS counts as ``number``, from line to line."""
        return self.crossed[plid][number] - self.crossed[plid][number - 1]

    def corners_s(self, plid: int, number: int) -> list[float]:
        # The first crossing, where lap 1 begins for the places, is at one lap.
        base = number * LAP_M
        return [
            self.exact_s(plid, base + corner.end_m) - self.exact_s(plid, base + corner.start_m)
            for corner in CORNERS
        ]

    def best(self, plid: int):
        return self.laps.best().get(plid)


def test_a_lap_is_kept_as_the_places_the_car_was_seen_at():
    race = Race({7: 1.0})
    race.until(7, 2)
    lap = race.best(7)
    assert lap is not None and lap.number == 2 and lap.driver == "Driver 7"
    assert lap.time_ms == round(race.lap_s(7, 2) * 1000.0)
    sizes = {len(values) for values in (lap.along_m, lap.clock_s, lap.kmh, lap.x, lap.y)}
    assert len(sizes) == 1 and sizes.pop() > 500
    # From the last place before the line to the first after the next crossing, in order.
    assert lap.along_m[0] <= 0.0 < lap.along_m[1] and lap.along_m[-2] < LAP_M <= lap.along_m[-1]
    assert np.all(np.diff(lap.along_m) > 0.0) and np.all(np.diff(lap.clock_s) > 0.0)
    # The clock starts at the line and the lap is as long as LFS timed it.
    assert float(np.interp(0.0, lap.along_m, lap.clock_s)) == pytest.approx(0.0, abs=1e-9)
    assert float(np.interp(LAP_M, lap.along_m, lap.clock_s)) == pytest.approx(lap.time_ms / 1000.0)
    # A second or so into the next lap, only the places of that one are still held, and
    # the one before the line with them.
    trail = race.laps._trails[7]
    assert 10 <= len(trail.when) <= 17 and trail.total[0] < trail.start <= trail.total[1]


def test_the_time_through_each_corner_of_a_lap_is_the_one_the_car_took():
    race = Race({7: 1.0})
    race.until(7, 2)
    document = rival_document(race.best(7), CORNERS, LAP_M)
    assert document["lap"] == 2 and document["driver"] == "Driver 7"
    assert document["time_ms"] == round(race.lap_s(7, 2) * 1000.0)
    assert [corner["n"] for corner in document["corners"]] == [c.number for c in CORNERS]
    exact = race.corners_s(7, 2)
    # Ten places a second of a car that slows from 216 to 90 km/h: to three thousandths.
    for corner, seconds in zip(document["corners"], exact, strict=True):
        assert corner["time_ms"] == pytest.approx(seconds * 1000.0, abs=3.0)
    # The channels are read where those of a lap of the driver are, the lap clock from
    # nothing to the time of LFS.
    grid = lap_grid(LAP_M)
    traces = document["traces"]
    assert set(traces) == {"t", "speed", "x", "y"}
    assert document["points"] == len(grid) == len(traces["t"])
    assert traces["t"][0] == 0 and traces["t"][-1] == document["time_ms"]
    began = race.exact_s(7, 2 * LAP_M)
    for index in (0, 40, 150, 900, len(grid) - 1):
        metres = float(grid[index])
        seconds = race.exact_s(7, 2 * LAP_M + metres) - began
        assert traces["t"][index] == pytest.approx(seconds * 1000.0, abs=4.0)
        assert traces["speed"][index] == pytest.approx(_speed_ms(metres) * 3.6, abs=4.0)
        assert (traces["x"][index], traces["y"][index]) == pytest.approx(
            (float(np.interp(metres, _S, _X)), float(np.interp(metres, _S, _Y))), abs=0.6
        )


def test_the_slowest_speed_of_a_corner_and_where_the_car_slowed_down_for_it(monkeypatch):
    race = Race({7: 1.0})
    race.until(7, 2)
    free = 0
    document = rival_document(race.best(7), CORNERS, LAP_M)
    for place, (corner, figures) in enumerate(zip(CORNERS, document["corners"], strict=True)):
        assert figures["min_kmh"] == pytest.approx(SLOW_MS * 3.6, abs=0.05)
        assert figures["entry_kmh"] == pytest.approx(SLOW_MS * 3.6, abs=1.5)
        assert figures["exit_kmh"] == pytest.approx(SLOW_MS * 3.6, abs=1.5)
        # It lifts 120 m before a corner, and its places are 6 m apart at that speed. One
        # that follows another closely is slowed down for from the end of that one, if at all.
        slows = figures["slows_m"]
        before = CORNERS[place - 1].end_m if place else None
        into = corner.apex_m - corner.start_m
        if before is None or corner.start_m - before >= BRAKING_M + PULLING_M:
            free += 1
            assert slows is not None and BRAKING_M - 1.0 <= slows - into <= BRAKING_M + 7.0
        else:
            assert slows is None or 0.0 <= slows - into <= corner.start_m - before
    assert free >= 3
    # A corner taken almost flat out is one the car did not slow down for.
    monkeypatch.setattr("tests.telemetry.test_car_laps.SLOW_MS", FAST_MS - 1.0)
    flat = Race({7: 1.0})
    flat.until(7, 2)
    corners = rival_document(flat.best(7), CORNERS, LAP_M)["corners"]
    assert corners and all(corner["slows_m"] is None for corner in corners)
    assert all(corner["min_kmh"] == pytest.approx(212.4, abs=0.05) for corner in corners)


def test_the_moment_of_a_place_is_put_on_the_even_beat_of_lfs():
    # The clock of the capture goes in steps of 15 ms: the places of the cars are that much
    # older or newer than it says, now and then, for a while.
    exact = Race({7: 1.0})
    rough = Race({7: 1.0})
    rough.ages = [0.03] * 23 + [0.045] * 17 + [0.03] * 31 + [0.015] * 13
    for race in (exact, rough):
        race.until(7, 2)
    lap = rough.best(7)
    assert lap is not None and lap.time_ms == exact.best(7).time_ms
    # Its places are an even tenth of a second apart all the same.
    assert np.diff(lap.clock_s) == pytest.approx(np.diff(exact.best(7).clock_s), abs=2e-4)
    corners = rival_document(lap, CORNERS, LAP_M)["corners"]
    for corner, seconds in zip(corners, rough.corners_s(7, 2), strict=True):
        assert corner["time_ms"] == pytest.approx(seconds * 1000.0, abs=3.0)
    # A snapshot that was not read leaves a place out: the next one is two beats later.
    holed = Race({7: 1.0})
    holed.until(7, 1)
    for _ in range(40):
        holed.drive(0.4)
        holed.drive(0.1, positions=False)
    holed.until(7, 2)
    lap = holed.best(7)
    assert lap is not None and len(lap.clock_s) <= len(exact.best(7).clock_s) - 35
    assert sorted({round(float(step), 3) for step in np.diff(lap.clock_s)}) == [0.1, 0.2]
    corners = rival_document(lap, CORNERS, LAP_M)["corners"]
    for corner, seconds in zip(corners, holed.corners_s(7, 2), strict=True):
        assert corner["time_ms"] == pytest.approx(seconds * 1000.0, abs=6.0)


def test_the_best_lap_of_each_car_is_kept():
    race = Race({3: 1.0, 9: 0.9})
    assert race.laps.revision == 0 and race.laps.best() == {}
    race.until(9, 2)
    quick, slow = race.best(3), race.best(9)
    assert set(race.laps.best()) == {3, 9} and race.laps.revision == 2
    assert quick.time_ms < slow.time_ms and quick.number == 2 == slow.number
    assert slow.time_ms == pytest.approx(quick.time_ms / 0.9, rel=0.001)
    # The slower car loses in every corner what its pace says.
    ours, theirs = (rival_document(lap, CORNERS, LAP_M)["corners"] for lap in (quick, slow))
    for a, b in zip(ours, theirs, strict=True):
        assert b["time_ms"] == pytest.approx(a["time_ms"] / 0.9, abs=8.0)
    # A lap in the same time, to the thousandth, is not a better one.
    race.until(3, 3)
    assert race.last_ms[3] == quick.time_ms
    assert race.best(3) is quick and race.laps.revision == 2
    # A slower lap afterwards changes nothing, and a quicker one is the best from then on.
    race.paces[3] = 0.8
    race.until(3, 4)
    assert race.best(3) is quick and race.laps.revision == 2
    race.paces[3] = 1.05
    race.until(3, 5)
    assert race.best(3).number == 5 and race.best(3).time_ms < quick.time_ms
    assert race.laps.revision == 3
    # What is handed out is not what is kept.
    race.laps.best().clear()
    assert set(race.laps.best()) == {3, 9}


def test_the_lap_from_the_grid_is_not_a_lap_from_line_to_line():
    race = Race({7: 1.0})
    race.until(7, 1)
    # LFS has timed lap 1 from the start, a second longer than from the line.
    assert race.done[7] == 1 and race.last_ms[7]
    assert race.best(7) is None and race.laps.revision == 0


@pytest.mark.parametrize("where", ["in", "out"])
def test_a_lap_through_the_pits_is_not_kept(where):
    race = Race({7: 1.0})
    race.until(7, 2)
    race.paces[7] = 1.1  # quicker from here on: a lap that counts would be the best
    if where == "in":
        # In the pit lane when lap 3 ends, and out of it early on lap 4.
        race.drive(40.0)
        race.pits.add(7)
        race.until(7, 3, more_s=3.0)
        race.pits.clear()
    else:
        # Lap 3 on the road; a visit to the pit lane in the middle of lap 4.
        race.until(7, 3)
        assert race.best(7).number == 3
        race.drive(20.0)
        race.pits.add(7)
        race.drive(5.0)
        race.pits.clear()
    kept = race.best(7)
    race.until(7, 4)
    assert race.best(7) is kept
    # The lap after it, from line to line on the road, is kept again.
    race.paces[7] = 1.2
    race.until(7, 5)
    assert race.best(7).number == 5


def test_a_car_that_jumps_or_goes_silent_starts_its_lap_again():
    race = Race({7: 1.0})
    race.until(7, 2)
    kept = race.best(7)
    race.paces[7] = 1.1
    # A reset puts it 400 m back: it did not drive there, and LFS counts its laps when
    # it is still far from where its places say.
    race.drive(10.0)
    race.away[7] = -400.0
    race.until(7, 4)
    assert race.best(7) is kept
    # Back where it is, in the middle of lap 5: that lap began elsewhere.
    race.drive(10.0)
    race.away.clear()
    race.until(7, 5)
    assert race.best(7) is kept
    race.until(7, 6)
    assert race.best(7).number == 6
    # Two seconds without places in the middle of a lap: it is not in one piece.
    race.paces[7] = 1.2
    race.drive(20.0)
    race.drive(2.0, positions=False)
    race.until(7, 7)
    assert race.best(7).number == 6
    race.until(7, 8)
    assert race.best(7).number == 8


@pytest.mark.parametrize("what", ["x", "y", "node", "speed_kmh"])
def test_a_car_whose_place_is_not_known_for_a_moment_starts_its_lap_again(what):
    race = Race({7: 1.0})
    race.until(7, 1)
    race.drive(20.0)
    # A car that lags has no place in the snapshot, and one off the road no node.
    snapshot = race.snapshot()
    snapshot["standings"][0][what] = None
    race.laps.update(snapshot, route=ROUTE)
    assert 7 not in race.laps._trails
    race.until(7, 2)
    assert race.best(7) is None
    race.until(7, 3)
    assert race.best(7).number == 3
    # A row that is no row, or of no car, is passed over.
    snapshot = race.snapshot()
    row = snapshot["standings"][0]
    snapshot["standings"] += [
        None,
        {**row, "plid": None},
        {**row, "plid": True},
        {**row, "plid": 2.0},
    ]
    race.laps.update(snapshot, route=ROUTE)
    assert list(race.laps._trails) == [7]


def test_a_lap_that_lfs_counts_late_or_before_the_car_is_seen_past_the_line():
    # LFS counts the lap after the place that shows the car past the line of the table.
    late = Race({7: 1.0})
    late.lap_delay_s = 0.6
    late.until(7, 2)
    assert late.best(7).number == 2
    # And before it: at Rockingham its timing line is some 24 m before that of the table,
    # which the car takes four tenths to drive.
    early = Race({7: 1.0})
    early.timing_m = -24.0
    early.until(7, 2)
    assert early.best(7).number == 2
    assert early.best(7).time_ms == pytest.approx(late.best(7).time_ms, abs=2)
    assert np.array_equal(early.best(7).along_m, late.best(7).along_m)
    # A count that comes long after the line is of no lap that was seen to end.
    never = Race({7: 1.0})
    never.lap_delay_s = 5.0
    never.until(7, 3)
    assert never.best(7) is None


@pytest.mark.parametrize("lags", [0, 1])
def test_the_time_of_a_lap_is_read_once_lfs_has_told_it(lags):
    # The count of a lap and its time are two notices of LFS, which the capture can hear
    # with a snapshot between them. Every lap is quicker than the one before, by less
    # than what tells two laps apart: a time read too soon would be that of the lap before.
    race = Race({7: 1.0})
    race.time_lags = lags
    for number in (2, 3, 4):
        race.paces[7] *= 1.002
        race.until(7, number)
        lap = race.best(7)
        assert lap.number == number
        assert lap.time_ms == round(race.lap_s(7, number) * 1000.0)


def test_another_session_or_another_track_forgets_the_laps():
    race = Race({7: 1.0})
    race.until(7, 2)
    assert race.best(7) is not None and race.laps.revision == 1
    race.generation += 1
    race.drive(0.2)
    assert race.best(7) is None and race.laps.revision == 2
    # The lap under way when it began again is not whole; the one after it is.
    race.until(7, 3)
    assert race.best(7) is None
    race.until(7, 4)
    assert race.best(7).number == 4 and race.laps.revision == 3
    race.track = "BL2"
    race.drive(0.2)
    assert race.best(7) is None and race.laps.revision == 4
    race.until(7, 6)
    assert race.best(7).number == 6
    # Without a track to go round, the lap under way is dropped and the best stays.
    kept = race.best(7)
    race.paces[7] = 1.1
    race.drive(10.0)
    race.route = None
    race.send()
    race.route = ROUTE
    race.until(7, 7)
    assert race.best(7) is kept
    race.until(7, 8)
    assert race.best(7).number == 8


@pytest.mark.parametrize("apart", [FORGET_S + 1.0, -5.0])
def test_snapshots_far_apart_or_out_of_order_are_of_another_capture(apart):
    race = Race({7: 1.0})
    race.until(7, 2)
    assert race.best(7) is not None
    race.now += apart
    race.send()
    assert race.best(7) is None and not race.laps._trails[7].start
    race.until(7, 4)
    assert race.best(7).number == 4
    # Nearer than that they are of the same one, and a snapshot without a clock is of none.
    race.now += FORGET_S - 1.0
    race.send()
    assert race.best(7).number == 4
    race.laps.update(race.snapshot(ts=None), route=ROUTE)
    assert race.best(7) is None


def test_another_car_in_the_place_of_one_does_not_inherit_its_lap():
    race = Race({3: 1.0, 9: 0.9})
    race.until(9, 2)
    assert set(race.laps.best()) == {3, 9}
    revision = race.laps.revision
    # The slot of car 9 is freed and another car takes it: LFS gives it the same number.
    race.entries[9] = 500
    race.drive(0.2)
    assert set(race.laps.best()) == {3} and race.laps.revision == revision + 1
    assert race.laps._trails[9].start is None
    race.until(9, 4)
    assert race.best(9).number == 4
    # A car that leaves the track keeps its lap until the session ends.
    del race.paces[3]
    race.drive(0.2)
    assert set(race.laps.best()) == {3, 9}


def test_a_pause_is_not_time_of_a_lap():
    race = Race({7: 1.0})
    race.until(7, 1)
    race.drive(20.0)
    race.pace = 0.0
    # LFS goes on telling the same places, each a little older or newer than the last.
    race.ages = [0.03, 0.045, 0.015, 0.03, 0.05]
    for _ in range(50):
        # Five seconds of a paused game: the same places, and the clock of the PC goes on.
        race.now += 0.1
        race.send()
    race.pace, race.ages = 1.0, [0.03]
    race.until(7, 2)
    lap = race.best(7)
    assert lap is not None and lap.number == 2
    assert lap.time_ms == round(race.lap_s(7, 2) * 1000.0)
    # The lap is the one of a game that was never paused: no place twice, no time added.
    calm = Race({7: 1.0})
    calm.until(7, 2)
    assert len(lap.clock_s) == len(calm.best(7).clock_s)
    assert lap.clock_s == pytest.approx(calm.best(7).clock_s, abs=1e-6)
    assert np.array_equal(lap.along_m, calm.best(7).along_m)


def test_the_same_places_told_twice_are_taken_once():
    race = Race({7: 1.0})
    race.until(7, 1)
    for _ in range(300):
        race.drive(0.1)
        # The next snapshot comes before LFS says where the cars are again: its clock is
        # 40 ms on and the places 40 ms older, a thousandth more or less.
        again = race.snapshot()
        again["ts"] = round(again["ts"] + 0.040, 3)
        again["cars_age_s"] = round(again["cars_age_s"] + 0.039, 3)
        race.laps.update(again, route=ROUTE)
    race.until(7, 2)
    lap = race.best(7)
    assert lap is not None
    calm = Race({7: 1.0})
    calm.until(7, 2)
    assert np.array_equal(lap.along_m, calm.best(7).along_m)
    assert lap.clock_s == pytest.approx(calm.best(7).clock_s, abs=1e-6)


def test_a_car_that_never_reaches_the_line_does_not_grow_without_end():
    race = Race({7: 0.01}, behind_line_m=1000.0)  # it crawls: 400 m in these 700 s
    race.drive(700.0)
    assert 500 < len(race.laps._trails[7].when) < 6100
    assert race.best(7) is None


def test_a_snapshot_without_cars_keeps_no_lap_under_way():
    race = Race({7: 1.0})
    race.until(7, 2)
    kept = race.best(7)
    race.paces[7] = 1.1
    for missing in ({"cars_age_s": None}, {"standings": None}):
        number = race.done[7]
        race.drive(10.0)
        race.send(**missing)
        assert not race.laps._trails
        race.until(7, number + 1)
        assert race.best(7) is kept
        race.until(7, number + 2)
        kept = race.best(7)
        assert kept.number == number + 2
        race.paces[7] *= 1.05


def test_a_track_that_does_not_close_keeps_no_lap():
    class Open:
        lap_m = 0.0
        position = staticmethod(ROUTE.position)

    race = Race({7: 1.0})
    race.route = Open
    race.until(7, 3)
    assert race.best(7) is None and not race.laps._trails


def test_a_jump_away_and_back_in_the_middle_of_a_lap_breaks_it():
    race = Race({7: 1.0})
    race.until(7, 2)
    kept = race.best(7)
    race.paces[7] = 1.1
    race.drive(30.0)
    # Lag has the car 60 m on for three tenths of a second, and back where it is. LFS
    # times its lap as if nothing, and so would its two crossings of the line.
    race.away[7] = 60.0
    race.drive(0.3)
    race.away.clear()
    race.until(7, 3)
    assert race.best(7) is kept
    race.until(7, 4)
    assert race.best(7).number == 4
    # LFS puts the car 400 m back, and from there it drives on: it crosses the line when
    # it does and LFS times the lap that long, but it did not drive it in one piece.
    kept = race.best(7)
    race.paces[7] = 1.3
    race.drive(30.0)
    race.raced[7] -= 400.0
    race.until(7, 5)
    assert race.best(7) is kept
    race.until(7, 6)
    assert race.best(7).number == 6


def test_a_car_that_goes_back_over_the_line_begins_its_lap_at_the_next_crossing():
    race = Race({7: 1.0})
    race.until(7, 2)
    while LAP_M - race.raced[7] % LAP_M > 6.5:
        race.drive(0.1)
    race.drive(0.1)
    past = race.raced[7] % LAP_M
    trail = race.laps._trails[7]
    line = trail.start
    assert past < 6.5 and line == pytest.approx(race.raced[7] - past) and not trail.broken
    # Its next place is 2 m before the line: the lap it had begun did not begin there.
    race.away[7] = -(past + 8.0)
    race.drive(0.1)
    assert race.laps._trails[7] is trail and trail.start is None and trail.broken
    # Over the line again, and from there a lap like any other.
    race.away.clear()
    race.drive(0.1)
    assert race.laps._trails[7] is trail and trail.start == line and not trail.broken
    race.paces[7] = 1.1
    race.until(7, 4)
    assert race.best(7).number == 4


def test_a_car_that_rolls_back_a_little_does_not_make_its_places_go_back():
    race = Race({7: 1.0})
    race.until(7, 2)
    race.paces[7] = 1.1
    race.drive(30.0)
    race.away[7] = -9.0  # one notice of LFS has it some metres behind where it was
    race.drive(0.1)
    race.away.clear()
    race.until(7, 3)
    lap = race.best(7)
    assert lap.number == 3
    steps = np.diff(lap.along_m)
    assert np.all(steps >= 0.0) and int(np.sum(steps == 0.0)) == 1


def test_a_lap_whose_time_lfs_never_tells_is_not_kept():
    race = Race({7: 1.0})
    race.timed = False
    race.until(7, 3)
    assert race.best(7) is None and race.last_ms == {}


def test_a_time_that_does_not_agree_with_the_places_is_of_another_lap():
    # The time comes two snapshots after the count: what is read is the time of the lap
    # before, which was a second slower.
    race = Race({7: 1.0})
    race.time_lags = 2
    for number in (2, 3, 4):
        race.paces[7] *= 1.01
        race.until(7, number)
    assert race.best(7) is None


def test_a_driver_without_a_name_is_still_a_driver():
    race = Race({7: 1.0})
    race.names[7] = None
    race.until(7, 2)
    assert race.best(7).driver == ""


def test_a_capture_that_does_not_say_its_pace_goes_at_that_of_the_clock():
    race = Race({7: 1.0})
    race.pace = None
    race.until(7, 2)
    calm = Race({7: 1.0})
    calm.until(7, 2)
    assert race.best(7).time_ms == calm.best(7).time_ms
    assert race.best(7).clock_s == pytest.approx(calm.best(7).clock_s, abs=1e-6)


def test_a_snapshot_written_just_before_lfs_tells_the_places_again_has_them_old():
    # Now a hundredth of a second old, now almost a tenth: the capture writes when it
    # writes, and LFS tells when it tells. The moment of a place is not that of its snapshot.
    race = Race({7: 1.0})
    race.ages = [0.01] * 7 + [0.095] * 5 + [0.04] * 3
    race.until(7, 2)
    calm = Race({7: 1.0})
    calm.until(7, 2)
    assert race.best(7).time_ms == calm.best(7).time_ms
    assert race.best(7).clock_s == pytest.approx(calm.best(7).clock_s, abs=1e-6)


# ---------------------------------------------------------------------------
# With the snapshots that the capture really builds
# ---------------------------------------------------------------------------


class Captured(Race):
    """The same cars, told by LFS to a race context that the capture makes its snapshots of."""

    def __init__(self, monkeypatch, paces: dict[int, float]):
        from lfs_telemetry.telemetry.protocol import insim

        super().__init__(paces)
        monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: self.now))
        self.ctx = insim.RaceContext()
        self.ctx.connected = True
        self.ctx.track = "BL1"
        self.ctx.race_in_progress = 1
        self.told = dict.fromkeys(paces, 0)

    def snapshot(self, **changes) -> dict:
        from lfs_telemetry.telemetry.live_publisher import build_snapshot
        from lfs_telemetry.telemetry.protocol.packets import CompCar, InSimLap, InSimMCI

        rows = self.rows()
        for row in rows:
            plid = row["plid"]
            if self.done[plid] > self.told[plid] and plid in self.last_ms:
                self.told[plid] = self.done[plid]
                self.ctx.update(
                    InSimLap(
                        player_id=plid,
                        laps_done=self.done[plid],
                        lap_time_ms=self.last_ms[plid],
                        elapsed_time_ms=round(self.clock * 1000.0),
                        flags=0,
                        penalty=0,
                        num_stops=0,
                        fuel200=255,
                    )
                )
        cars = [
            CompCar(
                node=row["node"],
                lap=row["lap"],
                player_id=row["plid"],
                position=row["pos"],
                info=0,
                x_m=row["x"],
                y_m=row["y"],
                z_m=0.0,
                speed_ms=row["speed_kmh"] / 3.6,
                direction_rad=0.0,
                heading_rad=0.0,
                ang_vel_rads=0.0,
            )
            for row in rows
        ]
        self.ctx.update(InSimMCI(cars=cars))
        return build_snapshot(self.ctx, armed=False, samples_count=0, monotonic_ts=self.now + 0.03)


def test_the_laps_are_read_from_the_snapshots_that_the_capture_builds(monkeypatch):
    """What a lap is made of is what ``build_snapshot`` publishes of every car, by those names."""
    race = Captured(monkeypatch, {3: 1.0, 9: 0.9})
    race.until(9, 2)
    quick, slow = race.best(3), race.best(9)
    assert quick is not None and slow is not None
    assert (quick.number, slow.number) == (2, 2)
    assert quick.time_ms == round(race.lap_s(3, 2) * 1000.0) < slow.time_ms
    # No driver is known of a car that LFS has only told the place of.
    assert quick.driver == "PLID 3"
    corners = rival_document(quick, CORNERS, LAP_M)["corners"]
    for corner, seconds in zip(corners, race.corners_s(3, 2), strict=True):
        assert corner["time_ms"] == pytest.approx(seconds * 1000.0, abs=3.0)
        assert corner["min_kmh"] == pytest.approx(SLOW_MS * 3.6, abs=0.1)
    # A race that starts again is another session of the capture: the laps go with it.
    race.ctx.session_generation += 1
    race.drive(0.2)
    assert race.laps.best() == {}
