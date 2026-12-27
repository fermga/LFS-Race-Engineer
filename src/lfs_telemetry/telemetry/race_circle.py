"""Where every car is round the lap, on a circle.

The overlay and the engineer's page draw this picture, each in its own way.
A turn of the circle is a lap of the track: the finish line is at the top
and a car goes round clockwise as it drives. It tells at a glance what the
standings cannot, which is who is where on the road, whatever lap each car
is on. Somebody who knows what a pit stop costs reads in it among which
cars the observed one would come back out; the picture works none of that
out.

Which cars are in it and where each one goes is decided here, so that both
people see the same.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from .map_markers import map_split_rows
from .track.loader import cached_track_geometry
from .track.proximity import cached_proximity
from .track_traffic import NO_POSITION, NO_TRACK, PARTIAL, WAITING

Row = Mapping[str, Any]


class CircleCar(NamedTuple):
    """A car in the picture."""

    #: Its place in the rows it was read from.
    row: int
    #: How much of the lap it has behind it since the line: from 0 to 1.
    share: float
    own: bool
    #: In the pit lane: beside the road, not on it.
    pit: bool


class RaceCircle(NamedTuple):
    """The picture; without any car while there is a note that says why."""

    #: In the order of the rows they were read from.
    cars: tuple[CircleCar, ...] = ()
    #: Where each sector ends, as a share of the lap. The line is at 0.
    splits: tuple[float, ...] = ()
    #: Why there is no circle, or what is wrong with the one there is.
    note: str = ""


def _splits(track: str, nodes: object, lap_m: float) -> tuple[float, ...]:
    """The checkpoints of the session as shares of the lap, in the order driven."""
    rows = map_split_rows(track, nodes)
    geometry = cached_track_geometry(track.upper()) if rows else None
    if geometry is None:
        return ()
    return tuple(round(float(geometry.s_m[row]) / lap_m, 4) for row in rows)


def race_circle(snap: Mapping[str, Any], rows: Sequence[Any] | None = None) -> RaceCircle:
    """Every car with a place on the road, at its share of the lap.

    *rows* are the standings of *snap*, for a caller that looks its own ones
    up in the answer. A car in the pits has a place too: its node is the one
    of the road beside it. A track that does not close on itself has no lap
    to go round.
    """
    if snap.get("insim_connected") is False or snap.get("capture_ended"):
        return RaceCircle(note=WAITING)
    if rows is None:
        standings = snap.get("standings")
        rows = standings if isinstance(standings, list) else []
    track = snap.get("track")
    code = track if isinstance(track, str) else ""
    route = cached_proximity(code) if code else None
    if route is None or not route.lap_m:
        return RaceCircle(note=NO_TRACK)
    lap_m = route.lap_m
    cars: list[CircleCar] = []
    missing = False
    for index, car in enumerate(rows):
        if not isinstance(car, Mapping):
            missing = True
            continue
        position = route.position(car.get("node"), car.get("x"), car.get("y"))
        if position is None:
            missing = True
            continue
        if car.get("x") is None or car.get("y") is None:
            missing = True  # known to its node, which can be tens of metres long
        share = round(position / lap_m % 1.0, 4) % 1.0
        cars.append(CircleCar(index, share, bool(car.get("view")), bool(car.get("in_pit"))))
    if not cars:
        return RaceCircle(note=NO_POSITION if missing else WAITING)
    splits = _splits(code, snap.get("split_nodes"), lap_m)
    return RaceCircle(tuple(cars), splits, PARTIAL if missing else "")


__all__ = ["CircleCar", "RaceCircle", "race_circle"]
