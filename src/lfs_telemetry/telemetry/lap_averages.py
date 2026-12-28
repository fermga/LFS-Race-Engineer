"""Which laps count, and the lap-time averages built on that.

The project has one definition of each kind of lap, used by the live
overlay (lap times from InSim) and by the stint analysis (laps loaded
from files) alike:

**stint lap**
    A lap of the stint proper: every completed lap except the first one,
    driven out of the pits or off the grid, and the *pit laps*.
    :func:`stint_lap_numbers`.

**pit lap**
    A lap in which the car was in the pit lane: the lap into the pits and
    the lap out of them. Which two laps those are depends on the side of
    the finish line the box of the car is on, since the line runs across
    the pit lane. The live data has the pit lane itself (IS_PLA); a lap
    file has the place of the stop along the lap, and
    :func:`pit_lap_numbers` tells the two laps from it.

**clean lap**
    A lap that was not thrown out (invalidated, or not a racing lap at
    all) and whose time is within :data:`CLEAN_THRESHOLD` (103 %) of the
    best such lap, the usual meaning of "race pace".
    :func:`clean_lap_numbers`.

Three averages come out of them (:func:`compute_lap_averages`):

* ``total`` — arithmetic mean of every completed lap.
* ``clean`` — arithmetic mean of the clean laps.
* ``stint`` — arithmetic mean of the stint laps.

And where the pace is going, by the last clean laps (:func:`lap_trend`).

Laps are identified by their number, starting at 1, which is also their
place in the list of lap times: a lap without a usable time keeps its
number (it is skipped, the others are not renumbered), so that pit-stop
lap numbers keep pointing at the right laps.

Everything here is pure logic (no I/O, no Qt).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence

CLEAN_THRESHOLD = 1.03
#: Whole laps of each car that are kept to show how its pace goes.
PACE_LAPS = 10
#: The trend is that of the last laps of a stint, and needs this many clean
#: ones. Lap times vary by themselves from one to the next: with fewer laps,
#: that would be most of what it says.
TREND_LAPS = 5
TREND_LEAST = 4


def _usable(value: object) -> float | None:
    """``value`` as a lap time, or ``None`` if it is not a positive number."""
    if value is None:
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number > 0.0 else None


def stint_lap_numbers(
    n_laps: int,
    *,
    out_laps: Iterable[int] = (),
    pit_laps: Iterable[int] = (),
) -> list[int]:
    """Numbers (1-based) of the laps that belong to the stint proper.

    ``out_laps`` are laps known to start from the pits or the grid;
    ``pit_laps`` the laps in which the car was in the pit lane (the lap
    into the pits and the lap out of them).
    """
    skip = {int(n) for n in out_laps} | {int(n) for n in pit_laps}
    return [n for n in range(1, int(n_laps) + 1) if n not in skip]


def pit_lap_numbers(
    stops: Mapping[int, float | None],
    session_numbers: Sequence[int | None] | None = None,
) -> set[int]:
    """The pit laps of a list of laps, from where on its lap each stop was.

    ``stops`` gives, for the place in the list (from 1) of each lap in
    which the car stopped at its box, how far along that lap the stop was:
    0 at the line, 1 at the next crossing, ``None`` if it is not known.

    A box after the finish line is reached after crossing it: the stop is
    early in its lap, and the lap before it ended in the pit lane. A box
    before the line is left by crossing it: the stop is late in its lap,
    and the lap after it starts in the pit lane. So the other pit lap of a
    stop is the one before it or the one after it. Where the place is not
    known it is taken to be the one after.

    ``session_numbers`` are the numbers the laps have in their session, in
    the order of the list. With them, the lap beside a stop in the list
    counts only if its number follows on: of laps 3, 7 and 8 ticked by
    hand, lap 7 is not the lap out of the pits of a stop in lap 3.
    """
    laps: set[int] = set()
    for place, where in stops.items():
        laps.add(int(place))
        step = -1 if where is not None and where < 0.5 else 1
        other = int(place) + step
        if session_numbers is not None:
            if not 1 <= other <= len(session_numbers):
                continue
            mine, theirs = session_numbers[int(place) - 1], session_numbers[other - 1]
            if mine is not None and theirs is not None and theirs != mine + step:
                continue
        laps.add(other)
    return laps


def clean_lap_numbers(
    lap_times: Sequence[float | None],
    *,
    excluded: Iterable[int] = (),
) -> list[int]:
    """Numbers (1-based) of the clean laps among ``lap_times``.

    ``excluded`` are the laps thrown out beforehand (invalidated by LFS,
    marked by the user, not racing laps). Of the rest, the laps within
    :data:`CLEAN_THRESHOLD` of the best one are clean. Any unit works, as
    long as it is the same for all laps.
    """
    out = {int(n) for n in excluded}
    times = {
        n: t
        for n, value in enumerate(lap_times, start=1)
        if n not in out and (t := _usable(value)) is not None
    }
    if not times:
        return []
    limit = min(times.values()) * CLEAN_THRESHOLD
    return [n for n, t in times.items() if t <= limit]


def mean_lap_time(lap_times: Sequence[float | None], numbers: Iterable[int]) -> float | None:
    """Mean time of the laps ``numbers`` (1-based) that have a usable time."""
    picked = [t for n in numbers if 1 <= n <= len(lap_times) and (t := _usable(lap_times[n - 1]))]
    return sum(picked) / len(picked) if picked else None


def lap_trend(laps: Sequence[tuple[int, float]]) -> float | None:
    """What a lap takes over the one before, by the last laps of a stint.

    ``laps`` are (number, time) in order. A number that is missing, as after
    a visit to the pits, starts another stint. The trend is the slope of the
    line that fits the last :data:`TREND_LAPS` best, without those that are
    not clean, in the unit of the times. ``None`` until there are
    :data:`TREND_LEAST` of them.
    """
    stint: list[tuple[int, float]] = []
    for number, time in laps:
        if stint and number != stint[-1][0] + 1:
            stint.clear()
        stint.append((number, time))
    last = stint[-TREND_LAPS:]
    clean = [last[n - 1] for n in clean_lap_numbers([time for _number, time in last])]
    if len(clean) < TREND_LEAST:
        return None
    middle = sum(number for number, _time in clean) / len(clean)
    level = sum(time for _number, time in clean) / len(clean)
    spread = sum((number - middle) ** 2 for number, _time in clean)
    return sum((number - middle) * (time - level) for number, time in clean) / spread


def compute_lap_averages(
    lap_times_ms: Iterable[int],
    pit_laps: Iterable[int] = (),
) -> dict[str, int | None]:
    """Return ``{"stint", "clean", "total"}`` averages in ms.

    ``lap_times_ms`` is the chronological list of completed lap times
    (lap 1 first). ``pit_laps`` are the 1-based numbers, in that list, of
    the laps in which the car was in the pit lane. Lap 1 is taken as an
    out-lap: it starts in the pits or on the grid.
    """
    times: list[float | None] = [_usable(t) for t in lap_times_ms]
    everything = range(1, len(times) + 1)
    stint = stint_lap_numbers(len(times), out_laps=(1,), pit_laps=pit_laps)
    averages = {
        "stint": mean_lap_time(times, stint),
        "clean": mean_lap_time(times, clean_lap_numbers(times)),
        "total": mean_lap_time(times, everything),
    }
    return {name: None if value is None else round(value) for name, value in averages.items()}


__all__ = [
    "CLEAN_THRESHOLD",
    "PACE_LAPS",
    "TREND_LAPS",
    "TREND_LEAST",
    "clean_lap_numbers",
    "compute_lap_averages",
    "lap_trend",
    "mean_lap_time",
    "pit_lap_numbers",
    "stint_lap_numbers",
]
