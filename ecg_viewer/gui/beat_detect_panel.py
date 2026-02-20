"""
beat_detect_panel.py — Beat detection settings panel.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                              QLineEdit, QPushButton, QFileDialog, QGroupBox,
                              QCheckBox)
from PySide6.QtCore import Signal


class BeatDetectPanel(QWidget):
    """
    Beat Detection tab: template file selector and threshold controls.

    Signals
    -------
    options_changed(dict)
        Emitted when any control value changes.
    """

    options_changed = Signal(dict)

    def __init__(self, default_template: str = "", parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout()

        # --- Template file ---
        tmpl_box = QGroupBox("Template")
        tmpl_layout = QVBoxLayout()

        tmpl_row = QHBoxLayout()
        self._edit_template = QLineEdit(default_template)
        self._edit_template.setPlaceholderText("Path to template .mat file…")
        self._btn_browse = QPushButton("Browse…")
        self._btn_browse.clicked.connect(self._browse_template)
        tmpl_row.addWidget(self._edit_template)
        tmpl_row.addWidget(self._btn_browse)
        tmpl_layout.addLayout(tmpl_row)
        tmpl_box.setLayout(tmpl_layout)
        layout.addWidget(tmpl_box)

        # --- Thresholds ---
        thr_box = QGroupBox("Detection Thresholds")
        thr_layout = QVBoxLayout()

        ut_row = QHBoxLayout()
        ut_row.addWidget(QLabel("Upper threshold:"))
        self._edit_ut = QLineEdit("0.45")
        self._edit_ut.setFixedWidth(60)
        ut_row.addWidget(self._edit_ut)
        thr_layout.addLayout(ut_row)

        lt_row = QHBoxLayout()
        lt_row.addWidget(QLabel("Lower threshold:"))
        self._edit_lt = QLineEdit("0.35")
        self._edit_lt.setFixedWidth(60)
        lt_row.addWidget(self._edit_lt)
        thr_layout.addLayout(lt_row)

        thr_box.setLayout(thr_layout)
        layout.addWidget(thr_box)

        # --- Options ---
        self._chk_refine = QCheckBox("Refine beat locations")
        self._chk_refine.setChecked(False)
        layout.addWidget(self._chk_refine)

        layout.addStretch()
        self.setLayout(layout)

        # Wire signals
        self._edit_template.editingFinished.connect(self._emit)
        self._edit_ut.editingFinished.connect(self._emit)
        self._edit_lt.editingFinished.connect(self._emit)
        self._chk_refine.stateChanged.connect(self._emit)

    # ------------------------------------------------------------------
    def _browse_template(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Template File", "",
            "MATLAB Files (*.mat);;All Files (*)"
        )
        if path:
            self._edit_template.setText(path)
            self._emit()

    def _emit(self, *_) -> None:
        self.options_changed.emit(self.opts)

    # ------------------------------------------------------------------
    @property
    def opts(self) -> dict:
        return {
            'template_path': self._edit_template.text(),
            'temp_ut':  float(self._edit_ut.text() or '0.45'),
            'temp_lt':  float(self._edit_lt.text() or '0.35'),
            'opt_refine': self._chk_refine.isChecked(),
            'opt_speed':  1,   # default: skip+interpolate
        }

    @property
    def template_path(self) -> str:
        return self._edit_template.text()
