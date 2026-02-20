"""
ecg_reader.py — Load ECG data from .mat or .txt files.

Mirrors the file-loading logic in ecgViewer.m (J. Ramshur, 2010).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import scipy.io


def load_ecg(file_path: str | Path,
             sample_rate: float = 1000.0,
             start_sec: float = 0.0,
             length_sec: float = 0.0) -> tuple[np.ndarray, np.ndarray, float]:
    """
    Load an ECG file and return (time_axis, ecg, sample_rate).

    Supported formats
    -----------------
    .mat — MATLAB data file.  The function searches for a variable named
           'ecg' or 'ECG', or falls back to the first non-metadata variable.
    .txt / .dat / .csv — whitespace- or comma-delimited text.

    The loaded data may be:
    - 1-column: amplitude only → time axis generated from sample_rate.
    - 2-column: [time (s), amplitude] → time axis taken from column 0.

    Parameters
    ----------
    file_path : str or Path
        Path to the ECG file.
    sample_rate : float
        Nominal sample rate in Hz (used when the file contains no time column,
        and for segment extraction when start_sec / length_sec are given).
    start_sec : float
        Custom start time in seconds (0 = beginning of file).
    length_sec : float
        Segment length in seconds (0 = whole file).

    Returns
    -------
    time_axis : np.ndarray, shape (N,)
        Time values in seconds.
    ecg : np.ndarray, shape (N,)
        ECG amplitude values.
    sample_rate : float
        Effective sample rate (may be inferred from the time column).
    """
    file_path = Path(file_path)
    ext = file_path.suffix.lower()

    if ext == '.mat':
        time_axis, ecg, sample_rate = _load_mat(file_path, sample_rate)
    elif ext in ('.txt', '.dat', '.csv'):
        time_axis, ecg, sample_rate = _load_text(file_path, sample_rate)
    else:
        raise ValueError(
            f"Unsupported file extension '{ext}'. "
            "Supported: .mat, .txt, .dat, .csv"
        )

    # Apply custom start / length segment
    if start_sec > 0 or length_sec > 0:
        start_idx = int(round(start_sec * sample_rate))
        if length_sec > 0:
            end_idx = start_idx + int(round(length_sec * sample_rate))
        else:
            end_idx = len(ecg)
        start_idx = max(0, start_idx)
        end_idx = min(len(ecg), end_idx)
        time_axis = time_axis[start_idx:end_idx]
        ecg = ecg[start_idx:end_idx]

    return time_axis, ecg, sample_rate


def _load_mat(file_path: Path,
              sample_rate: float) -> tuple[np.ndarray, np.ndarray, float]:
    """Load a MATLAB .mat file."""
    mat = scipy.io.loadmat(str(file_path))

    data = None
    for key in ('ecg', 'ECG', 'data', 'signal'):
        if key in mat:
            data = mat[key]
            break

    if data is None:
        # Fall back to first non-metadata variable
        keys = [k for k in mat if not k.startswith('_')]
        if not keys:
            raise ValueError(f"No usable variable found in {file_path}.")
        data = mat[keys[0]]

    data = np.asarray(data, dtype=float).squeeze()

    return _split_columns(data, sample_rate)


def _load_text(file_path: Path,
               sample_rate: float) -> tuple[np.ndarray, np.ndarray, float]:
    """Load a whitespace- or comma-delimited text file."""
    # Auto-detect delimiter by peeking at the first non-empty line
    with open(file_path, 'r') as fh:
        first_line = fh.readline()
    delimiter = ',' if ',' in first_line else None
    data = np.loadtxt(str(file_path), delimiter=delimiter)
    data = data.squeeze()
    return _split_columns(data, sample_rate)


def _split_columns(data: np.ndarray,
                   sample_rate: float
                   ) -> tuple[np.ndarray, np.ndarray, float]:
    """
    Split a 1- or 2-column array into (time_axis, ecg, sample_rate).
    Infers sample_rate from the time column when possible.
    """
    if data.ndim == 1 or (data.ndim == 2 and data.shape[1] == 1):
        ecg = data.ravel()
        time_axis = np.arange(len(ecg)) / sample_rate
    elif data.ndim == 2 and data.shape[1] >= 2:
        time_axis = data[:, 0]
        ecg = data[:, 1]
        # Infer sample rate from time column (avoid division by zero)
        dt = np.median(np.diff(time_axis))
        if dt > 0:
            sample_rate = 1.0 / dt
    else:
        raise ValueError(
            f"Unexpected data shape {data.shape}. "
            "Expected 1-D vector or 2-column matrix."
        )

    return time_axis, ecg, float(sample_rate)
