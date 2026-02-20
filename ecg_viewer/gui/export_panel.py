"""
export_panel.py — Export controls panel.
"""

from __future__ import annotations

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                              QCheckBox, QFileDialog, QMessageBox)
from PySide6.QtCore import Signal


class ExportPanel(QWidget):
    """
    Export tab: export ECG or IBI to a chosen file format.

    Signals
    -------
    export_ecg_requested(str, bool)
        (file_path, window_only)
    export_ibi_requested(str, bool)
        (file_path, window_only)
    """

    export_ecg_requested = Signal(str, bool)
    export_ibi_requested = Signal(str, bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout()

        self._chk_window = QCheckBox("Export current window only")
        self._chk_window.setChecked(False)
        layout.addWidget(self._chk_window)

        btn_ecg = QPushButton("Export ECG…")
        btn_ecg.clicked.connect(self._export_ecg)
        layout.addWidget(btn_ecg)

        btn_ibi = QPushButton("Export IBI…")
        btn_ibi.clicked.connect(self._export_ibi)
        layout.addWidget(btn_ibi)

        layout.addStretch()
        self.setLayout(layout)

    def _export_ecg(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export ECG", "",
            "MATLAB (*.mat);;Text (*.txt);;CSV (*.csv);;Binary int16 (*.dat)"
        )
        if path:
            self.export_ecg_requested.emit(path, self._chk_window.isChecked())

    def _export_ibi(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export IBI", "",
            "IBI (*.ibi);;CSV (*.csv);;Text (*.txt);;MATLAB (*.mat)"
        )
        if path:
            self.export_ibi_requested.emit(path, self._chk_window.isChecked())
