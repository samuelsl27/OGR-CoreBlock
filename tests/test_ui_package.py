# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001: the first interface test, with the [gui] extra.

A window of the suite's look (``ogr_ui``) built off screen, its theme, and
the preferences going where the runner says. It gives RF-15 to RF-17 a real
window to work on, beyond the runner's fake folders.
"""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMainWindow

from ogr_ui.themes import apply_theme, current_theme
from ogr_ui.user_prefs import Preferences


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_a_window_with_the_suite_theme_opens_off_screen():
    app = _app()
    previous = current_theme(app)
    try:
        apply_theme(app, "dark")
        window = QMainWindow()
        window.setWindowTitle("OGR CoreBlock")
        window.show()
        assert window.isVisible()
        assert current_theme(app) == "dark"
        assert QApplication.platformName() == "offscreen"
    finally:
        apply_theme(app, previous)  # rule 5: the theme is restored


def test_the_preferences_of_ogr_ui_stay_in_the_run_folder():
    folder = Path(os.environ["OGR_SETTINGS_DIR"])
    Preferences("OGR CoreBlock tests", "ogr-coreblock-tests").save_language("es")
    assert (folder / "ogr-coreblock-tests.ini").exists()
