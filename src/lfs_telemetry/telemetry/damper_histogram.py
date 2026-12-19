"""Damper-velocity histograms (bump/rebound × low/high-speed).

Race-engineering workhorse: bin per-wheel suspension velocities into a
symmetric histogram and split each side (bump = positive, rebound =
negative) into low- and high-speed populations. The reported
percentages and means are the standard MoTeC/AIM/Cosworth Pi setup
indicators used to decide bump/rebound clicks.

Definitions used here:

* Samples that are exactly zero (a stationary car, the first sample of a
  capture) are neither bump nor rebound. They are left out of the
  histogram and of every percentage and reported apart
  (``zero_samples``), so a pit stop does not dilute the four quadrants.
* Zero and the low/high-speed boundary are bin edges, so each bar
  belongs to exactly one quadrant and the quadrant percentages are the
  sums of the bars drawn in that colour. They add up to 100.
* ``fractions`` (and ``percent``) are the bars normalised by the number
  of binned samples: use them, not ``counts``, to overlay laps of
  different length or sampling rate.

The module is pure ``numpy`` + ``pandas`` so it can be reused from the
Studio's Dampers tab (which draws ``percent`` and prints the quadrant
percentages as they are) or from a notebook / batch report.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Default low-speed boundary in m/s. 25 mm/s is the conventional split
# between low-speed (chassis pitch/roll) and high-speed (kerbs, bumps)
# damper work used by every major data-engineering tool.
DEFAULT_LOW_SPEED_MPS: float = 0.025
# 5 mm/s bars: every boundary a user is likely to pick (multiples of
# 5 mm/s) falls on a bin edge.
DEFAULT_BIN_WIDTH_MPS: float = 0.005
DEFAULT_MAX_ABS_MPS: float = 0.200


@dataclass(frozen=True)
class DamperHistogram:
    """Binned damper-velocity distribution + setup metrics.

    Attributes
    ----------
    bins:
        Bin centers in m/s, symmetric around 0 (rebound on the left,
        bump on the right). No bin straddles zero or the low-speed
        boundary.
    counts:
        Number of moving samples in each bin (raw count).
    fractions:
        ``counts / sum(counts)`` — same shape as ``bins``; sums to 1.
    low_speed_boundary_mps:
        Absolute speed below which a sample counts as "low-speed".
    bump_low_pct, bump_high_pct, rebound_low_pct, rebound_high_pct:
        Percentages (0..100) of the binned samples in each quadrant.
        They add up to 100 and equal the sum of ``percent`` over the
        bins of that quadrant.
    bump_avg_mps, rebound_avg_mps:
        Mean of |speed| restricted to that side (0 if empty).
    samples:
        Number of samples in the histogram (finite and not zero).
    zero_samples:
        Number of finite samples that were exactly zero and therefore
        left out (see the module docstring).
    beyond_rebound_pct, beyond_bump_pct:
        Percentages (0..100) of the binned samples that were faster than
        the range of the histogram. They are counted in the outermost bin
        of their side (and in its quadrant), which therefore holds more
        than its own 5 mm/s: a view that draws the bins can take this
        share out of that bar and show it for what it is.
    """

    bins: np.ndarray
    counts: np.ndarray
    fractions: np.ndarray
    low_speed_boundary_mps: float
    bump_low_pct: float
    bump_high_pct: float
    rebound_low_pct: float
    rebound_high_pct: float
    bump_avg_mps: float
    rebound_avg_mps: float
    samples: int = 0
    zero_samples: int = 0
    beyond_rebound_pct: float = 0.0
    beyond_bump_pct: float = 0.0

    @property
    def bin_width_mps(self) -> float:
        if self.bins.size < 2:
            return 0.0
        return float(self.bins[1] - self.bins[0])

    @property
    def percent(self) -> np.ndarray:
        """``fractions`` in percent: the bar heights to plot and compare."""
        return 100.0 * self.fractions

    @property
    def zero_pct(self) -> float:
        """Share (0..100) of all finite samples that were exactly zero."""
        total = self.samples + self.zero_samples
        return 100.0 * self.zero_samples / total if total else 0.0


def damper_histogram(
    speeds_mps: np.ndarray | pd.Series,
    *,
    bin_width_mps: float = DEFAULT_BIN_WIDTH_MPS,
    max_abs_mps: float = DEFAULT_MAX_ABS_MPS,
    low_speed_mps: float = DEFAULT_LOW_SPEED_MPS,
) -> DamperHistogram:
    """Compute a damper-velocity histogram for one wheel.

    Samples outside ``[-max_abs_mps, +max_abs_mps]`` are clamped to the
    extreme bin (so spikes don't fall off the chart).

    ``bin_width_mps`` is a request: when the low-speed boundary is not a
    whole number of bins away from zero, the nearest width that makes it
    one is used instead (10 mm/s bins with a 25 mm/s boundary become
    12.5 mm/s bins), so that no bar mixes low- and high-speed samples.
    Read the width actually used from ``DamperHistogram.bin_width_mps``.
    """
    arr = np.asarray(speeds_mps, dtype=float)
    arr = arr[np.isfinite(arr)]
    low = abs(low_speed_mps)
    if arr.size == 0 or bin_width_mps <= 0 or max_abs_mps <= 0:
        return _empty_histogram(low)
    moving = arr[arr != 0.0]
    zero_samples = int(arr.size - moving.size)
    if moving.size == 0:
        return _empty_histogram(low, zero_samples=zero_samples)

    # Bin edges at whole multiples of the width: zero is always an edge,
    # and the width is adjusted so that the low-speed boundary is one too.
    width = float(bin_width_mps)
    low_bins = 0
    if low > 0:
        low_bins = max(1, round(low / width))
        width = low / low_bins
    # Always keep at least one high-speed bin on each side.
    n_half = max(low_bins + 1, int(np.ceil(max_abs_mps / width - 1e-9)))
    edges = np.arange(-n_half, n_half + 1) * width
    bins = 0.5 * (edges[:-1] + edges[1:])
    clamped = np.clip(moving, edges[0], edges[-1])
    counts, _ = np.histogram(clamped, bins=edges)
    total = float(counts.sum())
    fractions = counts.astype(float) / total

    # Each bin lies wholly inside one quadrant, so the quadrant shares are
    # sums of bars (and add up to exactly 100).
    def _pct(mask: np.ndarray) -> float:
        return 100.0 * float(counts[mask].sum()) / total

    bump = moving[moving > 0]
    rebound = moving[moving < 0]
    return DamperHistogram(
        bins=bins,
        counts=counts,
        fractions=fractions,
        low_speed_boundary_mps=low,
        bump_low_pct=_pct((bins > 0) & (bins < low)),
        bump_high_pct=_pct(bins > low),
        rebound_low_pct=_pct((bins < 0) & (bins > -low)),
        rebound_high_pct=_pct(bins < -low),
        bump_avg_mps=float(bump.mean()) if bump.size else 0.0,
        rebound_avg_mps=float(-rebound.mean()) if rebound.size else 0.0,
        samples=int(moving.size),
        zero_samples=zero_samples,
        beyond_rebound_pct=100.0 * float(np.count_nonzero(moving < edges[0])) / total,
        beyond_bump_pct=100.0 * float(np.count_nonzero(moving > edges[-1])) / total,
    )


def _empty_histogram(low_speed_mps: float, *, zero_samples: int = 0) -> DamperHistogram:
    return DamperHistogram(
        bins=np.zeros(0),
        counts=np.zeros(0, dtype=int),
        fractions=np.zeros(0),
        low_speed_boundary_mps=abs(low_speed_mps),
        bump_low_pct=0.0,
        bump_high_pct=0.0,
        rebound_low_pct=0.0,
        rebound_high_pct=0.0,
        bump_avg_mps=0.0,
        rebound_avg_mps=0.0,
        samples=0,
        zero_samples=zero_samples,
    )


__all__ = [
    "DEFAULT_BIN_WIDTH_MPS",
    "DEFAULT_LOW_SPEED_MPS",
    "DEFAULT_MAX_ABS_MPS",
    "DamperHistogram",
    "damper_histogram",
]
