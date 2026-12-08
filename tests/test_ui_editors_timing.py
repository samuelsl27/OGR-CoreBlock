# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, «Rendimiento»: redrawing a chart (τ–σn, the bolt diagram, the density) when a parameter
changes takes less than 100 ms, and pasting 1000 rows less than 1 s. Measured on the development PC
(the runner runs these alone, at the end)."""

from __future__ import annotations

import time

from PySide6.QtWidgets import QApplication

TIMED = ("test_changing_a_joint_parameter_redraws_the_curve_in_less_than_a_tenth_of_a_second",
         "test_changing_a_bolt_parameter_redraws_the_diagram_in_less_than_a_tenth_of_a_second",
         "test_changing_the_deviation_redraws_the_density_in_less_than_a_tenth_of_a_second",
         "test_pasting_a_thousand_rows_takes_less_than_a_second")


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _best(action, repeats: int = 5) -> float:
    """The best of a few runs, in seconds: the time of the code, not of a busy processor."""

    best = float("inf")
    for index in range(repeats):
        start = time.perf_counter()
        action(index)
        best = min(best, time.perf_counter() - start)
    return best


def test_changing_a_joint_parameter_redraws_the_curve_in_less_than_a_tenth_of_a_second():
    from ogr_coreblock.strength import StrengthModel
    from ogr_coreblock.ui.editors import JointPropertiesEditor, JointProperty

    _app()
    editor = JointPropertiesEditor((JointProperty.default("p", "P", "#e69f00"),))
    editor.resize(1000, 600)
    editor.show()
    box = editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[1]
    draws = editor.chart.draws
    elapsed = _best(lambda i: box.setValue(30.0 + i))
    assert editor.chart.draws == draws + 5
    assert elapsed < 0.1, f"{elapsed * 1000:.0f} ms"
    editor.close()


def test_changing_a_bolt_parameter_redraws_the_diagram_in_less_than_a_tenth_of_a_second():
    from ogr_coreblock.support import BoltType
    from ogr_coreblock.ui.editors import BoltPropertiesEditor, BoltProperty

    _app()
    editor = BoltPropertiesEditor((BoltProperty.default("b", "B", "#0072b2").replace(kind=BoltType.GROUTED),))
    editor.resize(1000, 600)
    editor.show()
    box = editor.parameter_rows["plate_capacity"].box
    draws = editor.chart.draws
    elapsed = _best(lambda i: box.setValue(110.0 + i))  # each a new value: each one redraws
    assert editor.chart.draws == draws + 5
    assert elapsed < 0.1, f"{elapsed * 1000:.0f} ms"
    editor.close()


def test_changing_the_deviation_redraws_the_density_in_less_than_a_tenth_of_a_second():
    from ogr_coreblock.statistics import Distribution
    from ogr_coreblock.ui.editors import DistributionEditor, DistributionValue

    _app()
    editor = DistributionEditor(DistributionValue(Distribution.LOGNORMAL, 35.0, 2.0, 6.0, 6.0))
    editor.resize(600, 500)
    editor.show()
    draws = editor.chart.draws
    elapsed = _best(lambda i: editor.std.setValue(2.5 + 0.1 * i))
    assert editor.chart.draws == draws + 5
    assert elapsed < 0.1, f"{elapsed * 1000:.0f} ms"
    editor.close()


def test_pasting_a_thousand_rows_takes_less_than_a_second():
    from ogr_coreblock.ui.editors import JointOrientationTable, JointProperty

    _app()
    table = JointOrientationTable()
    table.set_properties((JointProperty.default("p", "Strong", "#e69f00"),))
    text = "".join(f"{(i % 90)},5\t{i % 360}\tStrong\n" for i in range(1000))
    start = time.perf_counter()
    result = table.paste_text(text)
    elapsed = time.perf_counter() - start
    assert len(result.rows) == 1000 and len(table.rows()) == 1000
    assert elapsed < 1.0, f"{elapsed:.2f} s"
