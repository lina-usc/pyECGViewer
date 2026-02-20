"""
make_template.py — Build a QRS template by averaging aligned beat windows.

Port of makeTemplate.m (J. Ramshur, 2010).
"""

import numpy as np


def make_template(s: np.ndarray,
                  indices: np.ndarray,
                  t_width: int) -> np.ndarray:
    """
    Create a template waveform by averaging signal windows centred on
    each beat location.

    Parameters
    ----------
    s : array_like
        1-D input signal (e.g. filtered ECG).
    indices : array_like of int
        0-based sample indices of beat centres.
    t_width : int
        Template width in samples (must be an odd number).

    Returns
    -------
    np.ndarray
        Averaged template of length *t_width*.

    Raises
    ------
    ValueError
        If *t_width* is even, too large, or if any window extends past the
        signal boundaries.

    Examples
    --------
    >>> template = make_template(ecg, beat_indices, 161)
    """
    s = np.asarray(s, dtype=float).ravel()
    indices = np.asarray(indices, dtype=np.intp).ravel()

    if t_width > len(s):
        raise ValueError("Template width cannot be greater than signal length.")
    if t_width % 2 == 0:
        raise ValueError("Template width must be an odd number.")

    hw = (t_width - 1) // 2  # half-width

    if indices[0] - hw < 0:
        raise ValueError(
            f"Template window extends before start of signal "
            f"(first beat at {indices[0]}, half-width {hw})."
        )
    if indices[-1] + hw >= len(s):
        raise ValueError(
            f"Template window extends past end of signal "
            f"(last beat at {indices[-1]}, half-width {hw}, signal length {len(s)})."
        )

    # Stack all beat windows as columns, then average
    segments = np.stack(
        [s[idx - hw: idx + hw + 1] for idx in indices],
        axis=1
    )  # shape: (t_width, n_beats)

    return segments.mean(axis=1)
