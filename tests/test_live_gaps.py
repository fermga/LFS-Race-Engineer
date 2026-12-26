"""Live gaps: how long ago the car in front was where the other one is now.

Two cars go round a circuit of 1 km that has a straight at 60 m/s and a
hairpin at 15 m/s. Their positions arrive as those of LFS do: a path node
and a lap count, ten times a second. The second car does what the first
one did some seconds before, so the gap between them is always known.
"""

from __future__ import annotations

import itertools
import math
from types import SimpleNamespace

import pytest

from lfs_telemetry.telemetry.live_gaps import PassageBook
from lfs_telemetry.telemetry.live_publisher import FinishLineSeam, build_snapshot
from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    CCI_LAG,
    CCI_OOB,
    ISS_PAUSED,
    CompCar,
    InSimMCI,
)

NODES, NODE_M = 100, 10.0
LAP_M = NODES * NODE_M
#: The finish is not at node 0, and LFS counts the lap a little after it.
FINISH, LINE_M = 40, 7.0
NODE_TO_S_M = [((node - FINISH) % NODES) * NODE_M for node in range(NODES)]
GAP_S = 4.0


def _speed_ms(s_m: float) -> float:
    """A straight of 600 m, the braking, a hairpin and the way out of it."""
    if s_m < 600.0:
        return 60.0
    if s_m < 700.0:
        return 60.0 - 0.45 * (s_m - 600.0)
    return 15.0 if s_m < 800.0 else 15.0 + 0.225 * (s_m - 800.0)


class Race:
    """The cars, the clock and what the snapshots say of them."""

    def __init__(self, monkeypatch, gap_s: float = GAP_S, view: int = 2) -> None:
        self.now = 500.0
        monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: self.now))
        self.ctx = RaceContext()
        self.ctx.connected = True
        self.ctx.track = "XX1"
        self.ctx.race_in_progress = 1
        self.ctx.view_player_id = view
        self.book, self.seam = PassageBook(), FinishLineSeam()
        self.raced = {1: LAP_M, 2: LAP_M}
        self.astray = {1: 0, 2: 0}  # nodes away from where the car is
        self.speed = {1: 0.0, 2: 0.0}
        self.info = {1: 0, 2: 0}
        self.late = itertools.cycle([0.03])  # from the packet to the snapshot
        self.line_m = LINE_M
        self.passed: list[tuple[float, float]] = []  # when the first car was where
        self.race_s = self.wait = 0.0
        self._drive(gap_s, 1.0, 0.0)

    def _drive(self, seconds: float, front: float, rear: float) -> None:
        for _ in range(round(seconds * 100)):
            self.passed.append((self.race_s, self.raced[1]))
            self.race_s += 0.01
            for plid, pace in ((1, front), (2, rear)):
                self.speed[plid] = _speed_ms(self.raced[plid] % LAP_M) * pace
                self.raced[plid] += self.speed[plid] * 0.01

    def exact_s(self) -> float:
        """How long ago the first car was last where the second one is."""
        return self.race_s - max(at for at, raced in self.passed if raced <= self.raced[2])

    def _car(self, plid: int) -> CompCar:
        raced = self.raced[plid]
        s_m = raced % LAP_M
        angle = 2 * math.pi * s_m / LAP_M
        radius = LAP_M / (2 * math.pi)
        return CompCar(
            node=(int(s_m // NODE_M) + FINISH + self.astray[plid]) % NODES,
            lap=int((raced - self.line_m) // LAP_M),
            player_id=plid,
            position=plid,
            info=self.info[plid],
            x_m=radius * math.cos(angle),
            y_m=radius * math.sin(angle),
            z_m=0.0,
            speed_ms=abs(self.speed[plid]),
            direction_rad=angle,
            heading_rad=angle,
            ang_vel_rads=0.0,
        )

    def snapshot(self, passages: PassageBook | None, *, alone: bool = False) -> dict:
        snap = build_snapshot(
            self.ctx,
            armed=False,
            samples_count=0,
            monotonic_ts=self.now + self.wait,
            node_to_s_m=NODE_TO_S_M,
            track_length_m=LAP_M,
            seam=self.seam,
            passages=passages,
        )
        if alone:
            return {}
        row = next(row for row in snap["standings"] if row["pos"] == 2)
        side = "ahead" if self.ctx.view_player_id == 2 else "behind"
        assert row["gap_to_leader_s"] == row["interval_s"]
        return {"row": row["interval_s"], "layer": snap["traffic"][f"{side}_gap_s"]}

    def run(
        self, seconds: float, *, front: float = 1.0, rear: float = 1.0, rate: float = 1.0
    ) -> list[SimpleNamespace]:
        """Drive on. ``front`` and ``rear`` scale the speed, ``rate`` the clock of the game."""
        readings = []
        for _ in range(round(seconds * 10)):
            self._drive(0.1 * rate, front, rear)
            self.now += 0.1
            self.wait = next(self.late)
            self.ctx.update(InSimMCI(cars=[self._car(1), self._car(2)]))
            before, now = self.snapshot(None), self.snapshot(self.book)
            readings.append(
                SimpleNamespace(**now, distance=before["row"], exact=self.exact_s(), at=self.race_s)
            )
        return readings


@pytest.fixture
def race(monkeypatch) -> Race:
    return Race(monkeypatch)


def _exact(readings: list[SimpleNamespace], within: float = 0.12) -> bool:
    return all(
        abs(reading.row - reading.exact) <= within and abs(reading.layer - reading.exact) <= within
        for reading in readings
    )


def test_a_steady_gap_reads_the_same_on_the_straight_and_in_the_hairpin(race):
    race.run(GAP_S + 0.5)  # until the second car is where the first one was first seen
    readings = race.run(75.0)  # more than two laps

    assert _exact(readings)
    assert all(3.9 < reading.row < 4.1 for reading in readings)
    # The same cars, by the distance between them and a speed.
    assert min(reading.distance for reading in readings) < 2.5
    assert max(reading.distance for reading in readings) > 10.0


@pytest.mark.parametrize("gap_s", [0.3, 1.0, 20.0])
def test_it_is_as_exact_close_behind_and_most_of_a_lap_away(monkeypatch, gap_s):
    race = Race(monkeypatch, gap_s)
    race.run(gap_s + 0.5)
    assert _exact(race.run(60.0))


def test_it_holds_at_the_finish_line_wherever_lfs_counts_the_lap(race):
    race.line_m = -24.0
    race.run(GAP_S + 0.5)
    assert _exact(race.run(75.0))


def test_the_reading_does_not_tremble(monkeypatch):
    """The two cars are never seen at the same point of a node, nor on time."""
    race = Race(monkeypatch, 2.05)
    race.late = itertools.cycle([0.0, 0.07, 0.02, 0.09, 0.05])
    race.run(2.5)
    readings = race.run(60.0)
    assert _exact(readings, within=0.08)
    steps = [abs(after.row - before.row) for before, after in itertools.pairwise(readings)]
    assert sum(steps) / len(steps) < 0.02


def test_two_cars_nose_to_tail_keep_their_tenths(monkeypatch):
    """They share a node in the hairpin. The lap before must not shorten that gap."""
    race = Race(monkeypatch, 0.3)
    race.late = itertools.cycle([0.0, 0.07, 0.02, 0.09, 0.05])
    race.run(28.0)
    for pace in (1.0, 0.96, 1.02, 0.99, 1.03, 0.97) * 6:  # no lap is like the one before
        assert _exact(race.run(1.1, front=pace, rear=pace), within=0.05)


def _falling(readings: list[SimpleNamespace]) -> bool:
    return all(
        after.row <= before.row and after.layer <= before.layer + 0.05
        for before, after in itertools.pairwise(readings)
    )


def test_until_both_were_seen_at_the_same_place_the_distance_stands(race):
    first = race.run(GAP_S - 0.5)
    assert [reading.row for reading in first] == [reading.distance for reading in first]


@pytest.mark.parametrize("view", [1, 2])
def test_the_gap_to_a_car_that_stops_falls_as_the_other_one_gets_there(monkeypatch, view):
    """Both drivers need it: the one who stopped sees the other one coming."""
    race = Race(monkeypatch, view=view)
    race.run(50.0)
    before = race.run(0.1)[0]
    stopped = race.run(GAP_S - 0.3, front=0.0)

    assert 3.9 < before.row < 4.1
    assert _falling(stopped)
    for left, reading in enumerate(reversed(stopped)):
        needed = 0.3 + left / 10  # what the second car takes to get there
        assert needed - 0.15 < reading.row < min(4.1, 1.25 * needed + 0.6)
        assert reading.layer == pytest.approx(reading.row, abs=0.01)
    assert stopped[-1].row < 0.9


def test_a_car_that_stops_on_the_first_lap_is_as_near_as_the_road_to_it(race):
    """No lap before says how long that road takes, so its length and the speed do."""
    race.run(6.0)
    stopped = race.run(GAP_S - 0.3, front=0.0)
    assert _falling(stopped)
    assert stopped[-1].row < 0.9


def test_a_car_that_crawls_on_the_first_lap_is_not_half_a_minute_away(race):
    race.run(6.0)
    crawling = race.run(2.0, front=0.03)
    assert max(reading.distance for reading in crawling) > 30.0
    assert _falling(crawling)
    assert crawling[0].row < 4.1 and crawling[-1].row < 2.3


def test_a_car_that_goes_on_after_a_long_stop_is_as_near_as_it_was(race):
    """Its stop is not part of the road that is left to it, on the first lap either."""
    race.run(6.0)
    race.run(2.0, front=0.0)
    race.run(20.0, front=0.0, rear=0.0)
    going = race.run(1.5, front=0.5)
    assert going[-1].exact > 20.0  # the second car is still short of that place
    assert all(reading.row < 2.5 and reading.layer < 2.5 for reading in going)
    race.run(2.0)
    assert _exact(race.run(20.0))


def test_a_car_that_stops_falls_back_by_the_time_it_stands_still(race):
    race.run(50.0)
    standing = race.run(5.0, rear=0.0)
    assert _exact(standing, within=0.35)
    assert standing[-1].row > 8.6
    assert _exact(race.run(2.0), within=0.35)
    assert all(8.9 < reading.row < 9.1 for reading in race.run(30.0))


def test_a_slow_field_keeps_its_gaps(race):
    """Behind a safety car the lap before no longer says how long the road takes."""
    race.run(50.0)
    slow = race.run(40.0, front=0.4, rear=0.4)
    assert _exact(slow, within=0.3)
    assert _exact(slow[140:]) and slow[-1].row == pytest.approx(GAP_S / 0.4, abs=0.05)


def test_a_replay_is_timed_by_its_own_clock(race):
    race.run(30.0)
    race.ctx.state_flags = ISS_PAUSED
    paused = race.run(20.0, rate=0.0)
    race.ctx.state_flags = 0
    assert all(3.9 < reading.row < 4.1 for reading in paused)
    race.ctx.replay_speed = 0.5
    assert all(3.9 < reading.row < 4.1 for reading in race.run(30.0, rate=0.5))


def test_a_car_that_was_moved_starts_again(race):
    """It did not drive over the road in between, so nothing is known of it there."""
    race.run(6.0)
    race.raced[1] += 300.0
    moved = race.run(1.0)
    assert [reading.row for reading in moved] == [reading.distance for reading in moved]


def test_what_the_car_behind_took_a_lap_ago_stands_in_for_a_car_just_seen(race):
    race.run(56.0)
    race.raced[1] += 200.0
    here, there = race.raced[2], race.raced[1]
    needed = sum(NODE_M / _speed_ms(m % LAP_M) for m in range(int(here), int(there), int(NODE_M)))
    moved = race.run(0.1)[0]
    assert moved.distance > needed + 5.0
    assert moved.row == pytest.approx(needed, abs=0.2)


def test_a_new_race_or_circuit_starts_again(race):
    race.run(50.0)
    for change in ({"session_generation": 5}, {"track": "XX2"}):
        for name, value in change.items():
            setattr(race.ctx, name, value)
        first = race.run(0.1)[0]
        assert first.row == first.distance
        race.run(GAP_S + 0.5)
        assert _exact(race.run(1.0))


def test_a_car_that_left_the_track_and_comes_back_starts_again(race):
    """In the garage it has no position, and it can be back at once somewhere near."""
    race.run(8.0)
    garaged = InSimMCI(cars=[race._car(2)])
    race.ctx._drop_from_traffic(1)
    race.ctx.update(garaged)
    race.snapshot(race.book, alone=True)
    back = race.run(0.1)[0]
    assert back.row == back.distance


@pytest.mark.parametrize("reason", [CCI_LAG, CCI_OOB])
def test_a_moment_without_a_valid_position_is_bridged_and_a_long_one_is_not(race, reason):
    race.run(8.0)
    race.info[1], race.astray[1] = reason, 35
    assert all(reading.row is None for reading in race.run(2.0))
    race.info[1], race.astray[1] = 0, 0
    # It braked on the road where it was not seen, so there it is only close.
    assert _exact(race.run(6.0), within=0.5)
    assert _exact(race.run(1.0))
    race.info[1] = reason
    race.run(8.0)
    race.info[1] = 0
    back = race.run(0.1)[0]
    assert back.row == back.distance


def test_a_car_that_rolls_back_keeps_what_is_known_of_it(race):
    race.run(8.0)
    race.run(1.0, front=-0.4)
    assert _exact(race.run(1.5))
    race.run(4.0)
    assert _exact(race.run(40.0))


def test_a_car_already_passed_has_no_gap_until_lfs_changes_the_order(race):
    race.run(50.0)
    race.run(5.1, front=0.2)
    assert 0.0 < race.raced[2] - race.raced[1] < 10.0
    for reading in race.run(0.3, front=0.2):
        assert reading.row == 0.0 and reading.layer < 1.0


def test_the_packets_of_one_update_carry_their_own_time(monkeypatch):
    """More than 16 cars come in several packets, and a snapshot falls in between."""
    now = 10.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: now))
    ctx = RaceContext()
    car = CompCar(3, 1, 7, 1, 0, 0.0, 0.0, 0.0, 50.0, 0.0, 0.0, 0.0)
    assert ctx.car_seen_at(7) is None
    ctx.update(InSimMCI(cars=[car]))
    now = 10.4
    ctx.update(InSimMCI(cars=[CompCar(4, 1, 8, 2, 0, 0.0, 0.0, 0.0, 50.0, 0.0, 0.0, 0.0)]))
    assert ctx.car_seen_at(7) == 10.0 and ctx.car_seen_at(8) == 10.4
