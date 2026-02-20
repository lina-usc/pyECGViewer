# SPDX-License-Identifier: GPL-3.0-or-later
#
# ECG Viewer (Python)
# Copyright (C) 2024  LINA Lab, University of Southern California
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# This software is a Python port of ECG_Viewer, a MATLAB application
# originally developed by Jonathan Ramshur (https://github.com/jramshur/ECG_Viewer),
# also licensed under GPL-3.0.
"""
app.py — Entry point for ECG Viewer.

Run with:
    python -m ecg_viewer
or (after pip install):
    ecg-viewer
"""

import sys
from PySide6.QtWidgets import QApplication
from .main_window import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Python ECG Viewer")
    app.setOrganizationName("LINA@USC")

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
