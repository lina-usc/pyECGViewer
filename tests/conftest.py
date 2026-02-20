"""
conftest.py — Shared pytest fixtures for ECG Viewer tests.
"""

from pathlib import Path
import numpy as np
import pytest
import scipy.io

SAMPLE_DIR = Path(__file__).parent.parent / "sampleData"
TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


@pytest.fixture(scope="session")
def sample_ecg() -> np.ndarray:
    """Load the sample ECG signal (1-D amplitude array)."""
    mat = scipy.io.loadmat(str(SAMPLE_DIR / "sample_ecg.mat"))
    # Try common variable names
    for key in ("ecg", "ECG", "data"):
        if key in mat:
            return np.asarray(mat[key], dtype=float).ravel()
    keys = [k for k in mat if not k.startswith("_")]
    return np.asarray(mat[keys[0]], dtype=float).ravel()


@pytest.fixture(scope="session")
def sample_ecg_txt() -> np.ndarray:
    """Load the sample ECG from the text file."""
    data = np.loadtxt(str(SAMPLE_DIR / "sample_ecg.txt"))
    if data.ndim == 2 and data.shape[1] >= 2:
        return data[:, 1]
    return data.ravel()


@pytest.fixture(scope="session")
def sample_template() -> np.ndarray:
    """Load the sample QRS template."""
    mat = scipy.io.loadmat(str(TEMPLATE_DIR / "sample_template.mat"))
    keys = [k for k in mat if not k.startswith("_")]
    return np.asarray(mat[keys[0]], dtype=float).ravel()


@pytest.fixture
def synthetic_ecg() -> np.ndarray:
    """
    Simple synthetic ECG: 10 s at 1000 Hz with a Gaussian pulse every ~0.8 s.
    Useful for deterministic tests where exact peak positions are known.
    """
    sr = 1000
    t = np.arange(0, 10, 1 / sr)
    ecg = np.zeros_like(t)
    beat_times = np.arange(0.5, 9.5, 0.8)
    for bt in beat_times:
        idx = int(bt * sr)
        width = 10  # samples
        win = np.arange(-width, width + 1)
        gauss = np.exp(-0.5 * (win / (width / 3)) ** 2)
        lo = max(0, idx - width)
        hi = min(len(ecg), idx + width + 1)
        ecg[lo:hi] += gauss[: hi - lo]
    return ecg


@pytest.fixture
def synthetic_ibi() -> np.ndarray:
    """
    Simple IBI array: 100 beats at ~800 ms with 5% jitter.
    """
    rng = np.random.default_rng(42)
    n = 100
    ibi_dur = 0.8 + rng.normal(0, 0.04, n)
    times = np.cumsum(ibi_dur)
    return np.column_stack([times, ibi_dur])
