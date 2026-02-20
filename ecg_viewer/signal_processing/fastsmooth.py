"""
fastsmooth.py — Running-average signal smoothing.

Port of fastsmooth.m (T. C. O'Haver, May 2008), as used in ECG Viewer
(J. Ramshur, 2010).
"""

import numpy as np


def _sa(y: np.ndarray, w: int, ends: bool) -> np.ndarray:
    """Single-pass sliding average of width w."""
    w = int(round(w))
    if w < 1:
        return y.copy()
    kernel = np.ones(w) / w
    # 'full' convolution then trim to original length, aligned to match
    # MATLAB's centred running-sum (shift by halfw-1).
    halfw = int(round(w / 2))
    conv = np.convolve(y, kernel, mode='full')
    smooth = conv[halfw - 1: halfw - 1 + len(y)]

    if ends:
        start = (w + 1) // 2
        smooth[0] = (y[0] + y[1]) / 2.0
        for k in range(1, start):
            smooth[k] = y[:2 * k].mean()
            if len(y) - k - 1 >= 0:
                smooth[-(k + 1)] = y[-(2 * k):].mean()
        smooth[-1] = (y[-1] + y[-2]) / 2.0
    else:
        # Zero the boundary region where the sliding window is partial.
        # MATLAB's running-sum loop leaves these positions as 0.
        n_zero = halfw - 1
        if n_zero > 0:
            smooth[:n_zero] = 0.0
            smooth[-n_zero:] = 0.0

    return smooth


def fastsmooth(y: np.ndarray, w: int,
               smooth_type: int = 1,
               ends: bool = False) -> np.ndarray:
    """
    Smooth signal y with a running average of width w.

    Parameters
    ----------
    y : array_like
        Input 1-D signal.
    w : int
        Smooth width (samples).
    smooth_type : int
        1 = rectangular (single pass)
        2 = triangular (two passes)
        3 = pseudo-Gaussian (three passes)
    ends : bool
        If True, taper the ends of the signal with progressively smaller
        smooths (matches MATLAB ends=1). If False, ends are zero-padded.

    Returns
    -------
    np.ndarray
        Smoothed signal, same length as y.
    """
    y = np.asarray(y, dtype=float).ravel()
    if smooth_type == 1:
        return _sa(y, w, ends)
    elif smooth_type == 2:
        return _sa(_sa(y, w, ends), w, ends)
    elif smooth_type == 3:
        return _sa(_sa(_sa(y, w, ends), w, ends), w, ends)
    return y.copy()
