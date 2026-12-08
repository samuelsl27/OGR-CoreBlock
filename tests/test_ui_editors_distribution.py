# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T5: the editor of a statistical distribution, off screen.

RF-18 (kind, mean, deviation grey with its reason where it is not used, relative limits with the
absolute ones beside them, «3σ», the truncated density with its limits and mean) and RF-19 (the reason
next to the field at fault and an empty chart). The density drawn is the core's (spec 010), checked
against closed forms: the uniform 1/(b − a) and the truncated normal φ((x − μ)/σ)/(σ·m) (Law and
Kelton 1991).
"""

from __future__ import annotations

import math

import numpy as np
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from scipy import stats

from ogr_coreblock.statistics import Distribution
from ogr_coreblock.units import Quantity, UnitSystem


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _editor(value=None, **kwargs):
    from ogr_coreblock.ui.editors.distribution import DistributionEditor
    from ogr_coreblock.ui.editors.model import DistributionValue

    _app()
    kwargs.setdefault("quantity", Quantity.STRESS)
    return DistributionEditor(value or DistributionValue(Distribution.NORMAL, 35.0, 2.0, 6.0, 6.0), **kwargs)


def test_the_editor_offers_the_eight_distributions_of_the_core_by_their_names():
    editor = _editor()
    names = [editor.kind.itemText(i) for i in range(editor.kind.count())]
    assert names == ["No distribution", "Normal", "Uniform", "Triangular", "Beta", "Exponential", "Lognormal", "Gamma"]
    assert editor.kind.currentData() == Distribution.NORMAL
    assert editor.value().params.tolist() == [35.0, 2.0, 6.0, 6.0]


def test_the_deviation_is_grey_with_its_reason_where_the_distribution_has_none():
    editor = _editor()
    assert editor.std.isEnabled()
    for kind in (Distribution.UNIFORM, Distribution.TRIANGULAR, Distribution.EXPONENTIAL):
        editor.kind.setCurrentIndex(editor.kind.findData(kind))
        assert not editor.std.isEnabled()
        assert editor.std.toolTip() == "This distribution has no standard deviation"
    editor.kind.setCurrentIndex(editor.kind.findData(Distribution.NONE))
    assert not editor.std.isEnabled() and not editor.relative_minimum.isEnabled()
    assert editor.relative_minimum.toolTip() == "No distribution: the datum is its mean"
    assert editor.chart.message() == "No distribution: the datum is its mean"


def test_the_absolute_limits_are_written_beside_the_relative_ones_and_follow_the_mean():
    editor = _editor()
    assert editor.minimum_label.text() == "Minimum: 29.00 kPa"
    assert editor.maximum_label.text() == "Maximum: 41.00 kPa"
    editor.mean.set_internal(40.0)
    editor.mean.valueChanged.emit(editor.mean.value())
    assert editor.minimum_label.text() == "Minimum: 34.00 kPa"


def test_three_sigma_puts_both_limits_three_deviations_away():
    from ogr_coreblock.ui.editors.model import DistributionValue

    editor = _editor(DistributionValue(Distribution.NORMAL, 35.0, 2.0, 1.0, 1.0))
    editor.three_sigma_button.click()
    assert editor.value().params.tolist() == [35.0, 2.0, 6.0, 6.0]
    editor.kind.setCurrentIndex(editor.kind.findData(Distribution.UNIFORM))
    assert not editor.three_sigma_button.isEnabled()
    assert editor.three_sigma_button.toolTip() == "This distribution has no standard deviation"
    editor.kind.setCurrentIndex(editor.kind.findData(Distribution.EXPONENTIAL))
    editor.three_sigma_button.click()  # spec 010, RF-5: three means
    assert editor.value().relative_maximum == 105.0


def test_the_density_drawn_is_the_truncated_one_with_its_limits_and_mean():
    editor = _editor()
    (_label, x, y, _colour), = editor.chart.series()
    assert math.isclose(x[0], 29.0) and math.isclose(x[-1], 41.0)
    mass = stats.norm.cdf(41.0, 35.0, 2.0) - stats.norm.cdf(29.0, 35.0, 2.0)
    assert np.allclose(y, stats.norm.pdf(x, 35.0, 2.0) / mass, rtol=1e-9)
    assert [m[0] for m in editor.chart.marks()] == [29.0, 35.0, 41.0]
    editor.kind.setCurrentIndex(editor.kind.findData(Distribution.UNIFORM))
    (_label, x, y, _colour), = editor.chart.series()
    assert np.allclose(y, 1.0 / 12.0, rtol=1e-9)


def test_the_density_is_shown_in_the_units_of_the_user():
    from ogr_coreblock.ui.editors.model import DistributionValue, Units

    editor = _editor(DistributionValue(Distribution.UNIFORM, 1000.0, 0.0, 500.0, 500.0),
                     units=Units(UnitSystem.METRIC_MPA))
    (_label, x, y, _colour), = editor.chart.series()
    assert math.isclose(x[0], 0.5) and math.isclose(x[-1], 1.5)
    assert np.allclose(y, 1.0)  # 1/(1.5 − 0.5) per MPa
    assert editor.mean.text() == "1 MPa"
    assert editor.chart.axes.get_xlabel() == "Value (MPa)"
    assert editor.value().mean == 1000.0


def test_a_bad_distribution_is_said_next_to_its_field_and_the_chart_is_empty():
    from ogr_coreblock.orientation import Code
    from ogr_coreblock.ui.editors.model import DistributionValue
    from ogr_coreblock.ui.editors.reasons import code_text

    editor = _editor(DistributionValue(Distribution.NORMAL, 35.0, 0.0, 6.0, 6.0))
    reason = code_text(Code.STANDARD_DEVIATION_INVALID)
    assert editor.invalid_reason() == reason
    assert editor.reasons["std"].text() == reason and editor.reasons["mean"].text() == ""
    assert editor.chart.message() == reason and not editor.chart.series()
    editor.set_value(DistributionValue(Distribution.TRIANGULAR, 10.0, 0.0, 1.0, 8.0))
    reason = code_text(Code.TRIANGULAR_MODE_OUTSIDE)  # mode 3·10 − 9 − 18 = 3 < 9
    assert editor.reasons["mean"].text() == reason and editor.reasons["std"].text() == ""
    editor.set_value(DistributionValue(Distribution.LOGNORMAL, -1.0, 1.0, 0.5, 0.5))
    assert editor.reasons["mean"].text() == code_text(Code.MEAN_NOT_POSITIVE)
    editor.set_value(DistributionValue(Distribution.NORMAL, 35.0, 2.0, 1.0, 1.0))
    assert editor.invalid_reason() == "" and editor.chart.series()


def test_a_mean_given_by_the_datum_is_grey_with_its_reason():
    editor = _editor(mean_fixed=True)
    assert not editor.mean.isEnabled()
    assert editor.mean.toolTip() == "The mean is the value of the datum"


def test_the_dialog_is_not_modal_and_applies_the_distribution():
    from ogr_coreblock.ui.editors.distribution import DistributionDialog
    from ogr_coreblock.ui.editors.model import DistributionValue

    _app()
    dialog = DistributionDialog(DistributionValue(Distribution.NORMAL, 35.0, 2.0, 6.0, 6.0),
                                quantity=Quantity.ANGLE, label="Friction angle")
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert not dialog.isModal() and dialog.windowTitle() == "Statistical distribution"
        assert dialog.editor.chart.axes.get_xlabel() == "Friction angle (°)"
        dialog.editor.std.set_internal(0.0)
        dialog.editor.std.valueChanged.emit(0.0)
        assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
        dialog.editor.std.set_internal(3.0)
        dialog.editor.std.valueChanged.emit(3.0)
        dialog.buttons.button(QDialogButtonBox.Ok).click()
        assert got == [DistributionValue(Distribution.NORMAL, 35.0, 3.0, 6.0, 6.0)] and not dialog.isVisible()
    finally:
        dialog.close()
