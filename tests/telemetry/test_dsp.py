"""The numpy replacements give SciPy's numbers (OPT-05)."""

from __future__ import annotations

import numpy as np
import pytest

from lfs_telemetry.telemetry.dsp import gaussian_smooth, welch_psd

ndimage = pytest.importorskip("scipy.ndimage")
signal = pytest.importorskip("scipy.signal")


@pytest.mark.parametrize("wrap", [False, True])
@pytest.mark.parametrize("sigma", [0.3, 1.0, 2.5, 4.0, 17.0])
@pytest.mark.parametrize("size", [1, 2, 7, 64, 403])
def test_gaussian_smooth_matches_scipy(size, sigma, wrap):
    rng = np.random.default_rng(size * 1000 + int(sigma * 10))
    values = rng.normal(size=size).cumsum()
    expected = ndimage.gaussian_filter1d(values, sigma=sigma, mode="wrap" if wrap else "nearest")
    result = gaussian_smooth(values, sigma, wrap=wrap)
    assert result.shape == values.shape
    np.testing.assert_allclose(result, expected, rtol=1e-12, atol=1e-12)


def test_gaussian_smooth_edge_cases():
    values = np.array([1.0, 5.0, 2.0])
    for sigma in (0.0, -1.0, 0.1):  # 0.1: the kernel radius rounds to zero
        result = gaussian_smooth(values, sigma)
        np.testing.assert_array_equal(result, values)
        assert result is not values
    assert gaussian_smooth([], 2.0).size == 0
    # A constant stays constant, with either treatment of the ends.
    np.testing.assert_allclose(gaussian_smooth(np.full(10, 3.5), 2.0), 3.5)
    np.testing.assert_allclose(gaussian_smooth(np.full(10, 3.5), 2.0, wrap=True), 3.5)
    # Periodic: the smoothed lap closes on itself, the held-ends one does not.
    ramp = np.arange(50.0)
    assert gaussian_smooth(ramp, 3.0, wrap=True)[0] > gaussian_smooth(ramp, 3.0)[0] + 1.0
    with pytest.raises(ValueError):
        gaussian_smooth(np.zeros((2, 2)), 1.0)


@pytest.mark.parametrize("nperseg", [16, 64, 255, 256])
@pytest.mark.parametrize("size", [16, 100, 257, 1000, 4096])
def test_welch_psd_matches_scipy(size, nperseg):
    rng = np.random.default_rng(size + nperseg)
    t = np.arange(size) / 100.0
    x = np.sin(2 * np.pi * 3.0 * t) + 0.3 * rng.normal(size=size) + 5.0
    n = min(nperseg, size)
    f_expected, p_expected = signal.welch(x, fs=100.0, nperseg=n)
    f, p = welch_psd(x, fs=100.0, nperseg=nperseg)
    np.testing.assert_allclose(f, f_expected, rtol=0, atol=1e-12)
    np.testing.assert_allclose(p, p_expected, rtol=1e-10, atol=1e-14)


def test_welch_psd_finds_the_dominant_frequency_and_handles_no_data():
    t = np.arange(2000) / 100.0
    f, p = welch_psd(np.sin(2 * np.pi * 2.5 * t), fs=100.0, nperseg=256)
    assert f[np.argmax(p)] == pytest.approx(2.5, abs=100.0 / 256)
    f, p = welch_psd([], fs=100.0)
    assert f.size == 0 and p.size == 0
    with pytest.raises(ValueError):
        welch_psd(np.zeros((2, 2)))
