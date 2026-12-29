"""What somebody who watches the session is shown, as plain data.

The live snapshot says where every car is ten times a second. Somebody
who follows the session beside the driver, on a phone or another
computer, wants the picture of the moment: who is where, the laps, the
gaps, the fastest lap, the flags, how the driver they came to see is
doing. This module makes that picture from the snapshots, without Qt and
without a network:

* :func:`observer_state` is the picture, ready to be sent as JSON to the
  page that draws it: the classification (by position in a race, by best
  lap otherwise), each car with its place on the track, the flag it is
  being shown and its latest sector times, the holder of the fastest
  lap, the flag of the track and the observed driver: the cars in front
  of it and behind, and the figures only its own computer has (speed,
  gear, lap pace, tyre temperatures and events, fuel use and range);
* :class:`PlaceWatch` and :class:`GapWatch` keep what a single picture
  cannot say: who has just gained or lost a place, and whether the cars
  next to the observed one are coming closer or going away;
* :class:`TyreWatch` keeps brief wheel events visible between page updates;
* :func:`track_outline` is the path of the track the cars are drawn on.

Nothing here decides for the driver: it is a broadcast, not a pit wall.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

from .car_alerts import dashboard_warnings, driver_events, pit_limiter_on
from .constants import WHEEL_ORDER_CANON
from .finite import finite
from .lap_pace import lap_pace
from .map_markers import map_arrow, map_finish_index, map_splits, penalty_label, race_position
from .map_pits import map_pit_paths
from .observer_stop import completed_stop
from .race_circle import race_circle
from .timing_marks import timing_marks
from .track_traffic import track_traffic
from .tyre_state import grip_in_hand
from .tyre_trend import TrendView, air_trend, grip_trend

#: Seconds a place gained or lost stays marked on the page.
HOLD_S = 12.0
#: The most sectors a lap of LFS has: three split lines.
MAX_SECTORS = 4
#: A live gap this far (s) from the tenth on show moves on to another one.
STEADY_S = 0.08
#: After this long (s) without a picture nothing is compared with the one before.
LOST_S = 4.0


def _rows(snap: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    rows = snap.get("standings")
    return [row for row in rows if isinstance(row, Mapping)] if isinstance(rows, list) else []


def _valid_name_runs(name: str, runs: Any) -> bool:
    """Optional formatting can only colour the existing plain player name."""
    if not isinstance(runs, list) or not 1 <= len(runs) <= 24:
        return False
    for pair in runs:
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or type(pair[0]) is not int
            or not 0 <= pair[0] <= 8
            or not isinstance(pair[1], str)
            or not pair[1]
        ):
            return False
    return any(code != 8 for code, _ in runs) and "".join(text for _, text in runs) == name


def _int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _mode(snap: Mapping[str, Any]) -> str:
    return str(snap.get("session_mode") or "practice")


def _key(row: Mapping[str, Any]) -> Any:
    """What tells a car from another from one snapshot to the next."""
    plid = row.get("plid")
    return plid if plid is not None else row.get("name")


DriverKey = tuple[int, int] | str


def _entry_id(row: Mapping[str, Any]) -> int | None:
    value = row.get("entry_id")
    return value if type(value) is int and 0 < value < 2**53 else None


def _handover_count(row: Mapping[str, Any]) -> int:
    swap = row.get("handover")
    count = swap.get("count") if isinstance(swap, Mapping) else None
    return count if type(count) is int and 0 < count < 2**53 else 0


def driver_identity(row: Mapping[str, Any]) -> DriverKey:
    """Same car, different driver even if the two public names are identical."""
    entry = _entry_id(row)
    if entry is not None:
        return entry, _handover_count(row)
    return str(row.get("name") or "")


def _relay_fields(row: Mapping[str, Any], result: dict[str, Any]) -> None:
    """Publish only a vehicle identifier and the previous public display name."""
    entry = _entry_id(row)
    if entry is None:
        return
    result["entry_id"] = entry
    count = _handover_count(row)
    if not count:
        return
    swap = row["handover"]
    previous, lap = swap.get("previous"), swap.get("lap")
    name = previous if isinstance(previous, str) and previous.strip() else None
    data: dict[str, Any] = {
        "count": count,
        "lap": lap if type(lap) is int and 0 < lap <= 65535 else None,
        "previous": name,
    }
    if name and _valid_name_runs(name, swap.get("previous_runs")):
        data["previous_runs"] = swap["previous_runs"]
    result["handover"] = data


def _stint(row: Mapping[str, Any]) -> tuple[Any, DriverKey, int] | None:
    # A handover can reuse a PLID, and a stop can fall between snapshots.
    key = _key(row)
    if key is None:
        return None
    return key, driver_identity(row), _int(row.get("pit_stops")) or 0


def _places(rows: Sequence[Mapping[str, Any]], mode: str) -> list[int | None]:
    """The place shown for each row.

    The rows come in classification order. In a race the place is the
    position LFS gives; outside one LFS has no position that means
    anything, and the place by best lap is the order itself.
    """
    if mode == "race":
        return [_int(row.get("pos")) for row in rows]
    return list(range(1, len(rows) + 1))


def unique_race_places(rows: Sequence[Mapping[str, Any]]) -> set[int]:
    """Positions that identify a single driver, even between two MCI packets."""
    counts = Counter(_int(row.get("pos")) for row in rows)
    return {p for p, count in counts.items() if p is not None and p > 0 and count == 1}


def steady_tenth(shown: float | None, live: float) -> float:
    """``live`` to a tenth of a second, without hopping between two of them."""
    return shown if shown is not None and abs(live - shown) < STEADY_S else round(live, 1)


def _lap_shown(lap: int | None, laps_total: int | None) -> int | None:
    """The lap a car is on, never past the last one of the race.

    LFS goes on counting when a car has taken the flag: on its slowing-down
    lap it is "on lap 7" of a race of 6.
    """
    if lap is None or laps_total is None:
        return lap
    return min(lap, laps_total)


def timing_line(checkpoint: Sequence[int]) -> tuple[int, int]:
    """The line of a ``checkpoint`` as (lap in progress, splits passed): a finish is split 0 of the next lap."""
    lap, split = checkpoint[0], checkpoint[1]
    return lap + (split == 0), split


def next_line(previous: tuple[int, int], line: tuple[int, int], sectors: int) -> bool:
    """Whether ``line`` is the one that comes after ``previous`` on a lap of ``sectors``, with none missed between.

    A lap whose split lines are not known (0 sectors) only joins two finishes
    in a row, or a split and the one after it: how many are missing before
    the finish cannot be told.
    """
    lap, split = previous
    return line == (lap, split + 1) or (line == (lap + 1, 0) and split == (sectors or 1) - 1)


class PlaceWatch:
    """Who has just gained or lost a place, from one snapshot to the next."""

    def __init__(self, hold_s: float = HOLD_S) -> None:
        self._hold_s = float(hold_s)
        self._session: tuple[Any, str, Any, bool] | None = None
        self._place: dict[tuple[Any, int | str], int] = {}
        #: Car -> (+1 gained or -1 lost, the clock until which it is shown).
        self._moved: dict[tuple[Any, int | str], tuple[int, float]] = {}
        self._clock = 0.0
        self._replay_ms: int | None = None

    def update(self, snap: Mapping[str, Any]) -> dict[Any, int]:
        """Take a snapshot in; returns ``{car: +1 | -1}`` for the places just changed.

        A car is in it for ``hold_s`` seconds of the snapshots' own clock
        after it gained (+1) or lost (-1) a place. The key is the one
        :func:`observer_state` looks its rows up by.
        """
        clock = finite(snap.get("ts"))
        if clock is None:
            clock = self._clock
        rows = _rows(snap)
        mode = _mode(snap)
        replay = bool(snap.get("spectator_replay"))
        session = (snap.get("track"), mode, snap.get("session_generation"), replay)
        replay_ms = _int(snap.get("spectator_replay_ms")) if replay else None
        rewound = (
            replay_ms is not None and self._replay_ms is not None and replay_ms < self._replay_ms
        )
        disconnected = snap.get("capture_ended") or snap.get("insim_connected") is False
        if disconnected or clock < self._clock or rewound or (rows and session != self._session):
            # A different grid is not a pass, even if LFS reuses the same player IDs.
            self._place.clear()
            self._moved.clear()
            self._replay_ms = None
        self._clock = clock
        if disconnected:
            return {}
        if rows:
            self._session = session
        if replay_ms is not None:
            self._replay_ms = replay_ms

        known = unique_race_places(rows) if mode == "race" else None
        places = {
            (_key(row), _entry_id(row) or str(row.get("name") or "")): place
            for row, place in zip(rows, _places(rows, mode), strict=True)
            if place is not None and (known is None or place in known)
        }
        for key, place in places.items():
            before = self._place.get(key)
            if before is not None and place != before:
                self._moved[key] = (1 if place < before else -1, clock + self._hold_s)
        if places:
            self._place = places
        self._moved = {
            key: move for key, move in self._moved.items() if move[1] > clock and key in places
        }
        return {key: move[0] for (key, _), move in self._moved.items()}


class GapWatch:
    """Whether the cars next to the observed one come closer or go away.

    Compare the gap to the same car at the same track node a lap ago.
    A gap in seconds opens and closes as the cars speed up and slow down.
    The first reading at each node keeps repeated samples on a slow corner
    from overwriting the comparison. Finish crossings also work on older
    captures without nodes.

    Outside a race the "gaps" are differences of best lap: there is
    nothing to follow. The readings start again with another track, kind
    of session or capture, when another car is observed and when the
    laps of the observed car go back (the race was restarted). A change
    of rival or an unreliable interval between crossings breaks the
    comparison on that side only.
    """

    SIDES = ("ahead", "behind")

    def __init__(self) -> None:
        self._session: tuple[Any, str, Any] | None = None
        self._clock = 0.0
        self._car: Any = None  # the observed car the readings are of
        self._lap: int | None = None  # its lap in progress in the last snapshot
        self._rival: dict[str, Any] = {}
        # One (lap, gap) per node or timing point, independent of lap count.
        self._reading: dict[str, dict[tuple[str, int], tuple[int, float]]] = {}
        #: Seconds the gap to the current rival changed over the last lap.
        self._change: dict[str, float] = {}

    def _forget(self) -> None:
        self._car = None
        self._lap = None
        self._rival.clear()
        self._reading = {}
        self._change = {}

    @staticmethod
    def _running(row: Mapping[str, Any]) -> bool:
        # A null node marks lag or an invalid position. Older captures omit the key.
        return row.get("node", 0) is not None and not (
            row.get("in_pit")
            or row.get("finished")
            or row.get("yellow_flag")
            or row.get("off_path")
            or row.get("retired")
        )

    def _interval(
        self,
        rows: Sequence[Mapping[str, Any]],
        mine: int,
        offset: int,
        crossed: bool,
        known: set[int],
    ) -> tuple[Any, float, tuple[str, int] | None] | None:
        """The next rival, interval and point where the reading was taken."""
        if not 0 <= mine + offset < len(rows):
            return None
        row, other = rows[mine], rows[mine + offset]
        pos = _int(row.get("pos"))
        if (
            pos is None
            or pos not in known
            or pos + offset not in known
            or _int(other.get("pos")) != pos + offset
            or not self._running(other)
        ):
            return None
        # The trailing car carries the interval. A full lap apart gives no
        # interval, but two close cars can straddle the finish line.
        trailing = row if offset < 0 else other
        rival, gap = _stint(other), finite(trailing.get("interval_s"))
        point: tuple[str, int] | None = None
        if gap is None:
            ms = finite(trailing.get("interval_ms"))
            if ms is None or row.get("lap") != other.get("lap"):
                return None
            gap = ms / 1000
            # With no track geometry both clocks are taken at their last
            # shared split, or the finish that began this lap.
            times = (car.get("current_sectors_ms") for car in (row, other))
            point = ("split", min(len(t) if isinstance(t, list) else 0 for t in times))
        elif crossed:
            point = ("finish", 0)
        else:
            node = _int(row.get("node"))
            if node is not None and 0 <= node < 65535:
                point = ("node", node)
        if rival is None or gap is None or gap < 0:
            return None
        return rival, gap, point

    def update(self, snap: Mapping[str, Any]) -> dict[str, float]:
        """Take a snapshot in; returns ``{"ahead": seconds, "behind": seconds}``.

        What the gap to the car in front and to the car behind changed
        over a rolling lap of the observed car: negative, the two
        came closer. A side is only there when there are two readings one
        lap apart against the car that is on that side now. For
        :func:`observer_state` (``trends``).
        """
        try:
            clock = float(snap["ts"])
        except (KeyError, TypeError, ValueError):
            clock = self._clock  # a snapshot without a clock says nothing of the capture
        rows = _rows(snap)
        mode = _mode(snap)
        session = (snap.get("track"), mode, snap.get("session_generation"))
        if rows and session != self._session:
            self._session = session
            self._forget()
        if clock < self._clock:
            self._forget()  # another capture, with a clock of its own
        self._clock = clock
        if snap.get("capture_ended") or snap.get("insim_connected") is False:
            self._forget()
            return {}
        if not rows:
            return {}  # the data stopped for a moment: what is known is kept

        mine = next((i for i, row in enumerate(rows) if row.get("view")), None)
        if mode != "race" or mine is None:
            self._forget()
            return {}
        row = rows[mine]
        car, lap = _stint(row), _int(row.get("lap"))
        if car is None or lap is None or not self._running(row):
            self._forget()
            return {}
        if car != self._car or (self._lap is not None and lap < self._lap):
            self._forget()
        self._car = car

        crossed = self._lap is not None and lap > self._lap
        known = unique_race_places(rows)
        for side in self.SIDES:
            pair = self._interval(rows, mine, -1 if side == "ahead" else 1, crossed, known)
            if pair is None or self._rival.get(side) != pair[0]:
                # Do this even mid-lap so a returning rival cannot revive an old trend.
                self._reading.pop(side, None)
                self._change.pop(side, None)
                self._rival.pop(side, None)
            if pair is None:
                continue
            rival, gap, point = pair
            self._rival[side] = rival
            if point is None:
                continue
            readings = self._reading.setdefault(side, {})
            before = readings.get(point)
            if before is not None and before[0] == lap:
                continue
            readings[point] = (lap, gap)
            if before is not None and before[0] == lap - 1:
                self._change[side] = round(gap - before[1], 2)
            elif crossed or point[0] == "split":
                self._change.pop(side, None)
        self._lap = lap
        return self._change.copy()


def _pedal_pct(raw: Any) -> float | None:
    """Keep an absent reading distinct from a fully released pedal."""
    return round(raw * 100, 1) if type(raw) in (float, int) and 0 <= raw <= 1 else None


def _steer_deg(raw: Any) -> float | None:
    """Signed road-wheel angle, with zero reserved for a measured centre."""
    return float(raw) if type(raw) in (float, int) and -180 <= raw <= 180 else None


def _gear(raw: Any) -> str | None:
    """The gear as it is said: ``R``, ``N``, ``1``, ``2``...

    LFS counts 0 reverse, 1 neutral, 2 first gear (``view_gear``); the
    overlay shows it the same way.
    """
    gear = _int(raw)
    if gear is None or gear < 0:
        return None
    return "R" if gear == 0 else ("N" if gear == 1 else str(gear - 1))


_TYRE_EVENTS = ("lock", "spin", "slide")


def _wheel_rows(snap: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    rows = snap.get("tyres")
    current: dict[str, Mapping[str, Any]] = {}
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, Mapping) and (corner := row.get("corner")) in WHEEL_ORDER_CANON:
                current[corner] = row
    return current


class TyreWatch:
    """Keep each wheel's events visible for one second after the last positive sample."""

    def __init__(self) -> None:
        self._session: tuple[Any, ...] | None = None
        self._clock = 0.0
        self._lap: int | None = None
        self._until: dict[tuple[str, str], float] = {}

    def update(self, snap: Mapping[str, Any]) -> dict[str, list[str]]:
        driver = next((row for row in _rows(snap) if row.get("view")), None)
        if (
            driver is None
            or snap.get("capture_ended")
            or snap.get("insim_connected") is False
            or driver.get("in_pit")
            or driver.get("finished")
        ):
            self._until.clear()
            return {}

        # A driver handover may keep the same PLID. A stop can replace all
        # tyres even when no snapshot captured the car in the pit lane.
        session = (
            snap.get("track"),
            _mode(snap),
            snap.get("session_generation"),
            _key(driver),
            driver_identity(driver),
            driver.get("pit_stops"),
        )
        lap = _int(driver.get("lap"))
        clock = finite(snap.get("ts"))
        if (
            clock is None
            or clock < self._clock
            or session != self._session
            or (self._lap is not None and lap is not None and lap < self._lap)
        ):
            self._until.clear()
        self._session, self._lap, self._clock = session, lap, clock or 0.0

        # Rebuild from the current wheels only. A missing wheel immediately
        # loses its history, without affecting any of the other three.
        until: dict[tuple[str, str], float] = {}
        active: dict[str, list[str]] = {}
        for corner, row in _wheel_rows(snap).items():
            for event in _TYRE_EVENTS:
                key = (corner, event)
                seen = row.get(event) is True
                if seen or self._until.get(key, self._clock) > self._clock:
                    active.setdefault(corner, []).append(event)
                    if clock is not None:
                        until[key] = clock + 1.0 if seen else self._until[key]
        self._until = until
        return active


def _mapping(raw: Any) -> Mapping[str, Any]:
    return raw if isinstance(raw, Mapping) else {}


def _tyres(snap: Mapping[str, Any], active: Mapping[str, list[str]] | None) -> list[dict[str, Any]]:
    """Match live grip, events and air temperature to those of the last laps by corner."""
    current = _wheel_rows(snap)
    laps = _mapping(snap.get("tyre_laps"))
    means = _mapping(laps.get("mean_c"))
    result = []
    for corner in WHEEL_ORDER_CANON:
        now = current.get(corner, {})
        grip = grip_in_hand(now)
        result.append(
            {
                "corner": corner,
                "temp_c": finite(now.get("temp_c")),
                "mean_c": finite(means.get(corner)),
                "grip_pct": None if grip is None else round(100.0 * grip, 1),
                "active": [event for event in _TYRE_EVENTS if now.get(event) is True]
                if active is None
                else active.get(corner, []),
            }
        )
    return result


def _sectors(
    row: Mapping[str, Any], count: int, *, current: bool = False
) -> list[dict[str, int]] | None:
    """Keep the completed lap and the timed prefix of this lap separate."""
    if not count:
        return None
    times = row.get("current_sectors_ms" if current else "sectors_ms")
    if not isinstance(times, list):
        return None
    if not (0 < len(times) < count if current else len(times) == count):
        return None
    marks = row.get("current_sector_marks" if current else "sector_marks")
    marks = marks if isinstance(marks, list) else []
    out: list[dict[str, int]] = []
    for index, raw in enumerate(times):
        time_ms = _int(raw)
        if time_ms is None or time_ms <= 0:
            return None
        mark = _int(marks[index]) if index < len(marks) else None
        out.append({"ms": time_ms, "mark": mark if mark in (1, 2) else 0})
    return out


def _reference_times(raw: Any, count: int) -> list[int] | None:
    """Keep only complete timed laps. The reference is a single lap in milliseconds."""
    if not count or not isinstance(raw, list) or len(raw) != count:
        return None
    return list(raw) if all(type(ms) is int and ms > 0 for ms in raw) else None


def _checkpoint(raw: Any, count: int) -> list[int] | None:
    """Keep only an official race clock with an identifiable lap and split."""
    if not isinstance(raw, list) or len(raw) != 3 or not all(type(n) is int for n in raw):
        return None
    lap, split, elapsed = raw
    if lap <= 0 or not 0 <= split < (count or MAX_SECTORS) or elapsed <= 0:
        return None
    return [lap, split, elapsed]


def _rival(
    entry: Mapping[str, Any], gap_from: Mapping[str, Any], trend_s: float | None
) -> dict[str, Any]:
    """The car next to the observed one, the gap between the two and how it changes."""
    return {
        "pos": entry["pos"],
        "name": entry["name"],
        **({"name_runs": entry["name_runs"]} if entry.get("name_runs") else {}),
        "gap_s": gap_from["int_s"],
        "gap_ms": gap_from["int_ms"],
        "trend_s": trend_s,
    }


def _pace(rows: Sequence[Mapping[str, Any]], mode: str) -> dict[str, Any]:
    """The picture of the pace that the overlay also draws, as plain data."""
    view = lap_pace(rows, mode)
    return {
        "trend_s": view.trend_s,
        "count": view.known,
        "cars": [
            {
                "row": car.row,
                "place": car.place,
                "own": car.own,
                "last_ms": car.last_ms,
                "lines": [[list(point) for point in line] for line in car.lines],
            }
            for car in view.cars
        ],
        "best": None if view.best is None else list(view.best),
        "seconds": [list(line) for line in view.seconds],
        "laps": [list(mark) for mark in view.laps],
    }


def _trend(view: TrendView) -> dict[str, Any]:
    """A picture of how the tyres go that the overlay also draws, as plain data."""
    return {
        "trend": view.trend,
        "count": view.known,
        "tyres": [
            {
                "wheel": tyre.wheel,
                "last": tyre.last,
                "lines": [[list(point) for point in line] for line in tyre.lines],
            }
            for tyre in view.tyres
        ],
        "marks": [list(mark) for mark in view.marks],
        "laps": [list(mark) for mark in view.laps],
    }


def _circle(snap: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The cars round the lap as [row, share of the lap, in the pits], in the order of the rows."""
    found = race_circle(snap, rows)
    return {
        "cars": [[car.row, car.share, car.pit] for car in found.cars],
        "splits": list(found.splits),
        "note": found.note,
    }


def _traffic(snap: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The neighbours on the track as [row, metres], the nearest first on each side."""
    found = track_traffic(snap, rows)
    index = {id(row): i for i, row in enumerate(rows)}
    return {
        "ahead": [[index[id(car)], metres] for car, metres in found.ahead],
        "behind": [[index[id(car)], metres] for car, metres in found.behind],
        "note": found.note,
    }


def observer_state(
    snap: Mapping[str, Any],
    moves: Mapping[Any, int] | None = None,
    trends: Mapping[str, float] | None = None,
    active: Mapping[str, list[str]] | None = None,
    *,
    public_only: bool = False,
) -> dict[str, Any]:
    """The picture of the moment, as plain data for the page.

    With ``public_only``, ignore the LFS camera subject completely. All
    drivers use public InSim timing and the page has no private driver panel.

    When LFS colours are available, ``name_runs`` gives the same name as
    [colour, text] pairs. Colours 0 to 7 come from LFS, 8 uses the page's default.

    ``rows`` are in classification order, each with what a viewer reads
    (session-local player ID, place, name, live InSim speed, lap in progress,
    last and best lap, three-lap mean, gaps, pit facts and brief public
    incident and repair notices in ``events``),
    where the car is on the track (``x``, ``y``, metres of the LFS
    world), where its nose points (``heading_rad``, anticlockwise from
    north when available), its shared map colour key (``arrow``),
    the flag it is being shown (``blue``: a car that laps it is
    behind; ``yellow``: it is slow or stopped where it is a danger),
    whether it has finished, whether it is the observed car or holds the
    fastest lap, and ``move``: +1 or -1 if it has just gained or lost a
    place (``moves``, from :class:`PlaceWatch`), 0 otherwise. ``sectors``
    are the sectors of its last lap, ``{"ms", "mark"}`` each, where the
    mark is 2 for the best time of the session in that sector, 1 for the
    best of that car and 0 otherwise; ``None`` when that lap does not
    have them all. ``current_sectors`` holds the timed sectors of the lap
    in progress. ``best_lap_sectors_ms`` is a single lap, never a set of
    personal sector records. ``session["sectors"]`` is how many a lap has (0: not
    known, or the track has no split line). Each entry in
    ``session["split_lines"]`` gives the centre and normal of a timing
    line in world coordinates, in sector order with the finish excluded.
    ``session["epoch"]`` changes on restart or reconnection and
    ``session["at_ms"]`` says when the cars were where the rows have them,
    on a clock that can only be compared with itself. Race rows
    include ``grid_pos`` only for a known starting grid and ``checkpoint``
    as [lap, split, race clock in ms], split zero at the end of that lap.
    Older snapshots leave these three fields null.

    ``flags`` is the flag of the track: the names of the cars a yellow is
    out for, and whether the chequered flag has fallen. ``me`` is the
    observed car: its row, the cars in front and behind with the
    gap to each and what that gap changed over the last lap
    (``trend_s``, negative when the two came closer; from ``trends``,
    which :class:`GapWatch` gives), its active dashboard ``warnings`` from
    OutGauge even in the pit lane, and its own figures: how it is being
    driven now (``speed_kmh``, ``speed_delta_kmh`` against the driver's
    best lap at this point, ``gear`` as it is said, ``rpm``, whether the
    pit ``limiter`` is on, ``throttle_pct``,
    ``brake_pct``, ``clutch_pct`` and road-wheel ``steer_deg``, positive
    left, only for a verified local driver), the three-lap mean
    (``pace_3_ms``), the picture of how its pace goes beside those of the
    cars it races (``pace``, see :mod:`.lap_pace`), per-wheel
    data (``tyres``, with live events held by
    :class:`TyreWatch` when ``active`` is supplied; the air temperature is
    ``temp_c`` now and ``mean_c`` over the last ``tyre_laps`` whole laps, up to
    three), the nearest cars along the track (``traffic``, see
    :mod:`.track_traffic`), every car round the lap (``circle``, see
    :mod:`.race_circle`), how its tyres go lap after lap (``grip_trend``
    and ``air_trend``, see :mod:`.tyre_trend`), the lap in progress (``lap_ms``
    run so far and ``delta_ms`` against its best, negative when it is
    ahead) and the fuel left (``fuel_pct`` of the tank, ``fuel_laps`` at
    the rate it is burning, ``fuel_burn_pct_per_lap`` in tank percentage
    points per lap). On the lead lap of a fixed-distance race,
    ``fuel_margin_laps`` is the capture's estimated surplus at the finish.
    """
    rows = _rows(snap)
    taken, age = finite(snap.get("ts")), finite(snap.get("cars_age_s"))
    if public_only:
        rows = [{**row, "view": False} if row.get("view") else row for row in rows]
    mode = _mode(snap)
    live = bool(rows) and snap.get("insim_connected") is not False and not snap.get("capture_ended")
    moves = moves or {}
    trends = trends or {}
    laps_total = _int(snap.get("race_laps_total")) if mode == "race" else None
    sectors = _int(snap.get("num_sectors")) or 0
    if not 2 <= sectors <= MAX_SECTORS:
        sectors = 0
    splits = map_splits(snap.get("track"), snap.get("split_nodes"))
    out_rows: list[dict[str, Any]] = []
    fastest: dict[str, Any] | None = None
    mine = next((i for i, row in enumerate(rows) if row.get("view")), None)
    viewed_pos = race_position(rows[mine] if mine is not None else None, mode)
    marks = timing_marks(rows, mode, sectors=sectors)
    for row, place, mark in zip(rows, _places(rows, mode), marks, strict=True):
        best_ms = _int(row.get("best_lap_ms"))
        # A fresh off-path report still includes the car's speed. Older
        # snapshots with a null node cannot distinguish this case from lag.
        has_report = row.get("node", 0) is not None or row.get("off_path") is True
        speed = finite(row.get("speed_kmh")) if live and has_report else None
        # The observed car has stricter capture checks for gaps. Keep
        # its figure identical in both panels, including older snapshots.
        pace = _int((snap if row.get("view") else row).get("pace_3_ms"))
        reference = _reference_times(row.get("best_lap_sectors_ms"), sectors)
        grid = row.get("grid_pos") if mode == "race" else None
        entry: dict[str, Any] = {
            "plid": _int(row.get("plid")),
            "speed_kmh": speed if speed is not None and speed >= 0 else None,
            "pos": place,
            "grid_pos": grid if type(grid) is int and 0 < grid <= 255 else None,
            "checkpoint": (
                _checkpoint(row.get("checkpoint"), sectors)
                if mode == "race" and live and has_report and not row.get("in_pit")
                else None
            ),
            "name": str(row.get("name") or ""),
            "lap": _lap_shown(_int(row.get("lap")), laps_total),
            "last_ms": _int(row.get("last_lap_ms")),
            "pace_3_ms": pace if pace and pace > 0 and not row.get("in_pit") else None,
            "best_ms": best_ms,
            "gap_s": row.get("gap_to_leader_s"),
            "gap_ms": _int(row.get("gap_to_leader_ms")),
            "int_s": row.get("interval_s"),
            "int_ms": _int(row.get("interval_ms")),
            "laps_down": _int(row.get("laps_down")) or 0,
            "pit": bool(row.get("in_pit")),
            "penalty": penalty_label(row.get("penalty")) if live else "",
            "events": driver_events(row) if live else {},
            "stops": _int(row.get("pit_stops")) or 0,
            "x": finite(row.get("x")),
            "y": finite(row.get("y")),
            "heading_rad": finite(row.get("heading_rad")),
            "arrow": map_arrow(row, viewed_pos, race_position(row, mode)),
            "blue": bool(row.get("blue_flag")),
            "yellow": bool(row.get("yellow_flag")),
            "finished": bool(row.get("finished")),
            "me": bool(row.get("view")),
            "fastest": bool(mark.best),
            "move": int(moves.get(_key(row), 0)),
            "sectors": _sectors(row, sectors),
            "current_sectors": (
                _sectors(row, sectors, current=True) if live and not row.get("finished") else None
            ),
            "best_lap_sectors_ms": reference if reference and sum(reference) == best_ms else None,
        }
        # Carry display marks into compact layouts and delayed broadcasts
        # even when the underlying timing columns or reference are omitted.
        if mark.last:
            entry["last_mark"] = mark.last
        if live and mark.progress:
            entry["progress"] = mark.progress
        _relay_fields(row, entry)
        if _valid_name_runs(entry["name"], row.get("name_runs")):
            entry["name_runs"] = row["name_runs"]
        if entry["fastest"] and fastest is None:
            # The first matching row, also for identical nicknames or a tie
            # between two different drivers.
            fastest = {"name": entry["name"], "ms": best_ms}
            if "name_runs" in entry:
                fastest["name_runs"] = entry["name_runs"]
        out_rows.append(entry)

    me: dict[str, Any] | None = None
    if mine is not None:
        ahead = out_rows[mine - 1] if mine > 0 else None
        behind = out_rows[mine + 1] if mine + 1 < len(out_rows) else None
        if mode == "race":
            known = unique_race_places(out_rows)
            pos = out_rows[mine]["pos"]
            if pos not in known:
                ahead = behind = None
            else:
                if ahead and (ahead["pos"] != pos - 1 or pos - 1 not in known):
                    ahead = None
                if behind and (behind["pos"] != pos + 1 or pos + 1 not in known):
                    behind = None
        # Past the flag the lap in progress is the slowing-down one: its
        # time, how it compares with the best and the gaps say nothing.
        racing = not out_rows[mine]["finished"]
        on_track = live and racing and not out_rows[mine]["pit"]
        closing = {side: finite(trends.get(side)) if on_track else None for side in GapWatch.SIDES}
        previous = _reference_times(snap.get("view_previous_best_sectors_ms"), sectors)
        qualifying = _reference_times(snap.get("qualifying_ref_sectors_ms"), sectors)
        # A reference without the corresponding classified time cannot identify a rival.
        target = 1 if mine == 0 else 0
        if qualifying and (
            target >= len(out_rows) or sum(qualifying) != out_rows[target]["best_ms"]
        ):
            qualifying = None
        current = live and sum(bool(r.get("view")) for r in rows) == 1
        plid = rows[mine].get("plid")
        local = (
            snap.get("view_local_driver") is True
            and snap.get("insim_connected") is True
            and type(plid) is int
            and 0 < plid <= 255
            and not rows[mine].get("is_ai")
            and not rows[mine].get("retired")
        )
        inputs = snap if current and local else {}
        me = {
            "row": mine,
            "previous_best_sectors_ms": previous if mode in ("practice", "qualifying") else None,
            "qualifying_ref_sectors_ms": qualifying if mode == "qualifying" else None,
            # The gap to the car in front is this car's own interval; the
            # gap to the car behind is the interval of that one.
            "ahead": (
                _rival(ahead, out_rows[mine], closing["ahead"]) if ahead is not None else None
            ),
            "behind": _rival(behind, behind, closing["behind"]) if behind is not None else None,
            # What the capture knows of the car it runs beside, and of no other.
            "speed_kmh": finite(snap.get("view_speed_kmh")),
            "speed_delta_kmh": (finite(snap.get("speed_delta_kmh_vs_best")) if on_track else None),
            "gear": _gear(snap.get("view_gear")),
            "rpm": finite(snap.get("view_rpm")),
            "limiter": pit_limiter_on(snap.get("view_show_lights")) if current else None,
            "throttle_pct": _pedal_pct(inputs.get("view_throttle")),
            "brake_pct": _pedal_pct(inputs.get("view_brake")),
            "clutch_pct": _pedal_pct(inputs.get("view_clutch")),
            "steer_deg": _steer_deg(inputs.get("view_steer_deg")),
            "warnings": dashboard_warnings(snap.get("view_show_lights")) if current else [],
            "tyres": _tyres(snap, active if on_track else {}),
            "tyre_laps": _int(_mapping(snap.get("tyre_laps")).get("laps")) or 0,
            "traffic": _traffic(snap, rows) if live else None,
            "circle": _circle(snap, rows) if live else None,
            "grip_trend": _trend(grip_trend(snap)),
            "air_trend": _trend(air_trend(snap)),
            "pace_3_ms": out_rows[mine]["pace_3_ms"],
            "pace": _pace(rows, mode),
            "lap_ms": _int(snap.get("current_lap_ms")) if racing else None,
            "delta_ms": _int(snap.get("delta_vs_best_ms")) if racing else None,
            "fuel_pct": finite(snap.get("view_fuel_pct")),
            "fuel_laps": finite(snap.get("fuel_laps_remaining")),
            "fuel_burn_pct_per_lap": finite(snap.get("fuel_burn_pct_per_lap")),
            # A lapped driver may take the flag before completing the full distance.
            "fuel_margin_laps": (
                finite(snap.get("fuel_margin_laps"))
                if on_track and laps_total and laps_total > 0 and not out_rows[mine]["laps_down"]
                else None
            ),
        }
        if (
            current
            and local
            and plid is not None
            and not snap.get("spectator_replay")
            and not snap.get("capture_ended")
            and (receipt := completed_stop(snap.get("view_last_stop"), plid))
        ):
            me["last_stop"] = receipt
    return {
        "live": live,
        "session": {
            "mode": mode,
            "epoch": _int(snap.get("session_generation")),
            "at_ms": None if taken is None else round(1000 * (taken - (age or 0.0))),
            "track": snap.get("track"),
            "laps_total": _int(snap.get("race_laps_total")),
            # ``lap`` is the lap in progress of each car: the highest is the lap of the race.
            "leader_lap": max((r["lap"] or 0 for r in out_rows), default=0),
            "cars": len(out_rows),
            "sectors": sectors,
            "split_lines": [
                [round(s.x, 2), round(s.y, 2), round(s.nx, 5), round(s.ny, 5)] for s in splits
            ],
        },
        "rows": out_rows,
        "fastest": fastest,
        "me": me,
        "flags": {
            "yellow": [r["name"] for r in out_rows if r["yellow"]],
            "finish": mode == "race" and any(r["finished"] for r in out_rows),
        },
    }


#: Target sample count for legacy paths without usable cross-sections.
OUTLINE_POINTS = 400
#: A path this wide (m) is the ground of its environment and not a road on it.
OPEN_GROUND_M = 1000.0


def track_outline(track: str | None, *, line: bool = False) -> dict[str, Any] | None:
    """The reference path, optional left and right drive edges, and map bounds.

    From the track tables that come with the application (no LFS folder
    needed). ``xy`` are points in metres of the LFS world, the frame the
    cars' positions are in, starting at the finish on closed circuits. ``bounds``
    are ``[x_min, y_min, x_max, y_max]`` with room for the road. ``line``
    adds the theoretical line of a closed circuit. ``corners`` says where
    a map writes the number of each bend, as the map of Analysis does:
    ``[number, x, y, east, north]``, a point at the edge of the road on
    the outside of the bend and the direction that leaves it there.
    ``None`` for a track the application has no table of.
    """
    if not track:
        return None
    from .track.loader import cached_theoretical_line, cached_track_geometry

    geometry = cached_track_geometry(str(track))
    if geometry is None or geometry.num_nodes < 3:
        return None
    import numpy as np

    xy = geometry.xy
    widths = geometry.width_m[np.isfinite(geometry.width_m) & (geometry.width_m > 0)]
    width = float(widths.mean()) if widths.size else 10.0
    edges = geometry.drive_edges()
    bounds = edges.reshape(-1, 2) if edges is not None else xy
    pits = map_pit_paths(str(track), geometry) if edges is not None else ()
    if pits:
        bounds = np.vstack((bounds, *pits))
    step = 1 if edges is not None else max(1, len(xy) // OUTLINE_POINTS)
    # Use the same rounding as the split coordinates, including halfway cases.
    points = [[round(float(x), 2), round(float(y), 2)] for x, y in xy[::step]]
    margin = min(width, float(np.ptp(bounds, axis=0).max()) * 0.02) if edges is not None else width
    result: dict[str, Any] = {
        "track": str(track),
        "xy": points,
        "closed": bool(geometry.closed),
        "width": round(width, 1),
        "bounds": [
            round(float(bounds[:, 0].min()) - margin, 1),
            round(float(bounds[:, 1].min()) - margin, 1),
            round(float(bounds[:, 0].max()) + margin, 1),
            round(float(bounds[:, 1].max()) + margin, 1),
        ],
    }
    if edges is not None:
        result["edges"] = edges.reshape(-1, 4).round(2).tolist()
        numbers = _corner_numbers(str(track), geometry)
        if numbers:
            result["corners"] = numbers
    if line and (smoothest := cached_theoretical_line(str(track))) is not None:
        result["line"] = smoothest.round(2).tolist()
    if pits:
        result["pit_paths"] = [[list(point) for point in lane] for lane in pits]
    if not geometry.closed:
        finish = map_finish_index(str(track), geometry)
        result["finish_index"] = (
            finish // step if finish is not None and finish % step == 0 else None
        )
    return result


def venue_outline(track: str | None) -> dict[str, Any] | None:
    """What a map can show of a track without a table: where it is driven.

    An open configuration (``BL1X``) has no path of its own, so there is no
    road to draw, no sector and no lap. It is driven on the roads of its
    environment, and of that there is a picture. ``venue`` is the
    environment and ``bounds`` what the configurations of it with a table
    take up between them, each as in :func:`track_outline`: a map opens on
    that. There is no ``xy``.

    Layout Square has no roads to open on: it is a square of asphalt 4 km
    across, with a layout somewhere on it. Its ``bounds`` are left out, and
    a map opens on the cars.

    ``None`` for a track that has a table, and for one of an environment
    without any.
    """
    if not track:
        return None
    from .track.loader import cached_track_geometry, tabled_tracks
    from .track.overlay import track_to_environment

    code = str(track)
    environment = track_to_environment(code)
    if not environment or cached_track_geometry(code) is not None:
        return None
    roads = [road for name in tabled_tracks(environment) if (road := track_outline(name))]
    if not roads:
        return None
    venue: dict[str, Any] = {"track": code, "venue": environment}
    boxes = [road["bounds"] for road in roads if road["width"] < OPEN_GROUND_M]
    if boxes:
        venue["bounds"] = [
            min(box[0] for box in boxes),
            min(box[1] for box in boxes),
            max(box[2] for box in boxes),
            max(box[3] for box in boxes),
        ]
    return venue


def _corner_numbers(track: str, geometry: Any) -> list[list[float]]:
    """Where the number of each bend of ``track`` goes on a map (see :func:`track_outline`)."""
    from .corners import track_corners
    from .track_map import TrackAxis

    axis = TrackAxis.from_geometry(geometry)
    numbers = []
    for corner in track_corners(track) or ():
        place = axis.outside(corner.apex_m, corner.kind)
        if place is not None:
            x, y, east, north = place
            numbers.append(
                [corner.number, round(x, 1), round(y, 1), round(east, 3), round(north, 3)]
            )
    return numbers


__all__ = [
    "HOLD_S",
    "LOST_S",
    "OPEN_GROUND_M",
    "OUTLINE_POINTS",
    "GapWatch",
    "PlaceWatch",
    "TyreWatch",
    "next_line",
    "observer_state",
    "steady_tenth",
    "timing_line",
    "track_outline",
    "venue_outline",
]
