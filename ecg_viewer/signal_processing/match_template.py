"""
match_template.py — Template-matching QRS beat detector.

Port of matchTemplate.m (J. Ramshur, 2010).

The algorithm slides a window across the signal and computes the Pearson
correlation between the window and the template at each position.  Peaks in
the resulting correlation series are detected with peak_detect().

All returned indices are 0-based (Python convention).
"""

from __future__ import annotations

import numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed

from .peak_detect import peak_detect


# ---------------------------------------------------------------------------
# Internal correlation helper (matches crosscorr.c exactly)
# ---------------------------------------------------------------------------

def _pearson_r(x: np.ndarray, y: np.ndarray) -> float:
    """
    Pearson correlation coefficient between vectors *x* and *y*.

    Equivalent to the crosscorr.c MEX function:
        rxy = sum_coproduct / sqrt(sum_sq_x * sum_sq_y)
    where deviations are taken from the respective means.
    """
    xm = x - x.mean()
    ym = y - y.mean()
    denom = np.sqrt((xm * xm).sum() * (ym * ym).sum())
    if denom == 0.0:
        return 0.0
    return float((xm * ym).sum() / denom)


# ---------------------------------------------------------------------------
# Worker for parallel execution
# ---------------------------------------------------------------------------

def _corr_worker(args):
    """Top-level function (needed for ProcessPoolExecutor pickling)."""
    segment, template = args
    return _pearson_r(segment, template)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def match_template(signal: np.ndarray,
                   template: np.ndarray,
                   th_primary: float,
                   th_second: float,
                   opt_refine: bool = False,
                   opt_speed: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """
    Detect QRS complexes by sliding-window cross-correlation.

    Parameters
    ----------
    signal : array_like
        1-D ECG signal (filtered or unfiltered).
    template : array_like
        1-D template waveform.
    th_primary : float
        Primary (upper) detection threshold (0–1, fraction of normalised rxy).
    th_second : float
        Secondary (lower) detection threshold (0–1).
    opt_refine : bool
        If True, refine each detected beat location to the nearest true peak
        in the original signal within ±10 samples.
    opt_speed : int
        0 — full loop, every sample, using _pearson_r (slowest, most accurate)
        1 — skip every 3 samples + linear interpolation (default, recommended)
        2 — parallel (ProcessPoolExecutor), every sample

    Returns
    -------
    indices : np.ndarray of int
        0-based sample positions of detected beats.
    rxy : np.ndarray of float
        Cross-correlation series (same length as *signal*).
    """
    signal = np.asarray(signal, dtype=float).ravel()
    template = np.asarray(template, dtype=float).ravel()

    n = len(signal)
    m = len(template)
    hw = (m - 1) // 2   # half-width of template

    rxy = np.zeros(n, dtype=float)

    # -- compute correlation series ------------------------------------------
    if opt_speed == 0:
        # Full loop — every sample
        for i in range(hw, n - hw):
            rxy[i] = _pearson_r(signal[i - hw: i + hw + 1], template)

    elif opt_speed == 1:
        # Skip every di samples then interpolate
        di = 3
        sample_positions = list(range(hw, n - hw, di))
        vals = [_pearson_r(signal[i - hw: i + hw + 1], template)
                for i in sample_positions]
        full_idx = np.arange(n)
        rxy = np.interp(full_idx, sample_positions, vals,
                        left=0.0, right=0.0)

    elif opt_speed == 2:
        # Parallel — all samples via ProcessPoolExecutor
        sample_positions = list(range(hw, n - hw))
        args = [(signal[i - hw: i + hw + 1].copy(), template)
                for i in sample_positions]
        with ProcessPoolExecutor() as executor:
            results = list(executor.map(_corr_worker, args))
        for idx, r in zip(sample_positions, results):
            rxy[idx] = r

    # -- detect peaks in rxy -------------------------------------------------
    indices = peak_detect(rxy, th_primary, th_second, skip_win=10)

    # -- optional refinement against original signal -------------------------
    if opt_refine and len(indices) > 0:
        refine_dx = 10
        for k, idx in enumerate(indices):
            lo = max(0, idx - refine_dx)
            hi = min(n, idx + refine_dx + 1)
            local_max = lo + int(np.argmax(signal[lo:hi]))
            indices[k] = local_max

    return indices, rxy
