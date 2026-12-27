"""How the tyres go lap after lap: the grip they keep in hand and the air inside them.

Two pictures in the format of the pace (:mod:`.lap_pace`): a box of 1 by 1
from its top-left corner, with a lap farther to the right the later it was.
The overlay and the engineer's page draw them, each in its own way, and what
is in them and where it goes is worked out here, so that both people see the
same.

* :func:`grip_trend`: the grip each tyre kept in hand over each of the last
  whole laps, and the mean of the four, which is the line to look at. A lap
  is higher the more grip was left. It falls as the tyres give less for the
  same driving, and also when the driver asks more of them: read it beside
  the pace.
* :func:`air_trend`: the air inside each tyre in each sector of those laps,
  higher the warmer.

The laps and their figures come from the capture (:mod:`.tyre_laps`), in
the field ``tyre_trend`` of the live snapshot.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from itertools import pairwise
from typing import Any, NamedTuple

from .constants import WHEEL_ORDER_CANON
from .lap_averages import TREND_LAPS as SLOPE_LAPS
from .lap_averages import TREND_LEAST
from .lap_pace import LEAST_LAPS, PIT_MARK, Line, Point, figure_side
from .tyre_laps import TREND_LAPS

__all__ = [
    "LEAST_C",
    "LEAST_PCT",
    "MEAN",
    "MEAN_COLOUR",
    "TREND_COLOURS",
    "Mark",
    "TrendView",
    "TyreLine",
    "air_trend",
    "grip_trend",
]

#: From the top to the foot there are at least these many points of grip,
#: and these many degrees. With less, laps that are as good as equal would
#: look like mountains.
LEAST_PCT = 10.0
LEAST_C = 10.0
#: The name of the line of the mean of the four tyres.
MEAN = ""

#: The mean is the line to look at: a yellow that no tyre has.
MEAN_COLOUR = "#ffdc3c"

#: The colour of each line: of the mean, and of each tyre by its corner. A tyre
#: has the hue of its wheel in the charts of Studio
#: (:data:`.constants.WHEEL_DARK_COLORS`) with four fifths of its lightness and
#: all the colour that fits, so that the four stay behind the mean and still
#: read apart from each other. Mixing them with the dark ground took colour
#: away too, and the orange and the red came too close.
#: ``tools/palettes/tyre_trend.json`` measures them: the mean from every tyre,
#: also for those who confuse red and green. (The orange and the green of two
#: tyres read alike to them, as in Studio: the tyres are named beside the
#: picture.)
TREND_COLOURS: dict[str, str] = {
    MEAN: MEAN_COLOUR,
    "FL": "#1b77cf",
    "FR": "#c57100",
    "RL": "#4ba516",
    "RR": "#cd2a44",
}


class Mark(NamedTuple):
    """A line across the picture, to tell how much a difference is."""

    down: float
    value: int
    #: Its figure goes at the right end, for a line runs through the left one.
    far: bool
    #: And under the line, for there is no room over it.
    under: bool


class TyreLine(NamedTuple):
    """A tyre in the picture, or the mean of the four."""

    #: Its corner (FL, FR, RL, RR), or :data:`MEAN`.
    wheel: str
    #: Its last figure in the picture.
    last: float
    #: Its laps, in as many lines as stops there were, and one more.
    lines: tuple[Line, ...]


class TrendView(NamedTuple):
    """A picture; without any tyre until there is a whole lap to show."""

    #: The mean first, where the picture has one, and then the tyres from
    #: the front left to the rear right.
    tyres: tuple[TyreLine, ...] = ()
    marks: tuple[Mark, ...] = ()
    #: What is written at the foot: the first and last laps, and the stops.
    laps: tuple[tuple[float, str], ...] = ()
    #: What the mean of the four changes from a lap to the next, to the
    #: tenth it is shown with. ``None`` without enough laps of one run.
    trend: float | None = None
    #: How many laps are known.
    known: int = 0


def _figures(values: object) -> dict[str, float] | None:
    """The four tyres of a mapping as numbers, or ``None`` if one is missing."""
    if not isinstance(values, Mapping):
        return None
    out = {}
    for corner in WHEEL_ORDER_CANON:
        value = values.get(corner)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if not math.isfinite(value):
            return None
        out[corner] = float(value)
    return out


#: A lap of the snapshot: its number, the grip of each tyre and its air by sector.
_Lap = tuple[int, dict[str, float], list[dict[str, float]]]


def _known(snap: Mapping[str, Any]) -> list[_Lap]:
    """The laps of the snapshot that the pictures hold, the oldest first."""
    trend = snap.get("tyre_trend")
    raw = trend.get("laps") if isinstance(trend, Mapping) else None
    laps: list[_Lap] = []
    for lap in raw if isinstance(raw, list) else ():
        if not isinstance(lap, Mapping):
            continue
        number, grip = lap.get("lap"), _figures(lap.get("grip_pct"))
        sectors = lap.get("sectors_c")
        air = [_figures(sector) for sector in sectors] if isinstance(sectors, list) else []
        if type(number) is not int or number <= 0 or grip is None or not air:
            continue
        if any(sector is None for sector in air):
            continue
        if laps and number <= laps[-1][0]:
            laps.clear()  # the count went back: another run
        laps.append((number, grip, [sector for sector in air if sector is not None]))
    return [lap for lap in laps if lap[0] > laps[-1][0] - TREND_LAPS]


def _whole(top: float, foot: float) -> list[int]:
    """Two or three round figures between the two ends of a scale."""
    span = top - foot
    step = next((s for s in (1, 2, 5, 10, 20) if span <= 3.0 * s), 50)
    first = math.ceil(foot / step)
    return [n * step for n in range(first, math.floor(top / step) + 1)]


def _slope(points: Sequence[tuple[float, float]]) -> float | None:
    """What the figure changes from a lap to the next, by the last laps of a run."""
    run: list[tuple[float, float]] = []
    for number, value in points:
        if run and number != run[-1][0] + 1:
            run.clear()
        run.append((number, value))
    last = run[-SLOPE_LAPS:]
    if len(last) < TREND_LEAST:
        return None
    middle = sum(number for number, _value in last) / len(last)
    level = sum(value for _number, value in last) / len(last)
    spread = sum((number - middle) ** 2 for number, _value in last)
    slope = sum((number - middle) * (value - level) for number, value in last) / spread
    # Adding zero takes the sign away from a trend of nothing.
    return round(slope, 1) + 0.0


def _picture(
    series: Sequence[tuple[str, Sequence[tuple[float, float]]]],
    numbers: Sequence[int],
    least: float,
    trend: float | None,
) -> TrendView:
    """Lay *series* out: each a name and its (lap, figure) points, in order.

    The lap of a point can be a fraction: the end of a sector of that lap.
    *numbers* are the laps that are known, which the foot is written with.
    The picture begins at the first point and ends at the last lap.
    """
    if not numbers:
        return TrendView()
    first, to = numbers[0], numbers[-1]
    start = series[0][1][0][0]
    across = max(LEAST_LAPS - 1, to - start)
    values = [value for _name, points in series for _lap, value in points]
    top, foot = max(values), min(values)
    middle, reach = (top + foot) / 2.0, max(least / 2.0, 0.56 * (top - foot))

    def at(lap: float) -> float:
        return round((lap - start) / across, 3)

    def down(value: float) -> float:
        return round((middle + reach - value) / (2.0 * reach), 3)

    missing = {after for before, after in pairwise(numbers) if after != before + 1}
    tyres = []
    for name, points in series:
        lines: list[list[Point]] = []
        whole = None
        for lap, value in points:
            number = math.ceil(lap)
            # A lap through the pits is missing: the line begins again after it.
            if whole is None or (number != whole and number in missing):
                lines.append([])
            whole = number
            lines[-1].append((at(lap), down(value)))
        tyres.append(TyreLine(name, points[-1][1], tuple(map(tuple, lines))))

    ends = [first] if first == to else [first, to]
    marks = [(at(number), str(number)) for number in ends]
    for before, after in pairwise(numbers):
        if after != before + 1:
            marks.append((at((before + after) / 2.0), PIT_MARK))
    drawn = [line for tyre in tyres for line in tyre.lines]
    return TrendView(
        tyres=tuple(tyres),
        marks=tuple(
            Mark(down(value), value, *figure_side(down(value), drawn))
            for value in _whole(middle + reach, middle - reach)
        ),
        laps=tuple(marks),
        trend=trend,
        known=len(numbers),
    )


def grip_trend(snap: Mapping[str, Any]) -> TrendView:
    """The grip each tyre kept in hand over the last whole laps, with the mean of the four.

    In per cent of its contact patch. A lap is at its own number, as in the
    picture of the pace.
    """
    laps = _known(snap)
    mean = [(float(number), sum(grip.values()) / len(grip)) for number, grip, _air in laps]
    series = [(MEAN, [(number, round(value, 1)) for number, value in mean])]
    series += [
        (corner, [(float(number), grip[corner]) for number, grip, _air in laps])
        for corner in WHEEL_ORDER_CANON
    ]
    return _picture(series, [number for number, _grip, _air in laps], LEAST_PCT, _slope(mean))


def air_trend(snap: Mapping[str, Any]) -> TrendView:
    """The air inside each tyre in each sector of the last whole laps, in degrees.

    Each sector is where it ends: the last one of a lap at the number of the
    lap, the others before it. The laps that were timed in another number of
    sectors than the newest one are left out.
    """
    laps = _known(snap)
    count = len(laps[-1][2]) if laps else 0
    laps = [lap for lap in laps if len(lap[2]) == count]
    series = [
        (
            corner,
            [
                (number - 1 + (sector + 1) / count, air[sector][corner])
                for number, _grip, air in laps
                for sector in range(count)
            ],
        )
        for corner in WHEEL_ORDER_CANON
    ]
    return _picture(series, [number for number, _grip, _air in laps], LEAST_C, None)
