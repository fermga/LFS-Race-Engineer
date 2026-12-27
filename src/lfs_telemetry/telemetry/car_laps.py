"""The best lap of every car, from where the live snapshot says each one is.

LFS says ten times a second where every car is and how fast it goes
(IS_MCI), and the capture puts that in every snapshot. Set along the
lap, the places of a car tell how long it took through each corner, how
slow it went in it and where it began to slow down for it: what the pit
wall compares between its driver and a rival. :class:`CarLaps` keeps the
best lap of every car in the session under way, as the places it was
seen at; :func:`.session_laps.rival_document` reduces one to what the
page of the race engineer compares.

It is not a lap file: ten places a second, and nothing of the pedals.
Against the lap files of the same car in a race recorded with LFS 0.8D
(one player and seven cars of the AI), the time through a corner was
within 2 ms, the slowest speed in it within 1 km/h and the place where
the car began to slow down within 8 m. Over the Internet the places of
the other cars are what the local LFS makes of them between two updates:
there two laps are compared to the hundredth of a second, not to the
thousandth, and that is how the page shows them.

Only whole laps count, once LFS has timed them: from the line to the
line, without a visit to the pits, a jump (a reset, a teleport) or a
silence, and as long as LFS says they were. A lap during which the car
left the road far enough for LFS to say so is not kept either: its place
along the lap is not known there.

A lap belongs to the car that drove it until another takes its place on
the track (``entry_id``), and to its session: a restart forgets them all.

Pure logic (no I/O, no Qt): state kept from one snapshot to the next, as
:class:`.live_gaps.PassageBook`.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, NamedTuple, Protocol

import numpy as np

__all__ = ["CarLap", "CarLaps", "Route"]

#: A car without a new position for longer than this (s of the race) did
#: not drive its lap in one piece.
SILENCE_S = 1.0
#: The most a car covers between two positions: this speed (m/s) and a few
#: metres. One that is further away did not drive there.
MAX_SPEED_MS = 120.0
SLACK_M = 10.0
#: LFS counts a lap this long (s) before or after the car is seen past the
#: line, at the most.
LAP_WAIT_S = 3.0
#: The lap that the positions tell is as long as the one LFS timed to this
#: (s), or it is another lap.
AGREE_S = 0.25
#: Positions of a car that never gets to the line: after this many, it
#: starts again.
MOST_POSITIONS = 6000
#: Snapshots further apart than this (s), or out of order, are not of one
#: capture: everything starts again.
FORGET_S = 10.0


class Route(Protocol):
    """A closed track: how long a lap is and where a car is along it."""

    @property
    def lap_m(self) -> float: ...

    def position(self, node: object, x: object, y: object) -> float | None: ...


class CarLap(NamedTuple):
    """A whole lap of a car, as the places it was seen at.

    The arrays are as long as each other, in the order driven. The first
    place is the last one before the line, or on it, and the last place
    the first one after the next crossing, so that every metre of the lap
    lies between two of them.
    """

    #: The lap LFS counted it as, and the time it gave it.
    number: int
    time_ms: int
    #: Who drove it.
    driver: str
    #: Metres from the line.
    along_m: np.ndarray
    #: Seconds since the car crossed the line, stretched by the little it
    #: takes for the lap to be as long as LFS timed it.
    clock_s: np.ndarray
    kmh: np.ndarray
    x: np.ndarray
    y: np.ndarray


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def _whole(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _where(row: Mapping[str, Any], route: Route) -> tuple[float, float, float, float] | None:
    """Where the car of ``row`` is: metres along the lap, km/h, and its place in the world.

    ``None`` when the snapshot does not say: a car that lags has no place
    in it, and one that LFS has off the road no node to look for it near.
    """
    x, y, kmh = (_number(row.get(key)) for key in ("x", "y", "speed_kmh"))
    if x is None or y is None or kmh is None:
        return None
    place = route.position(row.get("node"), x, y)
    return None if place is None else (place, kmh, x, y)


class _Trail:
    """Where one car has been since it was first seen, or since it jumped."""

    __slots__ = (
        "broken",
        "counted",
        "ended",
        "kmh",
        "lap",
        "place",
        "start",
        "total",
        "when",
        "x",
        "y",
    )

    def __init__(
        self, place: float, when: float, kmh: float, x: float, y: float, lap: int | None
    ) -> None:
        self.when = [when]
        #: Metres driven, counted so that the line is at every whole lap.
        self.total = [place]
        self.kmh = [kmh]
        self.x = [x]
        self.y = [y]
        self.place = place
        #: The lap LFS says the car is on.
        self.lap = lap
        #: Where the lap under way began, when it began at the line.
        self.start: float | None = None
        #: The lap under way is not whole: the pits, or it began elsewhere.
        self.broken = False
        #: The lap that ended at the line and waits for its time: where it
        #: began and ended, when the car was seen past the line, and whether
        #: the lap was not whole.
        self.ended: tuple[float, float, float, bool] | None = None
        #: The lap LFS counted, which waits for the time it gave it: its
        #: number and when it was counted.
        self.counted: tuple[int, float] | None = None

    def add(self, step: float, place: float, when: float, kmh: float, x: float, y: float) -> None:
        self.when.append(when)
        self.total.append(self.total[-1] + step)
        self.kmh.append(kmh)
        self.x.append(x)
        self.y.append(y)
        self.place = place

    def forget(self, before: float) -> None:
        """Drop the positions of before the place ``before``, but the last of them."""
        keep = 0
        while keep + 1 < len(self.total) and self.total[keep + 1] < before:
            keep += 1
        if keep:
            for values in (self.when, self.total, self.kmh, self.x, self.y):
                del values[:keep]


class CarLaps:
    """The best lap of every car of the session, as the places it was seen at.

    Keep one instance for as long as snapshots of a capture come and call
    :meth:`update` with every one. Another session, another track, a car
    that did not drive to where it is and a gap in the snapshots start
    again by themselves.

    Times are seconds of the race: they stop while the game is paused and
    run at the speed of a replay.
    """

    def __init__(self) -> None:
        self._trails: dict[int, _Trail] = {}
        self._entries: dict[int, object] = {}
        self._best: dict[int, CarLap] = {}
        self._session: tuple[object, object] | None = None
        self._now = 0.0
        self._clock = 0.0
        self._revision = 0

    @property
    def revision(self) -> int:
        """A number that changes whenever a best lap is kept or forgotten."""
        return self._revision

    def best(self) -> dict[int, CarLap]:
        """The quickest whole lap of each car in this session, by its PLID."""
        return dict(self._best)

    def _forget(self, plid: int) -> None:
        self._trails.pop(plid, None)
        if self._best.pop(plid, None) is not None:
            self._revision += 1

    def update(self, snapshot: Mapping[str, Any], *, route: Route | None) -> None:
        """Take the place of every car in ``snapshot``, a live snapshot of the capture.

        ``route`` is the track that is driven; without one (an open
        configuration, a track the application has no table of) no lap is
        kept.
        """
        now = _number(snapshot.get("ts"))
        session = snapshot.get("session_generation"), snapshot.get("track")
        # A snapshot without a clock is of no capture: nothing is as far from the last one.
        apart = math.nan if now is None else now - self._now
        if session != self._session or not 0.0 <= apart <= FORGET_S:
            self._session = session
            self._trails.clear()
            if self._best:
                self._best.clear()
                self._revision += 1
        if now is None:
            return
        self._now = now
        rate = _number(snapshot.get("game_pace"))
        # With every trail gone, what the clock reads from here on is all the same.
        self._clock += apart * (1.0 if rate is None else rate)
        age = _number(snapshot.get("cars_age_s"))
        rows = snapshot.get("standings")
        if route is None or age is None or not isinstance(rows, list) or not route.lap_m > 0.0:
            self._trails.clear()
            return
        lap_m = route.lap_m
        when = self._clock - age
        for row in rows:
            plid = _whole(row.get("plid")) if isinstance(row, Mapping) else None
            if plid is None:
                continue
            entry = row.get("entry_id")
            if self._entries.get(plid) != entry:
                self._forget(plid)  # another car has taken its place on the track
            self._entries[plid] = entry
            seen = _where(row, route)
            if seen is None:
                self._trails.pop(plid, None)
                continue
            place, kmh, x, y = seen
            lap = _whole(row.get("lap"))
            trail = self._trails.get(plid)
            if trail is None:
                trail = self._trails[plid] = _Trail(place, when, kmh, x, y, lap)
            # The same place at the same speed is the one that was told before: two
            # snapshots between two notices of LFS, or a game that is paused.
            elif (x, y, kmh) != (trail.x[-1], trail.y[-1], trail.kmh[-1]):
                step = (place - trail.place + lap_m / 2.0) % lap_m - lap_m / 2.0
                elapsed = when - trail.when[-1]
                reach = MAX_SPEED_MS * elapsed + SLACK_M
                if elapsed > SILENCE_S or abs(step) > reach or len(trail.when) >= MOST_POSITIONS:
                    trail = self._trails[plid] = _Trail(place, when, kmh, x, y, lap)
                else:
                    trail.add(step, place, when, kmh, x, y)
                    self._cross(trail, lap_m)
            if row.get("in_pit"):
                trail.broken = True
            self._settle(plid, trail, row, when, lap)

    @staticmethod
    def _cross(trail: _Trail, lap_m: float) -> None:
        """See whether the last step took the car over the line."""
        before, after = trail.total[-2], trail.total[-1]
        laps = math.floor(after / lap_m)
        if laps == math.floor(before / lap_m):
            return
        if after < before:
            # Back over the line: the lap under way no longer began at it.
            trail.start, trail.broken = None, True
            return
        line = laps * lap_m
        if trail.start is not None:
            trail.ended = (trail.start, line, trail.when[-1], trail.broken)
        trail.start, trail.broken = line, False

    def _settle(
        self, plid: int, trail: _Trail, row: Mapping[str, Any], when: float, lap: int | None
    ) -> None:
        """Put together the lap that was seen to end and the time LFS gave it."""
        # What LFS counted at an earlier snapshot: by now it has told its time.
        counted, trail.counted = trail.counted, None
        ended = trail.ended
        time_ms = _whole(row.get("last_lap_ms"))
        if ended is not None and counted is not None:
            trail.ended = None
            if time_ms is not None and not ended[3]:
                driver = row.get("name")
                kept = _lap_of(
                    trail,
                    ended[0],
                    ended[1],
                    counted[0],
                    time_ms,
                    driver if isinstance(driver, str) else "",
                )
                best = self._best.get(plid)
                if kept is not None and (best is None or kept.time_ms < best.time_ms):
                    self._best[plid] = kept
                    self._revision += 1
        elif ended is not None and when - ended[2] > LAP_WAIT_S:
            trail.ended = None  # LFS did not count it: a lap that does not count
        elif counted is not None and when - counted[1] <= LAP_WAIT_S:
            trail.counted = counted  # counted before the car was seen past the line
        if lap != trail.lap:
            if trail.lap is not None and lap == trail.lap + 1:
                # LFS has counted the lap. Its time may come with the next
                # snapshot: the two notices can be heard in either order.
                trail.counted = (trail.lap, when)
            trail.lap = lap
        if trail.ended is None and trail.start is not None:
            trail.forget(trail.start)


def _even(when: np.ndarray) -> np.ndarray:
    """``when`` with the beat LFS tells the places at, which is even.

    The moment of a place is when its packet arrived, on a clock that goes
    in steps of some 15 ms on Windows; LFS sends them an exact time apart
    (measured: the way between two places over their speed is 100 ms to
    0.15 ms). So each place is put a whole number of beats after the one
    before, the beat being the usual time between two. What the beat is
    out by, the lap makes up when it is stretched to the time LFS gave it.
    """
    steps = np.diff(when)
    beat = float(np.median(steps))
    return when[0] + np.concatenate(([0.0], np.cumsum(np.rint(steps / beat) * beat)))


def _lap_of(
    trail: _Trail, start: float, end: float, number: int, time_ms: int, driver: str
) -> CarLap | None:
    """The lap between ``start`` and ``end``; ``None`` if it is not the one LFS timed."""
    when = _even(np.asarray(trail.when))
    # A car that rolls back a little must not make the places go back.
    total = np.maximum.accumulate(np.asarray(trail.total))
    began, finished = (float(v) for v in np.interp([start, end], total, when))
    official = time_ms / 1000.0
    if abs(finished - began - official) > AGREE_S:
        return None
    # From the last place before the line to the first one after the next crossing:
    # the trail holds both.
    first = int(np.searchsorted(total, start, side="right")) - 1
    last = int(np.searchsorted(total, end, side="left"))
    kept = slice(first, last + 1)
    return CarLap(
        number=number,
        time_ms=time_ms,
        driver=driver,
        along_m=total[kept] - start,
        clock_s=(when[kept] - began) * (official / (finished - began)),
        kmh=np.asarray(trail.kmh)[kept],
        x=np.asarray(trail.x)[kept],
        y=np.asarray(trail.y)[kept],
    )
