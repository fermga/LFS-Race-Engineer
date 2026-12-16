"""Small signal-processing helpers in plain numpy.

They replace the two SciPy functions the project used outside
``scipy.spatial``: ``scipy.ndimage.gaussian_filter1d`` and
``scipy.signal.welch``. Importing those brought several hundred SciPy
modules and tens of megabytes of binaries into the installed application
for a few lines of arithmetic. Each function here returns the same numbers
as the SciPy one called with the same arguments (the tests compare them).
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

__all__ = ["gaussian_smooth", "welch_psd"]


def gaussian_smooth(
    values: npt.ArrayLike, sigma: float, *, wrap: bool = False, truncate: float = 4.0
) -> np.ndarray:
    """Smooth a 1-D signal with a Gaussian kernel of standard deviation ``sigma``.

    ``sigma`` is in samples. With ``wrap`` the signal is treated as periodic
    (a closed lap); otherwise the first and last values are held beyond the
    ends. The kernel is cut at ``truncate`` standard deviations.

    Equivalent to ``scipy.ndimage.gaussian_filter1d(values, sigma,
    mode="wrap" if wrap else "nearest", truncate=truncate)``.
    """
    data = np.asarray(values, dtype=float)
    if data.ndim != 1:
        raise ValueError("gaussian_smooth needs a one-dimensional signal")
    if data.size == 0 or not sigma > 0:
        return data.copy()
    radius = int(truncate * float(sigma) + 0.5)
    if radius == 0:
        return data.copy()
    offsets = np.arange(-radius, radius + 1, dtype=float)
    kernel = np.exp(-0.5 / (float(sigma) * float(sigma)) * offsets**2)
    kernel /= kernel.sum()
    padded = np.pad(data, radius, mode="wrap" if wrap else "edge")
    # The kernel is symmetric, so convolution and correlation are the same.
    return np.convolve(padded, kernel, mode="valid")


def welch_psd(
    signal: npt.ArrayLike, fs: float = 1.0, nperseg: int = 256
) -> tuple[np.ndarray, np.ndarray]:
    """Power spectral density of a 1-D signal by Welch's method.

    Segments of ``nperseg`` samples overlapping by half, each with its mean
    removed and a periodic Hann window, averaged; one-sided density
    (signal units squared per hertz). Returns ``(frequencies_hz, psd)``.

    Equivalent to ``scipy.signal.welch(signal, fs=fs, nperseg=nperseg)``
    with its defaults. A signal shorter than ``nperseg`` is taken as a
    single segment.
    """
    data = np.asarray(signal, dtype=float)
    if data.ndim != 1:
        raise ValueError("welch_psd needs a one-dimensional signal")
    if data.size == 0:
        return np.zeros(0), np.zeros(0)
    n = int(min(nperseg, data.size))
    if n < 1:
        raise ValueError("nperseg must be at least 1")
    overlap = n // 2
    step = n - overlap
    count = (data.size - overlap) // step
    starts = np.arange(count) * step
    segments = data[starts[:, None] + np.arange(n)[None, :]]
    segments = segments - segments.mean(axis=1, keepdims=True)
    window = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(n) / n)
    spectrum = np.fft.rfft(segments * window, axis=1)
    psd = (spectrum.real**2 + spectrum.imag**2) / (float(fs) * float((window * window).sum()))
    # One-sided: every bin but DC (and Nyquist when n is even) counts twice.
    if n % 2 == 0:
        psd[:, 1:-1] *= 2.0
    else:
        psd[:, 1:] *= 2.0
    return np.fft.rfftfreq(n, d=1.0 / float(fs)), psd.mean(axis=0)
