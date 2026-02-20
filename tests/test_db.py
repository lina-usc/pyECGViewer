"""Tests for annotations_db.py"""

import tempfile
from pathlib import Path

import pytest
from ecg_viewer.db.annotations_db import AnnotationsDB


@pytest.fixture
def tmp_db():
    with tempfile.TemporaryDirectory() as tmpdir:
        db = AnnotationsDB(db_path=Path(tmpdir) / "test.db")
        yield db
        db.close()


def test_add_and_get_annotation(tmp_db):
    ann_id = tmp_db.add_annotation(
        filename="test.mat",
        rel_time=12.3,
        annotation="artifact",
        notes="motion",
    )
    assert ann_id > 0
    anns = tmp_db.get_annotations("test.mat")
    assert len(anns) == 1
    assert anns[0]["Annotation"] == "artifact"
    assert abs(anns[0]["RelTime"] - 12.3) < 1e-6


def test_no_annotations_for_unknown_file(tmp_db):
    anns = tmp_db.get_annotations("nonexistent.mat")
    assert anns == []


def test_delete_annotation(tmp_db):
    ann_id = tmp_db.add_annotation("f.mat", 1.0, "test")
    tmp_db.delete_annotation(ann_id)
    anns = tmp_db.get_annotations("f.mat")
    assert len(anns) == 0


def test_mark_file_complete(tmp_db):
    assert not tmp_db.is_file_complete("f.mat")
    tmp_db.add_completed_file("f.mat", {
        "mean_hr": 72.0, "sd_hr": 5.0, "per_outlier": 2.5,
        "total_outlier": 5, "total_ibi": 200,
        "outlier_thr": "sd=3", "template_thr": "0.45/0.35",
    })
    assert tmp_db.is_file_complete("f.mat")


def test_remove_completed_file(tmp_db):
    tmp_db.add_completed_file("f.mat", {"mean_hr": 70.0, "sd_hr": 4.0,
                                          "per_outlier": 1.0,
                                          "total_outlier": 2, "total_ibi": 200,
                                          "outlier_thr": "", "template_thr": ""})
    tmp_db.remove_completed_file("f.mat")
    assert not tmp_db.is_file_complete("f.mat")


def test_context_manager():
    with tempfile.TemporaryDirectory() as tmpdir:
        with AnnotationsDB(db_path=Path(tmpdir) / "ctx.db") as db:
            db.add_annotation("x.mat", 0.0, "test")
            assert len(db.get_annotations("x.mat")) == 1
        # Connection should be closed; no error expected


def test_multiple_annotations_ordered_by_time(tmp_db):
    tmp_db.add_annotation("f.mat", 5.0, "second")
    tmp_db.add_annotation("f.mat", 1.0, "first")
    anns = tmp_db.get_annotations("f.mat")
    assert anns[0]["RelTime"] < anns[1]["RelTime"]
