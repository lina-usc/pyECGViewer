# ECG Viewer (Python)

A Python/Qt desktop application for loading, filtering, beat-detecting, and
exporting single-lead ECG recordings. This is a port of the original
[ECG_Viewer MATLAB application](https://github.com/jramshur/ECG_Viewer) by
Jonathan Ramshur, re-implemented in Python using PySide6, NumPy, SciPy,
PyWavelets, and Matplotlib.

## Features

- **File browser** — browse a directory of ECG files; completed files are
  highlighted
- **Flexible file format support** — loads `.mat` (MATLAB), `.txt`, `.dat`,
  and `.csv` files; handles 1-column (amplitude only) and 2-column
  (time, amplitude) layouts
- **ECG filtering**
  - *None* — raw signal pass-through
  - *FastSmooth* — running-average band-pass (high-pass baseline removal +
    optional low-pass smoothing)
  - *Wavelet* — discrete wavelet decomposition with selective sub-band
    removal (Daubechies, Symlets, Coiflets families via PyWavelets)
- **Beat detection** — template-matching R-peak detector with configurable
  threshold and template file
- **IBI computation & filtering** — interbeat interval series with outlier
  detection and artifact flagging
- **Summary statistics** — mean HR, HR SD, percentage and count of outliers
- **Annotations** — time-stamped per-file annotations stored in a local
  SQLite database; mark files as complete
- **Export** — save filtered ECG or IBI series to CSV (full recording or
  current view window)
- **Keyboard navigation** — `←`/`→` to scroll the ECG window; `↑`/`↓` to
  jump to the next/previous outlier beat

## Requirements

- Python ≥ 3.9
- PySide6 ≥ 6.5
- NumPy ≥ 1.24
- SciPy ≥ 1.10
- PyWavelets ≥ 1.4
- Matplotlib ≥ 3.7

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd ECGViewer_Python

# Install in editable mode (recommended for development)
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

## Running

```bash
# After pip install
ecg-viewer

# Or directly
python -m ecg_viewer
```

## Project Structure

```
ecg_viewer/
├── app.py                  # Entry point
├── main_window.py          # Main Qt window, wires all panels together
├── pipeline.py             # Processing pipeline (filter → detect → IBI)
├── state.py                # Shared application state dataclass
├── gui/                    # Qt panel widgets
│   ├── ecg_plot_widget.py
│   ├── ibi_plot_widget.py
│   ├── file_panel.py
│   ├── filter_panel.py
│   ├── beat_detect_panel.py
│   ├── ibi_filter_panel.py
│   ├── export_panel.py
│   └── summary_panel.py
├── io/
│   ├── ecg_reader.py       # Load .mat / .txt / .dat / .csv
│   └── ecg_exporter.py     # Export ECG and IBI to CSV
├── signal_processing/
│   ├── ecg_filters.py      # FastSmooth and wavelet filters
│   ├── fastsmooth.py       # Running-average smoother
│   ├── peak_detect.py      # R-peak detection
│   ├── match_template.py   # Template-based beat matching
│   ├── locate_outliers.py  # IBI outlier detection
│   └── leslie_ibi_filt.py  # Additional IBI filtering
├── db/
│   ├── annotations_db.py   # SQLite annotation database
│   └── schema.sql
└── workers/
    └── ecg_processor.py    # Background QThread processing worker
sampleData/                 # Example ECG files (.mat and .txt)
templates/                  # Example beat template (.mat)
tests/                      # pytest test suite
```

## Running Tests

```bash
pytest
```

## Origin & Attribution

This application is a Python port of **ECG_Viewer**, a MATLAB application
originally developed by **Jonathan Ramshur**:

> Ramshur, J. (2010). *ECG_Viewer* [MATLAB software].
> https://github.com/jramshur/ECG_Viewer

The algorithms, processing pipeline, and overall workflow are derived from
the original MATLAB code. See [NOTICE](NOTICE) for full attribution details.

## License

This program is free software, distributed under the terms of the
**GNU General Public License v3** (GPL-3.0-or-later). See [LICENSE](LICENSE)
for the full license text.

The original MATLAB ECG_Viewer is also released under GPL-3.0.
