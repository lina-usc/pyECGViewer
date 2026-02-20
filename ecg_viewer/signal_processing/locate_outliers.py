"""
locate_outliers.py — Locate artifacts/outliers in an IBI series.

Port of locateOutliers.m (J. Ramshur, 2010).
Supports four methods: percent, sd, thresh, median.
"""

import numpy as np
from scipy.signal import detrend as scipy_detrend


def locate_outliers(t, s, method: str,
                    opt1=None, opt2=None) -> np.ndarray:
    """
    Locate outliers in data series *s*.

    Parameters
    ----------
    t : array_like or None
        Time array (used only by the 'sd' method for detrending context;
        currently unused but kept for API compatibility).
    s : array_like
        1-D data series (e.g. IBI values in seconds).
    method : str
        'percent' — percentage filter (opt1 = limit, e.g. 20 for 20%)
        'sd'      — standard-deviation filter (opt1 = number of SDs)
        'thresh'  — threshold filter (opt1 = 'above'|'below', opt2 = value)
        'median'  — median absolute deviation filter (opt1 = tau)
    opt1, opt2 : scalar or str, optional
        Method-specific parameters (see above).

    Returns
    -------
    np.ndarray of bool
        Boolean mask; True = outlier/artifact.
    """
    s = np.asarray(s, dtype=float).ravel()

    method = method.lower()

    if method == 'percent':
        out = _percent_filter(s, opt1)
    elif method == 'sd':
        out = _sd_filter(s, opt1)
    elif method == 'thresh':
        out = _thresh_filter(s, opt1, opt2)
    elif method == 'median':
        out = _median_filter(s, opt1)
    else:
        out = np.zeros(len(s), dtype=bool)

    return out.astype(bool)


# ---------------------------------------------------------------------------
# Private sub-filters
# ---------------------------------------------------------------------------

def _percent_filter(s: np.ndarray, per_limit) -> np.ndarray:
    """
    Percentage filter: flag points where the change from the previous
    sample exceeds *per_limit* percent.

    References
    ----------
    Clifford (2002); Aubert et al. (1999).
    """
    per_limit = float(per_limit)
    if per_limit > 1.0:
        per_limit /= 100.0  # assume user passed e.g. 20, convert to 0.20

    out = np.zeros(len(s), dtype=bool)
    p_change = np.abs(np.diff(s)) / np.abs(s[:-1])
    out[1:] = p_change > per_limit
    return out


def _sd_filter(s: np.ndarray, sd_limit) -> np.ndarray:
    """
    Standard-deviation filter: flag points more than *sd_limit* SDs from
    the (linearly detrended) mean.

    References
    ----------
    Aubert et al. (1999).
    """
    sd_limit = float(sd_limit)
    s_det = scipy_detrend(s, type='linear')
    mu = s_det.mean()
    sigma = s_det.std(ddof=1)  # ddof=1 matches MATLAB std()
    if sigma == 0:
        return np.zeros(len(s), dtype=bool)
    return np.abs(s_det - mu) > sd_limit * sigma


def _thresh_filter(s: np.ndarray, direction: str, thresh) -> np.ndarray:
    """Threshold filter: flag values above or below a fixed threshold."""
    thresh = float(thresh)
    if direction == 'above':
        return s > thresh
    elif direction == 'below':
        return s < thresh
    return np.zeros(len(s), dtype=bool)


def _median_filter(s: np.ndarray, tau) -> np.ndarray:
    """
    Median absolute deviation filter.

    References
    ----------
    Thuraisingham (2006).
    """
    tau = float(tau)
    s_m = np.median(s)
    med = np.median(np.abs(s - s_m))
    if med == 0:
        # All values are identical except possible outliers — flag anything
        # that differs from the median (matches MATLAB's Inf > tau behaviour).
        return s != s_m
    D = np.abs(s - s_m) / (1.483 * med)
    return D > tau
