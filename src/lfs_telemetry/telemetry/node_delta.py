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

from array import array
from bisect import bisect_left
from dataclasses import dataclass, field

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


@dataclass
class NodeDeltaTracker:
    """Per-node best-lap clock + live delta interpolation.

    For a car whose position on the track ruler is not known; see the
    module docstring for what that costs.

    Usage from the capture loop::

        tracker = NodeDeltaTracker()
        # On each IS_MCI tick, once we know the view car's node and the
        # elapsed time since the last IS_LAP:
        tracker.record(node=view.node, elapsed_ms=cur_lap_ms)
        delta = tracker.delta_ms(node=view.node, elapsed_ms=cur_lap_ms)
        # On every IS_LAP for the view car:
        tracker.complete_lap(last_lap_ms)
    """

    best_lap_ms: int | None = None
    best_node_to_ms: dict[int, int] = field(default_factory=dict)
    # Parallel per-node *speed* table (m/s) for the same lap that
    # produced ``best_node_to_ms``. Lets us expose a "speed delta vs PB
    # at the same track point" gauge, mirroring Detect&Monitor's
    # km/h-delta bar that complements the time delta.
    best_node_to_speed_ms: dict[int, float] = field(default_factory=dict)
    # Last *completed valid* lap, kept as a transient reference so the
    # delta bar has something to show on lap 2 even when lap 1 was the
    # PB itself (typical case) AND when the first attempted lap was
    # invalid (cut, /restart, lag) so no PB has been promoted yet.
    # Detect&Monitor exposes the same fallback so the gauge never
    # sits at "--.---" once the driver has done at least one lap.
    last_lap_ms: int | None = None
    _last_node_to_ms: dict[int, int] = field(default_factory=dict)
    _last_node_to_speed_ms: dict[int, float] = field(default_factory=dict)
    _last_keys_sorted: list[int] = field(default_factory=list)
    _cur_node_to_ms: dict[int, int] = field(default_factory=dict)
    _cur_node_to_speed_ms: dict[int, float] = field(default_factory=dict)
    # Cached sorted keys of ``best_node_to_ms`` for O(log n) interpolation.
    _best_keys_sorted: list[int] = field(default_factory=list)

    # ------------------------------------------------------------------
    # Mutators
    # ------------------------------------------------------------------

    def reset_lap(self) -> None:
        """Drop the in-progress lap buffer (e.g. on /restart, pit-out)."""
        self._cur_node_to_ms.clear()
        self._cur_node_to_speed_ms.clear()

    def record(
        self,
        *,
        node: int,
        elapsed_ms: int,
        speed_ms: float | None = None,
    ) -> None:
        """Note that the view car is at ``node`` after ``elapsed_ms``.

        Only the *first* (i.e. minimum) elapsed time per node within
        the current lap is kept; subsequent ticks at the same node
        (the car is moving slowly, or the publisher fires multiple
        times before the node advances) are ignored. When ``speed_ms``
        is supplied, the same first-sample-per-node policy is applied
        to the parallel speed table so both gauges share a consistent
        reference for the lap.
        """
        if node < 0 or elapsed_ms < 0:
            return
        prev = self._cur_node_to_ms.get(node)
        if prev is None or elapsed_ms < prev:
            self._cur_node_to_ms[node] = int(elapsed_ms)
            if speed_ms is not None:
                self._cur_node_to_speed_ms[node] = float(speed_ms)

    def complete_lap(self, lap_ms: int) -> None:
        """Close the current lap; promote it to PB if faster.

        ``lap_ms`` is the value LFS reports in IS_LAP. Non-positive
        values are treated as "invalid lap" and only clear the buffer.
        Valid laps are *always* stored as the "last lap" reference so
        the delta gauge has a fallback before any PB is set.
        """
        if lap_ms > 0:
            self.last_lap_ms = int(lap_ms)
            self._last_node_to_ms = dict(self._cur_node_to_ms)
            self._last_node_to_speed_ms = dict(self._cur_node_to_speed_ms)
            self._last_keys_sorted = sorted(self._last_node_to_ms)
            if self.best_lap_ms is None or lap_ms < self.best_lap_ms:
                self.best_lap_ms = int(lap_ms)
                self.best_node_to_ms = dict(self._cur_node_to_ms)
                self.best_node_to_speed_ms = dict(self._cur_node_to_speed_ms)
                self._best_keys_sorted = sorted(self.best_node_to_ms)
        self._cur_node_to_ms.clear()
        self._cur_node_to_speed_ms.clear()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def delta_ms(self, *, node: int, elapsed_ms: int) -> int | None:
        """Live delta (ms) vs PB at the same track node.

        Positive = slower than PB, negative = faster. Returns ``None``
        until at least one full valid lap has been recorded; falls back
        to the *last completed valid lap* when no PB exists yet so the
        gauge becomes useful from lap 2 onwards even after invalid
        first laps (Detect&Monitor parity).
        """
        if elapsed_ms < 0 or node < 0:
            return None
        if self._best_keys_sorted:
            keys = self._best_keys_sorted
            table = self.best_node_to_ms
        elif self._last_keys_sorted:
            keys = self._last_keys_sorted
            table = self._last_node_to_ms
        else:
            return None
        i = bisect_left(keys, node)
        if i < len(keys) and keys[i] == node:
            best_at = table[node]
        elif i == 0:
            best_at = table[keys[0]]
        elif i == len(keys):
            best_at = table[keys[-1]]
        else:
            lo, hi = keys[i - 1], keys[i]
            t_lo = table[lo]
            t_hi = table[hi]
            span = hi - lo
            if span <= 0:
                best_at = t_lo
            else:
                frac = (node - lo) / span
                best_at = int(t_lo + frac * (t_hi - t_lo))
        return int(elapsed_ms) - int(best_at)

    def speed_delta_ms(
        self,
        *,
        node: int,
        speed_ms: float,
    ) -> float | None:
        """Live speed delta (m/s) vs PB through the same track node.

        Positive = faster than PB at the same point, negative = slower.
        Mirrors :meth:`delta_ms` but on the parallel per-node speed
        table: lets the overlay show a Detect&Monitor-style "are you
        carrying more or less speed than your best lap right here?"
        bar. Falls back to the last completed valid lap when no PB
        speed table exists yet.
        """
        if node < 0:
            return None
        if self._best_keys_sorted and self.best_node_to_speed_ms:
            keys = self._best_keys_sorted
            table = self.best_node_to_speed_ms
        elif self._last_keys_sorted and self._last_node_to_speed_ms:
            keys = self._last_keys_sorted
            table = self._last_node_to_speed_ms
        else:
            return None
        i = bisect_left(keys, node)
        if i < len(keys) and keys[i] == node and node in table:
            best_at = table[node]
        elif i == 0:
            first = keys[0]
            if first not in table:
                return None
            best_at = table[first]
        elif i == len(keys):
            last = keys[-1]
            if last not in table:
                return None
            best_at = table[last]
        else:
            lo, hi = keys[i - 1], keys[i]
            if lo not in table or hi not in table:
                return None
            v_lo = table[lo]
            v_hi = table[hi]
            span = hi - lo
            if span <= 0:
                best_at = v_lo
            else:
                frac = (node - lo) / span
                best_at = v_lo + frac * (v_hi - v_lo)
        return float(speed_ms) - float(best_at)

    def ghost_node_at(self, *, elapsed_ms: int) -> int | None:
        """Find the PB node whose recorded clock matches ``elapsed_ms``.

        Used by the track-map replay ghost dots: where on the
        racing line you would be right now if you were on PB pace.
        Falls back to the last completed valid lap when no PB exists
        yet, mirroring :meth:`delta_ms`. Returns ``None`` until at
        least one full lap has been recorded.
        """
        if elapsed_ms < 0:
            return None
        if self._best_keys_sorted:
            keys = self._best_keys_sorted
            table = self.best_node_to_ms
        elif self._last_keys_sorted:
            keys = self._last_keys_sorted
            table = self._last_node_to_ms
        else:
            return None
        # Pairs are (best_time_ms, node), sorted by node. We want the
        # node whose best_time is closest to elapsed_ms; do a linear
        # scan because n_nodes is small (~few hundred for any LFS
        # track) and ticks are 10 Hz.
        best_diff = None
        best_node = None
        for node in keys:
            t = table[node]
            diff = abs(int(elapsed_ms) - t)
            if best_diff is None or diff < best_diff:
                best_diff = diff
                best_node = node
        return best_node


__all__ = ["LapDeltaTracker", "NodeDeltaTracker"]
