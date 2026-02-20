"""
peak_detect.py — Double-threshold peak detector.

Port of peakDetect.m (J. Ramshur, 2010).

Note: all returned indices are 0-based (Python convention).
MATLAB's 1-based indices are NOT reproduced here.
"""

import numpy as np


def peak_detect(s: np.ndarray,
                th_primary: float,
                th_second: float,
                skip_win: int = 0) -> np.ndarray:
    """
    Detect peaks in signal *s* using a double-threshold hysteresis detector.

    The detector switches to a "high" state when *s* crosses upward through
    *th_primary*, then stays high until *s* drops below *th_second*.  The
    maximum of *s* within each high-state segment is recorded as a peak.

    Parameters
    ----------
    s : array_like
        1-D input signal (e.g. cross-correlation series).
    th_primary : float
        Upper (primary) threshold — triggers start of a peak search.
    th_second : float
        Lower (secondary) threshold — triggers end of a peak search.
    skip_win : int
        Minimum number of samples to skip after a detected peak (currently
        kept for API compatibility; the hysteresis logic naturally enforces
        separation).

    Returns
    -------
    np.ndarray of int
        0-based sample indices of detected peaks.
    """
    s = np.asarray(s, dtype=float)
    n = len(s)

    over_pk = (s >= th_primary).astype(np.int8)
    b = np.diff(over_pk)
    # Last sample cannot be a peak
    b = np.append(b, 0)

    # Positions where signal crosses *above* th_primary (0-based)
    s1 = np.where(b == 1)[0] + 1

    peaks = []
    x = 0  # current search position
    # Process all threshold crossings (MATLAB used len(s1)-1 which missed the
    # last peak; we include it since the while loop guards against out-of-bounds).
    for i in range(len(s1)):
        if x <= s1[i]:
            x = s1[i]
            # Walk forward until signal drops below secondary threshold
            while x + 1 < n and s[x + 1] >= th_second:
                x += 1
            # Find the maximum within [s1[i], x]
            segment = s[s1[i]: x + 1]
            local_max_idx = int(np.argmax(segment)) + s1[i]
            peaks.append(local_max_idx)

    return np.array(peaks, dtype=np.intp)
