"""
annotations_db.py — SQLite annotation database.

Replaces the Microsoft Access 'annotations.mdb' and MATLAB Database Toolbox
calls used in ecgViewer.m (J. Ramshur, 2010).

The database is stored at ~/.ecgviewer/annotations.db by default.
"""

from __future__ import annotations

import datetime
import sqlite3
from pathlib import Path

_DEFAULT_DB_PATH = Path.home() / ".ecgviewer" / "annotations.db"
_SCHEMA_PATH = Path(__file__).parent / "schema.sql"


class AnnotationsDB:
    """
    Thin wrapper around a SQLite database holding ECG annotations and
    completed-file records.

    Usage
    -----
    >>> db = AnnotationsDB()
    >>> db.add_annotation("subject01.mat", rel_time=42.3,
    ...                   annotation="artifact", notes="")
    >>> anns = db.get_annotations("subject01.mat")
    >>> db.close()

    Use as a context manager to ensure the connection is closed:

    >>> with AnnotationsDB() as db:
    ...     anns = db.get_annotations("subject01.mat")
    """

    def __init__(self, db_path: str | Path = _DEFAULT_DB_PATH) -> None:
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    # ------------------------------------------------------------------
    # Context manager support
    # ------------------------------------------------------------------

    def __enter__(self) -> "AnnotationsDB":
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def close(self) -> None:
        """Close the database connection."""
        if self.conn:
            self.conn.close()

    # ------------------------------------------------------------------
    # Schema initialisation
    # ------------------------------------------------------------------

    def _init_schema(self) -> None:
        schema_sql = _SCHEMA_PATH.read_text(encoding="utf-8")
        self.conn.executescript(schema_sql)
        self.conn.commit()

    # ------------------------------------------------------------------
    # Annotations
    # ------------------------------------------------------------------

    def get_annotations(self, filename: str) -> list[dict]:
        """Return all annotations for *filename* as a list of dicts."""
        cur = self.conn.execute(
            "SELECT ID, CreatedDate, RecordDate, FileName, RelTime, "
            "Annotation, Notes "
            "FROM tblAnn WHERE FileName = ? ORDER BY RelTime",
            (filename,),
        )
        return [dict(row) for row in cur.fetchall()]

    def add_annotation(self,
                       filename: str,
                       rel_time: float,
                       annotation: str,
                       notes: str = "",
                       record_date: str = "") -> int:
        """
        Insert a new annotation and return its ID.

        Parameters
        ----------
        filename : str
            ECG filename (basename, matching tblAnn.FileName convention).
        rel_time : float
            Time (seconds) within the recording where the annotation was made.
        annotation : str
            Annotation text / label.
        notes : str
            Free-form notes.
        record_date : str
            Optional recording date string.
        """
        cur = self.conn.execute(
            "INSERT INTO tblAnn "
            "(CreatedDate, RecordDate, FileName, RelTime, Annotation, Notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                datetime.datetime.now().isoformat(timespec="seconds"),
                record_date,
                filename,
                rel_time,
                annotation,
                notes,
            ),
        )
        self.conn.commit()
        return cur.lastrowid

    def delete_annotation(self, ann_id: int) -> None:
        """Delete the annotation with the given *ann_id*."""
        self.conn.execute("DELETE FROM tblAnn WHERE ID = ?", (ann_id,))
        self.conn.commit()

    def get_annotation_detail(self, ann_id: int) -> dict | None:
        """Return a single annotation by *ann_id*, or None if not found."""
        cur = self.conn.execute(
            "SELECT * FROM tblAnn WHERE ID = ?", (ann_id,)
        )
        row = cur.fetchone()
        return dict(row) if row else None

    # ------------------------------------------------------------------
    # Completed files
    # ------------------------------------------------------------------

    def is_file_complete(self, filename: str) -> bool:
        """Return True if *filename* has been marked as reviewed/complete."""
        cur = self.conn.execute(
            "SELECT 1 FROM tblCompletedFiles "
            "WHERE FileName = ? AND Complete = 1",
            (filename,),
        )
        return cur.fetchone() is not None

    def add_completed_file(self, filename: str, stats: dict) -> None:
        """
        Mark *filename* as complete and store IBI/HR summary statistics.

        Expected keys in *stats*
        ------------------------
        record_date : str
        mean_hr     : float    (beats/min)
        sd_hr       : float
        per_outlier : float    (%)
        total_outlier : int
        total_ibi   : int
        outlier_thr : str      (description of outlier filter settings)
        template_thr : str     (description of template detection settings)
        notes       : str
        """
        self.conn.execute(
            "INSERT OR REPLACE INTO tblCompletedFiles "
            "(FileName, RecordDate, Complete, CreatedDate, MeanHR, SDHR, "
            "PerOutlier, TotalOutlier, TotalIBI, OutlierThr, TemplateThr, Notes) "
            "VALUES (?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                filename,
                stats.get("record_date", ""),
                datetime.datetime.now().isoformat(timespec="seconds"),
                stats.get("mean_hr"),
                stats.get("sd_hr"),
                stats.get("per_outlier"),
                stats.get("total_outlier"),
                stats.get("total_ibi"),
                stats.get("outlier_thr", ""),
                stats.get("template_thr", ""),
                stats.get("notes", ""),
            ),
        )
        self.conn.commit()

    def get_completed_file(self, filename: str) -> dict | None:
        """Return completion record for *filename*, or None."""
        cur = self.conn.execute(
            "SELECT * FROM tblCompletedFiles WHERE FileName = ?",
            (filename,),
        )
        row = cur.fetchone()
        return dict(row) if row else None

    def remove_completed_file(self, filename: str) -> None:
        """Unmark *filename* as complete."""
        self.conn.execute(
            "DELETE FROM tblCompletedFiles WHERE FileName = ?", (filename,)
        )
        self.conn.commit()
