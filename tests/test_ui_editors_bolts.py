# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T9 and T10: the editor of bolt properties and the user-defined bolt, off screen.

RF-13 (the type with its drawing, the parameters of each type with their defaults, active or passive,
efficiency, shear capacity; a simple bolt has only its force and how it is applied), RF-14 (the force
diagram along a bolt of a given length with the failure mode of each stretch), RF-15 (the table of a
user-defined bolt, its chart, import and export in CSV), RF-16 (the anchorage factors of the active
standard, read-only), B11 (a passive bolt is marked). The diagram drawn is the core's (spec 008),
checked against the formula of the help of both reference programs for a grouted dowel:
min(B·(L − x), T, P + B·x).
"""

from __future__ import annotations

import math
import os
import tempfile

import numpy as np
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QMainWindow

from ogr_coreblock.support import BoltFailure, BoltType, EfficiencyMethod
from ogr_coreblock.units import UnitSystem


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _bolts():
    from ogr_coreblock.ui.editors.model import BoltProperty

    return (BoltProperty.default("b1", "Bolt 1", "#0072b2"),
            BoltProperty.default("b2", "Bolt 2", "#d55e00").replace(kind=BoltType.GROUTED))


def _editor(**kwargs):
    from ogr_coreblock.ui.editors.bolts import BoltPropertiesEditor

    _app()
    editor = BoltPropertiesEditor(_bolts(), **kwargs)
    editor.resize(1000, 640)
    return editor


def _kind(editor, kind):
    editor.kind_combo.setCurrentIndex(editor.kind_combo.findData(kind))


def _shown(editor):
    return [key for key, row in editor.parameter_rows.items() if row.box.isVisibleTo(editor)]


# ------------------------------------------------------------ T9 (RF-13, RF-14, RF-16)


def test_each_type_shows_its_parameters_with_the_defaults_of_the_core():
    editor = _editor()
    assert editor.kind_combo.count() == 7
    assert [editor.kind_combo.itemText(i) for i in range(7)] == [
        "Simple bolt force", "Mechanically anchored", "Grouted dowel", "Cable bolt", "Split set", "Swellex",
        "User-defined"]
    assert editor.kind_combo.currentData() == BoltType.MECHANICAL
    assert _shown(editor) == ["tensile_capacity", "plate_capacity", "anchor_capacity"]
    assert [editor.parameter_rows[k].box.text() for k in _shown(editor)] == ["100 kN", "100 kN", "100 kN"]
    _kind(editor, BoltType.GROUTED)
    assert _shown(editor) == ["tensile_capacity", "plate_capacity", "bond_strength", "bonded_length"]
    assert editor.parameter_rows["bond_strength"].box.text() == "340 kN/m"
    assert editor.whole_length.isChecked() and not editor.parameter_rows["bonded_length"].box.isEnabled()
    assert editor.parameter_rows["bonded_length"].box.toolTip() == "Bonded along its whole length"
    _kind(editor, BoltType.CABLE)
    assert _shown(editor) == ["tensile_capacity", "plate_capacity", "bond_strength"]


def test_each_type_draws_its_own_picture():
    editor = _editor()
    pictures = set()
    for kind in BoltType:
        _kind(editor, kind)
        pictures.add(editor.picture.pixmap().toImage().bits().tobytes())
    assert len(pictures) == len(BoltType)


def test_a_simple_bolt_has_only_its_force_and_how_it_is_applied():
    editor = _editor()
    _kind(editor, BoltType.SIMPLE)
    assert _shown(editor) == ["tensile_capacity"]
    assert editor.parameter_rows["tensile_capacity"].label.text() == "Force:"
    assert not editor.use_efficiency.isVisibleTo(editor) and not editor.use_shear.isVisibleTo(editor)
    assert editor.application.isVisibleTo(editor)


def test_changing_the_type_and_back_keeps_its_parameters():
    editor = _editor()
    editor.parameter_rows["tensile_capacity"].box.setValue(150.0)
    _kind(editor, BoltType.GROUTED)
    assert editor.parameter_rows["tensile_capacity"].box.text() == "240 kN"
    _kind(editor, BoltType.MECHANICAL)
    assert editor.values()[0].values()[0] == 150.0


def test_every_option_changes_what_is_given():
    """Rule 7: each option moves the property the program receives."""

    editor = _editor()
    first = editor.values()[0]
    assert first.active and first.efficiency_method == EfficiencyMethod.COSINE and not first.use_shear
    editor.application.setCurrentIndex(editor.application.findData(False))
    editor.use_efficiency.setChecked(False)
    editor.use_shear.setChecked(True)
    editor.shear.setValue(25.0)
    got = editor.values()[0]
    assert not got.active and got.efficiency_method == EfficiencyMethod.NONE and got.use_shear
    assert got.values()[5] == 25.0
    assert not editor.efficiency.isEnabled()
    assert editor.efficiency.toolTip() == "Only when the orientation efficiency is used"
    editor.use_efficiency.setChecked(True)
    editor.efficiency.setCurrentIndex(editor.efficiency.findData(EfficiencyMethod.LINEAR))
    assert editor.values()[0].efficiency_method == EfficiencyMethod.LINEAR
    _kind(editor, BoltType.GROUTED)
    editor.whole_length.setChecked(False)
    editor.parameter_rows["bonded_length"].box.setValue(2.0)
    assert editor.values()[0].values()[4] == 2.0


def test_a_shear_capacity_not_used_is_grey_saying_why():
    editor = _editor()
    box = editor.shear
    assert not box.isEnabled() and box.toolTip() == "Only when the shear capacity is used"
    editor.use_shear.setChecked(True)
    assert box.isEnabled()


def test_a_passive_bolt_is_marked_as_not_on_the_side_of_safety():
    editor = _editor()
    assert not editor.passive_note.isVisibleTo(editor)
    editor.application.setCurrentIndex(editor.application.findData(False))
    assert editor.passive_note.isVisibleTo(editor)


def test_the_diagram_of_a_grouted_dowel_is_its_formula_with_the_mode_of_each_stretch():
    editor = _editor()
    editor.list.setCurrentRow(1)  # the grouted dowel, with the defaults of spec 008
    assert editor.diagram_length.internal_value() == 15.0
    x, capacity, failure = editor.diagram()
    assert x[0] == 0.0 and x[-1] == 15.0 and len(x) == 201
    expected = np.minimum(np.minimum(340.0 * (15.0 - x), 240.0), 100.0 + 340.0 * x)
    assert np.allclose(capacity, expected, rtol=1e-9)
    assert failure[0] == BoltFailure.STRIPPING and failure[100] == BoltFailure.TENSILE
    assert failure[-2] == BoltFailure.PULLOUT
    labels = [s[0] for s in editor.chart.series() if s[0]]
    assert labels == ["Stripping", "Tensile", "Pullout"]  # each mode named once in the legend
    assert editor.chart.axes.get_xlabel() == "Distance from the head (m)"


def test_the_diagram_follows_the_length_and_the_data():
    editor = _editor()
    editor.diagram_length.setValue(4.0)
    x, capacity, _failure = editor.diagram()
    assert x[-1] == 4.0
    editor.parameter_rows["plate_capacity"].box.setValue(50.0)
    _x, after, _f = editor.diagram()
    assert after[100] == 50.0 and capacity[100] == 100.0  # min(T, P, A) of a mechanically anchored bolt


def test_the_units_of_the_user_are_used_and_the_data_do_not_change():
    from ogr_coreblock.ui.editors.model import Units

    editor = _editor()
    editor.set_units(Units(UnitSystem.METRIC_TONNES))
    assert editor.parameter_rows["tensile_capacity"].box.text() == "10.19716213 tonnes"
    assert editor.values()[0].values()[0] == 100.0


def test_the_design_factors_tab_shows_the_anchorage_factors_of_the_active_standard():
    from ogr_coreblock.design import STANDARDS

    editor = _editor()
    table = editor.factors
    assert table.rowCount() == 3 and table.editable() is False
    assert [table.item(r, 1).text() for r in range(3)] == [
        "Tensile and plate strength", "Bond strength", "Shear strength"]
    assert [table.item(r, 4).text() for r in range(3)] == ["1", "1", "1"]
    editor.set_standard(STANDARDS["eurocode_7_da1_c1"])
    assert [table.item(r, 4).text() for r in range(3)] == ["1.1", "1.1", "1.1"]
    assert [table.item(r, 3).text() for r in range(3)] == ["÷", "÷", "÷"]
    assert editor.tabs.tabText(editor.tabs.indexOf(editor.factors_page)) == \
        "Design factors (Eurocode 7, Design Approach 1, Combination 1)"


def test_the_list_commands_are_in_a_menu_with_their_reasons():
    from ogr_ui.testing import menus

    editor = _editor()
    editor.actions()["add"].trigger()
    assert editor.values()[-1].name == "Bolt property 3" and editor.values()[-1].kind == BoltType.MECHANICAL
    window = QMainWindow()
    editor.fill_menu(window.menuBar().addMenu("Bolts"))
    assert not menus.unreachable(window, editor.actions()) and not menus.silent_disabled(window)


# ------------------------------------------------------------ T10: the user-defined bolt (RF-15)


def test_a_user_defined_bolt_has_a_table_with_its_chart_instead_of_parameters():
    editor = _editor()
    _kind(editor, BoltType.USER_DEFINED)
    assert _shown(editor) == [] and editor.user_table.isVisibleTo(editor)
    table = editor.user_table
    table.set_points(((0.0, 0.0), (0.5, 120.0), (3.0, 120.0)))
    assert editor.values()[0].table == ((0.0, 0.0), (0.5, 120.0), (3.0, 120.0))
    (_label, x, y, _c), = table.chart.series()
    assert x.tolist() == [0.0, 0.5, 3.0] and y.tolist() == [0.0, 120.0, 120.0]
    x, capacity, failure = editor.diagram()
    assert math.isclose(np.interp(1.0, x, capacity), 120.0) and failure[100] == BoltFailure.USER_DEFINED


def test_a_table_with_one_row_or_repeated_distances_is_refused_with_its_reason():
    editor = _editor()
    _kind(editor, BoltType.USER_DEFINED)
    assert editor.invalid_reason() == "Bolt 1: The table needs at least two points"
    editor.user_table.set_points(((0.0, 10.0),))
    assert editor.invalid_reason() == "Bolt 1: The table needs at least two points"
    editor.user_table.set_points(((0.0, 10.0), (0.0, 20.0)))
    assert editor.invalid_reason() == "Bolt 1: Each distance must be greater than the one before"
    editor.user_table.set_points(((0.0, 10.0), (1.0, 20.0)))
    assert editor.invalid_reason() == ""


def test_the_rows_of_the_table_are_added_deleted_edited_and_pasted():
    from ogr_coreblock.ui.editors.bolts import UserBoltTable

    _app()
    table = UserBoltTable()
    table.actions()["add_point"].trigger()
    table.actions()["add_point"].trigger()
    assert table.points() == ((0.0, 0.0), (1.0, 0.0))
    table.table.item(1, 1).setText("50")
    assert table.points() == ((0.0, 0.0), (1.0, 50.0))
    table.table.item(1, 1).setText("5,0x")
    assert table.invalid_reason() == "Row 2: write a number with a decimal point"
    table.paste_text("0\t0\n2,5\t80\n")
    assert table.points() == ((0.0, 0.0), (2.5, 80.0))
    table.table.selectRow(0)
    table.actions()["delete_points"].trigger()
    assert table.points() == ((2.5, 80.0),)


def test_the_table_goes_to_a_csv_file_and_back():
    from ogr_coreblock.ui.editors.bolts import UserBoltTable

    _app()
    table = UserBoltTable()
    table.set_points(((0.0, 0.0), (0.5, 120.0), (3.0, 120.0)))
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "bolt.csv")
    table.export_csv(path)
    with open(path, encoding="utf-8") as handle:
        assert handle.readline().strip() == "Distance (m),Capacity (kN)"
    other = UserBoltTable()
    assert other.import_csv(path) == ""
    assert other.points() == table.points()
    bad = os.path.join(folder, "bad.csv")
    with open(bad, "w", encoding="utf-8") as handle:
        handle.write("0,0\n1,x\n")
    assert other.import_csv(bad) == "Line 2: a value is not a number"
    assert other.points() == table.points()  # nothing was imported
    assert other.message_label.text() == "Line 2: a value is not a number"


def test_import_and_export_open_file_dialogs_that_do_not_wait():
    from ogr_coreblock.ui.editors.bolts import UserBoltTable

    _app()
    table = UserBoltTable()
    for key in ("import_csv", "export_csv"):
        dialog = table.open_file_dialog(key)
        try:
            assert dialog.isVisible()
        finally:
            dialog.close()


def test_the_dialog_applies_the_bolt_properties():
    from ogr_coreblock.ui.editors.bolts import BoltPropertiesDialog

    _app()
    dialog = BoltPropertiesDialog(_bolts())
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert dialog.windowTitle() == "Bolt properties" and not dialog.isModal()
        dialog.editor.parameter_rows["tensile_capacity"].box.setValue(120.0)
        dialog.buttons.button(QDialogButtonBox.Apply).click()
        assert got[-1][0].values()[0] == 120.0 and dialog.isVisible()
    finally:
        dialog.close()


# ------------------------------------------------------------ change of 2026-12-15 (2): RF-25


def test_without_the_application_the_row_is_not_shown_and_every_property_is_passive():
    from ogr_coreblock.ui.editors.bolts import BoltPropertiesDialog

    # as the slopes had it: the choice is there and the properties keep what they were
    editor = _editor()
    assert editor.application_shown() and editor.application.isVisibleTo(editor)
    assert [b.active for b in editor.values()] == [True, True]
    # in a tunnel (RF-25): no row, and passive what arrives active, what is edited and what is added
    editor = _editor(application=False)
    assert not editor.application_shown()
    assert not editor.application.isVisibleTo(editor) and not editor._application_label.isVisibleTo(editor)
    assert not editor.passive_note.isVisibleTo(editor)  # no choice, nothing to explain
    assert [b.active for b in editor.values()] == [False, False]
    editor.parameter_rows["tensile_capacity"].box.setValue(120.0)
    editor.actions()["add"].trigger()
    assert [b.active for b in editor.values()] == [False, False, False]
    assert editor.values()[0].values()[0] == 120.0
    # the dialog passes it on
    _app()
    dialog = BoltPropertiesDialog(_bolts(), application=False)
    try:
        assert not dialog.editor.application_shown()
        assert [b.active for b in dialog.editor.values()] == [False, False]
    finally:
        dialog.close()


def test_the_design_factors_tab_tells_what_each_anchorage_factor_acts_on():
    """RF-34 to RF-36 (change of 2026-12-17 (2)) in the tab of the bolt editor and in its dialog: the line under its
    three anchorage rows says the text of the chosen one, without ``factor_uses`` there is none, and a new language
    asks for the texts again and translates the table (RF-23, RF-35: before the change the table of the tab stayed in
    the language it was made in)."""

    from ogr_ui import i18n

    from ogr_coreblock.ui.editors.bolts import BoltPropertiesDialog

    plain = _editor()
    assert not plain.factors.use_note.isVisibleTo(plain)
    texts = {"anchorage_tensile_and_plate": "tensile", "anchorage_bond": "bond", "anchorage_shear": "shear"}
    uses = {key: (lambda text=text: f"{i18n.current_language()}: {text}") for key, text in texts.items()}
    previous = i18n.current_language()
    dialog = BoltPropertiesDialog(_bolts(), factor_uses=uses)
    try:
        editor = dialog.editor
        table, note = editor.factors, editor.factors.use_note
        assert note.isVisibleTo(editor.factors_page)
        assert editor.factors_page.layout().indexOf(note) == editor.factors_page.layout().indexOf(table) + 1
        assert [table.item(row, 1).toolTip() for row in range(3)] == ["en: tensile", "en: bond", "en: shear"]
        table.setCurrentCell(1, 4)
        assert note.text() == "en: bond"
        i18n.set_language("es")
        assert note.text() == "es: bond"
        assert table.horizontalHeaderItem(0).text() == "Grupo" and table.item(0, 0).text() == "Anclajes"
    finally:
        i18n.set_language(previous)
        dialog.close()
