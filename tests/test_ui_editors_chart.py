# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T3: the chart of the editors, matplotlib inside the editor, off screen.

RF-11, RF-14, RF-18 (curves, diagrams and densities with their marks), RF-19 (an empty chart says
why), RF-23 (the colours of the theme), the decimal point of the suite and the cursor that reads a
value.
"""

from __future__ import annotations

import numpy as np
from PySide6.QtWidgets import QApplication


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _chart():
    from ogr_coreblock.ui.editors.chart import Chart

    _app()
    chart = Chart()
    chart.resize(600, 400)
    return chart


def test_the_chart_draws_what_it_is_given():
    chart = _chart()
    xs = np.linspace(0.0, 10.0, 11)
    chart.plot([("τ", xs, 2.0 * xs, "#0072b2")], "σn (kPa)", "τ (kPa)", marks=[(5.0, "#d55e00", "x = 5")])
    assert len(chart.axes.lines) == 2  # the curve and the mark
    (label, x, y, colour), = chart.series()
    assert label == "τ" and np.array_equal(x, xs) and np.array_equal(y, 2.0 * xs) and colour == "#0072b2"
    assert chart.axes.get_xlabel() == "σn (kPa)" and chart.axes.get_ylabel() == "τ (kPa)"
    assert chart.marks() == [(5.0, "#d55e00", "x = 5")]
    assert chart.message() == ""
    assert not chart.axes.xaxis.get_major_formatter().get_useLocale()  # the decimal point of the suite


def test_an_empty_chart_says_why():
    chart = _chart()
    chart.plot([("a", [0, 1], [0, 1], "#000000")], "x", "y")
    chart.set_message("The standard deviation must be greater than 0")
    assert chart.series() == [] and not chart.axes.lines
    assert chart.message() == "The standard deviation must be greater than 0"
    assert any(t.get_text() == chart.message() for t in chart.axes.texts)


def test_the_chart_takes_the_colours_of_the_theme():
    from matplotlib.colors import to_hex
    from ogr_ui.themes import apply_theme, current_theme, theme_color

    app = _app()
    previous = current_theme(app)
    chart = _chart()
    chart.show()
    try:
        apply_theme(app, "light")
        app.processEvents()
        chart.plot([("a", [0, 1], [0, 1], "#000000")], "x", "y")
        assert to_hex(chart.figure.get_facecolor()) == theme_color("canvas_bg", "light")
        before = chart.draws
        apply_theme(app, "dark")
        app.processEvents()
        assert chart.draws > before  # told, and drawn again
        assert to_hex(chart.figure.get_facecolor()) == theme_color("canvas_bg", "dark")
        assert to_hex(chart.axes.xaxis.label.get_color()) == theme_color("ink", "dark")
    finally:
        apply_theme(app, previous)
        chart.close()


def test_moving_the_cursor_over_the_chart_says_where_it_is():
    from matplotlib.backend_bases import MouseEvent

    chart = _chart()
    chart.plot([("a", [0.0, 100.0], [0.0, 50.0], "#000000")], "x", "y")
    chart.canvas.draw()
    got = []
    chart.cursor_moved.connect(got.append)
    x, y = chart.axes.transData.transform((40.0, 10.0))
    event = MouseEvent("motion_notify_event", chart.canvas, x, y)
    chart.canvas.callbacks.process("motion_notify_event", event)
    assert len(got) == 1 and abs(got[0] - 40.0) < 1e-6
    outside = MouseEvent("motion_notify_event", chart.canvas, 1.0, 1.0)
    chart.canvas.callbacks.process("motion_notify_event", outside)
    assert len(got) == 1  # outside the axes, nothing
