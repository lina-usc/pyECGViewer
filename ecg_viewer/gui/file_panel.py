"""
file_panel.py — Left-hand file browser and annotation list panel.

Replaces the file list + annotation panels in ecgViewer.m.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                              QLineEdit, QPushButton, QLabel, QComboBox,
                              QListWidget, QListWidgetItem, QFileDialog,
                              QSizePolicy)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor


class FilePanel(QWidget):
    """
    Left panel containing:
    - Directory path bar + Browse button
    - ECG info (sample rate, start time, length)
    - File type filter combo + file listbox
    - Annotation listbox
    - Open / Previous / Next buttons

    Signals
    -------
    file_selected(str)
        Emitted when a file in the list is single-clicked (basename).
    file_open_requested(str)
        Emitted when "Open ECG" is clicked (basename).
    dir_changed(str)
        Emitted when the directory path changes.
    annotation_detail_requested(int)
        Emitted when an annotation is double-clicked (annotation ID).
    """

    file_selected = Signal(str)
    file_open_requested = Signal(str)
    dir_changed = Signal(str)
    annotation_detail_requested = Signal(int)

    def __init__(self, default_dir: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(230)

        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)

        # --- Directory panel ---
        dir_box = QGroupBox("Directory")
        dir_layout = QHBoxLayout()
        self._edit_dir = QLineEdit(default_dir)
        self._edit_dir.setPlaceholderText("ECG data directory…")
        self._btn_browse = QPushButton("…")
        self._btn_browse.setFixedWidth(28)
        dir_layout.addWidget(self._edit_dir)
        dir_layout.addWidget(self._btn_browse)
        dir_box.setLayout(dir_layout)
        layout.addWidget(dir_box)

        # --- ECG info ---
        info_box = QGroupBox("ECG Info")
        info_layout = QVBoxLayout()

        def _info_row(label: str, default: str) -> QLineEdit:
            row = QHBoxLayout()
            row.addWidget(QLabel(label), alignment=Qt.AlignRight)
            edit = QLineEdit(default)
            edit.setFixedWidth(80)
            row.addWidget(edit)
            info_layout.addLayout(row)
            return edit

        self._edit_rate = _info_row("Sample Rate (Hz):", "1000")
        self._edit_start = _info_row("Start (hh:mm:ss):", "00:00:00")
        self._edit_len = _info_row("Length (hh:mm:ss):", "00:00:00")
        info_box.setLayout(info_layout)
        layout.addWidget(info_box)

        # --- File list ---
        filetype_row = QHBoxLayout()
        filetype_row.addWidget(QLabel("ECG Files:"))
        self._combo_filetype = QComboBox()
        self._combo_filetype.addItems(["MATLAB (*.mat)", "Text (*.txt)",
                                       "All (*.*)"])
        filetype_row.addWidget(self._combo_filetype)
        layout.addLayout(filetype_row)

        self._list_files = QListWidget()
        self._list_files.setSizePolicy(QSizePolicy.Preferred,
                                       QSizePolicy.Expanding)
        layout.addWidget(self._list_files)

        # --- Annotation list ---
        layout.addWidget(QLabel("Annotations:"))
        self._list_ann = QListWidget()
        self._list_ann.setFixedHeight(100)
        layout.addWidget(self._list_ann)

        # --- Navigation buttons ---
        nav_row = QHBoxLayout()
        self._btn_prev = QPushButton("<")
        self._btn_prev.setFixedWidth(28)
        self._btn_open = QPushButton("Open ECG")
        font = self._btn_open.font()
        font.setBold(True)
        self._btn_open.setFont(font)
        self._btn_next = QPushButton(">")
        self._btn_next.setFixedWidth(28)
        nav_row.addWidget(self._btn_prev)
        nav_row.addWidget(self._btn_open)
        nav_row.addWidget(self._btn_next)
        layout.addLayout(nav_row)

        self.setLayout(layout)

        # --- Internal ---
        self._completed_files: set[str] = set()

        # --- Connect ---
        self._btn_browse.clicked.connect(self._browse_dir)
        self._edit_dir.editingFinished.connect(
            lambda: self.dir_changed.emit(self._edit_dir.text()))
        self._combo_filetype.currentIndexChanged.connect(
            lambda: self.dir_changed.emit(self._edit_dir.text()))
        self._list_files.itemClicked.connect(
            lambda item: self.file_selected.emit(item.text()))
        self._list_files.itemDoubleClicked.connect(
            lambda item: self.file_open_requested.emit(item.text()))
        self._btn_open.clicked.connect(self._on_open)
        self._btn_prev.clicked.connect(self._on_prev)
        self._btn_next.clicked.connect(self._on_next)
        self._list_ann.itemDoubleClicked.connect(self._on_ann_dblclick)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def populate_files(self, filenames: list[str],
                       completed: set[str] | None = None) -> None:
        """Fill the file list.  Completed files are shown in red."""
        self._completed_files = completed or set()
        self._list_files.clear()
        for name in filenames:
            item = QListWidgetItem(name)
            if name in self._completed_files:
                item.setForeground(QColor("red"))
            self._list_files.addItem(item)

    def mark_file_complete(self, filename: str) -> None:
        """Colour *filename* red in the list."""
        self._completed_files.add(filename)
        for i in range(self._list_files.count()):
            item = self._list_files.item(i)
            if item and item.text() == filename:
                item.setForeground(QColor("red"))
                break

    def populate_annotations(self, annotations: list[dict]) -> None:
        """Fill the annotation list from a list of annotation dicts."""
        self._list_ann.clear()
        for ann in annotations:
            t = ann.get("RelTime", "")
            text = ann.get("Annotation", "")
            display = f"{float(t):.1f}s — {text}" if t != "" else text
            item = QListWidgetItem(display)
            item.setData(Qt.UserRole, ann.get("ID"))
            self._list_ann.addItem(item)

    @property
    def current_filename(self) -> str | None:
        item = self._list_files.currentItem()
        return item.text() if item else None

    @property
    def sample_rate(self) -> float:
        try:
            return float(self._edit_rate.text())
        except ValueError:
            return 1000.0

    @property
    def start_seconds(self) -> float:
        """Parse hh:mm:ss → seconds."""
        return _hhmmss_to_sec(self._edit_start.text())

    @property
    def length_seconds(self) -> float:
        return _hhmmss_to_sec(self._edit_len.text())

    @property
    def current_dir(self) -> str:
        return self._edit_dir.text()

    @property
    def file_filter(self) -> str:
        idx = self._combo_filetype.currentIndex()
        return ["*.mat", "*.txt", "*.*"][idx]

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _browse_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(
            self, "Select ECG Directory", self._edit_dir.text())
        if d:
            self._edit_dir.setText(d)
            self.dir_changed.emit(d)

    def _on_open(self) -> None:
        name = self.current_filename
        if name:
            self.file_open_requested.emit(name)

    def _on_prev(self) -> None:
        row = self._list_files.currentRow()
        if row > 0:
            self._list_files.setCurrentRow(row - 1)
            self.file_open_requested.emit(self._list_files.currentItem().text())

    def _on_next(self) -> None:
        row = self._list_files.currentRow()
        if row < self._list_files.count() - 1:
            self._list_files.setCurrentRow(row + 1)
            self.file_open_requested.emit(self._list_files.currentItem().text())

    def _on_ann_dblclick(self, item: QListWidgetItem) -> None:
        ann_id = item.data(Qt.UserRole)
        if ann_id is not None:
            self.annotation_detail_requested.emit(int(ann_id))


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _hhmmss_to_sec(s: str) -> float:
    """Convert 'hh:mm:ss' string to total seconds.  Returns 0 on error."""
    try:
        parts = s.strip().split(":")
        if len(parts) == 3:
            h, m, sec = parts
            return int(h) * 3600 + int(m) * 60 + float(sec)
        elif len(parts) == 2:
            m, sec = parts
            return int(m) * 60 + float(sec)
        return float(s)
    except (ValueError, AttributeError):
        return 0.0
