-- ECG Viewer annotation database schema (SQLite).
-- Replaces the Microsoft Access annotations.mdb used in the MATLAB version.

CREATE TABLE IF NOT EXISTS tblAnn (
    ID           INTEGER PRIMARY KEY AUTOINCREMENT,
    CreatedDate  TEXT    NOT NULL,
    RecordDate   TEXT,
    FileName     TEXT    NOT NULL,
    RelTime      REAL,
    Annotation   TEXT,
    Notes        TEXT
);

CREATE TABLE IF NOT EXISTS tblCompletedFiles (
    ID           INTEGER PRIMARY KEY AUTOINCREMENT,
    FileName     TEXT    NOT NULL UNIQUE,
    RecordDate   TEXT,
    Complete     INTEGER DEFAULT 1,
    CreatedDate  TEXT    NOT NULL,
    MeanHR       REAL,
    SDHR         REAL,
    PerOutlier   REAL,
    TotalOutlier INTEGER,
    TotalIBI     INTEGER,
    OutlierThr   TEXT,
    TemplateThr  TEXT,
    Notes        TEXT
);

CREATE INDEX IF NOT EXISTS idx_ann_filename
    ON tblAnn(FileName);

CREATE INDEX IF NOT EXISTS idx_completed_filename
    ON tblCompletedFiles(FileName);
