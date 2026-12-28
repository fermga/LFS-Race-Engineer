"""How much grip a car showed in a recorded session.

LFS does not expose tyre coefficients directly, and mod-car ``.vob`` files
are encrypted. The only reliable cross-car estimator we have is the
telemetry itself. This module estimates, from the table of
:func:`.observables.observe_window`:

* ``mu_lat``  — peak lateral grip coefficient (a_lat,max / g)
* ``mu_long`` — peak combined longitudinal grip (max of |a_long|/g over
  high-throttle and high-brake samples)
* the slope of the lateral one over v², the downforce of the car

for the ``mu_lat``, ``mu_long`` and ``mu_lat_aero_k`` of ``cars.json``. The
mass and its distribution are measured at rest
(:class:`.car_calibration.RestCalibrator`).

The estimator uses a high percentile (default 98th) instead of the raw
maximum to suppress single-frame outliers (curb hits, contacts).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .constants import GRAVITY


def _percentile(arr: np.ndarray, q: float) -> float:
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return float("nan")
    return float(np.percentile(arr, q))


def estimate_mu_lat(
    df: pd.DataFrame, *, speed_min_ms: float = 8.0, percentile: float = 98.0
) -> float:
    """Estimate the peak lateral grip coefficient from telemetry.

    Uses ``|lat_accel| / g`` at samples where the car is moving and the
    driver is not on the brakes hard (so the lateral budget is full).
    """
    if "lat_accel" not in df:
        return float("nan")
    mask = np.ones(len(df), dtype=bool)
    if "speed_ms" in df:
        mask &= df["speed_ms"].to_numpy() >= speed_min_ms
    if "brake" in df:
        mask &= df["brake"].to_numpy() < 0.5
    if not mask.any():
        return float("nan")
    a = np.abs(df.loc[mask, "lat_accel"].to_numpy()) / GRAVITY
    return _percentile(a, percentile)


def estimate_mu_long(
    df: pd.DataFrame, *, speed_min_ms: float = 8.0, percentile: float = 98.0
) -> float:
    """Estimate the peak longitudinal grip coefficient from telemetry.

    Considers both braking (deceleration) and traction (acceleration) and
    returns the larger of the two percentiles. We require low lateral
    activity so we sample (close to) pure-longitudinal events.
    """
    if "long_accel" not in df:
        return float("nan")
    mask = np.ones(len(df), dtype=bool)
    if "speed_ms" in df:
        mask &= df["speed_ms"].to_numpy() >= speed_min_ms
    if "lat_accel" in df:
        mask &= np.abs(df["lat_accel"].to_numpy()) / GRAVITY < 0.4
    if not mask.any():
        return float("nan")
    a = df.loc[mask, "long_accel"].to_numpy() / GRAVITY
    decel = _percentile(np.abs(a[a < 0]), percentile)
    accel = _percentile(a[a > 0], percentile)
    candidates = [v for v in (decel, accel) if np.isfinite(v)]
    if not candidates:
        return float("nan")
    return max(candidates)


def estimate_mu_lat_curve(
    df: pd.DataFrame,
    *,
    speed_min_ms: float = 8.0,
    percentile: float = 98.0,
    n_bins: int = 8,
    min_per_bin: int = 30,
) -> tuple[float, float, int]:
    """Fit μ_lat(v) ≈ μ0 + k·v² from telemetry.

    Bins samples by speed, takes the high percentile of |a_y|/g per bin
    to estimate the *peak* μ at that speed, then linear-regresses against
    v². Returns ``(mu0, k, n_used_bins)``. ``k`` is in (m/s)⁻².

    Falls back to ``(estimate_mu_lat(df), 0.0, 0)`` if there are fewer
    than 3 usable bins (so non-aero cars stay flat).
    """
    if "lat_accel" not in df or "speed_ms" not in df:
        return (estimate_mu_lat(df, percentile=percentile), 0.0, 0)
    speed = df["speed_ms"].to_numpy()
    a_lat = np.abs(df["lat_accel"].to_numpy()) / GRAVITY
    brake = df["brake"].to_numpy() if "brake" in df else np.zeros(len(df))
    mask = (speed >= speed_min_ms) & (brake < 0.5) & np.isfinite(a_lat)
    if mask.sum() < min_per_bin * 3:
        return (estimate_mu_lat(df, percentile=percentile), 0.0, 0)
    speed = speed[mask]
    a_lat = a_lat[mask]
    v_lo, v_hi = float(speed.min()), float(speed.max())
    if v_hi - v_lo < 10.0:
        return (estimate_mu_lat(df, percentile=percentile), 0.0, 0)
    edges = np.linspace(v_lo, v_hi, n_bins + 1)
    v_centres = []
    mu_peaks = []
    for i in range(n_bins):
        # Close the rightmost bin on both ends so the fastest sample
        # (speed == v_hi) isn't dropped from the aero fit.
        if i == n_bins - 1:
            m = (speed >= edges[i]) & (speed <= edges[i + 1])
        else:
            m = (speed >= edges[i]) & (speed < edges[i + 1])
        if m.sum() < min_per_bin:
            continue
        v_centres.append(0.5 * (edges[i] + edges[i + 1]))
        mu_peaks.append(_percentile(a_lat[m], percentile))
    if len(v_centres) < 3:
        return (estimate_mu_lat(df, percentile=percentile), 0.0, 0)
    v_arr = np.asarray(v_centres)
    mu_arr = np.asarray(mu_peaks)
    # Linear regression mu = mu0 + k * v²; clamp k to be non-negative
    # (negative k means tyres losing grip at speed → not the aero model
    # we want; in that case fall back to constant μ).
    v2 = v_arr**2
    slope, intercept = np.polyfit(v2, mu_arr, 1)
    if slope < 0:
        return (float(np.mean(mu_arr)), 0.0, len(v_centres))
    return (float(intercept), float(slope), len(v_centres))
