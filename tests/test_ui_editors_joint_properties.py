# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T7 and T8: the editor of joint properties, off screen.

RF-10 (the list with colour and its commands, name, colour, model, parameters with their defaults and
waviness), RF-11 (the formula and the curve τ–σn, its range and the instantaneous cohesion and friction
under the cursor), RF-12 (the program's pages; the distribution of each parameter and the correlation
cohesion–friction in a probabilistic analysis), RF-2 (a bad datum or name does not let it be applied),
B11 (cohesion marked). The curves drawn are the core's (spec 005), checked against their closed forms:
Mohr-Coulomb τ = c + σn·tan φ + σn·tan i and Barton-Bandis τ = σn·tan(JRC·log₁₀(JCS/σn) + φr) (Barton
and Choubey 1977).
"""

from __future__ import annotations

import math

import numpy as np
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QLabel, QMainWindow, QVBoxLayout, QWidget

from ogr_coreblock.strength import StrengthModel
from ogr_coreblock.units import UnitSystem


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _properties():
    from ogr_coreblock.ui.editors.model import JointProperty

    return (JointProperty.default("p1", "Strong", "#e69f00"), JointProperty.default("p2", "Weak", "#56b4e9"),
            JointProperty.default("p3", "Clay", "#009e73"))


def _editor(**kwargs):
    from ogr_coreblock.ui.editors.joint_properties import JointPropertiesEditor

    _app()
    editor = JointPropertiesEditor(_properties(), **kwargs)
    editor.resize(1000, 600)
    return editor


def _set(box, value):
    """Write ``value`` (in the units shown) in a box as the user would."""

    box.setValue(value)


def _row_texts(editor):
    return [editor.list.item(i).text() for i in range(editor.list.count()) if not editor.list.item(i).isHidden()]


# ------------------------------------------------------------ T7: the list and the fields (RF-10)


def test_the_list_shows_each_property_with_its_colour_and_the_first_is_chosen():
    editor = _editor()
    assert _row_texts(editor) == ["Strong", "Weak", "Clay"]
    icon = editor.list.item(1).icon()
    assert icon.pixmap(8, 8).toImage().pixelColor(4, 4).name() == "#56b4e9"
    assert editor.name.text() == "Strong" and editor.colour.colour() == "#e69f00"
    assert editor.model_combo.currentData() == StrengthModel.MOHR_COULOMB
    assert editor.values() == _properties()  # RF-4: unchanged until edited


def test_each_model_shows_its_parameters_with_the_defaults_of_the_core_and_their_units():
    editor = _editor()
    boxes = editor.parameter_boxes(StrengthModel.MOHR_COULOMB)
    assert [b.text() for b in boxes] == ["0 kPa", "35°", "0 kPa"]
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.BARTON_BANDIS))
    assert [b.text() for b in editor.parameter_boxes(StrengthModel.BARTON_BANDIS)] == ["10", "30000 kPa", "30°"]
    assert editor.values()[0].model == StrengthModel.BARTON_BANDIS
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.POWER_CURVE))
    assert [b.text() for b in editor.parameter_boxes(StrengthModel.POWER_CURVE)] == [
        "0.7 kPa^(1−b)", "1", "3 kPa", "0 kPa"]
    editor.set_units(__import__("ogr_coreblock.ui.editors.model", fromlist=["Units"]).Units(UnitSystem.METRIC_MPA))
    assert editor.parameter_boxes(StrengthModel.POWER_CURVE)[2].text() == "0.003 MPa"
    assert editor.values()[0].parameter("cohesion") == 3.0  # RF-1: the datum does not change


def test_changing_the_model_and_back_keeps_the_parameters_of_the_first():
    editor = _editor()
    _set(editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[1], 30.0)
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.BARTON_BANDIS))
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.MOHR_COULOMB))
    assert editor.values()[0].values().tolist() == [0.0, 30.0, 0.0, 0.0]
    assert editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[1].text() == "30°"


def test_the_formula_of_the_model_is_shown_with_the_waviness():
    editor = _editor()
    assert editor.formula.text() == "τ = c + σn·tan φ + σn·tan i"
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.BARTON_BANDIS))
    assert editor.formula.text() == "τ = σn·tan(JRC·log₁₀(JCS/σn) + φr) + σn·tan i"


def test_choosing_another_property_shows_its_own_values():
    editor = _editor()
    _set(editor.waviness, 5.0)
    editor.list.setCurrentRow(1)
    assert editor.name.text() == "Weak" and editor.waviness.text() == "0°"
    editor.list.setCurrentRow(0)
    assert editor.waviness.text() == "5°" and editor.values()[0].waviness == 5.0


def test_name_and_colour_are_edited_and_a_repeated_or_empty_name_is_refused_with_its_reason():
    editor = _editor()
    editor.name.setText("Very strong")
    editor.colour.set_colour("#123456", emit=True)
    assert editor.values()[0].name == "Very strong" and editor.values()[0].colour == "#123456"
    assert editor.list.item(0).text() == "Very strong"
    editor.name.setText("Weak")
    assert editor.invalid_reason() == "Another property is called «Weak»"
    assert editor.name_reason.text() == editor.invalid_reason()
    editor.name.setText(" ")
    assert editor.invalid_reason() == "Give the property a name"
    editor.name.setText("Strong")
    assert editor.invalid_reason() == ""


def test_a_bad_parameter_is_said_and_refused():
    editor = _editor()
    _set(editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[1], 90.0)
    assert editor.invalid_reason() == "Strong: Must be less than 90°"
    _set(editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[1], 40.0)
    assert editor.invalid_reason() == ""


def test_add_delete_move_and_copy_values_with_their_reasons():
    from ogr_ui.testing import menus

    editor = _editor()
    actions = editor.actions()
    actions["add"].trigger()
    added = editor.values()[-1]
    assert added.name == "Joint property 4" and added.key not in ("p1", "p2", "p3")
    assert added.colour not in ("#e69f00", "#56b4e9", "#009e73")  # B4: a colour not yet taken
    assert editor.list.currentRow() == 3 and editor.name.text() == "Joint property 4"
    actions["move_up"].trigger()
    assert [p.name for p in editor.values()] == ["Strong", "Weak", "Joint property 4", "Clay"]
    editor.list.setCurrentRow(0)
    assert not actions["move_up"].isEnabled() and actions["move_up"].statusTip() == "It is already the first"
    _set(editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[0], 25.0)
    editor.copy_values_to("p3")
    copied = next(p for p in editor.values() if p.key == "p3")
    assert copied.parameter("cohesion") == 25.0 and copied.name == "Clay" and copied.colour == "#009e73"
    editor.set_used({"p1", "p2"})
    assert not actions["delete"].isEnabled()
    assert actions["delete"].statusTip() == "Joints use this property: give them another one first"
    editor.list.setCurrentRow(3)
    assert actions["delete"].isEnabled()
    actions["delete"].trigger()
    assert [p.key for p in editor.values()] == ["p1", "p2", added.key]
    window = QMainWindow()
    editor.fill_menu(window.menuBar().addMenu("Properties"))
    assert not menus.unreachable(window, actions) and not menus.silent_disabled(window)


def test_the_last_property_cannot_be_deleted():
    from ogr_coreblock.ui.editors.joint_properties import JointPropertiesEditor

    _app()
    editor = JointPropertiesEditor(_properties()[:1])
    assert not editor.actions()["delete"].isEnabled()
    assert editor.actions()["delete"].statusTip() == "A joint property is always needed"
    assert not editor.actions()["copy_values"].isEnabled()
    assert editor.actions()["copy_values"].statusTip() == "There is no other property"


def test_show_only_used_hides_the_others():
    editor = _editor()
    assert not editor.actions()["show_used"].isEnabled()  # nobody said which are used
    editor.set_used({"p2"})
    editor.actions()["show_used"].trigger()
    assert _row_texts(editor) == ["Weak"] and editor.name.text() == "Weak"
    editor.actions()["show_used"].trigger()
    assert _row_texts(editor) == ["Strong", "Weak", "Clay"]


def test_cohesion_is_marked_as_not_on_the_side_of_safety():
    editor = _editor()
    assert not editor.safety_note.isVisibleTo(editor)
    _set(editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[0], 10.0)
    assert editor.safety_note.isVisibleTo(editor)
    assert editor.safety_note.text().startswith("Cohesion and tensile strength only raise the factor of safety")


# ------------------------------------------------------------ T8: the curve τ–σn and the extensions


def test_the_curve_of_mohr_coulomb_with_waviness_is_its_formula():
    editor = _editor()
    boxes = editor.parameter_boxes(StrengthModel.MOHR_COULOMB)
    _set(boxes[0], 20.0)
    _set(boxes[1], 30.0)
    _set(editor.waviness, 5.0)
    (_label, x, y, _colour), = editor.chart.series()
    assert x[0] == 0.0 and x[-1] == 1000.0 and len(x) == 101
    expected = 20.0 + x * (math.tan(math.radians(30.0)) + math.tan(math.radians(5.0)))
    assert np.allclose(y, expected, rtol=1e-9)
    assert editor.chart.axes.get_xlabel() == "Normal stress σn (kPa)"


def test_the_curve_of_barton_bandis_is_its_formula():
    editor = _editor()
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.BARTON_BANDIS))
    (_label, x, y, _colour), = editor.chart.series()
    inside = (x > 0.0)
    angle = 10.0 * np.log10(30000.0 / x[inside]) + 30.0
    expected = x[inside] * np.tan(np.radians(np.minimum(angle, 70.0)))  # Hoek (2007): at most 70°
    assert np.allclose(y[inside], expected, rtol=1e-9)


def test_the_range_of_the_chart_moves_the_curve_and_a_bad_range_says_why():
    editor = _editor()
    _set(editor.stress_to, 200.0)
    (_label, x, _y, _colour), = editor.chart.series()
    assert x[-1] == 200.0
    _set(editor.stress_from, 300.0)
    assert editor.chart.message() == "The range of normal stress must go from a smaller to a larger value"
    assert editor.invalid_reason() == ""  # the range of a chart is not a datum


def test_the_instantaneous_cohesion_and_friction_under_the_cursor():
    editor = _editor()
    boxes = editor.parameter_boxes(StrengthModel.MOHR_COULOMB)
    _set(boxes[0], 20.0)
    editor.chart.cursor_moved.emit(100.0)
    assert editor.readout.text() == "σn = 100.00 kPa, τ = 90.02 kPa, cᵢ = 20.00 kPa, φᵢ = 35.00°"
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.BARTON_BANDIS))
    result = editor.probe(500.0)
    slope = result.slope[0]
    assert math.isclose(result.cohesion[0], result.tau[0] - 500.0 * slope, rel_tol=1e-9)



def test_the_largest_angle_of_barton_bandis_moves_the_curve_and_the_tangent():
    """Spec 016, change of 2026-12-15 (request of OGR SupraBlock, its R01-04; OGR InfraBlock, its R01-17):
    the editor draws with the largest angle the program computes with (spec 005, RF-9). Closed form:
    τ = σn·tan(min(JRC·log₁₀(JCS/σn) + φr, θmax)) (Barton and Choubey 1977; Hoek 2007, ch. 4). With
    JRC 20, JCS 30000 kPa and φr 30°, the angle passes 70° below σn = 300 kPa: inside the chart."""

    from ogr_coreblock.ui.editors.joint_properties import JointPropertiesDialog

    editor = _editor()
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.BARTON_BANDIS))
    _set(editor.parameter_boxes(StrengthModel.BARTON_BANDIS)[0], 20.0)
    assert editor.max_angle() is None
    (_label, x, free, _colour), = editor.chart.series()
    inside = x > 0.0
    angle = 20.0 * np.log10(30000.0 / x[inside]) + 30.0
    unlimited = np.where(angle >= 90.0, 70.0, angle)  # RF-9: no limit below 90°, past the pole of tan 70°
    assert np.allclose(free[inside], x[inside] * np.tan(np.radians(unlimited)), rtol=1e-9)
    assert np.any((angle > 70.0) & (angle < 90.0))  # where the largest angle changes something
    loose = editor.probe(100.0)
    editor.set_max_angle(70.0)
    assert editor.max_angle() == 70.0
    (_label, x, capped, _colour), = editor.chart.series()
    assert np.allclose(capped[inside], x[inside] * np.tan(np.radians(np.minimum(angle, 70.0))), rtol=1e-9)
    assert not np.allclose(capped, free)  # rule 7: the angle moves the curve
    assert editor.readout.text() == "σn = 100.00 kPa, τ = 274.75 kPa, cᵢ = 0.00 kPa, φᵢ = 70.00°"  # redrawn
    tight = editor.probe(100.0)
    assert math.isclose(tight.tau[0], 100.0 * math.tan(math.radians(70.0)), rel_tol=1e-9)
    assert math.isclose(tight.friction_angle[0], 70.0, rel_tol=1e-9) and abs(tight.cohesion[0]) < 1e-9
    assert loose.tau[0] > tight.tau[0] and loose.friction_angle[0] != tight.friction_angle[0]
    editor.set_max_angle(None)
    (_label, _x, back, _colour), = editor.chart.series()
    assert np.array_equal(back, free)
    for bad in (0.0, 90.0, float("nan"), -5.0):
        try:
            editor.set_max_angle(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} was taken")
    assert editor.max_angle() is None
    dialog = JointPropertiesDialog(_properties(), max_angle=65.0)
    assert dialog.editor.max_angle() == 65.0
    dialog.close()


class _WaterPage(QWidget):
    """A program's page: the custom water pressure of a joint property."""

    def __init__(self):
        super().__init__()
        self.pressure = __import__("ogr_coreblock.ui.editors.fields", fromlist=["ValueBox"]).ValueBox(minimum=0.0)
        QVBoxLayout(self).addWidget(self.pressure)

    def title(self):
        return "Water"

    def load(self, prop):
        self.pressure.set_internal(prop.extra.get("pressure", 0.0))

    def store(self, prop):
        return prop.replace(extra={**prop.extra, "pressure": self.pressure.internal_value()})

    def invalid_reason(self):
        return self.pressure.invalid_reason()


def test_a_page_of_the_program_keeps_its_data_in_the_property():
    editor = _editor()
    page = _WaterPage()
    editor.add_page(page)
    assert editor.tabs.tabText(editor.tabs.count() - 1) == "Water"
    page.pressure.setValue(50.0)
    assert editor.values()[0].extra == {"pressure": 50.0}
    editor.list.setCurrentRow(1)
    assert page.pressure.internal_value() == 0.0
    editor.list.setCurrentRow(0)
    assert page.pressure.internal_value() == 50.0


def test_in_a_probabilistic_analysis_each_parameter_has_its_distribution_and_c_phi_their_correlation():
    from ogr_coreblock.statistics import DEFAULT_CORRELATION, Distribution
    from ogr_coreblock.ui.editors.distribution import DistributionDialog
    from ogr_coreblock.ui.editors.model import DistributionValue

    editor = _editor()
    assert not editor.distribution_buttons(StrengthModel.MOHR_COULOMB)[0].isVisibleTo(editor)
    assert not editor.correlate.isVisibleTo(editor)
    editor.set_probabilistic(True)
    assert editor.distribution_buttons(StrengthModel.MOHR_COULOMB)[1].isVisibleTo(editor)
    assert editor.correlate.isVisibleTo(editor) and not editor.correlation.isEnabled()
    assert editor.correlation.toolTip() == "Only when cohesion and friction angle are correlated"
    editor.distribution_buttons(StrengthModel.MOHR_COULOMB)[1].click()
    dialog = editor.findChildren(DistributionDialog)[-1]
    try:
        assert dialog.editor.mean.internal_value() == 35.0
        dialog.editor.set_value(DistributionValue(Distribution.NORMAL, 35.0, 5.0, 15.0, 15.0))
        dialog.buttons.button(QDialogButtonBox.Ok).click()
    finally:
        dialog.close()
    assert editor.values()[0].distributions["friction_angle"] == DistributionValue(
        Distribution.NORMAL, 35.0, 5.0, 15.0, 15.0)
    assert editor.distribution_buttons(StrengthModel.MOHR_COULOMB)[1].text() == "Normal, σ = 5"
    editor.correlate.setChecked(True)
    assert editor.correlation.isEnabled() and editor.correlation.internal_value() == DEFAULT_CORRELATION
    _set(editor.correlation, -0.3)
    assert editor.values()[0].correlate and editor.values()[0].correlation == -0.3
    editor.model_combo.setCurrentIndex(editor.model_combo.findData(StrengthModel.BARTON_BANDIS))
    assert not editor.correlate.isVisibleTo(editor)  # only Mohr-Coulomb has c and φ


def test_the_dialog_applies_the_properties():
    from ogr_coreblock.ui.editors.joint_properties import JointPropertiesDialog

    _app()
    dialog = JointPropertiesDialog(_properties())
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert dialog.windowTitle() == "Joint properties" and not dialog.isModal()
        dialog.editor.name.setText("Weak")
        assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
        assert dialog.findChild(QLabel) is not None
        dialog.editor.name.setText("Hard")
        dialog.buttons.button(QDialogButtonBox.Ok).click()
        assert got and got[-1][0].name == "Hard" and not dialog.isVisible()
    finally:
        dialog.close()
