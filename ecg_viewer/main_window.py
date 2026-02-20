"""
main_window.py — ECG Viewer main application window.

Python port of ecgViewer.m (J. Ramshur, 2010).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PySide6.QtWidgets import (QMainWindow, QWidget, QSplitter, QVBoxLayout,
                              QTabWidget, QStatusBar, QInputDialog,
                              QMessageBox, QDialog, QFormLayout,
                              QDialogButtonBox, QLineEdit, QLabel)
from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QKeyEvent

from .state import AppState
from .pipeline import process_ecg, compute_stats, _load_template
from .io.ecg_reader import load_ecg
from .io.ecg_exporter import export_ecg, export_ibi
from .db.annotations_db import AnnotationsDB
from .workers.ecg_processor import ECGProcessorWorker
from .gui.file_panel import FilePanel
from .gui.ecg_plot_widget import ECGPlotWidget
from .gui.ibi_plot_widget import IBIPlotWidget
from .gui.filter_panel import FilterPanel
from .gui.beat_detect_panel import BeatDetectPanel
from .gui.ibi_filter_panel import IBIFilterPanel
from .gui.export_panel import ExportPanel
from .gui.summary_panel import SummaryPanel

_APP_NAME = "ECGViewer"
_ORG_NAME = "ECGViewer"


class MainWindow(QMainWindow):
    """
    Main window for ECG Viewer.

    Assembles all sub-panels, wires signals, manages AppState, and
    dispatches processing to the background worker.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ECG Viewer")
        self.resize(1100, 675)

        self._state = AppState()
        self._worker: ECGProcessorWorker | None = None
        self._db: AnnotationsDB | None = None

        self._settings = QSettings(_ORG_NAME, _APP_NAME)
        self._build_ui()
        self._restore_settings()
        self._try_open_db()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        splitter = QSplitter(Qt.Horizontal)

        # --- Left panel ---
        default_dir = str(Path(__file__).parent.parent / "sampleData")
        default_tmpl = str(Path(__file__).parent.parent / "templates" /
                           "sample_template.mat")
        self._file_panel = FilePanel(default_dir=default_dir)
        splitter.addWidget(self._file_panel)

        # --- Right panel ---
        right = QWidget()
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(2, 2, 2, 2)

        self._ecg_plot = ECGPlotWidget()
        self._ibi_plot = IBIPlotWidget()
        right_layout.addWidget(self._ecg_plot, stretch=6)
        right_layout.addWidget(self._ibi_plot, stretch=2)

        # Tool tabs
        self._tabs = QTabWidget()
        self._filter_panel = FilterPanel()
        self._beat_panel = BeatDetectPanel(default_template=default_tmpl)
        self._ibi_panel = IBIFilterPanel()
        self._export_panel = ExportPanel()
        self._summary_panel = SummaryPanel()

        self._tabs.addTab(self._filter_panel,  "ECG Filter")
        self._tabs.addTab(self._beat_panel,    "Beat Detect")
        self._tabs.addTab(self._ibi_panel,     "IBI Filter")
        self._tabs.addTab(self._export_panel,  "Export")
        self._tabs.addTab(self._summary_panel, "Summary")

        right_layout.addWidget(self._tabs, stretch=3)
        right.setLayout(right_layout)
        splitter.addWidget(right)
        splitter.setSizes([230, 870])

        self.setCentralWidget(splitter)
        self.setStatusBar(QStatusBar())

        # --- Wire signals ---
        self._file_panel.dir_changed.connect(self._on_dir_changed)
        self._file_panel.file_open_requested.connect(self._open_file)
        self._file_panel.annotation_detail_requested.connect(
            self._show_annotation_detail)

        self._ecg_plot.annotation_requested.connect(self._add_annotation)
        self._ecg_plot.mark_complete_requested.connect(self._mark_complete)

        self._filter_panel.options_changed.connect(
            lambda _: self._run_pipeline(level=3))
        self._beat_panel.options_changed.connect(
            lambda _: self._run_pipeline(level=2))
        self._ibi_panel.options_changed.connect(
            lambda _: self._run_pipeline(level=1))

        self._export_panel.export_ecg_requested.connect(self._export_ecg)
        self._export_panel.export_ibi_requested.connect(self._export_ibi)

    # ------------------------------------------------------------------
    # Settings persistence
    # ------------------------------------------------------------------

    def _restore_settings(self) -> None:
        default_dir = str(Path(__file__).parent.parent / "sampleData")
        last_dir = self._settings.value("last_dir", default_dir)
        self._file_panel._edit_dir.setText(last_dir)
        self._on_dir_changed(last_dir)

        template_path = self._settings.value(
            "template_path",
            str(Path(__file__).parent.parent / "templates" /
                "sample_template.mat")
        )
        self._beat_panel._edit_template.setText(template_path)

    def closeEvent(self, event) -> None:
        self._settings.setValue("last_dir", self._file_panel.current_dir)
        self._settings.setValue("template_path",
                                 self._beat_panel.template_path)
        if self._db:
            self._db.close()
        event.accept()

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------

    def _try_open_db(self) -> None:
        try:
            self._db = AnnotationsDB()
            self._state.use_db = True
        except Exception as exc:
            self.statusBar().showMessage(
                f"Annotation database unavailable: {exc}", 5000)
            self._state.use_db = False

    # ------------------------------------------------------------------
    # File management
    # ------------------------------------------------------------------

    def _on_dir_changed(self, directory: str) -> None:
        directory = directory.strip()
        if not Path(directory).is_dir():
            return

        ffilter = self._file_panel.file_filter
        import glob
        files = sorted(
            Path(f).name
            for f in glob.glob(str(Path(directory) / ffilter))
        )

        completed: set[str] = set()
        if self._db:
            completed = {f for f in files if self._db.is_file_complete(f)}

        self._file_panel.populate_files(files, completed)
        self._state.file_list = files
        self._state.current_dir = directory

    def _open_file(self, filename: str) -> None:
        if not filename:
            return

        file_path = Path(self._state.current_dir) / filename
        try:
            t, ecg, sr = load_ecg(
                file_path,
                sample_rate=self._file_panel.sample_rate,
                start_sec=self._file_panel.start_seconds,
                length_sec=self._file_panel.length_seconds,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Load Error", str(exc))
            return

        self._state.reset_signal()
        self._state.ecg_raw = ecg
        self._state.ecg_filtered = ecg.copy()
        self._state.time_axis = t
        self._state.sample_rate = sr
        self._state.n_samples = len(ecg)
        self._state.current_file = filename

        # Load template
        tmpl_path = self._beat_panel.template_path
        if tmpl_path:
            tmpl = _load_template(tmpl_path)
            self._state.template = tmpl
            self._state.template_path = tmpl_path

        # Load annotations
        if self._db:
            self._state.annotations = self._db.get_annotations(filename)
            self._file_panel.populate_annotations(self._state.annotations)

        self._ecg_plot.set_data(t, ecg, sample_rate=sr)
        self._ibi_plot.clear()
        self._summary_panel.clear()
        self._state.is_ready = True

        self.statusBar().showMessage(
            f"Loaded {filename}  |  {len(ecg)} samples  |  {sr:.0f} Hz")

        self._run_pipeline(level=3)

    # ------------------------------------------------------------------
    # Processing pipeline
    # ------------------------------------------------------------------

    def _collect_opts(self) -> dict:
        opts = {}
        opts.update(self._filter_panel.opts)
        opts.update(self._beat_panel.opts)
        opts.update(self._ibi_panel.opts)
        return opts

    def _run_pipeline(self, level: int = 3) -> None:
        if not self._state.is_ready:
            return

        # Stop any running worker
        if self._worker and self._worker.isRunning():
            self._worker.quit()
            self._worker.wait()

        opts = self._collect_opts()

        # Update template from beat panel
        tmpl_path = self._beat_panel.template_path
        if tmpl_path and tmpl_path != self._state.template_path:
            self._state.template = _load_template(tmpl_path)
            self._state.template_path = tmpl_path

        self._worker = ECGProcessorWorker(self._state, opts, level=level)
        self._worker.finished.connect(self._on_pipeline_finished)
        self._worker.error.connect(
            lambda msg: self.statusBar().showMessage(f"Error: {msg}", 5000))
        self.statusBar().showMessage("Processing…")
        self._worker.start()

    def _on_pipeline_finished(self, new_state: AppState) -> None:
        self._state = new_state

        # Update ECG plot (beat markers + outliers)
        self._ecg_plot.update_beats(new_state.index_r, new_state.art)

        # Update IBI plot
        self._ibi_plot.update_plot(new_state.ibi, new_state.art)

        # Update summary
        stats = compute_stats(new_state.ibi, new_state.art)
        self._summary_panel.update_stats(stats)

        n_beats = len(new_state.index_r)
        n_art = int(new_state.art.sum()) if len(new_state.art) > 0 else 0
        self.statusBar().showMessage(
            f"Ready  |  {n_beats} beats  |  {n_art} artifacts  "
            f"|  Mean HR {new_state.mean_hr:.1f} bpm"
            if not np.isnan(new_state.mean_hr) else
            f"Ready  |  {n_beats} beats  |  {n_art} artifacts"
        )

    # ------------------------------------------------------------------
    # Annotations
    # ------------------------------------------------------------------

    def _add_annotation(self, time_s: float) -> None:
        if not self._state.use_db or not self._db:
            return

        text, ok = QInputDialog.getText(
            self, "Add Annotation",
            f"Annotation at {time_s:.3f} s:"
        )
        if not ok or not text.strip():
            return

        notes, ok2 = QInputDialog.getText(self, "Notes", "Notes (optional):")
        if not ok2:
            notes = ""

        ann_id = self._db.add_annotation(
            filename=self._state.current_file,
            rel_time=time_s,
            annotation=text.strip(),
            notes=notes,
        )
        self._state.annotations = self._db.get_annotations(
            self._state.current_file)
        self._file_panel.populate_annotations(self._state.annotations)
        self.statusBar().showMessage(
            f"Annotation added at {time_s:.3f} s (ID {ann_id})", 3000)

    def _show_annotation_detail(self, ann_id: int) -> None:
        if not self._db:
            return
        ann = self._db.get_annotation_detail(ann_id)
        if not ann:
            return
        msg = "\n".join(f"{k}: {v}" for k, v in ann.items())
        QMessageBox.information(self, "Annotation Detail", msg)

    def _mark_complete(self) -> None:
        if not self._state.use_db or not self._db:
            return
        filename = self._state.current_file
        if not filename:
            return

        stats = compute_stats(self._state.ibi, self._state.art)
        stats_for_db = {
            'mean_hr':       stats['mean_hr'],
            'sd_hr':         stats['sd_hr'],
            'per_outlier':   stats['per_outlier'],
            'total_outlier': stats['n_outliers'],
            'total_ibi':     stats['n_beats'],
            'outlier_thr':   repr(self._ibi_panel.opts),
            'template_thr':  repr(self._beat_panel.opts),
        }
        self._db.add_completed_file(filename, stats_for_db)
        self._file_panel.mark_file_complete(filename)
        self.statusBar().showMessage(f"{filename} marked as complete.", 3000)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _export_ecg(self, file_path: str, window_only: bool) -> None:
        if not self._state.is_ready:
            return
        try:
            export_ecg(
                self._state.ecg_filtered,
                self._state.time_axis,
                file_path,
                window_only=window_only,
            )
            self.statusBar().showMessage(f"ECG exported to {file_path}", 3000)
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", str(exc))

    def _export_ibi(self, file_path: str, window_only: bool) -> None:
        if not self._state.is_ready or self._state.ibi.shape[0] == 0:
            return
        try:
            export_ibi(self._state.ibi, file_path, window_only=window_only)
            self.statusBar().showMessage(f"IBI exported to {file_path}", 3000)
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", str(exc))

    # ------------------------------------------------------------------
    # Keyboard navigation (mirrors KeyPressFcn in ecgViewer.m)
    # ------------------------------------------------------------------

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()

        if key == Qt.Key_Left:
            self._ecg_plot.step_backward()
        elif key == Qt.Key_Right:
            self._ecg_plot.step_forward()
        elif key in (Qt.Key_Up, Qt.Key_Down):
            # Navigate to next/prev outlier
            if self._state.ibi.shape[0] > 0 and len(self._state.art) > 0:
                art_mask = self._state.art
                outlier_times = self._state.ibi[art_mask, 0]
                direction = 1 if key == Qt.Key_Up else -1
                self._ecg_plot.navigate_to_outlier(direction, outlier_times)
        else:
            super().keyPressEvent(event)
