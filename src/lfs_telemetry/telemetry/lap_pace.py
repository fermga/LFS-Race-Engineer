"""How the pace of the observed car goes, beside that of the two it races.

The overlay and the engineer's page draw this picture, each in its own way.
Which laps are in it, where each one goes and what is written around them is
worked out here, so that both people see the same. It is a box of 1 by 1 from
its top-left corner: a lap is farther to the right the later it was, and higher
the faster.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from itertools import pairwise
from typing import Any, NamedTuple

from .lap_averages import CLEAN_THRESHOLD, PACE_LAPS, lap_trend
from .map_markers import race_position

#: From the top to the foot there is at least a second. With less, laps that
#: are as good as equal would look like mountains.
LEAST_MS = 1000.0
#: Laps from one side to the other, at least, while there are only a few.
LEAST_LAPS = 5
#: What a visit to the pits is marked with, between the laps before and after.
PIT_MARK = "P"

#: How much of the picture the figure of a whole second takes, beside its line.
_FIGURE = (0.22, 0.13)

#: (across, down), both from 0 to 1.
Point = tuple[float, float]
Line = tuple[Point, ...]


class Second(NamedTuple):
    """A line across the picture, to tell how much a difference is."""

    down: float
    seconds: int
    #: Its figure goes at the right end, for a car runs through the left one.
    far: bool
    #: And under the line, for there is no room over it.
    under: bool


class PaceCar(NamedTuple):
    """A car in the picture."""

    #: Its place in the rows it was read from.
    row: int
    #: Its place in the race, and none in any other session.
    place: int | None
    own: bool
    #: Its last lap in the picture.
    last_ms: int
    #: Its laps, in as many lines as times it stopped, and one more.
    lines: tuple[Line, ...]


class PaceView(NamedTuple):
    """The picture; without any car until there is a whole lap to show."""

    #: The one with the fastest last lap first, as their lines end.
    cars: tuple[PaceCar, ...] = ()
    #: The best lap of the observed car.
    best: Point | None = None
    seconds: tuple[Second, ...] = ()
    #: What is written at the foot: the first and last laps, and the stops.
    laps: tuple[tuple[float, str], ...] = ()
    #: What the observed car takes over the lap before, to the tenth it is
    #: shown with (see :func:`~.lap_averages.lap_trend`).
    trend_s: float | None = None
    #: How many laps of the observed car are known.
    known: int = 0


def _laps(row: Mapping[str, Any]) -> list[tuple[int, int]]:
    """The last whole laps of a car, as (number, ms)."""
    raw = row.get("recent_laps")
    return [
        (lap[0], lap[1])
        for lap in (raw if isinstance(raw, list) else ())
        if isinstance(lap, list) and len(lap) == 2 and all(type(n) is int and n > 0 for n in lap)
    ]


def _raced(rows: Sequence[Mapping[str, Any]], mine: int, mode: object) -> list[int]:
    """The rows of the cars one place up and one place down in the race."""
    place = race_position(rows[mine], mode)
    return [
        mine + step
        for step in (-1, 1)
        if place is not None
        and 0 <= mine + step < len(rows)
        and race_position(rows[mine + step], mode) == place + step
    ]


def _seconds(top: float, foot: float) -> list[int]:
    """Two or three whole seconds between two times in ms."""
    span = foot - top
    step = next((s for s in (1, 2, 5, 10, 30) if span <= 3000.0 * s), 60)
    first = math.ceil(top / 1000.0 / step)
    return [n * step for n in range(first, math.floor(foot / 1000.0 / step) + 1)]


def _taken(lines: Sequence[Line], left: float, top: float) -> bool:
    """Does a line run through a figure that has its corner there?"""
    width, height = _FIGURE
    for line in lines:
        for (x0, y0), (x1, y1) in pairwise(line if len(line) > 1 else line * 2):
            start, stop = max(x0, left), min(x1, left + width)
            if start > stop:
                continue
            slope = (y1 - y0) / (x1 - x0) if x1 > x0 else 0.0
            ends = y0 + slope * (start - x0), y0 + slope * (stop - x0)
            if min(ends) < top + height and max(ends) > top:
                return True
    return False


def figure_side(down: float, lines: Sequence[Line]) -> tuple[bool, bool]:
    """Where the figure of a line across the picture can be read: (far, under).

    Over its line, or under it at the top of the picture where there is no
    room over it; at the left end, or at the right one when a line of the
    picture runs through the left one and not through the right one.
    """
    width, height = _FIGURE
    under = down < height
    top = down if under else down - height
    far = _taken(lines, 0.0, top) and not _taken(lines, 1.0 - width, top)
    return far, under


def _second(down: float, seconds: int, lines: Sequence[Line]) -> Second:
    """The line of a whole second, with its figure where it can be read."""
    return Second(down, seconds, *figure_side(down, lines))


def lap_pace(rows: Sequence[Mapping[str, Any]], mode: object) -> PaceView:
    """The picture from the *rows* of the standings of a session of *mode*."""
    mine = next((i for i, row in enumerate(rows) if row.get("view")), None)
    if mine is None:
        return PaceView()
    known = {i: _laps(rows[i]) for i in (mine, *_raced(rows, mine, mode))}
    own = known[mine]
    trend = lap_trend([(number, ms / 1000.0) for number, ms in own])
    # Adding zero takes the sign away from a trend of nothing.
    trend_s = None if trend is None else round(trend, 1) + 0.0

    # The car in front ends its lap before this one. A car that is laps ahead
    # is compared by the same laps, not by those this one has not done yet.
    to = max((laps[-1][0] for laps in known.values() if laps), default=0)
    if own:
        to = min(to, own[-1][0] + 1)
    seen = {
        i: shown
        for i, laps in known.items()
        if (shown := [lap for lap in laps if to - PACE_LAPS < lap[0] <= to])
    }
    if not seen:
        return PaceView(trend_s=trend_s, known=len(own))

    first = min(laps[0][0] for laps in seen.values())
    across = max(LEAST_LAPS - 1, to - first)
    times = [ms for laps in seen.values() for _number, ms in laps]
    best = min(times)
    worst = max(ms for ms in times if ms <= best * CLEAN_THRESHOLD)
    middle, reach = (best + worst) / 2.0, max(LEAST_MS / 2.0, 0.56 * (worst - best))

    def at(number: float) -> float:
        return round((number - first) / across, 3)

    def down(ms: float) -> float:
        # A lap that was spoilt stays at the foot, not to flatten the others.
        return round(min(1.0, (ms - middle + reach) / (2.0 * reach)), 3)

    cars: list[PaceCar] = []
    for i, laps in seen.items():
        lines: list[list[Point]] = []
        for n, (number, ms) in enumerate(laps):
            # A lap through the pits is missing: the line begins again after it.
            if not n or laps[n - 1][0] != number - 1:
                lines.append([])
            lines[-1].append((at(number), down(ms)))
        place = race_position(rows[i], mode)
        cars.append(PaceCar(i, place, i == mine, laps[-1][1], tuple(map(tuple, lines))))

    ends = [first] if first == to else [first, to]
    marks = [(at(number), str(number)) for number in ends]
    shown = seen.get(mine, [])
    for (before, _ms), (after, _also) in pairwise(shown):
        if after != before + 1:
            marks.append((at((before + after) / 2.0), PIT_MARK))
    fastest = min(shown, key=lambda lap: lap[1], default=None)
    drawn = [line for car in cars for line in car.lines]
    return PaceView(
        cars=tuple(sorted(cars, key=lambda car: car.last_ms)),
        best=None if fastest is None else (at(fastest[0]), down(fastest[1])),
        seconds=tuple(
            _second(down(s * 1000.0), s, drawn) for s in _seconds(middle - reach, middle + reach)
        ),
        laps=tuple(marks),
        trend_s=trend_s,
        known=len(own),
    )


__all__ = [
    "LEAST_LAPS",
    "LEAST_MS",
    "PIT_MARK",
    "Line",
    "PaceCar",
    "PaceView",
    "Point",
    "Second",
    "figure_side",
    "lap_pace",
]
