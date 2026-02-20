"""
filter_panel.py — ECG filter options panel.

Replaces the ECG filter controls in ecgViewer.m.
"""

from __future__ import annotations

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                              QComboBox, QLabel, QLineEdit, QCheckBox,
                              QStackedWidget)
from PySide6.QtCore import Signal


class FilterPanel(QWidget):
    """
    ECG Filter tab: None / Wavelet / FastSmooth options.

    Signals
    -------
    options_changed(dict)
        Emitted whenever any control value changes.  The dict contains
        all filter options (see opts property).
    """

    options_changed = Signal(dict)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout()

        # --- Filter type selector ---
        row = QHBoxLayout()
        row.addWidget(QLabel("ECG Filter:"))
        self._combo_type = QComboBox()
        self._combo_type.addItems(["None", "Wavelet", "FastSmooth"])
        self._combo_type.setCurrentIndex(2)   # default: FastSmooth
        row.addWidget(self._combo_type)
        layout.addLayout(row)

        # --- Stacked sub-panels ---
        self._stack = QStackedWidget()

        # Page 0: None
        self._stack.addWidget(QWidget())

        # Page 1: Wavelet options
        wav_widget = QGroupBox("Wavelet Options")
        wav_layout = QVBoxLayout()

        wav_fam_row = QHBoxLayout()
        wav_fam_row.addWidget(QLabel("Family:"))
        self._combo_wav_family = QComboBox()
        self._combo_wav_family.addItems(["Daubechies (db)", "Symlets (sym)",
                                          "Coiflets (coif)"])
        self._combo_wav_family.setCurrentIndex(1)  # sym
        wav_fam_row.addWidget(self._combo_wav_family)
        wav_layout.addLayout(wav_fam_row)

        wav_ord_row = QHBoxLayout()
        wav_ord_row.addWidget(QLabel("Order:"))
        self._edit_wav_order = QLineEdit("3")
        self._edit_wav_order.setFixedWidth(40)
        wav_ord_row.addWidget(self._edit_wav_order)
        wav_layout.addLayout(wav_ord_row)

        wav_lev_row = QHBoxLayout()
        wav_lev_row.addWidget(QLabel("Level:"))
        self._edit_wav_level = QLineEdit("8")
        self._edit_wav_level.setFixedWidth(40)
        wav_lev_row.addWidget(self._edit_wav_level)
        wav_layout.addLayout(wav_lev_row)

        wav_rem_row = QHBoxLayout()
        wav_rem_row.addWidget(QLabel("Remove bands:"))
        self._edit_wav_remove = QLineEdit("1,2,8")
        wav_rem_row.addWidget(self._edit_wav_remove)
        wav_layout.addLayout(wav_rem_row)

        wav_widget.setLayout(wav_layout)
        self._stack.addWidget(wav_widget)

        # Page 2: FastSmooth options
        fs_widget = QGroupBox("FastSmooth Options")
        fs_layout = QVBoxLayout()

        fs_lp_row = QHBoxLayout()
        fs_lp_row.addWidget(QLabel("Low-pass span (samples):"))
        self._edit_lp = QLineEdit("5")
        self._edit_lp.setFixedWidth(60)
        fs_lp_row.addWidget(self._edit_lp)
        fs_layout.addLayout(fs_lp_row)

        fs_hp_row = QHBoxLayout()
        fs_hp_row.addWidget(QLabel("High-pass span (samples):"))
        self._edit_hp = QLineEdit("500")
        self._edit_hp.setFixedWidth(60)
        fs_hp_row.addWidget(self._edit_hp)
        fs_layout.addLayout(fs_hp_row)

        fs_type_row = QHBoxLayout()
        fs_type_row.addWidget(QLabel("Smooth type:"))
        self._combo_smooth_type = QComboBox()
        self._combo_smooth_type.addItems(["Rectangular", "Triangular",
                                          "Pseudo-Gaussian"])
        self._combo_smooth_type.setCurrentIndex(1)  # triangular default
        fs_type_row.addWidget(self._combo_smooth_type)
        fs_layout.addLayout(fs_type_row)

        fs_widget.setLayout(fs_layout)
        self._stack.addWidget(fs_widget)

        # Replace NaN checkbox (shared)
        self._chk_nan = QCheckBox("Replace NaN with 0")
        self._chk_nan.setChecked(True)

        layout.addWidget(self._stack)
        layout.addWidget(self._chk_nan)
        layout.addStretch()
        self.setLayout(layout)

        # Wire signals
        self._combo_type.currentIndexChanged.connect(self._on_type_changed)
        self._combo_wav_family.currentIndexChanged.connect(self._emit)
        self._edit_wav_order.editingFinished.connect(self._emit)
        self._edit_wav_level.editingFinished.connect(self._emit)
        self._edit_wav_remove.editingFinished.connect(self._emit)
        self._edit_lp.editingFinished.connect(self._emit)
        self._edit_hp.editingFinished.connect(self._emit)
        self._combo_smooth_type.currentIndexChanged.connect(self._emit)
        self._chk_nan.stateChanged.connect(self._emit)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_type_changed(self, idx: int) -> None:
        self._stack.setCurrentIndex(idx)
        self._emit()

    def _emit(self, *_) -> None:
        self.options_changed.emit(self.opts)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def opts(self) -> dict:
        """Return the current filter options as a dict."""
        ftype = self._combo_type.currentIndex() + 1  # 1=none, 2=wav, 3=fs

        wav_remove_str = self._edit_wav_remove.text()
        try:
            wav_remove = [int(x.strip()) for x in wav_remove_str.split(',')
                          if x.strip()]
        except ValueError:
            wav_remove = [1, 2, 8]

        return {
            'filter_type':     ftype,
            # wavelet
            'wavelet_family':  self._combo_wav_family.currentIndex() + 1,
            'wavelet_order':   int(self._edit_wav_order.text() or '3'),
            'wav_level':       int(self._edit_wav_level.text() or '8'),
            'wav_remove':      wav_remove,
            # fastsmooth
            'smooth_lp':       int(self._edit_lp.text() or '5'),
            'smooth_hp':       int(self._edit_hp.text() or '500'),
            'smooth_level':    self._combo_smooth_type.currentIndex() + 1,
            # shared
            'replace_nan':     self._chk_nan.isChecked(),
        }
