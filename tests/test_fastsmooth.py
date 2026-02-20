"""Tests for fastsmooth.py"""

import numpy as np
import pytest
from ecg_viewer.signal_processing.fastsmooth import fastsmooth


def test_output_same_length():
    y = np.random.default_rng(0).standard_normal(200)
    out = fastsmooth(y, 5, smooth_type=1)
    assert len(out) == len(y)


def test_rectangular_known_values():
    """fastsmooth([1 1 1 10 10 10 1 1 1 1], 3) ≈ [0 1 4 7 10 7 4 1 1 0] (MATLAB example)"""
    y = np.array([1, 1, 1, 10, 10, 10, 1, 1, 1, 1], dtype=float)
    expected = np.array([0, 1, 4, 7, 10, 7, 4, 1, 1, 0], dtype=float)
    out = fastsmooth(y, 3, smooth_type=1, ends=False)
    np.testing.assert_allclose(out, expected, atol=0.1)


def test_triangular_smoother_than_rectangular():
    rng = np.random.default_rng(42)
    y = rng.standard_normal(500)
    rect = fastsmooth(y, 11, smooth_type=1)
    tri = fastsmooth(y, 11, smooth_type=2)
    # Triangular should have smaller standard deviation (smoother)
    assert tri.std() <= rect.std()


def test_three_types_run_without_error():
    y = np.ones(100)
    for t in (1, 2, 3):
        out = fastsmooth(y, 5, smooth_type=t)
        assert len(out) == 100


def test_flat_signal_unchanged():
    y = np.ones(50) * 3.14
    out = fastsmooth(y, 5, smooth_type=1, ends=True)
    np.testing.assert_allclose(out, y, atol=1e-10)
