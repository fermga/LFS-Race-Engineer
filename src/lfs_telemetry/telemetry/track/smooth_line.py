"""The smoothest line a car can take round a circuit without leaving the road.

The maps draw it as the theoretical line. It is the line of **minimum
curvature**: of all the lines that keep the car on the road, the one whose
curvature, squared and added up over the lap, is the least. It crosses the
road from the outside to the inside of a corner and back by itself, because
that is what makes a corner wider.

It knows the two edges of the road and nothing else: no car, no driver, no
grip, no slope. A real line gives up some width for a better exit.

How it is found
---------------
The road between two nodes is the four-sided piece the maps draw, so extra
cross-sections come from the ones of its two nodes and a point on any of them
is on the drawn road. The only unknown of a cross-section is how far across
it the line goes, from 0 on the left edge to 1 on the right one.

The curvature is not a linear function of those fractions, but close to one
attempt it nearly is. Each round therefore solves a least-squares problem with
a lower and an upper limit per cross-section, and a few rounds settle it. The
curvature at a point depends on that point and its two neighbours, so the
matrix of every round has five diagonals and the solution takes milliseconds.

``scipy.optimize`` could solve each round too, but the installer leaves it
out: it is large and nothing else needs it.
"""

from __future__ import annotations

import numpy as np
from scipy.linalg import solveh_banded

#: Half the width of a car and a little more: the wheels stay on the road.
EDGE_MARGIN_M = 1.0
#: Between two points of the line, at most. A hairpin still looks round.
STEP_M = 3.0

_ROUNDS = 12
#: The line is settled when a round takes away less than this of its curvature.
#: What moves after that is a few centimetres on the straights.
_SETTLED = 1e-3
#: Points handed over: one each time the line has turned this much...
_TURN_RAD = np.radians(2.0)
#: ...or covered this distance on a straight.
_STRAIGHT_M = 20.0


def smoothest_line(
    left: np.ndarray,
    right: np.ndarray,
    *,
    closed: bool,
    edge_margin_m: float = EDGE_MARGIN_M,
    step_m: float = STEP_M,
) -> np.ndarray:
    """Points ``(M, 2)`` of the line of minimum curvature between two edges.

    ``left`` and ``right`` hold one point ``(x, y)`` per node, in the order
    of travel. A closed circuit joins its last node to the first one, and the
    line does so too without a seam: the first point is not repeated at the
    end. Where the road is narrower than two margins the line runs along its
    middle. Corners get points close together and straights a few.
    """
    left, right = _sections(np.asarray(left, float), np.asarray(right, float), closed, step_m)
    across = right - left
    width = np.hypot(across[:, 0], across[:, 1])
    low = np.minimum(edge_margin_m / np.maximum(width, 1e-9), 0.499)
    high = 1.0 - low
    share = np.full(len(left), 0.5)
    line = left + share[:, None] * across
    system = _Pentadiagonal(len(left), closed)
    least = np.inf
    for _ in range(_ROUNDS):
        attempt = left + share[:, None] * across
        bend, slopes = _curvature(attempt, across, closed)
        total = float(bend @ bend)
        if total < least:
            line = attempt
        if total > (1 - _SETTLED) * least:
            break
        least = total
        system.set_squares(slopes)
        # Least squares of ``bend + slopes · (new - share)``, inside the limits.
        pull = system.transposed(slopes, bend) - system.times(share)
        share = system.minimise(pull, low, high)
    return _thinned(line, closed)


def _sections(
    left: np.ndarray, right: np.ndarray, closed: bool, step_m: float
) -> tuple[np.ndarray, np.ndarray]:
    """Cross-sections no more than ``step_m`` apart, on the road as it is drawn."""
    middle = 0.5 * (left + right)
    following = np.roll(middle, -1, axis=0)
    gap = np.hypot(*(following - middle).T)
    pieces = np.maximum(1, np.ceil(gap / step_m)).astype(int)
    if not closed:
        pieces[-1] = 1  # the last node only closes the last piece
    node = np.repeat(np.arange(len(left)), pieces)
    part = np.concatenate([np.arange(count) / count for count in pieces])[:, None]
    return (
        left[node] * (1 - part) + np.roll(left, -1, axis=0)[node] * part,
        right[node] * (1 - part) + np.roll(right, -1, axis=0)[node] * part,
    )


def _thinned(line: np.ndarray, closed: bool) -> np.ndarray:
    """Leave out the points a drawing does not need, never one of a tight corner."""
    ahead = np.roll(line, -1, axis=0) - line
    back = np.roll(ahead, 1, axis=0)
    turn = np.abs(np.arctan2(_cross(back, ahead), np.sum(back * ahead, axis=1)))
    length = np.hypot(back[:, 0], back[:, 1])
    if not closed:
        turn[[0, -1]] = length[0] = 0.0  # nothing comes before or after an open road
    done = np.floor(np.cumsum(turn / _TURN_RAD + length / _STRAIGHT_M))
    keep = np.diff(done, prepend=-1.0) > 0
    keep[0] = True
    keep[-1] |= not closed
    return line[keep]


def _cross(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


def _curvature(
    line: np.ndarray, across: np.ndarray, closed: bool
) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Curvature at each point and what a step across the road changes in it.

    The three slopes are those of the point before, of the point itself and
    of the point after. A point turns by an angle over the length it stands
    for; the curvature comes times the root of that length, so that squares
    add up to an integral over the lap. The length matters as much as the
    angle: it is what makes the outside of a long corner the wider way.
    """
    ahead = np.roll(line, -1, axis=0) - line
    # A step of no length would turn a point of the inner edge into a wall.
    length = np.maximum(np.hypot(ahead[:, 0], ahead[:, 1]), 0.2)
    ahead = ahead / length[:, None]
    back, before = np.roll(ahead, 1, axis=0), np.roll(length, 1)
    turn = np.arctan2(_cross(back, ahead), np.sum(back * ahead, axis=1))
    mean = 0.5 * (before + length)
    weight = 1.0 / np.sqrt(mean)
    if not closed:
        weight[[0, -1]] = 0.0  # an open road has no curvature at its ends
    shorter = 0.25 * turn / mean
    last, following = np.roll(across, 1, axis=0), np.roll(across, -1, axis=0)
    return weight * turn, (
        weight * (_cross(back, last) / before + shorter * np.sum(back * last, axis=1)),
        weight
        * (
            shorter * np.sum((ahead - back) * across, axis=1)
            - _cross(back, across) / before
            - _cross(ahead, across) / length
        ),
        weight * (_cross(ahead, following) / length - shorter * np.sum(ahead * following, axis=1)),
    )


class _Pentadiagonal:
    """A symmetric matrix that joins each point to the next two, round a lap if closed.

    A closed circuit also joins its last points to the first ones, which would
    fill the far corners of the matrix. Taking the points alternately from
    both ends of the lap (first, last, second, last but one...) brings every
    pair of neighbours within four places of each other, so one banded solver
    serves for both kinds of road.
    """

    def __init__(self, n: int, closed: bool) -> None:
        self._n = n
        index = np.arange(n)
        self._place = np.where(index < (n + 1) // 2, 2 * index, 2 * (n - index) - 1)
        if not closed:
            self._place = index
        self._bands = 4 if closed else 2
        self._diagonal = np.zeros(n)
        self._next = np.zeros(n)
        self._second = np.zeros(n)
        self._banded = np.zeros((self._bands + 1, n))

    def set_squares(self, slopes: tuple[np.ndarray, np.ndarray, np.ndarray]) -> None:
        """Fill the matrix with ``slopesᵀ · slopes``."""
        before, here, after = slopes
        # The small constant keeps the middle of the road where nothing bends.
        self._diagonal = np.roll(before**2, -1) + here**2 + np.roll(after**2, 1) + 1e-6
        self._next = np.roll(before * here, -1) + here * after
        self._second = np.roll(before * after, -1)
        self._banded[:] = 0.0
        for offset, values in ((1, self._next), (2, self._second)):
            one = self._place
            other = np.roll(self._place, -offset)
            if self._bands == 2:  # an open road does not join its ends
                one, other, values = one[:-offset], other[:-offset], values[:-offset]
            row = self._bands - np.abs(one - other)
            np.add.at(self._banded, (row, np.maximum(one, other)), values)

    def transposed(
        self, slopes: tuple[np.ndarray, np.ndarray, np.ndarray], values: np.ndarray
    ) -> np.ndarray:
        """``slopesᵀ · values``."""
        before, here, after = slopes
        return np.roll(before * values, -1) + here * values + np.roll(after * values, 1)

    def times(self, x: np.ndarray) -> np.ndarray:
        return (
            self._diagonal * x
            + self._next * np.roll(x, -1)
            + np.roll(self._next * x, 1)
            + self._second * np.roll(x, -2)
            + np.roll(self._second * x, 2)
        )

    def _solve(self, extra: np.ndarray, right: np.ndarray) -> np.ndarray:
        """Solve with ``extra`` added to the diagonal."""
        self._banded[-1, self._place] = self._diagonal + extra
        ordered = np.empty(self._n)
        ordered[self._place] = right
        return solveh_banded(self._banded, ordered, check_finite=False)[self._place]

    def minimise(self, pull: np.ndarray, low: np.ndarray, high: np.ndarray) -> np.ndarray:
        """The ``x`` of least ``½ xᵀ·M·x + pullᵀ·x`` with ``low <= x <= high``.

        A primal-dual interior-point method: every limit pushes back with a
        force that fades from round to round until only the limits the line
        leans on are left pushing.
        """
        x = 0.5 * (low + high)
        force = max(1e-9, float(np.mean(np.abs(self.times(x) + pull))))
        push_low = np.full(self._n, force)
        push_high = np.full(self._n, force)
        for _ in range(60):
            room_low, room_high = x - low, high - x
            slope = self.times(x) + pull
            gap = float(np.mean(room_low * push_low + room_high * push_high)) / 2
            if gap < 1e-7 * force and np.max(np.abs(slope - push_low + push_high)) < 1e-5 * force:
                break
            target = 0.1 * gap
            step = self._solve(
                push_low / room_low + push_high / room_high,
                target / room_low - target / room_high - slope,
            )
            step_low = (target - push_low * step) / room_low - push_low
            step_high = (target + push_high * step) / room_high - push_high
            reach = min(_reach(room_low, step), _reach(room_high, -step))
            x = x + reach * step
            reach = min(_reach(push_low, step_low), _reach(push_high, step_high))
            push_low = push_low + reach * step_low
            push_high = push_high + reach * step_high
        return x


def _reach(value: np.ndarray, step: np.ndarray) -> float:
    """How much of ``step`` keeps every ``value`` above zero, at most all of it."""
    falling = step < 0
    if not falling.any():
        return 1.0
    return min(1.0, 0.995 * float(np.min(-value[falling] / step[falling])))


__all__ = ["EDGE_MARGIN_M", "STEP_M", "smoothest_line"]
