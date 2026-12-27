"""When something happened on our clock, from what another program tells of it.

What LFS sends comes a little late, now more and now less: it leaves with the
next picture that LFS draws. Its own clock is even, and so are the views that
move with it if they go by the moment something happened, and not by the
moment it was heard of.
"""

from __future__ import annotations

import math
from collections import deque


class ClockMap:
    """The time on our clock of what has a time on another one.

    The least late of the last readings says how far apart the two clocks are.
    """

    def __init__(self, *, keep: int = 100, broken_s: float = 0.25) -> None:
        """*keep* is how many readings it goes by.

        *broken_s* later than the others, a reading is not late: the other
        clock stood still (a pause of the game) or started again.
        """
        self._lags: deque[float] = deque(maxlen=keep)
        self._broken_s = broken_s

    def ours(self, theirs: float, now: float) -> float:
        """The time on our clock of *theirs*, which we were told *now*."""
        lag = now - theirs
        if self._lags and lag > min(self._lags) + self._broken_s:
            self._lags.clear()
        self._lags.append(lag)
        return theirs + min(self._lags)


class EvenTimes:
    """The same for what has no time of its own, but happens at even times.

    LFS places the cars every so many milliseconds of its clock, exactly, and
    does not say when. More than one report can come of the same moment.
    """

    #: Two seconds of them: long enough for one that was hardly late.
    KEEP = 20
    #: The latest that one can be, seconds, at 25 pictures a second.
    LATE_S = 0.04

    def __init__(self) -> None:
        self._start(0.0)

    def _start(self, every_s: float) -> None:
        self._every_s = every_s
        self._map = ClockMap(keep=self.KEEP, broken_s=self.LATE_S)
        self._count = 0
        self._at = -math.inf

    def heard(self, now: float, every_s: float) -> float:
        """When it happened, if it does every *every_s* seconds and we hear of it *now*."""
        if every_s != self._every_s:
            self._start(every_s)
        if every_s <= 0.0:
            return now
        if math.isfinite(self._at):
            # It cannot come early, so one that seems to is of the next moment.
            self._count += int((now - self._at + self.LATE_S / 2) / every_s)
        self._at = min(now, self._map.ours(self._count * every_s, now))
        return self._at


__all__ = ["ClockMap", "EvenTimes"]
