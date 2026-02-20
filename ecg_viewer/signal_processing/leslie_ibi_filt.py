"""
leslie_ibi_filt.py — Amplitude-based IBI outlier filter.

Port of leslie_IBIfilt.m (ECG Viewer, J. Ramshur, 2010).

Marks an IBI beat as an outlier if any ECG sample within a window
centred on that beat exceeds an amplitude threshold.
"""

import numpy as np


def leslie_ibi_filt(ecg: np.ndarray,
                    ibi: np.ndarray,
                    thr: float,
                    h_win: int,
                    sample_rate: float = 1000.0) -> np.ndarray:
    """
    Flag IBI beats whose surrounding ECG window contains a sample with
    absolute amplitude greater than *thr*.

    Parameters
    ----------
    ecg : array_like
        1-D ECG signal (amplitude values).
    ibi : array_like, shape (N, 2)
        Inter-beat interval array.  Column 0 = beat time (seconds),
        column 1 = IBI duration (seconds).
    thr : float
        Amplitude threshold.  Any |ecg| > thr within the window flags
        the beat as an outlier.
    h_win : int
        Half-window size in samples.  The window examined around each
        beat is [beat_sample - h_win, beat_sample + h_win].
    sample_rate : float
        ECG sample rate in Hz (default 1000, matching the original
        hard-coded value in leslie_IBIfilt.m).

    Returns
    -------
    np.ndarray of bool, shape (N,)
        Boolean mask; True = outlier/artifact.
    """
    ecg = np.asarray(ecg, dtype=float).ravel()
    ibi = np.asarray(ibi, dtype=float)

    n_ibi = ibi.shape[0]
    n_ecg = len(ecg)
    outliers = np.zeros(n_ibi, dtype=bool)

    # Convert beat times (seconds) to 0-based sample indices
    beats = np.round(ibi[:, 0] * sample_rate).astype(np.intp)

    # Clamp window boundaries to valid signal range
    b1 = np.clip(beats - h_win, 0, n_ecg - 1)
    b2 = np.clip(beats + h_win, 0, n_ecg - 1)

    for f in range(n_ibi):
        if np.any(np.abs(ecg[b1[f]: b2[f] + 1]) > thr):
            outliers[f] = True

    return outliers
