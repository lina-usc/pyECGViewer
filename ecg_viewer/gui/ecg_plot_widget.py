"""
ecg_plot_widget.py — Interactive ECG plot widget with scrolling and zoom.

Replaces the ECG axes + slider + zoom controls in ecgViewer.m.
"""

from __future__ import annotations

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSlider,
                              QLabel, QLineEdit, QPushButton, QSizePolicy)
from PySide6.QtCore import Qt, Signal


class ECGPlotWidget(QWidget):
    """
    Interactive ECG viewer with:
    - Matplotlib axes (beat markers, artifact highlighting)
    - Horizontal slider for scrolling through the recording
    - +/- buttons and text box for zoom (window %)
    - Double-click → annotation_requested(time_s)
    - Right-click → mark_complete_requested()
    """

    annotation_requested = Signal(float)    # time in seconds
    mark_complete_requested = Signal()
    window_changed = Signal(float, float)   # (start_s, end_s)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        # --- Matplotlib figure ---
        self._fig = Figure(figsize=(8, 3.5), tight_layout=True)
        self._ax = self._fig.add_subplot(111)
        self._canvas = FigureCanvasQTAgg(self._fig)
        self._canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # --- Slider row ---
        self._slider = QSlider(Qt.Horizontal)
        self._slider.setMinimum(0)
        self._slider.setMaximum(1000)
        self._slider.setValue(0)
        self._lbl_min = QLabel("0.0 s")
        self._lbl_max = QLabel("0.0 s")
        self._lbl_pos = QLabel("Position:")
        self._edit_pos = QLineEdit("0.000")
        self._edit_pos.setFixedWidth(70)

        slider_row = QHBoxLayout()
        slider_row.addWidget(self._lbl_min)
        slider_row.addWidget(self._slider)
        slider_row.addWidget(self._lbl_max)
        slider_row.addWidget(self._lbl_pos)
        slider_row.addWidget(self._edit_pos)

        # --- Zoom row ---
        self._btn_zoom_out = QPushButton("−")
        self._btn_zoom_out.setFixedWidth(28)
        self._edit_zoom = QLineEdit("10")
        self._edit_zoom.setFixedWidth(40)
        self._btn_zoom_in = QPushButton("+")
        self._btn_zoom_in.setFixedWidth(28)
        zoom_lbl = QLabel("% of recording")

        zoom_row = QHBoxLayout()
        zoom_row.addStretch()
        zoom_row.addWidget(QLabel("Window:"))
        zoom_row.addWidget(self._btn_zoom_out)
        zoom_row.addWidget(self._edit_zoom)
        zoom_row.addWidget(zoom_row_label := QLabel("%"))
        zoom_row.addWidget(self._btn_zoom_in)

        # --- Layout ---
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._canvas)
        layout.addLayout(slider_row)
        layout.addLayout(zoom_row)
        self.setLayout(layout)

        # --- Internal state ---
        self._time_axis: np.ndarray = np.array([])
        self._ecg: np.ndarray = np.array([])
        self._index_r: np.ndarray = np.array([], dtype=np.intp)
        self._art: np.ndarray = np.array([], dtype=bool)
        self._sample_rate: float = 1000.0
        self._window_pct: float = 10.0  # % of total recording

        # --- Connect signals ---
        self._slider.valueChanged.connect(self._on_slider_moved)
        self._edit_pos.editingFinished.connect(self._on_pos_edited)
        self._btn_zoom_in.clicked.connect(lambda: self._adjust_zoom(+2))
        self._btn_zoom_out.clicked.connect(lambda: self._adjust_zoom(-2))
        self._edit_zoom.editingFinished.connect(self._on_zoom_edited)

        # Matplotlib click events
        self._canvas.mpl_connect('button_press_event', self._on_canvas_click)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_data(self,
                 time_axis: np.ndarray,
                 ecg: np.ndarray,
                 index_r: np.ndarray | None = None,
                 art: np.ndarray | None = None,
                 sample_rate: float = 1000.0) -> None:
        """Load new signal data and reset the view."""
        self._time_axis = np.asarray(time_axis, dtype=float)
        self._ecg = np.asarray(ecg, dtype=float)
        self._index_r = np.asarray(index_r, dtype=np.intp) \
            if index_r is not None else np.array([], dtype=np.intp)
        self._art = np.asarray(art, dtype=bool) \
            if art is not None else np.array([], dtype=bool)
        self._sample_rate = float(sample_rate)

        total_s = float(self._time_axis[-1]) if len(self._time_axis) > 0 else 0.0
        self._lbl_min.setText("0.0 s")
        self._lbl_max.setText(f"{total_s:.1f} s")
        self._slider.setValue(0)
        self._edit_pos.setText("0.000")
        self._redraw(0.0)

    def update_beats(self,
                     index_r: np.ndarray,
                     art: np.ndarray | None = None) -> None:
        """Update beat markers without reloading the full signal."""
        self._index_r = np.asarray(index_r, dtype=np.intp)
        self._art = np.asarray(art, dtype=bool) \
            if art is not None else np.array([], dtype=bool)
        start_s = float(self._edit_pos.text() or '0')
        self._redraw(start_s)

    def clear(self) -> None:
        self._ax.cla()
        self._canvas.draw()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _redraw(self, start_s: float) -> None:
        if len(self._ecg) == 0:
            return

        total_s = self._time_axis[-1] if len(self._time_axis) > 0 else 0.0
        win_s = self._window_pct / 100.0 * total_s
        end_s = start_s + win_s

        # Sample indices for the window
        i1 = int(start_s * self._sample_rate)
        i2 = int(end_s * self._sample_rate)
        i1 = max(0, min(i1, len(self._ecg) - 1))
        i2 = max(0, min(i2, len(self._ecg)))

        t_win = self._time_axis[i1:i2]
        ecg_win = self._ecg[i1:i2]

        self._ax.cla()
        self._ax.plot(t_win, ecg_win, 'b-', linewidth=0.6)
        self._ax.set_xlim(start_s, end_s)
        self._ax.set_xlabel("Time (s)")
        self._ax.set_ylabel("Amplitude")

        # Draw beat markers
        if len(self._index_r) > 0:
            mask = (self._index_r >= i1) & (self._index_r < i2)
            r_win = self._index_r[mask]
            if len(r_win) > 0:
                r_t = self._time_axis[r_win]
                r_amp = self._ecg[r_win]

                # Outlier colouring
                if len(self._art) == len(self._index_r):
                    art_win = self._art[mask]
                else:
                    art_win = np.zeros(len(r_win), dtype=bool)

                good = ~art_win
                if good.any():
                    self._ax.plot(r_t[good], r_amp[good], 'g^',
                                  markersize=5, label='beat')
                if art_win.any():
                    self._ax.plot(r_t[art_win], r_amp[art_win], 'rv',
                                  markersize=5, label='artifact')

        self._canvas.draw()
        self.window_changed.emit(float(start_s), float(end_s))

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_slider_moved(self, value: int) -> None:
        if len(self._time_axis) == 0:
            return
        total_s = self._time_axis[-1]
        start_s = value / 1000.0 * total_s
        self._edit_pos.setText(f"{start_s:.3f}")
        self._redraw(start_s)

    def _on_pos_edited(self) -> None:
        try:
            start_s = float(self._edit_pos.text())
        except ValueError:
            return
        self._redraw(start_s)

    def _adjust_zoom(self, delta: float) -> None:
        pct = float(self._edit_zoom.text() or '10')
        pct = max(1.0, min(100.0, pct + delta))
        self._edit_zoom.setText(f"{pct:.0f}")
        self._window_pct = pct
        start_s = float(self._edit_pos.text() or '0')
        self._redraw(start_s)

    def _on_zoom_edited(self) -> None:
        try:
            self._window_pct = float(self._edit_zoom.text())
        except ValueError:
            return
        start_s = float(self._edit_pos.text() or '0')
        self._redraw(start_s)

    def _on_canvas_click(self, event) -> None:
        if event.inaxes != self._ax:
            return
        if event.dblclick and event.button == 1:
            self.annotation_requested.emit(float(event.xdata))
        elif event.button == 3:
            self.mark_complete_requested.emit()

    # ------------------------------------------------------------------
    # Keyboard navigation (called by MainWindow.keyPressEvent)
    # ------------------------------------------------------------------

    def step_forward(self) -> None:
        """Move the view one window forward."""
        self._move_by(+1)

    def step_backward(self) -> None:
        """Move the view one window backward."""
        self._move_by(-1)

    def _move_by(self, direction: int) -> None:
        if len(self._time_axis) == 0:
            return
        total_s = self._time_axis[-1]
        win_s = self._window_pct / 100.0 * total_s
        try:
            start_s = float(self._edit_pos.text())
        except ValueError:
            start_s = 0.0
        start_s = max(0.0, min(total_s - win_s, start_s + direction * win_s))
        self._edit_pos.setText(f"{start_s:.3f}")
        slider_val = int(start_s / total_s * 1000) if total_s > 0 else 0
        self._slider.blockSignals(True)
        self._slider.setValue(slider_val)
        self._slider.blockSignals(False)
        self._redraw(start_s)

    def navigate_to_outlier(self, direction: int,
                             outlier_times: np.ndarray) -> None:
        """
        Jump to the next (+1) or previous (-1) outlier beat.

        Parameters
        ----------
        direction : int  (+1 or -1)
        outlier_times : array of float  (times in seconds of all outliers)
        """
        if len(outlier_times) == 0:
            return
        try:
            current = float(self._edit_pos.text())
        except ValueError:
            current = 0.0

        if direction > 0:
            candidates = outlier_times[outlier_times > current]
            target = candidates.min() if len(candidates) > 0 else current
        else:
            candidates = outlier_times[outlier_times < current]
            target = candidates.max() if len(candidates) > 0 else current

        self._edit_pos.setText(f"{target:.3f}")
        self._redraw(target)
