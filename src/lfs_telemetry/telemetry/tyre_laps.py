"""What each tyre did over the last whole laps, for the pictures of their trend.

The capture reads the four wheels a hundred times a second. Lap after lap
it keeps two things of each tyre here:

* the grip it kept in hand, on average: the share of its contact patch
  that still gripped (:func:`.tyre_state.grip_in_hand`, what the grip panel
  of the overlay fills each tyre with), over the samples in which the
  wheel was on the ground;
* how warm the air inside it ran in each sector of the lap.

Only whole laps count: from the line to the line, without a visit to the
pits or a jump, which the capture tells when it closes the lap. A lap is
kept once LFS has given its number, which is the
one the pace is drawn with, so that the pictures of the pace and of the
tyres stand on the same laps (:mod:`.tyre_trend`).

No Qt, and nothing of LFS: the capture says what it sees.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from typing import Any

from .constants import WHEEL_ORDER_CANON
from .lap_averages import PACE_LAPS

__all__ = ["TREND_LAPS", "TyreLaps", "WheelSample"]

#: Whole laps that are kept: those of the picture of the pace.
TREND_LAPS = PACE_LAPS

#: A wheel at one instant: its corner, the share of its patch that grips
#: (``None`` in the air or without a reading) and the air inside it, °C.
WheelSample = tuple[str, float | None, float]


class _Running:
    """A lap that is being driven: what its samples add up to."""

    __slots__ = ("grip", "sectors", "seen")

    def __init__(self) -> None:
        self.grip = dict.fromkeys(WHEEL_ORDER_CANON, 0.0)
        self.seen = dict.fromkeys(WHEEL_ORDER_CANON, 0)
        #: For each sector, how many samples and the air of each tyre added up.
        self.sectors: list[tuple[list[int], dict[str, float]]] = []

    def take(self, sector: int, wheels: Sequence[WheelSample]) -> None:
        while len(self.sectors) <= sector:
            self.sectors.append(([0], dict.fromkeys(WHEEL_ORDER_CANON, 0.0)))
        count, air = self.sectors[sector]
        count[0] += 1
        for corner, grip, air_c in wheels:
            air[corner] += air_c
            if grip is not None:
                self.grip[corner] += grip
                self.seen[corner] += 1

    def figures(self) -> dict[str, Any] | None:
        """The lap in figures, or ``None`` if a sector or a tyre has no reading."""
        if not self.sectors or any(not count[0] for count, _air in self.sectors):
            return None
        if any(not self.seen[corner] for corner in WHEEL_ORDER_CANON):
            return None
        return {
            "grip_pct": {
                corner: round(100.0 * self.grip[corner] / self.seen[corner], 1)
                for corner in WHEEL_ORDER_CANON
            },
            "sectors_c": [
                {corner: round(air[corner] / count[0], 1) for corner in WHEEL_ORDER_CANON}
                for count, air in self.sectors
            ],
        }


class TyreLaps:
    """The laps that are being driven and the figures of the last whole ones.

    The capture calls :meth:`begin` when a lap starts at the line,
    :meth:`take` with every sample of it, :meth:`close` when it ends and
    :meth:`seal` when LFS has said which lap it was. Two laps can be open
    at once: the sample that crosses the line begins the next one just
    before the lap it ends is closed.
    """

    def __init__(self) -> None:
        self._running: dict[int, _Running] = {}
        self._ended: dict[int, dict[str, Any]] = {}
        self._laps: deque[dict[str, Any]] = deque(maxlen=TREND_LAPS)

    def begin(self, index: int) -> None:
        """The lap *index* of the capture starts at the line."""
        self._running[index] = _Running()

    def take(self, index: int, sector: int, wheels: Sequence[WheelSample]) -> None:
        """A sample of the lap *index*, in its *sector* (from 0)."""
        lap = self._running.get(index)
        if lap is not None and sector >= 0:
            lap.take(sector, wheels)

    def close(self, index: int, *, whole: bool) -> None:
        """The lap *index* ended. Only a *whole* one waits for its number."""
        lap = self._running.pop(index, None)
        figures = lap.figures() if lap is not None and whole else None
        if figures is not None:
            self._ended[index] = figures

    def seal(self, index: int, number: int | None) -> None:
        """LFS counted the lap *index* as its lap *number* (``None``: it did not count it)."""
        figures = self._ended.pop(index, None)
        if figures is None or number is None or number <= 0:
            return
        if self._laps and number <= self._laps[-1]["lap"]:
            # The count went back: what was kept is of another run.
            self._laps.clear()
        self._laps.append({"lap": number, **figures})

    def reset(self) -> None:
        """Another driver, another car or another session: nothing is kept."""
        self._running.clear()
        self._ended.clear()
        self._laps.clear()

    def summary(self) -> dict[str, Any] | None:
        """The whole laps that are kept, the newest last; ``None`` without any."""
        return {"laps": [dict(lap) for lap in self._laps]} if self._laps else None
