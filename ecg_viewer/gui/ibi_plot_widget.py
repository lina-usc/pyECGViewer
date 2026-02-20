"""
ibi_plot_widget.py — IBI time-series plot widget.
"""

from __future__ import annotations

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import QWidget, QVBoxLayout


class IBIPlotWidget(QWidget):
    """Matplotlib canvas showing the IBI (RR-interval) time series."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._fig = Figure(figsize=(8, 1.8), tight_layout=True)
        self._ax = self._fig.add_subplot(111)
        self._canvas = FigureCanvasQTAgg(self._fig)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._canvas)
        self.setLayout(layout)

        self._ax.set_xlabel("Time (s)")
        self._ax.set_ylabel("IBI (s)")
        self._ax.set_title("IBI")

    def update_plot(self,
                    ibi: np.ndarray,
                    art: np.ndarray | None = None,
                    x_range: tuple[float, float] | None = None) -> None:
        """
        Redraw the IBI plot.

        Parameters
        ----------
        ibi : array_like, shape (N, 2)
            IBI array (time, ibi_duration).
        art : array_like of bool, shape (N,) or None
            Outlier mask; True = artifact (plotted in red).
        x_range : (float, float) or None
            If given, restrict the x-axis to this time window.
        """
        self._ax.cla()
        self._ax.set_xlabel("Time (s)")
        self._ax.set_ylabel("IBI (s)")

        ibi = np.asarray(ibi, dtype=float)
        if ibi.shape[0] == 0:
            self._canvas.draw()
            return

        t = ibi[:, 0]
        dur = ibi[:, 1]

        if art is not None and len(art) == len(dur):
            art = np.asarray(art, dtype=bool)
            good = ~art
            self._ax.plot(t[good], dur[good], 'k.', markersize=3)
            if art.any():
                self._ax.plot(t[art], dur[art], 'r.', markersize=5)
        else:
            self._ax.plot(t, dur, 'k.', markersize=3)

        if x_range is not None:
            self._ax.set_xlim(x_range)

        self._canvas.draw()

    def clear(self) -> None:
        self._ax.cla()
        self._canvas.draw()
