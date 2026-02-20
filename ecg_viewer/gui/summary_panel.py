"""
summary_panel.py — IBI/HR statistics summary panel.
"""

from PySide6.QtWidgets import (QWidget, QGridLayout, QLabel, QGroupBox,
                              QVBoxLayout)
from PySide6.QtCore import Qt


class SummaryPanel(QWidget):
    """Read-only table showing HR and IBI statistics."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        box = QGroupBox("IBI / HR Summary")
        grid = QGridLayout()

        labels = [
            ("Mean HR (bpm):", "mean_hr"),
            ("SD HR (bpm):",   "sd_hr"),
            ("Total beats:",   "n_beats"),
            ("Outliers:",      "n_outliers"),
            ("Outlier (%):",   "per_outlier"),
        ]

        self._value_labels: dict[str, QLabel] = {}
        for row, (text, key) in enumerate(labels):
            grid.addWidget(QLabel(text), row, 0, Qt.AlignRight)
            val_lbl = QLabel("—")
            val_lbl.setAlignment(Qt.AlignLeft)
            grid.addWidget(val_lbl, row, 1)
            self._value_labels[key] = val_lbl

        box.setLayout(grid)
        outer = QVBoxLayout()
        outer.addWidget(box)
        outer.addStretch()
        self.setLayout(outer)

    def update_stats(self, stats: dict) -> None:
        """Update displayed values from a stats dict."""
        def fmt(v, decimals=2):
            if v is None:
                return "—"
            try:
                import math
                if math.isnan(float(v)):
                    return "—"
                return f"{float(v):.{decimals}f}"
            except (TypeError, ValueError):
                return str(v)

        self._value_labels["mean_hr"].setText(fmt(stats.get("mean_hr")))
        self._value_labels["sd_hr"].setText(fmt(stats.get("sd_hr")))
        self._value_labels["n_beats"].setText(str(stats.get("n_beats", "—")))
        self._value_labels["n_outliers"].setText(str(stats.get("n_outliers", "—")))
        self._value_labels["per_outlier"].setText(fmt(stats.get("per_outlier")))

    def clear(self) -> None:
        for lbl in self._value_labels.values():
            lbl.setText("—")
