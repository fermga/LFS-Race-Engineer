"""How a needle, a dot or a lamp goes from one reading to the next."""

from __future__ import annotations

import math

#: The longest way to a new reading, seconds: a little more than the time
#: between two snapshots, so that it does not stop between them. What only the
#: snapshot tells always takes this long, because they are not quite even.
MOST_S = 0.13


class Glide:
    """A value on its way to the newest reading.

    The way takes as long as the readings are apart, ten a second or a hundred,
    so that the value moves evenly. It never takes less than *least_s*: that is
    the damping of the instrument.
    """

    def __init__(self, least_s: float = 0.04) -> None:
        self._least_s = least_s
        self._from = self._to = 0.0
        self._since = self._asked = -math.inf
        self._takes = least_s

    def to(self, reading: float, now: float) -> float:
        """Where the value is *now*, on its way to *reading*.

        It has to be asked for every picture. After a silence nobody saw where
        it was, and it is at the reading.
        """
        if now - self._asked > 0.5:
            self._from = self._to = reading
            self._since = -math.inf
        elif reading != self._to:
            self._from = self._place(now)
            self._to = reading
            self._takes = max(self._least_s, min(MOST_S, 1.2 * (now - self._since)))
            self._since = now
        self._asked = now
        return self._place(now)

    def _place(self, now: float) -> float:
        done = (now - self._since) / self._takes
        return self._to if done >= 1.0 else self._from + (self._to - self._from) * max(0.0, done)


__all__ = ["MOST_S", "Glide"]
