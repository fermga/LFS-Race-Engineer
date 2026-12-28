"""Live lap-time predictor: Sum-of-Personal-Best splits (SPB).

This is a pure-logic helper (no I/O, no asyncio) that ingests the split
events LFS sends via InSim:

* :class:`lfs_telemetry.telemetry.protocol.packets.InSimSplitX` — fired at
  each split with the *cumulative* time since lap start;
* :class:`lfs_telemetry.telemetry.protocol.packets.InSimLap` — fired at the
  start/finish line with the full lap time.

From those, it maintains:

* :attr:`best_lap_ms` — fastest full lap seen so far,
* :attr:`best_segments_ms` — fastest *segment* (split N − split N−1)
  ever seen, per segment index (the final segment goes from the last
  split to the line),
* a transient view of the lap currently under way.

Two metrics that an overlay/dashboard typically wants:

* :meth:`spb_ms` — Sum-of-Personal-Best segment times (a hypothetical
  perfect lap with the personal best of every segment);
* :meth:`predicted_lap_ms` — projected time of the lap currently under
  way: the time at the last split, plus the best time of the segment in
  progress (or the time already spent in it, once that is longer), plus
  the best times of the segments still to come.

The number of splits is a fact of the track configuration: take it from
``RaceContext.num_splits`` (IS_RST ``Timing``), and feed the predictor the
splits of the lap in progress only (``RaceContext.current_lap_splits``).

Example::

    pred = SplitPredictor(n_splits=2)         # 2 splits → 3 segments (BL1)
    pred.observe_split(1, 28_500)             # IS_SPX split=1 split_time=28.5s
    pred.observe_split(2, 58_200)             # IS_SPX split=2
    pred.observe_lap(86_500)                  # IS_LAP last_lap_ms=86.5s
    pred.spb_ms()                             # → 86_500
    pred.predicted_lap_ms(elapsed_ms=30_000)  # → 88_000: 1.5 s over the best first segment
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .constants import timed_ms


@dataclass
class SplitPredictor:
    """Personal-best segment store + live lap projection.

    ``n_splits`` is the number of *intermediate* splits per lap (0 to 3 in
    LFS; IS_SPX carries ``split=1..n_splits``). Total segments per lap is
    ``n_splits + 1`` (the last segment runs from the final split to the
    start/finish line).

    ``best_segments_ms[i]`` (1-based segment index) is the fastest
    time ever observed for that segment in any lap.
    """

    n_splits: int
    best_lap_ms: int | None = None
    best_segments_ms: dict[int, int] = field(default_factory=dict)
    # Transient buffer for the lap underway: cumulative split times.
    _current_splits_ms: dict[int, int] = field(default_factory=dict)

    @property
    def n_segments(self) -> int:
        return self.n_splits + 1

    @property
    def last_split_idx(self) -> int:
        """The newest split crossed in the lap under way (0 before the first)."""
        return max(self._current_splits_ms, default=0)

    # ------------------------------------------------------------------
    # Event observers
    # ------------------------------------------------------------------

    def _keep_best(self, segment: int, segment_ms: int) -> None:
        if segment_ms <= 0:
            return
        best = self.best_segments_ms.get(segment)
        if best is None or segment_ms < best:
            self.best_segments_ms[segment] = segment_ms

    def observe_split(self, split_idx: int, cumulative_ms: int) -> None:
        """Ingest one IS_SPX event (cumulative time since lap start).

        The time of the segment that ends at this split is only known when
        the split before it was seen in the same lap: a capture that joins
        a lap half way does not turn a cumulative time into a "best
        segment". Feeding the same split again changes nothing.
        """
        if split_idx < 1 or split_idx > self.n_splits:
            return
        if timed_ms(cumulative_ms) is None:
            return
        self._current_splits_ms[split_idx] = int(cumulative_ms)
        previous = 0 if split_idx == 1 else self._current_splits_ms.get(split_idx - 1)
        if previous is not None:
            self._keep_best(split_idx, int(cumulative_ms) - previous)

    def observe_lap(self, lap_ms: int) -> None:
        """Ingest one IS_LAP event (full lap time).

        The last segment runs from the last split to the line; its time is
        only known when that split was seen in this lap.
        """
        if timed_ms(lap_ms) is None:
            self.reset_lap()
            return
        last_split = 0 if self.n_splits == 0 else self._current_splits_ms.get(self.n_splits)
        if last_split is not None:
            self._keep_best(self.n_segments, int(lap_ms) - last_split)
        if self.best_lap_ms is None or lap_ms < self.best_lap_ms:
            self.best_lap_ms = int(lap_ms)
        self._current_splits_ms.clear()

    def reset_lap(self) -> None:
        """Drop the transient buffer (e.g. on /restart, pit-out)."""
        self._current_splits_ms.clear()

    # ------------------------------------------------------------------
    # Derived metrics
    # ------------------------------------------------------------------

    def spb_ms(self) -> int | None:
        """Sum of personal-best segments. ``None`` if any is missing."""
        total = 0
        for segment in range(1, self.n_segments + 1):
            best = self.best_segments_ms.get(segment)
            if best is None:
                return None
            total += best
        return total

    def best_cumulative_at_split(self, split_idx: int) -> int | None:
        """SPB-cumulative time at the end of segment ``split_idx``."""
        if split_idx < 1 or split_idx > self.n_segments:
            return None
        total = 0
        for i in range(1, split_idx + 1):
            v = self.best_segments_ms.get(i)
            if v is None:
                return None
            total += v
        return total

    def predicted_lap_ms(
        self,
        *,
        elapsed_ms: int,
        last_split_idx: int | None = None,
    ) -> int | None:
        """Project the lap currently underway.

        ``elapsed_ms`` is the time since lap start at the moment of the
        query. ``last_split_idx`` is the index of the most recently
        completed split (``0`` if no split crossed yet); left out, it is
        the newest split observed in this lap.

        The projection assumes that the segment in progress and the ones
        after it are run at their personal best: it is the time at the
        last split, plus the best of the segment in progress, plus the
        best of the segments to come. It therefore stays still between
        two splits, instead of growing with the clock. Only when the
        segment in progress has already taken longer than its best does
        the projection follow the clock: ``elapsed_ms`` plus the best of
        the segments to come.

        Without the best of every segment involved it falls back to the
        best lap (never less than ``elapsed_ms``), and returns ``None``
        when there is no best lap either.
        """
        if elapsed_ms < 0:
            return None
        if last_split_idx is None:
            last_split_idx = self.last_split_idx
        at_split = 0 if last_split_idx == 0 else self._current_splits_ms.get(last_split_idx)
        in_progress = self.best_segments_ms.get(last_split_idx + 1)
        to_come = 0
        known = at_split is not None and in_progress is not None
        for segment in range(last_split_idx + 2, self.n_segments + 1):
            best = self.best_segments_ms.get(segment)
            if best is None:
                known = False
                break
            to_come += best
        if known:
            assert at_split is not None and in_progress is not None
            return int(max(elapsed_ms, at_split + in_progress) + to_come)
        if self.best_lap_ms is None:
            return None
        return int(max(elapsed_ms, self.best_lap_ms))

    def delta_to_best_ms(
        self,
        *,
        elapsed_ms: int,
        last_split_idx: int,
    ) -> int | None:
        """Live delta to the personal best at the same point in lap.

        Positive = slower than PB, negative = faster.
        """
        cum_best = self.best_cumulative_at_split(last_split_idx) if last_split_idx > 0 else 0
        if cum_best is None:
            return None
        # Add the partial elapsed since the last split to the cumulative
        # best at the last split → that's the comparable time.
        # However ``elapsed_ms`` is total since lap start, not since
        # the last split, so the comparison is direct: actual_cum vs
        # best_cum at the same split crossing point.
        if last_split_idx == 0:
            # No split yet — nothing to compare against.
            return None
        # We compare actual cumulative at the last completed split
        # against the personal-best cumulative at that same split.
        actual_at_split = self._current_splits_ms.get(last_split_idx)
        if actual_at_split is None:
            return None
        return int(actual_at_split - cum_best)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "n_splits": self.n_splits,
            "best_lap_ms": self.best_lap_ms,
            "best_segments_ms": {str(k): int(v) for k, v in self.best_segments_ms.items()},
        }

    @classmethod
    def from_dict(cls, data: dict) -> SplitPredictor:
        return cls(
            n_splits=int(data["n_splits"]),
            best_lap_ms=(int(data["best_lap_ms"]) if data.get("best_lap_ms") is not None else None),
            best_segments_ms={
                int(k): int(v) for k, v in (data.get("best_segments_ms") or {}).items()
            },
        )


__all__ = ["SplitPredictor"]
