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
  being shown and the sectors of its last lap, the holder of the fastest
  lap, the flag of the track and the observed driver: the cars in front
  of it and behind, and the figures only its own computer has (speed,
  gear, lap pace, tyre temperatures and events, fuel use and range);
* :class:`PlaceWatch` and :class:`GapWatch` keep what a single picture
  cannot say: who has just gained or lost a place, and whether the cars
  next to the observed one are coming closer or going away;
* :func:`track_outline` is the path of the track the cars are drawn on.

Nothing here decides for the driver: it is a broadcast, not a pit wall.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from .constants import WHEEL_ORDER_CANON
from .map_markers import map_arrow, race_position

#: Seconds a place gained or lost stays marked on the page.
HOLD_S = 12.0
#: The most sectors a lap of LFS has: three split lines.
MAX_SECTORS = 4


def _rows(snap: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    rows = snap.get("standings")
    return [row for row in rows if isinstance(row, Mapping)] if isinstance(rows, list) else []


def _int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _number(value: Any) -> float | None:
    try:
        number = float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
    return number if number is not None and math.isfinite(number) else None


def _mode(snap: Mapping[str, Any]) -> str:
    return str(snap.get("session_mode") or "practice")


def _key(row: Mapping[str, Any]) -> Any:
    """What tells a car from another from one snapshot to the next."""
    plid = row.get("plid")
    return plid if plid is not None else row.get("name")


def _places(rows: Sequence[Mapping[str, Any]], mode: str) -> list[int | None]:
    """The place shown for each row.

    The rows come in classification order. In a race the place is the
    position LFS gives; outside one LFS has no position that means
    anything, and the place by best lap is the order itself.
    """
    if mode == "race":
        return [_int(row.get("pos")) for row in rows]
    return list(range(1, len(rows) + 1))


def _lap_shown(lap: int | None, laps_total: int | None) -> int | None:
    """The lap a car is on, never past the last one of the race.

    LFS goes on counting when a car has taken the flag: on its slowing-down
    lap it is "on lap 7" of a race of 6.
    """
    if lap is None or laps_total is None:
        return lap
    return min(lap, laps_total)


def fastest_lap(rows: Sequence[Mapping[str, Any]]) -> tuple[str, int] | None:
    """``(name, milliseconds)`` of the best lap of the session, if anybody has one."""
    best: tuple[str, int] | None = None
    for row in rows:
        time_ms = _int(row.get("best_lap_ms"))
        if time_ms is not None and time_ms > 0 and (best is None or time_ms < best[1]):
            best = (str(row.get("name") or ""), time_ms)
    return best


class PlaceWatch:
    """Who has just gained or lost a place, from one snapshot to the next."""

    def __init__(self, hold_s: float = HOLD_S) -> None:
        self._hold_s = float(hold_s)
        self._session: tuple[Any, str] | None = None
        self._place: dict[Any, int] = {}
        #: Car -> (+1 gained or -1 lost, the clock until which it is shown).
        self._moved: dict[Any, tuple[int, float]] = {}
        self._clock = 0.0

    def update(self, snap: Mapping[str, Any]) -> dict[Any, int]:
        """Take a snapshot in; returns ``{car: +1 | -1}`` for the places just changed.

        A car is in it for ``hold_s`` seconds of the snapshots' own clock
        after it gained (+1) or lost (-1) a place. The key is the one
        :func:`observer_state` looks its rows up by.
        """
        clock = _number(snap.get("ts"))
        if clock is None:
            clock = self._clock
        rows = _rows(snap)
        mode = _mode(snap)
        session = (snap.get("track"), mode)
        disconnected = snap.get("capture_ended") or snap.get("insim_connected") is False
        if disconnected or clock < self._clock or (rows and session != self._session):
            # A different grid is not a pass, even if LFS reuses the same player IDs.
            self._place.clear()
            self._moved.clear()
        self._clock = clock
        if disconnected:
            return {}
        if rows:
            self._session = session

        places = {
            _key(row): place
            for row, place in zip(rows, _places(rows, mode), strict=True)
            if place is not None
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
        return {key: move[0] for key, move in self._moved.items()}


class GapWatch:
    """Whether the cars next to the observed one come closer or go away.

    A gap says where two cars are, not where they are going. Each time
    the observed car completes a lap of a race, the gap to the car in
    front of it and to the car behind is read; two readings one lap
    apart, against the same car, give what that gap changed over the lap.
    Read at the same place of the track every time, the gaps can be
    compared, which two taken anywhere cannot (a gap in seconds opens and
    closes along a lap as the cars speed up and slow down).

    Outside a race the "gaps" are differences of best lap: there is
    nothing to follow. The readings start again with another track, kind
    of session or capture, when another car is observed and when the
    laps of the observed car go back (the race was restarted). A change
    of rival or an unreliable interval between crossings breaks the
    comparison on that side only.
    """

    SIDES = ("ahead", "behind")

    def __init__(self) -> None:
        self._session: tuple[Any, str] | None = None
        self._clock = 0.0
        self._car: Any = None  # the observed car the readings are of
        self._lap: int | None = None  # its lap in progress in the last snapshot
        #: Side -> (the lap that began at the reading, the car it was against, the gap).
        self._reading: dict[str, tuple[int, Any, float]] = {}
        #: Seconds the gap to the current rival changed over the last lap.
        self._change: dict[str, float] = {}

    def _forget(self) -> None:
        self._car = None
        self._lap = None
        self._reading = {}
        self._change = {}

    @staticmethod
    def _running(row: Mapping[str, Any]) -> bool:
        # A null node marks lag or an invalid position. Older captures omit the key.
        return row.get("node", 0) is not None and not (
            row.get("in_pit") or row.get("finished") or row.get("yellow_flag")
        )

    def _interval(
        self, rows: Sequence[Mapping[str, Any]], mine: int, offset: int
    ) -> tuple[Any, float] | None:
        """The rival one place away and the estimated interval to it."""
        if not 0 <= mine + offset < len(rows):
            return None
        row, other = rows[mine], rows[mine + offset]
        pos = _int(row.get("pos"))
        if pos is None or _int(other.get("pos")) != pos + offset or not self._running(other):
            return None
        # The trailing car carries the interval. A full lap apart gives no
        # interval, but two close cars can straddle the finish line.
        trailing = row if offset < 0 else other
        rival, gap = _key(other), _number(trailing.get("interval_s"))
        if rival is None or gap is None or gap < 0:
            return None
        return rival, gap

    def update(self, snap: Mapping[str, Any]) -> dict[str, float]:
        """Take a snapshot in; returns ``{"ahead": seconds, "behind": seconds}``.

        What the gap to the car in front and to the car behind changed
        over the last lap the observed car completed: negative, the two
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
        session = (snap.get("track"), mode)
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
        car, lap = _key(row), _int(row.get("lap"))
        if car is None or lap is None or not self._running(row):
            self._forget()
            return {}
        if car != self._car or (self._lap is not None and lap < self._lap):
            self._forget()
        self._car = car

        crossed = self._lap is not None and lap > self._lap
        for side in self.SIDES:
            pair = self._interval(rows, mine, -1 if side == "ahead" else 1)
            before = self._reading.get(side)
            if pair is None or (before is not None and before[1] != pair[0]):
                # Do this even mid-lap so a returning rival cannot revive an old trend.
                self._reading.pop(side, None)
                self._change.pop(side, None)
                before = None
            if not crossed or pair is None:
                continue
            rival, gap = pair
            self._reading[side] = (lap, rival, gap)
            if before is not None and before[0] == lap - 1:
                self._change[side] = round(gap - before[2], 2)
            else:
                self._change.pop(side, None)
        self._lap = lap
        return self._change.copy()


def _gear(raw: Any) -> str | None:
    """The gear as it is said: ``R``, ``N``, ``1``, ``2``...

    LFS counts 0 reverse, 1 neutral, 2 first gear (``view_gear``); the
    overlay shows it the same way.
    """
    gear = _int(raw)
    if gear is None or gear < 0:
        return None
    return "R" if gear == 0 else ("N" if gear == 1 else str(gear - 1))


def _tyres(snap: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Match live air temperatures to lap summaries by corner, never by row number."""
    rows = snap.get("tyres")
    current: dict[str, float | None] = {}
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, Mapping) and isinstance(corner := row.get("corner"), str):
                current[corner] = _number(row.get("temp_c"))
    last = snap.get("last_lap_tyres")
    result = []
    for corner in WHEEL_ORDER_CANON:
        wheel = last.get(corner) if isinstance(last, Mapping) else None
        if not isinstance(wheel, Mapping):
            wheel = {}
        entry: dict[str, Any] = {
            "corner": corner,
            "temp_c": current.get(corner),
            "delta_c": _number(wheel.get("delta_c")),
        }
        for event in ("lock", "spin", "slide"):
            count = wheel.get(event)
            entry[event] = count if type(count) is int and count >= 0 else None
        result.append(entry)
    return result


def _sectors(row: Mapping[str, Any], count: int) -> list[dict[str, int]] | None:
    """The sectors of the last lap of ``row``: the time and the mark of each.

    ``None`` unless the row has the time of every one of the ``count``
    sectors of the lap. A mark that is missing or unknown is 0, a time
    that is neither the car's best nor the best of the session.
    """
    if not count:
        return None
    times = row.get("sectors_ms")
    if not isinstance(times, list) or len(times) != count:
        return None
    marks = row.get("sector_marks")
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


def _rival(
    entry: Mapping[str, Any], gap_from: Mapping[str, Any], trend_s: float | None
) -> dict[str, Any]:
    """The car next to the observed one, the gap between the two and how it changes."""
    return {
        "pos": entry["pos"],
        "name": entry["name"],
        "gap_s": gap_from["int_s"],
        "gap_ms": gap_from["int_ms"],
        "trend_s": trend_s,
    }


def observer_state(
    snap: Mapping[str, Any],
    moves: Mapping[Any, int] | None = None,
    trends: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """The picture of the moment, as plain data for the page.

    ``rows`` are in classification order, each with what a viewer reads
    (place, name, lap in progress, last and best lap, gaps, pit facts),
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
    have them all. ``session["sectors"]`` is how many a lap has (0: not
    known, or the track has no split line).

    ``flags`` is the flag of the track: the names of the cars a yellow is
    out for, and whether the chequered flag has fallen. ``me`` is the
    observed car: its row, the cars in front of it and behind with the
    gap to each and what that gap changed over the last lap
    (``trend_s``, negative when the two came closer; from ``trends``,
    which :class:`GapWatch` gives), and its own figures: how it is being
    driven now (``speed_kmh``, ``speed_delta_kmh`` against the driver's
    best lap at this point, ``gear`` as it is said), the three-lap mean
    (``pace_3_ms``), per-wheel data (``tyres``), the lap in progress (``lap_ms``
    run so far and ``delta_ms`` against its best, negative when it is
    ahead) and the fuel left (``fuel_pct`` of the tank, ``fuel_laps`` at
    the rate it is burning, ``fuel_burn_pct_per_lap`` in tank percentage
    points per lap). On the lead lap of a fixed-distance race,
    ``fuel_margin_laps`` is the capture's estimated surplus at the finish.
    """
    rows = _rows(snap)
    mode = _mode(snap)
    live = bool(rows) and snap.get("insim_connected") is not False and not snap.get("capture_ended")
    best = fastest_lap(rows)
    moves = moves or {}
    trends = trends or {}
    laps_total = _int(snap.get("race_laps_total")) if mode == "race" else None
    sectors = _int(snap.get("num_sectors")) or 0
    if not 2 <= sectors <= MAX_SECTORS:
        sectors = 0
    out_rows: list[dict[str, Any]] = []
    mine = next((i for i, row in enumerate(rows) if row.get("view")), None)
    viewed_pos = race_position(rows[mine] if mine is not None else None, mode)
    for row, place in zip(rows, _places(rows, mode), strict=True):
        best_ms = _int(row.get("best_lap_ms"))
        entry = {
            "pos": place,
            "name": str(row.get("name") or ""),
            "lap": _lap_shown(_int(row.get("lap")), laps_total),
            "last_ms": _int(row.get("last_lap_ms")),
            "best_ms": best_ms,
            "gap_s": row.get("gap_to_leader_s"),
            "gap_ms": _int(row.get("gap_to_leader_ms")),
            "int_s": row.get("interval_s"),
            "int_ms": _int(row.get("interval_ms")),
            "laps_down": _int(row.get("laps_down")) or 0,
            "pit": bool(row.get("in_pit")),
            "stops": _int(row.get("pit_stops")) or 0,
            "x": _number(row.get("x")),
            "y": _number(row.get("y")),
            "heading_rad": _number(row.get("heading_rad")),
            "arrow": map_arrow(row, viewed_pos, race_position(row, mode)),
            "blue": bool(row.get("blue_flag")),
            "yellow": bool(row.get("yellow_flag")),
            "finished": bool(row.get("finished")),
            "me": bool(row.get("view")),
            "fastest": best is not None and best_ms == best[1],
            "move": int(moves.get(_key(row), 0)),
            "sectors": _sectors(row, sectors),
        }
        out_rows.append(entry)

    me: dict[str, Any] | None = None
    if mine is not None:
        ahead = out_rows[mine - 1] if mine > 0 else None
        behind = out_rows[mine + 1] if mine + 1 < len(out_rows) else None
        # Past the flag the lap in progress is the slowing-down one: its
        # time, how it compares with the best and the gaps say nothing.
        racing = not out_rows[mine]["finished"]
        on_track = live and racing and not out_rows[mine]["pit"]
        closing = {side: _number(trends.get(side)) if on_track else None for side in GapWatch.SIDES}
        previous = _reference_times(snap.get("view_previous_best_sectors_ms"), sectors)
        qualifying = _reference_times(snap.get("qualifying_ref_sectors_ms"), sectors)
        # A reference without the corresponding classified time cannot identify a rival.
        target = 1 if mine == 0 else 0
        if qualifying and (
            target >= len(out_rows) or sum(qualifying) != out_rows[target]["best_ms"]
        ):
            qualifying = None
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
            "speed_kmh": _number(snap.get("view_speed_kmh")),
            "speed_delta_kmh": (_number(snap.get("speed_delta_kmh_vs_best")) if on_track else None),
            "gear": _gear(snap.get("view_gear")),
            "tyres": _tyres(snap),
            "pace_3_ms": _int(snap.get("pace_3_ms")),
            "lap_ms": _int(snap.get("current_lap_ms")) if racing else None,
            "delta_ms": _int(snap.get("delta_vs_best_ms")) if racing else None,
            "fuel_pct": _number(snap.get("view_fuel_pct")),
            "fuel_laps": _number(snap.get("fuel_laps_remaining")),
            "fuel_burn_pct_per_lap": _number(snap.get("fuel_burn_pct_per_lap")),
            # A lapped driver may take the flag before completing the full distance.
            "fuel_margin_laps": (
                _number(snap.get("fuel_margin_laps"))
                if on_track and laps_total and laps_total > 0 and not out_rows[mine]["laps_down"]
                else None
            ),
        }
    return {
        "live": live,
        "session": {
            "mode": mode,
            "track": snap.get("track"),
            "laps_total": _int(snap.get("race_laps_total")),
            # ``lap`` is the lap in progress of each car: the highest is the lap of the race.
            "leader_lap": max((r["lap"] or 0 for r in out_rows), default=0),
            "cars": len(out_rows),
            "sectors": sectors,
        },
        "rows": out_rows,
        "fastest": {"name": best[0], "ms": best[1]} if best is not None else None,
        "me": me,
        "flags": {
            "yellow": [r["name"] for r in out_rows if r["yellow"]],
            "finish": mode == "race" and any(r["finished"] for r in out_rows),
        },
    }


#: Points of the outline sent to the page: enough for any screen.
OUTLINE_POINTS = 400


def track_outline(track: str | None) -> dict[str, Any] | None:
    """The path of ``track`` for the page: its middle line, its width and its bounds.

    From the track tables that come with the application (no LFS folder
    needed). ``xy`` are points in metres of the LFS world, the frame the
    cars' positions are in, the first one at the finish line; ``bounds``
    are ``[x_min, y_min, x_max, y_max]`` with room for the road. ``None``
    for a track the application has no table of.
    """
    if not track:
        return None
    from .track.loader import cached_track_geometry

    geometry = cached_track_geometry(str(track))
    if geometry is None or geometry.num_nodes < 3:
        return None
    xy = geometry.xy
    step = max(1, int(len(xy) // OUTLINE_POINTS))
    points = [[round(float(x), 1), round(float(y), 1)] for x, y in xy[::step]]
    widths = geometry.width_m[geometry.width_m > 0]
    width = float(widths.mean()) if widths.size else 10.0
    margin = width
    return {
        "track": str(track),
        "xy": points,
        "closed": bool(geometry.closed),
        "width": round(width, 1),
        "bounds": [
            round(float(xy[:, 0].min()) - margin, 1),
            round(float(xy[:, 1].min()) - margin, 1),
            round(float(xy[:, 0].max()) + margin, 1),
            round(float(xy[:, 1].max()) + margin, 1),
        ],
    }


__all__ = [
    "HOLD_S",
    "OUTLINE_POINTS",
    "GapWatch",
    "PlaceWatch",
    "fastest_lap",
    "observer_state",
    "track_outline",
]
