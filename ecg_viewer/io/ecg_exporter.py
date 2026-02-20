"""
ecg_exporter.py — Export ECG and IBI data to various file formats.

Mirrors the export functionality in ecgViewer.m (J. Ramshur, 2010).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import scipy.io


def export_ecg(ecg: np.ndarray,
               time_axis: np.ndarray,
               file_path: str | Path,
               window_only: bool = False,
               x1: int = 0,
               x2: int | None = None) -> None:
    """
    Export ECG data to *file_path*.

    Supported formats
    -----------------
    .mat — MATLAB data file (variable 'ecg').
    .txt — tab-delimited text (amplitude only).
    .csv — comma-delimited text (amplitude only).
    .dat — raw int16 binary.

    Parameters
    ----------
    ecg : array_like
        1-D ECG signal.
    time_axis : array_like
        Corresponding time values (seconds).
    file_path : str or Path
    window_only : bool
        If True, export only the samples between *x1* and *x2*.
    x1, x2 : int
        Sample indices for the export window (0-based).
    """
    ecg = np.asarray(ecg, dtype=float).ravel()
    time_axis = np.asarray(time_axis, dtype=float).ravel()
    file_path = Path(file_path)

    if x2 is None:
        x2 = len(ecg)

    if window_only:
        ecg = ecg[x1:x2]
        time_axis = time_axis[x1:x2]

    ext = file_path.suffix.lower()

    if ext == '.mat':
        scipy.io.savemat(str(file_path), {'ecg': ecg, 'time': time_axis})
    elif ext == '.txt':
        np.savetxt(str(file_path), ecg, fmt='%.8f', delimiter='\t')
    elif ext == '.csv':
        np.savetxt(str(file_path), ecg, fmt='%.8f', delimiter=',')
    elif ext == '.dat':
        ecg.astype(np.int16).tofile(str(file_path))
    else:
        raise ValueError(
            f"Unsupported export format '{ext}'. "
            "Supported: .mat, .txt, .csv, .dat"
        )


def export_ibi(ibi: np.ndarray,
               file_path: str | Path,
               window_only: bool = False,
               x1: int = 0,
               x2: int | None = None) -> None:
    """
    Export IBI data to *file_path*.

    Supported formats
    -----------------
    .ibi / .txt / .csv — comma-delimited text (time_s, ibi_s columns).
    .mat — MATLAB data file (variable 'ibi').

    Parameters
    ----------
    ibi : array_like, shape (N, 2)
        IBI array: column 0 = beat time (s), column 1 = IBI (s).
    file_path : str or Path
    window_only : bool
        If True, export only rows *x1* to *x2*.
    x1, x2 : int
        Row indices for the export window (0-based).
    """
    ibi = np.asarray(ibi, dtype=float)
    if ibi.ndim == 1:
        ibi = ibi.reshape(-1, 1)
    file_path = Path(file_path)

    if x2 is None:
        x2 = ibi.shape[0]

    if window_only:
        ibi = ibi[x1:x2]

    ext = file_path.suffix.lower()

    if ext in ('.ibi', '.txt', '.csv'):
        np.savetxt(str(file_path), ibi, fmt='%.4f', delimiter=',')
    elif ext == '.mat':
        scipy.io.savemat(str(file_path), {'ibi': ibi})
    else:
        raise ValueError(
            f"Unsupported IBI export format '{ext}'. "
            "Supported: .ibi, .txt, .csv, .mat"
        )
