"""Live gaps between two cars, from when each of them was at the same place.

The distance between two cars divided by a speed is not the time between
them: with a steady gap of six seconds it reads less than four on a
straight and more than ten in a hairpin. A timing line shows how long
after the car in front the car behind gets to the same place, and IS_MCI
says ten times a second which path node (about one every 8 m) each car
is at. :class:`PassageBook` keeps when every car reached every node, which
makes a timing line of each of them.

Pure logic (no I/O, no asyncio); easy to unit-test.
"""

from __future__ import annotations

import math
from array import array
from collections.abc import Collection, Sequence
from statistics import fmean

from .car_laps import MAX_SPEED_MS
from .protocol.insim import RaceContext
from .protocol.packets import CompCar

#: A gap is the mean over this many nodes. An arrival falls between two
#: positions, so one alone is only known to a few hundredths of a second.
MEAN_NODES = 3
#: The most a car covers between two positions: MAX_SPEED_MS plus about a
#: node at either end (m). One that is further away did not drive there.
NODE_SLACK_M = 25.0
#: A car without a valid position for longer than this (s) starts again.
SILENCE_S = 5.0
#: Below these speeds (m/s) a car is standing still, and in trouble. In
#: trouble is a car that had got going: one that moves off from the grid or
#: from its garage is as slow, and nothing is wrong with it.
STANDING_MS = 0.5
CRAWL_MS = 5.0
#: The gap is no longer than the car behind needs to get to the other one,
#: with this margin: a proportion of that time and some seconds.
REACH_FACTOR = 1.25
REACH_SLACK_S = 0.2
#: Nodes behind a car over which its pace is compared with its lap before,
#: and how many times slower it can count as.
PACE_NODES = 12
MAX_SLOWDOWN = 3.0
#: The distance between two nodes and the one a gap is asked for agree to
#: this (m), unless one of them is counted a lap apart.
SAME_ROAD_M = 50.0


class _Trail:
    """When one car reached each node, over its last two laps.

    The nodes are counted up without going back to 0 where the path
    closes: a count is a node of one lap, and the same node a lap earlier
    is ``size`` less.
    """

    __slots__ = ("_times", "count", "first", "rolling", "size", "trouble", "when")

    def __init__(self, node: int, when: float, size: int) -> None:
        self.size = size
        self.count = node
        # When it reached the node it is first seen at is not known.
        self.first = node + 1
        self.rolling = False  # it has been at speed since it was first seen
        self.trouble = -1  # where it was last seen crawling, after that
        self.when = when
        self._times = array("d", bytes(8 * 2 * size))

    @property
    def node(self) -> int:
        return self.count % self.size

    def reached(self, count: int, when: float) -> None:
        self._times[count % (2 * self.size)] = when

    def arrival(self, count: int) -> float | None:
        """When the car reached ``count``; ``None``: not seen, or forgotten."""
        if not max(self.first, self.count - 2 * self.size + 1) <= count <= self.count:
            return None
        return self._times[count % (2 * self.size)]

    def took(self, start: int, end: int) -> float | None:
        """Seconds from ``start`` to ``end``."""
        left, arrived = self.arrival(start), self.arrival(end)
        return arrived - left if left is not None and arrived is not None else None


class PassageBook:
    """When each car reached each path node, and the gaps that come out of it.

    One snapshot cannot tell when the car in front was here, so this is
    state kept from one to the next. Keep one instance for the life of a
    capture and pass it to
    :func:`~lfs_telemetry.telemetry.live_publisher.build_snapshot`. A new
    session, another track or a car that did not drive to where it is now
    start again by themselves.

    Times are seconds of the race: they stop while the game is paused and
    run at the speed of a replay.
    """

    def __init__(self) -> None:
        self._trails: dict[int, _Trail] = {}
        self._session: tuple[int, str | None, int] | None = None
        self._s_m: Sequence[float] = ()
        self._length_m = 0.0
        self._now = 0.0
        self._clock = 0.0

    def update(
        self,
        ctx: RaceContext,
        now: float,
        *,
        node_to_s_m: Sequence[float] | None,
        track_length_m: float,
        skip: Collection[int] = (),
    ) -> None:
        """Take the latest position of every car but those in ``skip``.

        ``now`` is monotonic time. The cars to skip are the ones without a
        valid place on the path.
        """
        self._s_m, self._length_m = node_to_s_m or (), track_length_m
        size = len(self._s_m)
        rate = ctx.game_pace
        session = ctx.session_generation, ctx.track, size
        if session != self._session:
            self._session = session
            self._trails.clear()
        else:
            self._clock += (now - self._now) * rate
        self._now = now
        if ctx.last_mci is None or not size or track_length_m <= 0.0:
            return
        cars = ctx.last_mci.cars
        for car in cars:
            plid = car.player_id
            if plid in skip or not 0 <= car.node < size:
                continue
            seen = ctx.car_seen_at(plid)
            when = self._clock - (now - seen) * rate if seen is not None else self._clock
            trail = self._trails.get(plid)
            if trail is None or (when > trail.when and not self._drive(trail, car.node, when)):
                trail = self._trails[plid] = _Trail(car.node, when, size)
            if car.speed_ms >= CRAWL_MS:
                trail.rolling = True
            elif trail.rolling:
                trail.trouble = trail.count
        for plid in self._trails.keys() - {car.player_id for car in cars}:
            del self._trails[plid]

    def _ahead_m(self, here: int, there: int) -> float:
        """Metres along the track from one node to another."""
        return (self._s_m[there] - self._s_m[here]) % self._length_m

    def _drive(self, trail: _Trail, node: int, when: float) -> bool:
        """Take the car to ``node``; ``False``: it did not drive there."""
        size, here = trail.size, trail.node
        steps = (node - here) % size
        if steps:
            elapsed = when - trail.when
            limit = min(MAX_SPEED_MS * elapsed + NODE_SLACK_M, self._length_m / 2)
            forward = self._ahead_m(here, node)
            if elapsed > SILENCE_S:
                return False
            if 0.0 < forward <= limit:
                # The nodes between two positions share the time by distance.
                for step in range(1, steps + 1):
                    done = self._ahead_m(here, (here + step) % size) / forward
                    trail.reached(trail.count + step, trail.when + elapsed * done)
                trail.count += steps
            elif self._length_m - forward <= limit:
                trail.count -= size - steps  # it rolled back
            else:
                return False
        trail.when = when
        return True

    def gap_s(
        self, front: CompCar, rear: CompCar, gap_m: float, estimate: float | None
    ) -> float | None:
        """Seconds between two cars that are ``gap_m`` apart along the track.

        It is how long ago the car in front was where the other one is now.
        A car in front that has stopped, or lost speed, is nearer than
        that: the gap is then what the car behind needs to get to it, going
        by its own lap before or, on the first one, by the distance.

        ``None`` until the car behind gets to where the other one was first
        seen: on the grid, on connecting or after a jump in a replay. The
        distance over a speed would be a guess, and a wild one while they
        move off. Only a track without a path is left with it: ``estimate``.
        """
        if not self._s_m:
            return estimate
        ahead, behind = self._trails.get(front.player_id), self._trails.get(rear.player_id)
        if ahead is None or behind is None:
            return None
        road_m = self._ahead_m(behind.node, ahead.node)
        if abs(road_m - gap_m) > SAME_ROAD_M:
            # It has just been passed, or one of the two is counted a lap apart.
            return 0.0 if self._length_m - road_m <= SAME_ROAD_M else None
        steps = (ahead.node - behind.node) % ahead.size
        passage = self._since_passage(ahead, behind, steps)
        reach = self._time_to_reach(ahead, behind, steps)
        if passage is None:
            return reach
        if reach is not None:
            return min(passage, REACH_FACTOR * reach + REACH_SLACK_S)
        fastest = max(front.speed_ms, rear.speed_ms)
        if ahead.trouble >= ahead.count - steps and fastest > STANDING_MS:
            if not steps:
                # Two cars in one node are 0 m apart by their nodes: they
                # say themselves how far it is from one to the other.
                gap_m = max(gap_m, math.hypot(front.x_m - rear.x_m, front.y_m - rear.y_m))
            return min(passage, gap_m / fastest)
        return passage

    @staticmethod
    def _since_passage(ahead: _Trail, behind: _Trail, steps: int) -> float | None:
        """How long after the car in front the other one was at the same nodes."""
        waits = []
        for back in range(MEAN_NODES):
            first = ahead.arrival(ahead.count - steps - back)
            second = behind.arrival(behind.count - back)
            if first is not None and second is not None:
                waits.append(second - first)
        if not waits:
            return None
        wait = max(0.0, fmean(waits))
        # The next node is still to come: a car behind that has slowed down
        # is losing time before it gets there.
        coming = ahead.arrival(ahead.count - steps + 1)
        return max(wait, behind.when - coming) if coming is not None else wait

    @staticmethod
    def _time_to_reach(ahead: _Trail, behind: _Trail, steps: int) -> float | None:
        """What the car behind took a lap ago to where the other one is now."""
        here = behind.count - behind.size
        needed = behind.took(here, here + steps)
        if needed is None:
            return None
        # How far into its node each car is, as time of that lap.
        for trail, count, sign in ((ahead, here + steps, 1), (behind, here, -1)):
            arrived, whole = trail.arrival(trail.count), behind.took(count, count + 1)
            if arrived is not None and whole is not None:
                needed += sign * min(trail.when - arrived, whole)
        # The whole field may be slower than then, as behind a safety car.
        now = behind.took(behind.count - PACE_NODES, behind.count)
        before = behind.took(here - PACE_NODES, here)
        if now is not None and before is not None and before > 0.0:
            needed *= min(max(1.0, now / before), MAX_SLOWDOWN)
        return max(0.0, needed)


__all__ = ["PassageBook"]
