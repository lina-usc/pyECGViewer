"""Tests for locate_outliers.py"""

import numpy as np
import pytest
from ecg_viewer.signal_processing.locate_outliers import locate_outliers


@pytest.fixture
def clean_ibi():
    """Mostly regular IBI with one obvious outlier."""
    s = np.ones(20) * 0.8
    s[10] = 1.6   # 100% increase — always flagged by percent filter
    s[11] = 1.6
    return s


def test_percent_filter_flags_large_change(clean_ibi):
    art = locate_outliers(None, clean_ibi, 'percent', 20)
    assert art[10] or art[11], "Large change should be flagged"
    assert not art[0]


def test_sd_filter_flags_extreme_values():
    rng = np.random.default_rng(0)
    s = rng.normal(0.8, 0.02, 100)
    s[50] = 2.0  # extreme outlier
    art = locate_outliers(None, s, 'sd', 3)
    assert art[50]
    assert art.sum() < 10  # not too many flagged


def test_median_filter_flags_outlier():
    s = np.ones(30) * 0.8
    s[15] = 5.0
    art = locate_outliers(None, s, 'median', 4)
    assert art[15]
    assert not art[0]


def test_thresh_above():
    s = np.array([0.7, 0.8, 0.9, 0.3, 0.7])
    art = locate_outliers(None, s, 'thresh', 'above', 0.85)
    assert art[2]
    assert not art[0]


def test_thresh_below():
    s = np.array([0.7, 0.8, 0.9, 0.1, 0.7])
    art = locate_outliers(None, s, 'thresh', 'below', 0.15)
    assert art[3]
    assert not art[0]


def test_returns_bool_array():
    s = np.ones(10) * 0.8
    art = locate_outliers(None, s, 'sd', 3)
    assert art.dtype == bool


def test_unknown_method_returns_all_false():
    s = np.ones(10)
    art = locate_outliers(None, s, 'nonexistent_method')
    assert not art.any()


def test_percent_accepts_fractional_and_percentage():
    s = np.ones(10) * 0.8
    s[5] = 1.6
    art1 = locate_outliers(None, s, 'percent', 0.20)
    art2 = locate_outliers(None, s, 'percent', 20)
    np.testing.assert_array_equal(art1, art2)
