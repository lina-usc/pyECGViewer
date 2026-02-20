"""Tests for peak_detect.py"""

import numpy as np
from ecg_viewer.signal_processing.peak_detect import peak_detect


def _gaussians(*centers, n=600, sigma=20):
    """Generate a signal with Gaussian peaks at the given centres."""
    t = np.arange(n, dtype=float)
    s = np.zeros(n)
    for c in centers:
        s += np.exp(-0.5 * ((t - c) / sigma) ** 2)
    return s


def test_detects_single_broad_peak():
    s = _gaussians(300)
    peaks = peak_detect(s, th_primary=0.8, th_second=0.3)
    assert len(peaks) == 1
    assert abs(peaks[0] - 300) < 5


def test_detects_two_peaks():
    s = _gaussians(150, 450)
    peaks = peak_detect(s, th_primary=0.8, th_second=0.3)
    assert len(peaks) == 2
    assert abs(peaks[0] - 150) < 10
    assert abs(peaks[1] - 450) < 10


def test_detects_multiple_peaks():
    s = _gaussians(100, 300, 500)
    peaks = peak_detect(s, th_primary=0.8, th_second=0.3)
    assert len(peaks) == 3
    assert all(0 <= p < 600 for p in peaks)


def test_no_peaks_below_threshold():
    s = np.ones(20) * 0.5
    peaks = peak_detect(s, th_primary=0.9, th_second=0.8)
    assert len(peaks) == 0


def test_returns_0based_indices(synthetic_ecg):
    """Peak indices must be valid 0-based indices into the signal."""
    peaks = peak_detect(synthetic_ecg, th_primary=0.5, th_second=0.2)
    assert all(0 <= p < len(synthetic_ecg) for p in peaks)


def test_hysteresis_prevents_double_detection():
    """A single broad peak should yield exactly one detection."""
    t = np.arange(600, dtype=float)
    s = np.exp(-0.5 * ((t - 300) / 30) ** 2)
    peaks = peak_detect(s, th_primary=0.8, th_second=0.3)
    assert len(peaks) == 1


def test_peak_at_correct_maximum():
    """Detected peak index should coincide with the signal maximum."""
    s = _gaussians(200, 400)
    peaks = peak_detect(s, th_primary=0.8, th_second=0.3)
    assert len(peaks) == 2
    assert peaks[0] == np.argmax(s[:300])
    assert peaks[1] == np.argmax(s[300:]) + 300
