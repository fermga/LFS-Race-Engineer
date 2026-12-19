"""What somebody who watches the session is shown, as plain data.

The live snapshot says where every car is ten times a second. Somebody
who follows the session beside the driver, on a phone or another
computer, wants the picture of the moment: who is where, the laps, the
gaps, the fastest lap, the flags, how the driver they came to see is
doing. This module makes that picture from the snapshots, without Qt and
without a network:

* :func:`observer_state` is the picture, ready to be sent as JSON to the
  page that draws it: the classification (by position in a race, by best
  lap otherwise), each car with its place on the track and the flag it
  is being shown, the holder of the fastest lap, the flag of the track
  and the observed driver: the cars in front of it and behind, and the
  figures only its own computer has (how the lap in progress compares
  with its best, the fuel left);
* :class:`PlaceWatch` keeps the one thing a single picture cannot say:
  who has just gained or lost a place;
* :func:`track_outline` is the path of the track the cars are drawn on.

Nothing here decides for the driver: it is a broadcast, not a pit wall.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

#: Seconds a place gained or lost stays marked on the page.
HOLD_S = 12.0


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
        try:
            clock = float(snap.get("ts") or 0.0)
        except (TypeError, ValueError):
            clock = self._clock
        rows = _rows(snap)
        mode = _mode(snap)
        session = (snap.get("track"), mode)
        if rows and session != self._session:
            # Another track or another kind of session: nobody has moved yet.
            self._session = session
            self._place = {}
            self._moved = {}
        if clock < self._clock:
            self._moved = {}  # another capture, with a clock of its own
        self._clock = clock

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


def _rival(entry: Mapping[str, Any], gap_from: Mapping[str, Any]) -> dict[str, Any]:
    """The car next to the observed one, and the gap between the two."""
    return {
        "pos": entry["pos"],
        "name": entry["name"],
        "gap_s": gap_from["int_s"],
        "gap_ms": gap_from["int_ms"],
    }


def observer_state(
    snap: Mapping[str, Any], moves: Mapping[Any, int] | None = None
) -> dict[str, Any]:
    """The picture of the moment, as plain data for the page.

    ``rows`` are in classification order, each with what a viewer reads
    (place, name, lap in progress, last and best lap, gaps, pit facts),
    where the car is on the track (``x``, ``y``, metres of the LFS
    world), the flag it is being shown (``blue``: a car that laps it is
    behind; ``yellow``: it is slow or stopped where it is a danger),
    whether it has finished, whether it is the observed car or holds the
    fastest lap, and ``move``: +1 or -1 if it has just gained or lost a
    place (``moves``, from :class:`PlaceWatch`), 0 otherwise.

    ``flags`` is the flag of the track: the names of the cars a yellow is
    out for, and whether the chequered flag has fallen. ``me`` is the
    observed car: its row, the cars in front of it and behind with the
    gap to each, and its own figures: the lap in progress against its
    best (``delta_ms``, negative when it is ahead) and the fuel left
    (``fuel_pct`` of the tank, ``fuel_laps`` at the rate it is burning).
    """
    rows = _rows(snap)
    mode = _mode(snap)
    best = fastest_lap(rows)
    moves = moves or {}
    laps_total = _int(snap.get("race_laps_total")) if mode == "race" else None
    out_rows: list[dict[str, Any]] = []
    mine: int | None = None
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
            "x": row.get("x"),
            "y": row.get("y"),
            "blue": bool(row.get("blue_flag")),
            "yellow": bool(row.get("yellow_flag")),
            "finished": bool(row.get("finished")),
            "me": bool(row.get("view")),
            "fastest": best is not None and best_ms == best[1],
            "move": int(moves.get(_key(row), 0)),
        }
        if entry["me"] and mine is None:
            mine = len(out_rows)
        out_rows.append(entry)

    me: dict[str, Any] | None = None
    if mine is not None:
        ahead = out_rows[mine - 1] if mine > 0 else None
        behind = out_rows[mine + 1] if mine + 1 < len(out_rows) else None
        me = {
            "row": mine,
            # The gap to the car in front is this car's own interval; the
            # gap to the car behind is the interval of that one.
            "ahead": _rival(ahead, out_rows[mine]) if ahead is not None else None,
            "behind": _rival(behind, behind) if behind is not None else None,
            # What the capture knows of the car it runs beside, and of no other.
            # (Past the flag the lap in progress is the slowing-down one:
            # how it compares with the best says nothing.)
            "delta_ms": (
                None if out_rows[mine]["finished"] else _int(snap.get("delta_vs_best_ms"))
            ),
            "fuel_pct": _number(snap.get("view_fuel_pct")),
            "fuel_laps": _number(snap.get("fuel_laps_remaining")),
        }
    return {
        "live": bool(rows),
        "session": {
            "mode": mode,
            "track": snap.get("track"),
            "laps_total": _int(snap.get("race_laps_total")),
            # ``lap`` is the lap in progress of each car: the highest is the lap of the race.
            "leader_lap": max((r["lap"] or 0 for r in out_rows), default=0),
            "cars": len(out_rows),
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
    "PlaceWatch",
    "fastest_lap",
    "observer_state",
    "track_outline",
]
