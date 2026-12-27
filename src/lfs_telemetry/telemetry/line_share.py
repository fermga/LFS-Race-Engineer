"""Where a car is from the theoretical line, and how much of a lap it drives on it.

Shared by the overlay and the engineer's view, so that both show the same
figure. It is worked out from the live snapshot. The car is on the line while
the line passes under a car of the usual width: LFS does not say how wide each
one is.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, NamedTuple

import numpy as np

from .radar import CAR_WIDTH_M
from .track.loader import cached_theoretical_line

#: The stretch of the line searched first, in metres to each side of the last
#: place: a hairpin has another one a few metres away, and a bridge under it.
NEARBY_M = 150.0
#: Farther than this from that stretch the car has been moved somewhere else.
LOST_M = 25.0

#: Nearer than this to the middle of the car, the line is under it.
UNDER_M = CAR_WIDTH_M / 2.0
#: Between two readings the distance to the line is taken metre by metre.
#: Less than this along the line waits for the next one, and more is a hole.
MIN_MOVE_M = 0.5
MAX_MOVE_M = 60.0
#: A lap has a figure from here on.
FIRST_FIGURE_M = 100.0
#: A finished lap keeps its figure when at least this part of it was seen.
WHOLE_LAP = 0.9


class LineSpot(NamedTuple):
    """The point of the line nearest to a car."""

    along_m: float  # from the finish line
    offset_m: float  # from the line to the car: positive when the car is to the right
    x: float
    y: float


class LineFollower:
    """The nearest point of a closed line, followed from one reading to the next."""

    def __init__(self, xy: np.ndarray) -> None:
        points = np.asarray(xy, dtype=float)
        step = np.diff(points, axis=0)
        length = np.hypot(step[:, 0], step[:, 1])
        used = length > 1e-9  # a repeated point starts nothing
        self._x, self._y = points[:-1][used].T
        self._length = length[used]
        self._ux, self._uy = (step[used] / self._length[:, None]).T
        self._from = np.cumsum(self._length) - self._length
        self.length_m = float(self._length.sum())
        self._last: float | None = None

    def forget(self) -> None:
        """The next reading can be anywhere: look at the whole line for it."""
        self._last = None

    def stretch(self, along_m: float, back_m: float, ahead_m: float) -> np.ndarray:
        """Which points go from *back_m* before a place to *ahead_m* after it, in order."""
        count, half = self._from.size, self.length_m / 2.0
        ends = along_m - min(back_m, half), along_m + min(ahead_m, half)
        turns, rest = np.divmod(ends, self.length_m)
        first, last = (
            np.searchsorted(self._from, rest, side="right") - 1 + turns.astype(int) * count
        )
        return np.arange(first, min(last + 2, first + count + 1)) % count

    def locate(self, x: float, y: float) -> LineSpot:
        spot = None
        if self._last is not None:
            spot = self._nearest(x, y, self.stretch(self._last, NEARBY_M, NEARBY_M))
        if spot is None or abs(spot.offset_m) > LOST_M:
            spot = self._nearest(x, y, slice(None))
        self._last = spot.along_m
        return spot

    def _nearest(self, x: float, y: float, among: np.ndarray | slice) -> LineSpot:
        x0, y0, ux, uy = self._x[among], self._y[among], self._ux[among], self._uy[among]
        dx, dy = x - x0, y - y0
        done = np.clip(dx * ux + dy * uy, 0.0, self._length[among])
        gap = (dx - done * ux) ** 2 + (dy - done * uy) ** 2
        best = int(np.argmin(gap))
        # Across the line to its right: (uy, -ux).
        side = float(dx[best] * uy[best] - dy[best] * ux[best])
        return LineSpot(
            float(self._from[among][best] + done[best]) % self.length_m,
            math.copysign(math.sqrt(float(gap[best])), side),
            float(x0[best] + done[best] * ux[best]),
            float(y0[best] + done[best] * uy[best]),
        )


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


class LineShare:
    """The part of this lap and of the last one driven with the line under the car."""

    def __init__(self) -> None:
        self._snap: Mapping[str, Any] | None = None
        self._owner: tuple[object, ...] | None = None
        self._follower: LineFollower | None = None
        self._spot: LineSpot | None = None
        self._lap: int | None = None
        # Metres of this lap: on the line and in all.
        self._on_m = self._driven_m = 0.0
        self._last: int | None = None

    def update(self, snap: Mapping[str, Any]) -> None:
        """Take a snapshot in, once however many views bring it."""
        if snap is self._snap:
            return
        self._snap = snap
        standings = snap.get("standings")
        rows = standings if isinstance(standings, list) else ()
        own = next((row for row in rows if isinstance(row, Mapping) and row.get("view")), None)
        lap = own.get("lap") if own is not None else None
        if (
            own is None
            or not isinstance(lap, int)
            or snap.get("capture_ended")
            or snap.get("insim_connected") is False
        ):
            self._lose_sight()
            return
        track = snap.get("track")
        owner = snap.get("session_generation"), track, own.get("plid"), own.get("name")
        if owner != self._owner:
            line = cached_theoretical_line(track) if isinstance(track, str) else None
            self._owner = owner
            self._follower = LineFollower(line) if line is not None else None
            self._lap = None
        if lap != self._lap:
            self._turn_over(lap)
        # OutSim is finer than InSim, which gives every other car.
        pose = snap.get("view_pose")
        place = pose if isinstance(pose, Mapping) else own
        x, y = _number(place.get("x")), _number(place.get("y"))
        if self._follower is None or own.get("in_pit") or x is None or y is None:
            self._lose_sight()
            return
        self._advance(self._follower.locate(x, y), self._follower.length_m)

    def _lose_sight(self) -> None:
        """The next reading begins a stretch of its own."""
        self._spot = None
        if self._follower is not None:
            self._follower.forget()

    def _turn_over(self, lap: int) -> None:
        """Another lap. Anything but the next one starts afresh."""
        following = self._lap is not None and lap == self._lap + 1
        whole = self._follower is not None and (
            self._driven_m >= WHOLE_LAP * self._follower.length_m
        )
        self._last = self._percent() if following and whole else None
        self._on_m = self._driven_m = 0.0
        self._lap = lap
        if not following:
            self._lose_sight()

    def _advance(self, spot: LineSpot, length_m: float) -> None:
        before = self._spot
        if before is not None:
            moved = math.remainder(spot.along_m - before.along_m, length_m)
            if 0.0 <= moved < MIN_MOVE_M:
                return  # standing, or nearly: measured with the next reading
            if 0.0 < moved <= MAX_MOVE_M:
                parts = math.ceil(moved)
                for part in range(parts):
                    share = (part + 0.5) / parts
                    offset = before.offset_m + (spot.offset_m - before.offset_m) * share
                    self._driven_m += moved / parts
                    if abs(offset) <= UNDER_M:
                        self._on_m += moved / parts
        self._spot = spot

    def shares(self) -> tuple[int | None, int | None]:
        """Per cent of this lap and of the last one with the line under the car."""
        return self._percent() if self._driven_m >= FIRST_FIGURE_M else None, self._last

    def _percent(self) -> int:
        """Rounded down: a hundred is a lap that never left the line."""
        return int(100.0 * self._on_m / self._driven_m + 1e-6)
