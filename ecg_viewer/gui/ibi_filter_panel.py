"""
ibi_filter_panel.py — IBI filter options panel.
"""

from __future__ import annotations

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QCheckBox,
                              QLabel, QLineEdit, QGroupBox)
from PySide6.QtCore import Signal


class IBIFilterPanel(QWidget):
    """
    IBI Filter tab with 5 filter options (percent, SD, median,
    above-threshold, below-threshold).

    Signals
    -------
    options_changed(dict)
        Emitted whenever any control value changes.
    """

    options_changed = Signal(dict)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout()

        def _row(label: str, default_val: str,
                 default_on: bool) -> tuple[QCheckBox, QLineEdit]:
            chk = QCheckBox(label)
            chk.setChecked(default_on)
            edit = QLineEdit(default_val)
            edit.setFixedWidth(60)
            h = QHBoxLayout()
            h.addWidget(chk)
            h.addStretch()
            h.addWidget(edit)
            layout.addLayout(h)
            return chk, edit

        self._chk_sd,      self._edit_sd      = _row("SD filter (×SD):",          "3",     True)
        self._chk_percent, self._edit_percent  = _row("Percent filter (%):",       "20",    False)
        self._chk_median,  self._edit_median   = _row("Median filter (τ):",        "4",     False)
        self._chk_above,   self._edit_above    = _row("Above threshold (s):",      "0.24",  False)
        self._chk_below,   self._edit_below    = _row("Below threshold (s):",      "0.125", False)

        layout.addStretch()
        self.setLayout(layout)

        for w in (self._chk_sd, self._chk_percent, self._chk_median,
                  self._chk_above, self._chk_below):
            w.stateChanged.connect(self._emit)
        for w in (self._edit_sd, self._edit_percent, self._edit_median,
                  self._edit_above, self._edit_below):
            w.editingFinished.connect(self._emit)

    def _emit(self, *_) -> None:
        self.options_changed.emit(self.opts)

    @property
    def opts(self) -> dict:
        return {
            'use_sd':       self._chk_sd.isChecked(),
            'sd_val':       float(self._edit_sd.text() or '3'),
            'use_percent':  self._chk_percent.isChecked(),
            'percent_val':  float(self._edit_percent.text() or '20'),
            'use_median':   self._chk_median.isChecked(),
            'median_val1':  float(self._edit_median.text() or '4'),
            'use_above':    self._chk_above.isChecked(),
            'above_val':    float(self._edit_above.text() or '0.24'),
            'use_below':    self._chk_below.isChecked(),
            'below_val':    float(self._edit_below.text() or '0.125'),
        }
