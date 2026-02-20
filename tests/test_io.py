"""Tests for ecg_reader and ecg_exporter."""

import tempfile
from pathlib import Path

import numpy as np
import pytest
import scipy.io

from ecg_viewer.io.ecg_reader import load_ecg
from ecg_viewer.io.ecg_exporter import export_ecg, export_ibi

SAMPLE_DIR = Path(__file__).parent.parent / "sampleData"


def test_load_mat(sample_ecg):
    """load_ecg returns a 1-D float array from the sample .mat file."""
    t, ecg, sr = load_ecg(SAMPLE_DIR / "sample_ecg.mat")
    assert ecg.ndim == 1
    assert len(ecg) > 0
    assert t.shape == ecg.shape
    assert sr > 0


def test_load_txt():
    t, ecg, sr = load_ecg(SAMPLE_DIR / "sample_ecg.txt")
    assert ecg.ndim == 1
    assert len(ecg) > 0


def test_mat_txt_approximately_equal():
    """Both file formats should yield the same signal."""
    _, ecg_mat, _ = load_ecg(SAMPLE_DIR / "sample_ecg.mat")
    _, ecg_txt, _ = load_ecg(SAMPLE_DIR / "sample_ecg.txt")
    min_len = min(len(ecg_mat), len(ecg_txt))
    np.testing.assert_allclose(ecg_mat[:min_len], ecg_txt[:min_len],
                                rtol=1e-4, atol=1e-4)


def test_export_mat_roundtrip(sample_ecg):
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test.mat"
        t = np.arange(len(sample_ecg)) / 1000.0
        export_ecg(sample_ecg, t, path)
        _, ecg2, _ = load_ecg(path)
        np.testing.assert_allclose(sample_ecg, ecg2, rtol=1e-6)


def test_export_txt_roundtrip(sample_ecg):
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test.txt"
        t = np.arange(len(sample_ecg)) / 1000.0
        export_ecg(sample_ecg, t, path)
        data = np.loadtxt(str(path))
        # %.8f gives ~1e-8 absolute precision; use atol to handle small values
        np.testing.assert_allclose(sample_ecg, data.ravel(), atol=1e-7)


def test_export_ibi_csv_roundtrip(synthetic_ibi):
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test.csv"
        export_ibi(synthetic_ibi, path)
        loaded = np.loadtxt(str(path), delimiter=',')
        np.testing.assert_allclose(synthetic_ibi, loaded, rtol=1e-4)


def test_unsupported_extension_raises():
    with pytest.raises(ValueError):
        load_ecg("file.xyz")
