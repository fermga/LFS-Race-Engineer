"""The nearest cars along the track, shared by the overlay and the engineer's view."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from .track.proximity import cached_proximity

#: Cars listed on each side of the observed one.
PER_SIDE = 3

# Why there is no list, or what is wrong with the one there is.
WAITING = "waiting"
IN_PITS = "pits"
NO_TRACK = "no_track"
NO_POSITION = "no_position"
ALONE = "alone"
PARTIAL = "partial"

Row = Mapping[str, Any]


class TrackTraffic(NamedTuple):
    """The row of the observed car and those of its neighbours, the nearest first.

    Each neighbour carries its metres: positive ahead, negative behind and
    zero at the same point.
    """

    own: Row | None = None
    ahead: tuple[tuple[Row, int], ...] = ()
    behind: tuple[tuple[Row, int], ...] = ()
    note: str = ""


def track_traffic(snap: Mapping[str, Any], rows: Sequence[Any] | None = None) -> TrackTraffic:
    """Rank by shortest along-track separation, regardless of lap count or place.

    *rows* are the standings of *snap*, for a caller that looks its own ones
    up in the answer.
    """
    if snap.get("insim_connected") is False or snap.get("capture_ended"):
        return TrackTraffic(note=WAITING)
    if rows is None:
        standings = snap.get("standings")
        rows = standings if isinstance(standings, list) else []
    own = next((row for row in rows if isinstance(row, Mapping) and row.get("view")), None)
    if own is None:
        return TrackTraffic(note=WAITING)
    if own.get("in_pit"):
        return TrackTraffic(note=IN_PITS)
    track = snap.get("track")
    route = cached_proximity(track) if isinstance(track, str) and track else None
    if route is None:
        return TrackTraffic(note=NO_TRACK)
    origin = route.position(own.get("node"), own.get("x"), own.get("y"))
    if origin is None:
        return TrackTraffic(note=NO_POSITION)

    candidates: list[tuple[float, int, float, Row]] = []
    missing = False
    own_approx = own.get("x") is None or own.get("y") is None
    for car in rows:
        if not isinstance(car, Mapping):
            missing = True
            continue
        if car.get("view") or car.get("in_pit"):
            continue
        position = route.position(car.get("node"), car.get("x"), car.get("y"))
        if position is None:
            missing = True
            continue
        if own_approx or car.get("x") is None or car.get("y") is None:
            missing = True
            # A node alone cannot resolve the order within that node.
            if car.get("node") == own.get("node"):
                continue
        gap = route.offset(origin, position)
        # Compare actual distances before rounding. A stable tie-break avoids
        # swapping two cars at the same point when their race order changes.
        plid = car.get("plid")
        candidates.append((abs(gap), plid if isinstance(plid, int) else 0, gap, car))
    candidates.sort(key=lambda item: (item[0], item[1]))

    ahead: list[tuple[Row, int]] = []
    behind: list[tuple[Row, int]] = []
    # Put cars exactly alongside on the less crowded side first.
    # Keep the available places on the busy side for cars on that side.
    ahead_count = min(PER_SIDE, sum(gap > 0 for _, _, gap, _ in candidates))
    behind_count = min(PER_SIDE, sum(gap < 0 for _, _, gap, _ in candidates))
    for _, _, gap, car in candidates:
        side = ahead if gap > 0 else behind
        if gap == 0:
            side = ahead if ahead_count + len(ahead) <= behind_count + len(behind) else behind
            if len(side) == PER_SIDE:
                side = behind if side is ahead else ahead
        if len(side) < PER_SIDE:
            side.append((car, round(gap)))
        if len(ahead) == len(behind) == PER_SIDE:
            break
    if not candidates:
        return TrackTraffic(own, note=NO_POSITION if missing else ALONE)
    return TrackTraffic(own, tuple(ahead), tuple(behind), PARTIAL if missing else "")
