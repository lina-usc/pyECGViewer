"""
pipeline.py — Core ECG processing pipeline.

Mirrors the processEcg(opt) function in ecgViewer.m (J. Ramshur, 2010).

  level 3 → filter ECG  → detect beats → compute & filter IBI
  level 2 →              detect beats → compute & filter IBI
  level 1 →                             compute & filter IBI

This module contains no Qt dependency and can be tested independently.
"""

from __future__ import annotations

import copy

import numpy as np
import scipy.io

from .state import AppState
from .signal_processing.ecg_filters import filter_ecg
from .signal_processing.match_template import match_template
from .signal_processing.locate_outliers import locate_outliers
from .signal_processing.leslie_ibi_filt import leslie_ibi_filt


# ---------------------------------------------------------------------------
# IBI computation
# ---------------------------------------------------------------------------

def compute_ibi(index_r: np.ndarray,
                sample_rate: float) -> np.ndarray:
    """
    Compute IBI array from R-peak sample indices.

    Parameters
    ----------
    index_r : array_like of int
        0-based R-peak sample indices, sorted ascending.
    sample_rate : float
        ECG sample rate in Hz.

    Returns
    -------
    np.ndarray, shape (N-1, 2)
        Column 0 = beat time (seconds, at the second beat of each interval).
        Column 1 = IBI duration (seconds).
    """
    index_r = np.asarray(index_r, dtype=np.intp)
    if len(index_r) < 2:
        return np.zeros((0, 2), dtype=float)

    times = index_r / sample_rate
    ibi_dur = np.diff(times)          # IBI = time between consecutive beats
    ibi_time = times[1:]              # time stamp = second beat of interval

    return np.column_stack([ibi_time, ibi_dur])


# ---------------------------------------------------------------------------
# IBI filtering
# ---------------------------------------------------------------------------

def filter_ibi(ibi: np.ndarray, opts: dict) -> np.ndarray:
    """
    Apply the selected IBI outlier filters and return a boolean art mask.

    Expected keys in *opts*
    -----------------------
    use_percent : bool;  percent_val : float (%)
    use_sd      : bool;  sd_val      : float
    use_median  : bool;  median_val1 : float (tau)
    use_above   : bool;  above_val   : float (seconds)
    use_below   : bool;  below_val   : float (seconds)
    """
    if ibi.shape[0] == 0:
        return np.array([], dtype=bool)

    ibi_dur = ibi[:, 1]
    n = len(ibi_dur)
    art = np.zeros(n, dtype=bool)

    if opts.get('use_percent', False):
        art |= locate_outliers(None, ibi_dur, 'percent',
                               float(opts.get('percent_val', 20)))

    if opts.get('use_sd', True):
        art |= locate_outliers(None, ibi_dur, 'sd',
                               float(opts.get('sd_val', 3)))

    if opts.get('use_median', False):
        art |= locate_outliers(None, ibi_dur, 'median',
                               float(opts.get('median_val1', 4)))

    if opts.get('use_above', False):
        art |= locate_outliers(None, ibi_dur, 'thresh', 'above',
                               float(opts.get('above_val', 0.24)))

    if opts.get('use_below', False):
        art |= locate_outliers(None, ibi_dur, 'thresh', 'below',
                               float(opts.get('below_val', 0.125)))

    return art


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def compute_stats(ibi: np.ndarray,
                  art: np.ndarray) -> dict:
    """
    Compute HR summary statistics from IBI series.

    Returns a dict with keys: mean_hr, sd_hr, per_outlier, n_beats, n_outliers.
    """
    if ibi.shape[0] == 0:
        return dict(mean_hr=float('nan'), sd_hr=float('nan'),
                    per_outlier=float('nan'), n_beats=0, n_outliers=0)

    ibi_dur = ibi[:, 1]
    good = ibi_dur[~art] if len(art) == len(ibi_dur) else ibi_dur

    hr = 60.0 / good  # convert IBI (s) to HR (bpm)
    n_beats = len(ibi_dur)
    n_outliers = int(art.sum()) if len(art) == n_beats else 0

    return dict(
        mean_hr=float(hr.mean()) if len(hr) > 0 else float('nan'),
        sd_hr=float(hr.std(ddof=1)) if len(hr) > 1 else float('nan'),
        per_outlier=100.0 * n_outliers / n_beats if n_beats > 0 else 0.0,
        n_beats=n_beats,
        n_outliers=n_outliers,
    )


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def process_ecg(state: AppState, opts: dict,
                level: int = 3) -> AppState:
    """
    Run the ECG processing pipeline and return an updated *AppState*.

    The input *state* is not mutated; a shallow copy is returned.

    Parameters
    ----------
    state : AppState
        Current application state (must have ecg_raw and sample_rate set).
    opts : dict
        Processing options (see ecg_filters.filter_ecg, match_template,
        filter_ibi for expected keys).
    level : int
        3 = filter + detect + IBI  (full pipeline)
        2 = detect + IBI           (skip re-filtering)
        1 = IBI only               (use existing index_r)

    Returns
    -------
    AppState
        Updated state with ecg_filtered, index_r, ibi, art, and statistics.
    """
    s = copy.copy(state)

    # -- Level 3: ECG filtering ------------------------------------------
    if level >= 3:
        s.ecg_filtered = filter_ecg(s.ecg_raw, opts)

    # -- Level 2: Beat detection -----------------------------------------
    if level >= 2:
        ecg_for_detect = s.ecg_filtered if len(s.ecg_filtered) > 0 else s.ecg_raw

        if len(s.template) == 0:
            # Try to load template from path
            if s.template_path:
                s.template = _load_template(s.template_path)

        if len(s.template) == 0:
            # Cannot detect beats without a template
            s.index_r = np.array([], dtype=np.intp)
            s.ibi = np.zeros((0, 2), dtype=float)
        else:
            index_r, _ = match_template(
                ecg_for_detect,
                s.template,
                th_primary=float(opts.get('temp_ut', 0.45)),
                th_second=float(opts.get('temp_lt', 0.35)),
                opt_refine=bool(opts.get('opt_refine', False)),
                opt_speed=int(opts.get('opt_speed', 1)),
            )
            s.index_r = index_r
            s.ibi = compute_ibi(index_r, s.sample_rate)

        # Optional Leslie IBI filter (amplitude-based)
        if opts.get('use_leslie', False) and len(s.ibi) > 0:
            leslie_mask = leslie_ibi_filt(
                ecg_for_detect,
                s.ibi,
                thr=float(opts.get('leslie_thr', 1.5)),
                h_win=int(opts.get('leslie_hwin', 50)),
                sample_rate=s.sample_rate,
            )
            s.ibi = s.ibi[~leslie_mask]
            s.index_r = s.index_r[:len(s.ibi)]  # keep in sync

    # -- Level 1: IBI filtering ------------------------------------------
    if level >= 1 and len(s.ibi) > 0:
        s.art = filter_ibi(s.ibi, opts)
    else:
        s.art = np.zeros(len(s.ibi), dtype=bool)

    # -- Statistics ------------------------------------------
    stats = compute_stats(s.ibi, s.art)
    s.mean_hr = stats['mean_hr']
    s.sd_hr = stats['sd_hr']
    s.per_outlier = stats['per_outlier']

    return s


# ---------------------------------------------------------------------------
# Template loader
# ---------------------------------------------------------------------------

def _load_template(template_path: str) -> np.ndarray:
    """Load a template waveform from a .mat file."""
    try:
        mat = scipy.io.loadmat(template_path)
        keys = [k for k in mat if not k.startswith('_')]
        for key in ('template', 'Template'):
            if key in mat:
                return np.asarray(mat[key], dtype=float).ravel()
        if keys:
            return np.asarray(mat[keys[0]], dtype=float).ravel()
    except Exception:
        pass
    return np.array([], dtype=float)
