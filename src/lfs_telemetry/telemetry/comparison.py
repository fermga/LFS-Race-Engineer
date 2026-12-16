"""Distance-aligned lap overlay and delta-time computation.

This is the core MoTeC-style feature: pick *reference* lap A and
*compare* lap B, put both on a common position grid, and compute the
running delta time so the app can paint:

* channel overlay (any signal vs distance from both laps), and
* a delta-time trace (how much B is ahead/behind A vs distance).

Both laps are placed on the project's lap axis
(:attr:`LapTelemetry.axis <lfs_telemetry.telemetry.lap.LapTelemetry.axis>`:
the track ruler, 0 at the finish line), so the same point of the track
has the same position in both whatever line was driven and wherever each
file was cut. The math is then straightforward:

* position grid: uniform over the stretch of the lap both files hold,
* time(position) is monotonic-increasing → np.interp,
* delta_t(d) = t_b(d) - t_a(d).  Negative means B is faster at d.

Only :mod:`numpy` and :mod:`pandas` are imported.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from typing import Any

import numpy as np
import pandas as pd

from .lap import LapTelemetry


@dataclass
class LapComparison:
    """Distance-aligned overlay between two laps."""

    reference: LapTelemetry  # lap A (baseline)
    candidate: LapTelemetry  # lap B (compared against A)
    n_points: int = 1000  # samples in the position grid
    # ``None`` / ``True``: compare the lap itself, from the finish line to
    # the next crossing. ``False``: also the stretches before and after it
    # that both files happen to hold.
    restrict_post_line: bool | None = None

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    @classmethod
    def from_laps(
        cls,
        reference: LapTelemetry,
        candidate: LapTelemetry,
        *,
        n_points: int = 1000,
        restrict_post_line: bool | None = None,
    ) -> LapComparison:
        return cls(
            reference=reference,
            candidate=candidate,
            n_points=n_points,
            restrict_post_line=restrict_post_line,
        )

    # ------------------------------------------------------------------
    # Position grid
    # ------------------------------------------------------------------

    @cached_property
    def _post_line_only(self) -> bool:
        return True if self.restrict_post_line is None else bool(self.restrict_post_line)

    @cached_property
    def distance_grid_m(self) -> np.ndarray:
        """Uniform positions over the part of the lap both files hold.

        Positions are those of the lap axis: metres from the finish line
        along the track ruler. Only where both laps have samples: nothing
        is extrapolated, so two files of one lap cut at different places
        compare as identical. By default the grid stays inside the lap
        (from the line to the next crossing); the run from the grid of a
        race start and the metres recorded after the line are left out.
        Empty when the laps share no stretch or either has no position.
        """
        ref = self.reference.progress
        cand = self.candidate.progress
        if not (ref.available and cand.available):
            return np.zeros(0, dtype=float)
        d_lo = float(max(ref.position_m[0], cand.position_m[0]))
        d_hi = float(min(ref.position_m[-1], cand.position_m[-1]))
        if self._post_line_only:
            d_lo = max(d_lo, 0.0)
            length = self.reference.axis.track_length_m or self.candidate.axis.track_length_m
            if length:
                d_hi = min(d_hi, float(length))
        if not np.isfinite(d_lo) or not np.isfinite(d_hi) or d_hi <= d_lo:
            return np.zeros(0, dtype=float)
        return np.linspace(d_lo, d_hi, self.n_points)

    # ------------------------------------------------------------------
    # Delta time (the headline metric)
    # ------------------------------------------------------------------

    @cached_property
    def delta_time_s(self) -> np.ndarray:
        """Running ``t_candidate(d) - t_reference(d)`` along the grid.

        Negative values mean the candidate is **faster** than the
        reference at that point (further ahead in time). The trace is
        anchored at the start of the grid (``delta_time_s[0] == 0``):
        that is the finish line when both files contain it, and the
        first common point otherwise, where only the *change* in the gap
        is known.
        """
        d = self.distance_grid_m
        if d.size == 0:
            return np.zeros(0, dtype=float)
        ref = self.reference.progress
        cand = self.candidate.progress
        delta = np.interp(d, cand.position_m, cand.time_s) - np.interp(
            d, ref.position_m, ref.time_s
        )
        if delta.size and np.isfinite(delta[0]):
            delta = delta - delta[0]
        return delta

    @cached_property
    def total_delta_s(self) -> float:
        """Final delta at the end of the comparison window (s)."""
        if self.delta_time_s.size == 0:
            return float("nan")
        return float(self.delta_time_s[-1])

    # ------------------------------------------------------------------
    # Channel overlay
    # ------------------------------------------------------------------

    def channel(self, column: str, *, enriched: bool = True) -> pd.DataFrame:
        """Distance-aligned values of ``column`` for both laps.

        Returns a DataFrame indexed by position (m) with columns
        ``reference`` and ``candidate``. Use ``enriched=False`` to
        sample from the raw schema instead of the derived columns.
        """
        d = self.distance_grid_m
        ref = self.reference.resample(column, d, enriched=enriched)
        cand = self.candidate.resample(column, d, enriched=enriched)
        return pd.DataFrame(
            {"reference": ref, "candidate": cand},
            index=pd.Index(d, name="distance_m"),
        )

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    @cached_property
    def summary(self) -> dict[str, Any]:
        ref_time = self.reference.summary.get("lap_time_s")
        cand_time = self.candidate.summary.get("lap_time_s")
        d_grid = self.distance_grid_m
        out: dict[str, Any] = {
            "reference_lap_time_s": ref_time,
            "candidate_lap_time_s": cand_time,
            "lap_time_delta_s": (
                None if (ref_time is None or cand_time is None) else float(cand_time - ref_time)
            ),
            "total_delta_s_at_grid_end": self.total_delta_s,
            "grid_start_m": float(d_grid[0]) if d_grid.size else 0.0,
            "grid_end_m": float(d_grid[-1]) if d_grid.size else 0.0,
            "distance_grid_m": float(d_grid[-1] - d_grid[0]) if d_grid.size else 0.0,
            "n_points": self.n_points,
            "post_line_only": self._post_line_only,
            "reference_is_race_start": bool(self.reference.is_race_start),
            "candidate_is_race_start": bool(self.candidate.is_race_start),
        }
        d = self.delta_time_s
        if d.size:
            out["max_gain_s"] = float(-d.min())  # max time the candidate gained
            out["max_loss_s"] = float(d.max())  # max time the candidate lost
            out["max_swing_s"] = float(d.max() - d.min())
        return out


# ---------------------------------------------------------------------------
# Compatibility
# ---------------------------------------------------------------------------


def _unwrapped_lap_arrays(
    lap: LapTelemetry,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(index, position_m, time_s)`` of one lap, for older callers.

    The same data as :attr:`LapTelemetry.progress`, restricted to
    :attr:`LapTelemetry.lap_window` (the lap and the fragments around
    it): strictly increasing positions on the lap axis (0 = finish line,
    negative before it), their lap-clock times and the rows they come
    from. Nothing is detected or aligned here any more; new code reads
    ``lap.axis``, ``lap.time_s`` and ``lap.progress`` directly.
    """
    progress = lap.progress
    window = lap.lap_window
    inside = (progress.index >= window.start) & (progress.index < window.stop)
    return progress.index[inside], progress.position_m[inside], progress.time_s[inside]
