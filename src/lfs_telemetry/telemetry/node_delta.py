"""Live delta to the best lap: by the track ruler, or by path node.

Two trackers answer "how much time have I gained or lost on my best lap
at this point of the track":

* :class:`LapDeltaTracker` is the one the capture uses for the car it
  records. OutSim gives that car's position on the track ruler
  (``IndexedDistance``) with every sample, a hundred times a second, so
  the best lap is kept as (position, time) pairs and the time the best
  lap needed to reach the present position is interpolated between two
  of them. The delta is exact wherever the car is, and it is 0 all the
  way round for a lap driven exactly like the best one.
* :class:`NodeDeltaTracker` is what is left for a capture that has no
  ruler (basic OutSim, ``OutSim Opts 0``): it only knows the path *node*
  the car is in (``CompCar.node`` of IS_MCI, about one node every 8 m,
  refreshed ten times a second) and keeps one time per node. Between two
  nodes its delta grows with the clock and falls back at the next node;
  it is a coarse stand-in, not a measurement.

Pure logic (no I/O, no asyncio); easy to unit-test.
"""

from __future__ import annotations

import math
from array import array

import numpy as np


class _Trace:
    """The samples of one lap: where the car was, when, and how fast."""

    __slots__ = ("position_m", "speed_ms", "time_ms")

    def __init__(self) -> None:
        self.position_m = array("d")
        self.time_ms = array("d")
        self.speed_ms = array("d")

    def __len__(self) -> int:
        return len(self.position_m)


class LapDeltaTracker:
    """Delta to the best lap, from positions on the track ruler.

    A *lap* here is what
    :class:`~lfs_telemetry.telemetry.lap_slicer.LapTracker` calls one: the
    samples from one finish crossing on the ruler to the next, so the
    position runs from 0 to the track length without a seam in between,
    and the samples are in the order they were driven. The caller gives
    each lap a number, records its samples as they arrive and says when
    the lap is over::

        tracker.record(lap, position_m, time_ms, speed_ms)   # every sample
        delta = tracker.delta_ms(lap, position_m, time_ms)   # when needed
        tracker.end_lap(lap, lap_time_ms, complete=True)     # the lap is final

    Only laps that start at the finish line may be recorded: the delta of
    a lap is counted from its first sample.

    ``time_ms`` is the clock of the samples (LFS's own, in milliseconds).
    The best lap is the complete lap with the lowest ``lap_time_ms`` (the
    time LFS gave it; without one, the time its samples span). A lap that
    is not ``complete`` (cut short, or with a hole in it) is never a
    reference: its times would be compared with positions it did not
    cover.
    """

    def __init__(self) -> None:
        #: Time of the reference lap, as given to :meth:`end_lap`.
        self.best_lap_ms: int | None = None
        self._best_position_m: np.ndarray | None = None
        self._best_time_ms: np.ndarray | None = None
        self._best_speed_ms: np.ndarray | None = None
        self._laps: dict[int, _Trace] = {}

    @property
    def has_reference(self) -> bool:
        return self._best_position_m is not None

    def record(
        self, lap: int, position_m: float, time_ms: float, speed_ms: float | None = None
    ) -> None:
        """Note where the car is in lap ``lap`` at ``time_ms``.

        Positions must grow: a sample that is not ahead of the one before
        (the car stands still, spins or reverses) is left out, so the lap
        holds the first time the car reached each point.
        """
        trace = self._laps.get(lap)
        if trace is None:
            trace = self._laps[lap] = _Trace()
        elif position_m <= trace.position_m[-1]:
            return
        trace.position_m.append(position_m)
        trace.time_ms.append(time_ms)
        trace.speed_ms.append(float("nan") if speed_ms is None else speed_ms)

    def end_lap(self, lap: int, lap_ms: int | None, *, complete: bool) -> bool:
        """Lap ``lap`` is over; return whether it became the reference."""
        trace = self._laps.pop(lap, None)
        if trace is None or not complete or len(trace) < 2:
            return False
        if lap_ms is None or lap_ms <= 0:
            lap_ms = round(trace.time_ms[-1] - trace.time_ms[0])
            if lap_ms <= 0:
                return False
        if self.best_lap_ms is not None and lap_ms >= self.best_lap_ms:
            return False
        self.best_lap_ms = int(lap_ms)
        self._best_position_m = np.frombuffer(trace.position_m, dtype=np.float64).copy()
        self._best_time_ms = np.frombuffer(trace.time_ms, dtype=np.float64).copy()
        self._best_speed_ms = np.frombuffer(trace.speed_ms, dtype=np.float64).copy()
        return True

    def discard(self, lap: int) -> None:
        """Forget what was recorded of lap ``lap`` (it will not be ended)."""
        self._laps.pop(lap, None)

    def delta_ms(self, lap: int, position_m: float, time_ms: float) -> int | None:
        """Time lost (+) or gained (-) on the best lap, at ``position_m`` of ``lap``.

        It is the time lap ``lap`` took from its first sample to here,
        minus the time the best lap took over the same stretch of track.
        ``None`` without a reference or before the lap has a sample.
        """
        trace = self._laps.get(lap)
        positions, times = self._best_position_m, self._best_time_ms
        if trace is None or positions is None or times is None:
            return None
        there, here = np.interp((trace.position_m[0], position_m), positions, times)
        return round((time_ms - trace.time_ms[0]) - float(here - there))

    def speed_delta_ms(self, position_m: float, speed_ms: float) -> float | None:
        """Speed now minus the speed of the best lap at ``position_m`` (m/s)."""
        positions, speeds = self._best_position_m, self._best_speed_ms
        if positions is None or speeds is None:
            return None
        best = float(np.interp(position_m, positions, speeds))
        return None if best != best else float(speed_ms) - best


#: A lap by nodes that begins later than this share of the path, or ends
#: before the same share of its end, is a piece of one.
_EDGE = 0.05
#: Going back by fewer nodes than this is never crossing the line.
_LEAST_NODES = 20
#: The positions and the IS_LAP come by different packets: this long after one
#: of them says that the line was crossed, the other one has said it too.
_SETTLE_MS = 1000


class NodeDeltaTracker:
    """Delta to the best lap, from the path node the car is in.

    For a car whose position on the track ruler is not known; see the
    module docstring for what that costs.

    ``node`` counts from the finish line. LFS numbers the nodes of a path
    from somewhere on the track (the finish of Blackwood GP is its node
    364), so the caller takes the node of the finish away from the one of
    IS_MCI. Usage from the capture loop::

        tracker.record(node=node, elapsed_ms=clock)          # every IS_MCI
        delta = tracker.delta_ms(node=node, elapsed_ms=clock)
        tracker.complete_lap(lap_ms)                         # every IS_LAP

    where ``clock`` is the time since the IS_LAP before or, until there is
    one, since the capture began to record. As with the ruler, the delta
    counts from the crossing of the line: in the first lap of a race, LFS
    counts from the green light instead.
    """

    def __init__(self) -> None:
        #: Time of the reference lap, as LFS gave it.
        self.best_lap_ms: int | None = None
        # The reference: its nodes in driving order, and when and how fast.
        self._best: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
        # What was driven since the clock started: (node, clock, speed).
        self._driven: list[tuple[int, int, float]] = []
        self._last_node = 0  # the highest one seen: how long the path is
        # The clock at the last crossing, when the clock did not start there.
        self._crossed_ms = 0
        self._said: int | None = None

    def reset_lap(self) -> None:
        """Forget the lap in progress (a restart, a lap that LFS did not time)."""
        self._driven.clear()
        self._crossed_ms = 0
        self._said = None

    def _late(self, node: int, elapsed_ms: int) -> bool:
        """The clock of a lap has started and the position is still that of the one before."""
        return elapsed_ms < _SETTLE_MS and node > max(self._last_node // 2, _LEAST_NODES)

    def record(self, *, node: int, elapsed_ms: int, speed_ms: float | None = None) -> None:
        """Note that the car is at ``node`` after ``elapsed_ms``.

        Only the first time at each node counts: a car that stands still or
        slides back adds nothing until it goes on.
        """
        if node < 0 or elapsed_ms < 0:
            return
        self._last_node = max(self._last_node, node)
        if self._late(node, elapsed_ms):
            return
        if self._driven:
            back = self._driven[-1][0] - node
            if 0 <= back <= max(self._last_node // 2, _LEAST_NODES):
                return
            if back > 0:
                self._crossed_ms = int(elapsed_ms)
        speed = math.nan if speed_ms is None else float(speed_ms)
        self._driven.append((node, int(elapsed_ms), speed))

    def complete_lap(self, lap_ms: int) -> None:
        """LFS timed a lap in ``lap_ms``; it is the reference if it is the best one.

        What was recorded can begin with the run from the grid to the line
        and end with the first metres of the next lap: the lap is the
        longest stretch between two crossings. One that does not go from
        end to end, such as that of a capture that began in the middle, is
        not a reference: it knows nothing of the rest.
        """
        driven, self._driven = self._driven, []
        self._crossed_ms = 0
        if lap_ms <= 0 or (self.best_lap_ms is not None and lap_ms >= self.best_lap_ms):
            return
        lines = [i for i in range(1, len(driven)) if driven[i][0] < driven[i - 1][0]]
        stretches = zip([0, *lines], [*lines, len(driven)], strict=True)
        first, last = max(stretches, key=lambda ends: ends[1] - ends[0])
        lap = driven[first:last]
        slack = _EDGE * self._last_node
        if len(lap) < 2 or lap[0][0] > slack or lap[-1][0] < self._last_node - slack:
            return
        nodes, times, speeds = (np.array(column, dtype=float) for column in zip(*lap, strict=True))
        if first:
            times -= times[0]  # the clock was running before the line
        self.best_lap_ms = int(lap_ms)
        self._best = nodes, times, speeds

    def delta_ms(self, *, node: int, elapsed_ms: int) -> int | None:
        """Time lost (+) or gained (-) on the best lap at ``node``; ``None`` without one."""
        if self._best is None or elapsed_ms < 0 or node < 0:
            return None
        if not self._late(node, elapsed_ms):
            nodes, times, _speeds = self._best
            clock = elapsed_ms - self._crossed_ms
            self._said = round(clock - float(np.interp(node, nodes, times)))
        return self._said

    def speed_delta_ms(self, *, node: int, speed_ms: float) -> float | None:
        """Speed now minus the speed of the best lap at ``node`` (m/s)."""
        if self._best is None or node < 0:
            return None
        nodes, _times, speeds = self._best
        best = float(np.interp(node, nodes, speeds))
        return None if math.isnan(best) else float(speed_ms) - best


__all__ = ["LapDeltaTracker", "NodeDeltaTracker"]
