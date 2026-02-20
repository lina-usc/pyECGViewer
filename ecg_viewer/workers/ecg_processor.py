"""
ecg_processor.py — Background QThread worker for the ECG processing pipeline.

Runs filter → detect → IBI filter in a non-blocking thread so the GUI
remains responsive during slow operations (especially template matching
on long recordings).
"""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from ..state import AppState
from ..pipeline import process_ecg


class ECGProcessorWorker(QThread):
    """
    Background worker that executes the ECG processing pipeline.

    Signals
    -------
    finished(AppState)
        Emitted when processing completes successfully, carrying the updated
        application state.
    error(str)
        Emitted when an exception occurs during processing.
    progress(int)
        Emitted with an integer 0–100 during long operations (reserved for
        future use; currently emits 0 at start and 100 at finish).
    """

    finished = Signal(object)   # AppState
    error = Signal(str)
    progress = Signal(int)

    def __init__(self, state: AppState, opts: dict,
                 level: int = 3, parent=None) -> None:
        super().__init__(parent)
        self._state = state
        self._opts = opts
        self._level = level

    def run(self) -> None:
        """Called by Qt in the worker thread."""
        self.progress.emit(0)
        try:
            updated_state = process_ecg(self._state, self._opts, self._level)
            self.progress.emit(100)
            self.finished.emit(updated_state)
        except Exception as exc:
            self.error.emit(str(exc))
