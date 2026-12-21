"""Tests for damper-velocity derived columns + histogram analysis."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.damper_histogram import (
    DEFAULT_BIN_WIDTH_MPS,
    DEFAULT_LOW_SPEED_MPS,
    damper_histogram,
)
from lfs_telemetry.telemetry.derived import enrich_dataframe


def _synthetic_with_damper(n: int = 200) -> pd.DataFrame:
    """A short synthetic capture with sinusoidal suspension deflection."""
    t = np.arange(n) * 0.01  # 100 Hz
    df = pd.DataFrame({"time_ms": (t * 1000.0).astype(int), "car": "FOX"})
    # Each corner gets its own ~5 Hz sine of different amplitudes so the
    # derivative magnitude differs per wheel and we can verify the order
    # is preserved.
    amps = {"FL": 0.03, "FR": 0.03, "RL": 0.05, "RR": 0.05}
    for c, a in amps.items():
        df[f"wheel_{c}_susp_deflect_m"] = a * np.sin(2 * np.pi * 5.0 * t)
    return df


def test_enrich_adds_damper_velocity_columns():
    df = _synthetic_with_damper()
    out = enrich_dataframe(df, CarSpec())
    for c in ("FL", "FR", "RL", "RR"):
        col = f"wheel_{c}_susp_speed_mps"
        assert col in out.columns
        # First sample is the diff fill; remaining values must be finite.
        assert np.isfinite(out[col].iloc[1:]).all()
    # Rear corners have larger amplitude → larger peak velocity.
    peak_fl = out["wheel_FL_susp_speed_mps"].abs().max()
    peak_rl = out["wheel_RL_susp_speed_mps"].abs().max()
    assert peak_rl > peak_fl


def test_damper_velocity_sign_convention_bump_positive():
    """Compression (deflection growing) → positive velocity."""
    n = 50
    df = pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "car": ["FOX"] * n,
            # Monotonically increasing deflection = pure compression.
            "wheel_FL_susp_deflect_m": np.linspace(0.0, 0.05, n),
            "wheel_FR_susp_deflect_m": np.linspace(0.0, 0.05, n),
            "wheel_RL_susp_deflect_m": np.linspace(0.0, 0.05, n),
            "wheel_RR_susp_deflect_m": np.linspace(0.0, 0.05, n),
        }
    )
    out = enrich_dataframe(df, CarSpec())
    speeds = out["wheel_FL_susp_speed_mps"].iloc[1:]
    assert (speeds > 0).all(), "monotone compression must yield positive speeds"


def test_damper_histogram_basic_shape_and_metrics():
    rng = np.random.default_rng(42)
    # Mostly low-speed bump-biased distribution.
    speeds = np.concatenate(
        [
            rng.normal(0.005, 0.005, 800),  # low-speed bump
            rng.normal(-0.004, 0.005, 600),  # low-speed rebound
            rng.normal(0.060, 0.010, 80),  # high-speed bump (kerbs)
            rng.normal(-0.050, 0.008, 60),  # high-speed rebound
        ]
    )
    hist = damper_histogram(speeds, low_speed_mps=DEFAULT_LOW_SPEED_MPS)
    # Counts sum to total (some clamped to extreme bins, none lost).
    assert int(hist.counts.sum()) == speeds.size
    # Symmetric bins around 0.
    assert hist.bins.size > 0
    assert abs(hist.bins[0] + hist.bins[-1]) < 1e-9
    # Bump average is positive, rebound average is positive (it's |·|).
    assert hist.bump_avg_mps > 0
    assert hist.rebound_avg_mps > 0
    # Quadrant percentages sum to 100.
    total = hist.bump_low_pct + hist.bump_high_pct + hist.rebound_low_pct + hist.rebound_high_pct
    assert total == pytest.approx(100.0)
    # Most samples are low-speed in this sample.
    assert (hist.bump_low_pct + hist.rebound_low_pct) > (hist.bump_high_pct + hist.rebound_high_pct)


def _mixed_speeds(seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.concatenate(
        [
            rng.normal(0.006, 0.008, 3000),
            rng.normal(0.070, 0.015, 300),
            rng.normal(-0.055, 0.012, 250),
        ]
    )


def test_stationary_samples_do_not_break_the_percentages():
    """A pit stop adds exact zeros: neither bump nor rebound."""
    moving = _mixed_speeds()
    with_stop = np.concatenate([moving, np.zeros(1500)])
    hist = damper_histogram(with_stop)
    quadrants = (
        hist.bump_low_pct + hist.bump_high_pct + hist.rebound_low_pct + hist.rebound_high_pct
    )
    assert quadrants == pytest.approx(100.0)
    assert hist.zero_samples == 1500
    assert hist.samples == moving.size
    assert int(hist.counts.sum()) == moving.size
    assert hist.zero_pct == pytest.approx(100.0 * 1500 / with_stop.size)
    # ...and it is the same histogram as without the stop: no spike in the
    # first bump bin.
    reference = damper_histogram(moving)
    np.testing.assert_array_equal(hist.counts, reference.counts)
    assert hist.bump_low_pct == pytest.approx(reference.bump_low_pct)


def test_only_stationary_samples_is_an_empty_histogram():
    hist = damper_histogram(np.zeros(200))
    assert hist.bins.size == 0
    assert hist.zero_samples == 200
    assert hist.zero_pct == 100.0


@pytest.mark.parametrize("low_mm_s", [5, 10, 15, 25, 30, 50, 100])
def test_low_speed_boundary_is_a_bin_edge(low_mm_s):
    low = low_mm_s / 1000.0
    hist = damper_histogram(_mixed_speeds(), low_speed_mps=low)
    edges = np.append(hist.bins - hist.bin_width_mps / 2, hist.bins[-1] + hist.bin_width_mps / 2)
    assert hist.bin_width_mps == pytest.approx(DEFAULT_BIN_WIDTH_MPS)
    for edge in (-low, 0.0, low):
        assert np.isclose(edges, edge, atol=1e-12).any(), edge
    # Each quadrant is exactly the bars on its side of the boundary.
    assert hist.bump_high_pct == pytest.approx(hist.percent[hist.bins > low].sum())
    assert hist.rebound_high_pct == pytest.approx(hist.percent[hist.bins < -low].sum())
    assert hist.bump_low_pct == pytest.approx(
        hist.percent[(hist.bins > 0) & (hist.bins < low)].sum()
    )


def test_bin_width_adapts_when_the_boundary_would_fall_inside_a_bin():
    # 10 mm/s bins with a 25 mm/s boundary: 25 would sit in the middle of
    # the 20-30 mm/s bar, so the bins become 12.5 mm/s wide.
    hist = damper_histogram(_mixed_speeds(), bin_width_mps=0.010, low_speed_mps=0.025)
    assert hist.bin_width_mps == pytest.approx(0.0125)
    edges = hist.bins - hist.bin_width_mps / 2
    assert np.isclose(edges, 0.025).any()
    assert np.isclose(edges, 0.0).any()


def test_fractions_make_laps_of_different_length_comparable():
    one_lap = _mixed_speeds()
    three_laps = np.tile(one_lap, 3)
    a = damper_histogram(one_lap)
    b = damper_histogram(three_laps)
    assert a.fractions.sum() == pytest.approx(1.0)
    assert a.percent.sum() == pytest.approx(100.0)
    np.testing.assert_array_equal(b.counts, 3 * a.counts)  # raw counts differ...
    np.testing.assert_allclose(b.fractions, a.fractions)  # ...the fractions do not
    np.testing.assert_allclose(b.percent, a.percent)


def test_what_is_beyond_the_range_is_counted_apart_as_well():
    """The outermost bars pile up every faster sample: their share is known."""
    inside = _mixed_speeds()
    kerbs = np.concatenate([np.full(120, 0.35), np.full(40, -0.50)])  # beyond +-200 mm/s
    hist = damper_histogram(np.concatenate([inside, kerbs]))
    reference = damper_histogram(inside)
    total = inside.size + kerbs.size
    extra_bump = 100.0 * (120 + np.count_nonzero(inside > 0.200)) / total
    extra_rebound = 100.0 * (40 + np.count_nonzero(inside < -0.200)) / total
    assert hist.beyond_bump_pct == pytest.approx(extra_bump)
    assert hist.beyond_rebound_pct == pytest.approx(extra_rebound)
    # They are still in the outermost bins, as before: nothing else changes.
    assert int(hist.counts.sum()) == total
    assert hist.counts[-1] == reference.counts[-1] + 120
    assert hist.counts[0] == reference.counts[0] + 40
    # Taken out of those bars, what is left is their own 5 mm/s.
    own_last = hist.percent[-1] - hist.beyond_bump_pct
    assert own_last == pytest.approx(
        100.0 * np.count_nonzero((inside > 0.195) & (inside <= 0.200)) / total
    )
    # A sample exactly on the last edge is inside the range.
    edge = damper_histogram(np.array([0.200, -0.200, 0.01]))
    assert edge.beyond_bump_pct == 0.0 and edge.beyond_rebound_pct == 0.0
    assert damper_histogram(np.zeros(0)).beyond_bump_pct == 0.0


def test_damper_histogram_handles_empty_input():
    hist = damper_histogram(np.zeros(0))
    assert hist.bins.size == 0
    assert hist.bump_avg_mps == 0.0
    assert hist.rebound_avg_mps == 0.0
