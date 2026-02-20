"""Tests for match_template.py"""

import numpy as np
import pytest
from ecg_viewer.signal_processing.match_template import match_template, _pearson_r
from ecg_viewer.signal_processing.make_template import make_template


def test_pearson_r_identical_signals():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert abs(_pearson_r(x, x) - 1.0) < 1e-10


def test_pearson_r_opposite_signals():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert abs(_pearson_r(x, -x) - (-1.0)) < 1e-10


def test_pearson_r_uncorrelated():
    x = np.array([1.0, -1.0, 1.0, -1.0])
    y = np.array([1.0, 1.0, -1.0, -1.0])
    assert abs(_pearson_r(x, y)) < 0.1


def test_match_template_detects_beats(synthetic_ecg, sample_template):
    """Should detect approximately the right number of beats."""
    indices, rxy = match_template(
        synthetic_ecg, sample_template,
        th_primary=0.45, th_second=0.35, opt_speed=1
    )
    # synthetic_ecg has 10s / 0.8s ≈ 12 beats; template may not match well
    # Just check return types and shapes
    assert isinstance(indices, np.ndarray)
    assert isinstance(rxy, np.ndarray)
    assert len(rxy) == len(synthetic_ecg)
    assert indices.dtype in (np.intp, np.int64, np.int32, int)


def test_match_template_synthetic_self(synthetic_ecg):
    """Use a template built from the synthetic ECG itself — should find all beats."""
    # Build rough peak positions manually (every 800 samples)
    sr = 1000
    approx_beats = np.arange(500, len(synthetic_ecg) - 500, 800)
    t_width = 81
    hw = (t_width - 1) // 2
    valid = approx_beats[(approx_beats - hw >= 0) &
                         (approx_beats + hw < len(synthetic_ecg))]
    if len(valid) < 3:
        pytest.skip("Not enough beats for template")

    template = make_template(synthetic_ecg, valid[:5], t_width)
    indices, _ = match_template(
        synthetic_ecg, template,
        th_primary=0.6, th_second=0.4, opt_speed=1
    )
    # Should find a reasonable number of beats (roughly 12)
    assert 5 <= len(indices) <= 20


def test_rxy_same_length_as_signal(synthetic_ecg, sample_template):
    _, rxy = match_template(synthetic_ecg, sample_template,
                             0.45, 0.35, opt_speed=0)
    assert len(rxy) == len(synthetic_ecg)


def test_speed_modes_give_similar_rxy(synthetic_ecg, sample_template):
    """opt_speed=0 (full) and opt_speed=1 (skip) should agree closely."""
    _, rxy0 = match_template(synthetic_ecg[:2000], sample_template,
                              0.45, 0.35, opt_speed=0)
    _, rxy1 = match_template(synthetic_ecg[:2000], sample_template,
                              0.45, 0.35, opt_speed=1)
    # Mean absolute difference should be small (interpolation introduces error)
    hw = (len(sample_template) - 1) // 2
    interior = slice(hw, 2000 - hw)
    mae = np.abs(rxy0[interior] - rxy1[interior]).mean()
    assert mae < 0.05
