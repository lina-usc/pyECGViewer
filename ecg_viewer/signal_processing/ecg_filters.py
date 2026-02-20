"""
ecg_filters.py — ECG signal filtering pipeline.

Implements the two filtering methods available in ECG Viewer:
  1. FastSmooth — high-pass baseline removal + optional low-pass smoothing.
  2. Wavelet    — discrete wavelet decomposition with selective sub-band removal.

Ported from the inner filterEcg() function in ecgViewer.m (J. Ramshur, 2010).
Wavelet functionality requires PyWavelets (pip install PyWavelets).
"""

from __future__ import annotations

import numpy as np

from .fastsmooth import fastsmooth


# ---------------------------------------------------------------------------
# FastSmooth-based filter
# ---------------------------------------------------------------------------

def filter_ecg_fastsmooth(ecg: np.ndarray,
                           hp_span: int,
                           lp_span: int,
                           smooth_type: int = 2,
                           replace_nan: bool = True) -> np.ndarray:
    """
    Band-pass filter an ECG using running-average (fastsmooth) operations.

    A high-pass effect is achieved by subtracting a wide running average
    (the estimated baseline) from the signal.  An optional low-pass is then
    applied by a second, narrower running average.

    Parameters
    ----------
    ecg : array_like
        1-D ECG signal.
    hp_span : int
        Width (samples) of the high-pass baseline smoother.  Set to 0 to
        skip the high-pass step.
    lp_span : int
        Width (samples) of the low-pass smoother.  Set to 0 to skip.
    smooth_type : int
        Smooth kernel type passed to fastsmooth() (1=rect, 2=tri, 3=gauss).
    replace_nan : bool
        If True, replace any NaN values with 0 after filtering.

    Returns
    -------
    np.ndarray
        Filtered ECG, same length as input.
    """
    ecg = np.asarray(ecg, dtype=float).ravel()

    if hp_span > 0:
        baseline = fastsmooth(ecg, int(hp_span), smooth_type, ends=True)
        ecg = ecg - baseline

    if lp_span > 0:
        ecg = fastsmooth(ecg, int(lp_span), smooth_type, ends=True)

    if replace_nan:
        ecg = np.where(np.isnan(ecg), 0.0, ecg)

    return ecg


# ---------------------------------------------------------------------------
# Wavelet filter
# ---------------------------------------------------------------------------

def filter_ecg_wavelet(ecg: np.ndarray,
                       wavelet_name: str,
                       level: int,
                       remove_subbands: list[int],
                       replace_nan: bool = True) -> np.ndarray:
    """
    Filter an ECG using discrete wavelet decomposition.

    Selected detail sub-bands and (always) the approximation coefficient
    are zeroed before reconstruction, matching the behaviour of MATLAB's
    wthcoef() calls in ecgViewer.m.

    Sub-band numbering follows the MATLAB convention used in ecgViewer.m:
      - Sub-band 1 = the coarsest detail (D_level), i.e. coeffs[1] in pywt.
      - Sub-band *level* = the finest detail (D_1), i.e. coeffs[-1] in pywt.
      - Sub-band 0 (or *level*+1) = approximation — always removed.

    Parameters
    ----------
    ecg : array_like
        1-D ECG signal.
    wavelet_name : str
        PyWavelets wavelet name, e.g. 'db4', 'sym4', 'coif2'.
    level : int
        Decomposition level (matches MATLAB waveLevel).
    remove_subbands : list of int
        1-based MATLAB sub-band numbers to zero out (detail bands).
        The approximation is always zeroed regardless of this list.
    replace_nan : bool
        If True, replace any NaN in the reconstruction with 0.

    Returns
    -------
    np.ndarray
        Filtered ECG, same length as input.

    Notes
    -----
    PyWavelets wavedec returns:
        [cA_N, cD_N, cD_{N-1}, ..., cD_1]
      index 0 = approximation (coarsest)
      index 1 = detail D_N (coarsest detail)
      index k = detail D_{N-k+1}

    MATLAB sub-band i corresponds to pywt coeffs index i, *except* the
    approximation which is coeffs[0].  So MATLAB sub-band 1 → coeffs[1],
    sub-band 2 → coeffs[2], etc.
    """
    try:
        import pywt
    except ImportError as exc:
        raise ImportError(
            "PyWavelets is required for wavelet filtering. "
            "Install it with: pip install PyWavelets"
        ) from exc

    ecg = np.asarray(ecg, dtype=float).ravel()
    orig_len = len(ecg)

    coeffs = pywt.wavedec(ecg, wavelet_name, level=level)

    # Always zero the approximation (index 0) — matches wthcoef('a',…)
    coeffs[0] = np.zeros_like(coeffs[0])

    # Zero requested detail sub-bands — matches wthcoef('d',…,remove)
    # MATLAB sub-band i → pywt coeffs[i]  (1-based, same ordering)
    for band in remove_subbands:
        idx = int(band)
        if 1 <= idx < len(coeffs):
            coeffs[idx] = np.zeros_like(coeffs[idx])

    ecg_out = pywt.waverec(coeffs, wavelet_name)

    # waverec may produce a slightly longer array; trim to original length
    ecg_out = ecg_out[:orig_len]

    if replace_nan:
        ecg_out = np.where(np.isnan(ecg_out), 0.0, ecg_out)

    return ecg_out


# ---------------------------------------------------------------------------
# Convenience dispatcher
# ---------------------------------------------------------------------------

_WAVELET_FAMILIES = {
    1: 'db',    # Daubechies
    2: 'sym',   # Symlets
    3: 'coif',  # Coiflets
}


def filter_ecg(ecg: np.ndarray, opts: dict) -> np.ndarray:
    """
    Apply the selected ECG filter based on *opts* (mirrors ecgViewer.m defaults).

    Expected keys in *opts*
    -----------------------
    filter_type : int
        1 = none, 2 = wavelet, 3 = fastsmooth
    smooth_lp : int
        Low-pass span for fastsmooth (samples).
    smooth_hp : int
        High-pass span for fastsmooth (samples).
    smooth_level : int
        Smooth type (1/2/3) for fastsmooth.
    replace_nan : bool
        Replace NaN with 0 after filtering.
    wavelet_family : int
        1=db, 2=sym, 3=coif
    wavelet_order : int
        Wavelet order (appended to family name, e.g. sym4).
    wav_level : int
        Decomposition level.
    wav_remove : list of int
        MATLAB-style sub-band indices to zero.
    """
    ecg = np.asarray(ecg, dtype=float).ravel()
    ftype = int(opts.get('filter_type', 1))

    if ftype == 1:
        return ecg.copy()

    replace_nan = bool(opts.get('replace_nan', True))

    if ftype == 3:  # fastsmooth
        return filter_ecg_fastsmooth(
            ecg,
            hp_span=int(opts.get('smooth_hp', 500)),
            lp_span=int(opts.get('smooth_lp', 5)),
            smooth_type=int(opts.get('smooth_level', 2)),
            replace_nan=replace_nan,
        )

    if ftype == 2:  # wavelet
        family = _WAVELET_FAMILIES.get(int(opts.get('wavelet_family', 2)), 'sym')
        order = int(opts.get('wavelet_order', 3))
        wavelet_name = f"{family}{order}"
        return filter_ecg_wavelet(
            ecg,
            wavelet_name=wavelet_name,
            level=int(opts.get('wav_level', 8)),
            remove_subbands=list(opts.get('wav_remove', [1, 2, 8])),
            replace_nan=replace_nan,
        )

    return ecg.copy()
