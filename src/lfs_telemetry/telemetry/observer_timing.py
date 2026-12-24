"""Hold secondary Observer readings between timing lines, once for all viewers.

Run after live battle and event detection. Only the outgoing display dictionaries
are edited. Nothing here changes the timing inputs used by the capture or HUD.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .fuel_tracker import JUMP_STEP_PCT, REFUEL_STEP_PCT
from .observer_feed import DriverKey, driver_identity, unique_race_places
from .observer_stop import StopReadings

_Row = dict[str, Any]
_Point = tuple[int, int]  # lap in progress, number of splits passed
_Key = tuple[int | None, DriverKey, int]
_FUEL = ("fuel_pct", "fuel_laps", "fuel_burn_pct_per_lap", "fuel_margin_laps")
_PERSONAL = ("delta_ms", "speed_delta_kmh")
# Capture holds the previous finish projection for one second while InSim
# catches up with the line crossing. Read the settled value once afterwards.
_MARGIN_DELAY_S = 1.1


def _key(row: _Row) -> _Key:
    return row["plid"], driver_identity(row), row["stops"]


def _available(row: _Row) -> bool:
    events = row["events"]
    return not (
        row["pit"]
        or row["finished"]
        or events.get("off_path")
        or events.get("retired")
        or (row["x"] is None and row["speed_kmh"] is None and not row["checkpoint"])
    )


def _point(row: _Row) -> _Point:
    # IS_LAP can precede or follow the position packet. A finish belongs
    # to the completed lap, but starts the new sampling period.
    if clock := row["checkpoint"]:
        lap, sector = clock[:2]
        return lap + (sector == 0), sector
    return row["lap"] or 0, len(row["current_sectors"] or ())


def _consecutive(previous: _Point, point: _Point, sectors: int) -> bool:
    """A finish is point zero of the next lap, including finish-only layouts."""
    lap, split = previous
    return point == (lap, split + 1) or (point == (lap + 1, 0) and split == (sectors or 1) - 1)


@dataclass(slots=True)
class _Reading:
    # A new _Car after a pit visit or missing clock breaks the comparison,
    # even if the same player returns with the same name and stop count.
    front: _Car
    point: _Point
    rear_ms: int
    front_ms: int
    change: int | None = None


@dataclass(slots=True)
class _Car:
    point: _Point
    lap: int = 0
    reliable: bool = False
    clocks: dict[_Point, int] = field(default_factory=dict)
    gaps: dict[str, tuple[_Key, float]] = field(default_factory=dict)
    readings: dict[str, _Reading] = field(default_factory=dict)

    def advance(self, row: _Row, point: _Point) -> None:
        if point != self.point:
            self.gaps.clear()
            self.point = point
        if clock := row["checkpoint"]:
            self.clocks[point] = clock[2]
            # One lap of clocks is enough to match a car already past the next split.
            if len(self.clocks) > 4:
                self.clocks.pop(next(iter(self.clocks)))
            if len(self.clocks) > 1:
                # Each browser chooses its own pair. Send up to three prior
                # crossings per car rather than a matrix of all possible pairs.
                row["prior_clocks"] = [
                    [lap - (sector == 0), sector, elapsed]
                    for (lap, sector), elapsed in self.clocks.items()
                    if (lap, sector) != point
                ]

    def _record(self, kind: str, front: _Car, sectors: int) -> int | None:
        """Only compare two consecutive pairs of official race clocks."""
        rear_ms, front_ms = self.clocks[self.point], front.clocks[self.point]
        previous = self.readings.get(kind)
        change = None
        if previous and previous.front is front:
            if previous.point == self.point:
                # Polls between crossings retain the reading. A correction at
                # the same line can be a new baseline, never a gain or loss.
                if previous.rear_ms == rear_ms and previous.front_ms == front_ms:
                    return previous.change
            elif rear_ms <= previous.rear_ms or front_ms <= previous.front_ms:
                # Do not let a delayed packet become the next baseline.
                previous.change = None
                return None
            elif _consecutive(previous.point, self.point, sectors):
                change = (rear_ms - front_ms) - (previous.rear_ms - previous.front_ms)
        self.readings[kind] = _Reading(front, self.point, rear_ms, front_ms, change)
        return change

    def interval(self, row: _Row, kind: str, other: _Row, front: _Car | None, sectors: int) -> None:
        """Prefer exact race clocks. Hold an estimate only for this pair and line."""
        s, ms = kind + "_s", kind + "_ms"
        key = _key(other)
        if front is None or row["laps_down"] != other["laps_down"]:
            self.readings.pop(kind, None)
            self.gaps.pop(kind, None)
            row[s] = row[ms] = None
            return
        if self.point in self.clocks and self.point in front.clocks:
            diff = self.clocks[self.point] - front.clocks[self.point]
            if diff >= 0:
                row[s], row[ms] = None, diff
                self.gaps.pop(kind, None)
                expected = 1 if kind == "gap" else (row["pos"] or 0) - 1
                if (
                    self.reliable
                    and front.reliable
                    and row["pos"] > 1
                    and other["pos"] == expected
                    and row["plid"] != other["plid"]
                ):
                    if (change := self._record(kind, front, sectors)) is not None:
                        row[kind + "_change_ms"] = change
                else:
                    self.readings.pop(kind, None)
                return
        self.readings.pop(kind, None)
        if row[ms] is not None or row[s] is None:
            # Official intervals from tracks without geometry are already
            # sampled. Never carry an estimate through a loss of position.
            self.gaps.pop(kind, None)
            return
        previous = self.gaps.get(kind)
        if previous is None or previous[0] != key:
            self.gaps[kind] = key, row[s]
        else:
            row[s] = previous[1]


@dataclass(slots=True)
class _Observed:
    key: _Key
    point: _Point
    best: int | None
    last: int | None
    waiting_since: float | None = None
    samples: _Row = field(default_factory=dict)
    margin_due: float | None = None
    sector: int | None = None
    last_fuel: float | None = None

    def update(self, row: _Row, me: _Row, point: _Point, now: float) -> None:
        # Without a race clock, MCI can advance while IS_LAP still shows
        # the previous time and split prefix. Wait briefly for that packet,
        # allowing an identical lap time once the old splits have cleared.
        if not row["checkpoint"] and point[0] > self.point[0] and row["last_ms"] == self.last:
            if self.waiting_since is None:
                self.waiting_since = now
            if point[1] or now - self.waiting_since < 0.5:
                point = self.point
        else:
            self.waiting_since = None
        split = point[1]
        if point > self.point:
            # A missing split reading must not be filled by a later sample.
            self.samples = {name: me[name] for name in _PERSONAL}
            self.sector = split
            self.margin_due = None if split else now + _MARGIN_DELAY_S
            # At the line the live delta already refers to the next lap.
            # Compare the completed lap with the best before this crossing.
            if not split:
                last = row["last_ms"]
                self.samples["delta_ms"] = last - self.best if last and self.best else None
            elif (
                (parts := row["current_sectors"])
                and len(parts) == split
                and (ref := row["best_lap_sectors_ms"])
            ):
                self.samples["delta_ms"] = sum(p["ms"] for p in parts) - sum(ref[:split])
            # If IS_LAP came first, keep the old PB until MCI agrees.
            self.point, self.best, self.last = point, row["best_ms"], row["last_ms"]
        if self.sector is not None:
            me["timing_sector"] = self.sector
        fuel = me["fuel_pct"]
        if fuel is not None and self.last_fuel is not None:
            change = fuel - self.last_fuel
            if change > REFUEL_STEP_PCT or change < -JUMP_STEP_PCT:
                for name in _FUEL:
                    self.samples.pop(name, None)
                self.margin_due = None
        self.last_fuel = fuel
        if self.margin_due is not None and now >= self.margin_due:
            self.samples.pop("fuel_margin_laps", None)
            self.margin_due = None
        for name in (*_PERSONAL, *_FUEL):
            if me[name] is None and name in _FUEL:
                self.samples.pop(name, None)
            elif me[name] is not None or name in self.samples:
                me[name] = self.samples.setdefault(name, me[name])


class TimingWatch:
    """Sample each driver at their own splits. Use lap changes without split data."""

    def __init__(self) -> None:
        self._session: tuple[Any, ...] | None = None
        self._at = 0.0
        self._replay_ms: int | None = None
        self._cars: dict[_Key, _Car] = {}
        self._observed: _Observed | None = None
        self._stop: StopReadings | None = None
        self._trends: dict[str, tuple[_Key, _Point, float]] = {}

    def update(self, state: _Row, now: float) -> None:
        """Prepare a fresh observer_state for display. Time is monotonic seconds.

        Race rows can include gap_change_ms (leader) and int_change_ms (car
        ahead). A negative value means the trailing driver gained time.
        """
        session = state["session"]
        for row in state["rows"]:
            row.pop("gap_change_ms", None)
            row.pop("int_change_ms", None)
        identity = (
            session["track"],
            session["mode"],
            session["epoch"],
            session["laps_total"],
            session.get("sectors", 0),
            bool(session.get("replay")),
        )
        replay_ms = session.get("replay_ms")
        rewound = (
            replay_ms is not None and self._replay_ms is not None and replay_ms < self._replay_ms
        )
        if (
            not state["live"]
            or self._session != identity
            or not 0 <= now - self._at <= 4
            or rewound
        ):
            self._cars.clear()
            self._observed = None
            self._stop = None
            self._trends.clear()
            self._replay_ms = None
        self._session, self._at = identity, now
        if replay_ms is not None:
            self._replay_ms = replay_ms
        if not state["live"]:
            return

        rows, me = state["rows"], state["me"]
        own = rows[me["row"]] if me else None
        # A completed stop belongs to the local driver, even during the exit
        # down pit lane, before the usual sector sampling resumes.
        stop = me.get("last_stop") if me else None
        if own and stop and "zones" in stop:
            stop_key = (
                own["plid"],
                driver_identity(own),
                stop.get("number"),
                stop.get("laps_done"),
                stop["time_ms"],
            )
            if self._stop is None or self._stop.identity != stop_key:
                self._stop = StopReadings(stop_key, own["pit"])
            self._stop.update(stop, own, me, now, _MARGIN_DELAY_S)
        else:
            self._stop = None
        if session["mode"] == "race":
            self._race(rows, state.get("battles", []), session)
            if me:
                for side, index in (("ahead", me["row"]), ("behind", me["row"] + 1)):
                    if rival := me[side]:
                        rear = rows[index]
                        rival["gap_s"], rival["gap_ms"] = rear["int_s"], rear["int_ms"]
                        if rear["int_s"] is None and rear["int_ms"] is None:
                            rival["trend_s"] = None
        if not own or not _available(own):
            self._observed = None
            self._trends.clear()
            return
        point, key = _point(own), _key(own)
        if not self._observed or self._observed.key != key or point[0] < self._observed.point[0]:
            self._observed = _Observed(key, point, own["best_ms"], own["last_ms"])
            self._trends.clear()
        self._observed.update(own, me, point, now)
        if session["mode"] == "race":
            for side, offset in (("ahead", -1), ("behind", 1)):
                rival = me[side]
                if not rival:
                    self._trends.pop(side, None)
                    continue
                other = rows[me["row"] + offset]
                rear = own if offset < 0 else other
                if rival["trend_s"] is None or not _available(other):
                    self._trends.pop(side, None)
                    continue
                stamp = _key(other), _point(rear)
                previous = self._trends.get(side)
                if previous and previous[:2] == stamp:
                    rival["trend_s"] = previous[2]
                else:
                    self._trends[side] = *stamp, rival["trend_s"]

    def _race(self, rows: list[_Row], battles: list[_Row], session: _Row) -> None:
        cars: dict[_Key, _Car] = {}
        sectors = session.get("sectors", 0)
        for row in rows:
            if not _available(row):
                row["gap_s"] = row["gap_ms"] = row["int_s"] = row["int_ms"] = None
                continue
            key, point = _key(row), _point(row)
            car = self._cars.get(key)
            lap, clock = row["lap"] or 0, row["checkpoint"]
            if car is None or point < car.point or lap < car.lap or (car.clocks and not clock):
                car = _Car(point)
            car.lap = lap
            car.reliable = bool(
                clock
                # MCI can cross the finish just before the official clock.
                # An earlier split of the previous lap is already stale.
                and (clock[0] == lap or (clock[0] == lap - 1 and clock[1] in (0, sectors - 1)))
                and 0 < (row["plid"] or 0) <= 255
                and (row["pos"] or 0) > 0
                and not row["laps_down"]
                and not session.get("paused")
            )
            car.advance(row, point)
            cars[key] = car
        self._cars = cars
        by_rear = {b["rear"]: b for b in battles}
        known = unique_race_places(rows)
        leader = cars.get(_key(rows[0])) if rows and rows[0]["pos"] == 1 and 1 in known else None
        for i, row in enumerate(rows):
            car = cars.get(_key(row))
            if not car:
                continue
            pos = row["pos"]
            if pos not in known or pos == 1:
                row["gap_s"] = row["gap_ms"] = row["int_s"] = row["int_ms"] = None
                car.gaps.clear()
                car.readings.clear()
                continue
            car.interval(row, "gap", rows[0], leader, sectors)
            ahead = rows[i - 1] if i else row
            previous = (
                cars.get(_key(ahead)) if ahead["pos"] == pos - 1 and pos - 1 in known else None
            )
            car.interval(row, "int", ahead, previous, sectors)
            if battle := by_rear.get(row["plid"]):
                if row["int_ms"] is not None:
                    battle["gap_ms"] = row["int_ms"]
                elif row["int_s"] is not None:
                    battle["gap_ms"] = round(row["int_s"] * 1000)
