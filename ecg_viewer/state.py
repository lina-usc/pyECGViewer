"""
state.py — Application state dataclass.

Replaces the MATLAB global variables in ecgViewer.m:
    sldStep, dx, fileList, ecg1, ecgf, path1, x, rate, nx,
    indexR, ibi, h, art, flagReady, flagMultiCore, flagUseDB, Ann

All sample indices are 0-based (Python convention).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class AppState:
    # ---------------------------------------------------------------
    # Signal data
    # ---------------------------------------------------------------
    ecg_raw: np.ndarray = field(
        default_factory=lambda: np.array([], dtype=float))
    """Original (unfiltered) ECG loaded from file."""

    ecg_filtered: np.ndarray = field(
        default_factory=lambda: np.array([], dtype=float))
    """Filtered ECG (or copy of ecg_raw if no filter applied)."""

    time_axis: np.ndarray = field(
        default_factory=lambda: np.array([], dtype=float))
    """Time values in seconds, same length as ECG arrays."""

    sample_rate: float = 1000.0
    """ECG sample rate in Hz."""

    n_samples: int = 0
    """Total number of samples in the current recording."""

    # ---------------------------------------------------------------
    # Beat detection / IBI
    # ---------------------------------------------------------------
    index_r: np.ndarray = field(
        default_factory=lambda: np.array([], dtype=np.intp))
    """0-based sample indices of detected R-peaks."""

    ibi: np.ndarray = field(
        default_factory=lambda: np.zeros((0, 2), dtype=float))
    """
    Inter-beat interval array, shape (N, 2):
      column 0 = beat time (seconds)
      column 1 = IBI duration (seconds)
    """

    # ---------------------------------------------------------------
    # Outlier mask
    # ---------------------------------------------------------------
    art: np.ndarray = field(
        default_factory=lambda: np.array([], dtype=bool))
    """Boolean mask (N,); True = IBI flagged as artifact/outlier."""

    # ---------------------------------------------------------------
    # View state
    # ---------------------------------------------------------------
    window_samples: int = 0
    """Number of ECG samples currently visible in the plot window (dx)."""

    slider_step: float = 0.10
    """Fractional step the slider moves per click (sldStep)."""

    # ---------------------------------------------------------------
    # File management
    # ---------------------------------------------------------------
    file_list: list[str] = field(default_factory=list)
    """List of ECG filenames (basenames) in the current directory."""

    current_dir: str = ""
    """Path to the directory currently shown in the file list."""

    current_file: str = ""
    """Basename of the currently loaded ECG file."""

    # ---------------------------------------------------------------
    # Flags
    # ---------------------------------------------------------------
    is_ready: bool = False
    """True once at least one ECG file has been successfully loaded (flagReady)."""

    use_db: bool = True
    """True if annotation database features are enabled (flagUseDB)."""

    # ---------------------------------------------------------------
    # Annotations retrieved for the current file
    # ---------------------------------------------------------------
    annotations: list[dict] = field(default_factory=list)
    """List of annotation dicts for the current file (Ann)."""

    # ---------------------------------------------------------------
    # Template
    # ---------------------------------------------------------------
    template_path: str = ""
    """Path to the currently loaded template .mat file."""

    template: np.ndarray = field(
        default_factory=lambda: np.array([], dtype=float))
    """Loaded template waveform."""

    # ---------------------------------------------------------------
    # Computed statistics (populated after IBI filter)
    # ---------------------------------------------------------------
    mean_hr: float = float("nan")
    sd_hr: float = float("nan")
    per_outlier: float = float("nan")

    def reset_signal(self) -> None:
        """Clear all signal-derived state (called when a new file is loaded)."""
        self.ecg_raw = np.array([], dtype=float)
        self.ecg_filtered = np.array([], dtype=float)
        self.time_axis = np.array([], dtype=float)
        self.n_samples = 0
        self.index_r = np.array([], dtype=np.intp)
        self.ibi = np.zeros((0, 2), dtype=float)
        self.art = np.array([], dtype=bool)
        self.annotations = []
        self.mean_hr = float("nan")
        self.sd_hr = float("nan")
        self.per_outlier = float("nan")
        self.is_ready = False
