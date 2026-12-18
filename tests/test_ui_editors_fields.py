# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T2: the pieces every editor shares, off screen.

RF-1 (the unit next to each number, the values in internal units), RF-2 (each field checked as it is
written, with its reason; OK and Apply grey with it), RF-3 (Apply, OK, Cancel; Enter accepts but only
confirms a cell being edited; Escape closes only the active editor), RF-4 (the values are emitted, not
written anywhere), B8 (a field selects its text on entering).
"""

from __future__ import annotations

import math

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QFocusEvent, QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QDialogButtonBox,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.units import Quantity, UnitSystem


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _key(widget, which) -> bool:
    event = QKeyEvent(QEvent.KeyPress, which, Qt.NoModifier)
    QApplication.sendEvent(widget, event)
    return event.isAccepted()


def _box(**kwargs):
    from ogr_coreblock.ui.editors.fields import ValueBox

    _app()
    return ValueBox(**kwargs)


def test_a_value_box_shows_the_unit_of_the_user_and_gives_internal_values():
    from ogr_coreblock.ui.editors.model import Units

    box = _box(quantity=Quantity.STRESS, minimum=0.0)
    box.set_internal(30000.0)
    assert box.text() == "30000 kPa" and box.internal_value() == 30000.0
    box.set_units(Units(UnitSystem.METRIC_MPA))  # RF-1: what is shown changes, the datum does not
    assert box.text() == "30 MPa" and math.isclose(box.internal_value(), 30000.0)
    box.set_internal(12.345678)
    assert box.text() == "0.01234568 MPa"  # up to 8 decimals: tabbing through never rounds a datum
    angle = _box(quantity=Quantity.ANGLE, minimum=0.0, maximum=90.0)
    angle.set_internal(35.0)
    assert angle.text() == "35°"


def test_a_value_box_says_why_its_value_is_not_valid():
    box = _box(quantity=Quantity.ANGLE, minimum=0.0, maximum=90.0, include_maximum=False)
    box.set_internal(35.0)
    assert box.invalid_reason() == ""
    box.set_internal(90.0)  # spec 005: φ in [0°, 90°)
    assert box.invalid_reason() == "Must be less than 90°"
    assert box.toolTip() == "Must be less than 90°"
    box.lineEdit().setText("1.2.3°")
    assert box.invalid_reason() == "Write a number with a decimal point"
    positive = _box(quantity=Quantity.STRESS, minimum=0.0, include_minimum=False)
    positive.set_internal(0.0)
    assert positive.invalid_reason() == "Must be greater than 0 kPa"
    reasons = []
    box.reason_changed.connect(reasons.append)
    box.set_internal(10.0)
    assert reasons[-1] == ""


def test_a_value_box_selects_its_text_on_entering_and_escape_undoes_only_it():
    from ogr_coreblock.ui.editors.fields import EditorDialog

    box = _box(quantity=Quantity.ANGLE, minimum=0.0, maximum=90.0)
    box.set_internal(45.0)
    dialog = EditorDialog(_Editor(box), "Test")
    dialog.show()
    try:
        QApplication.sendEvent(box, QFocusEvent(QEvent.FocusIn, Qt.MouseFocusReason))
        QApplication.processEvents()
        assert box.lineEdit().selectedText() == "45"  # B8: a «5» typed over it gives 5
        box.lineEdit().setText("12°")
        assert _key(box, Qt.Key_Escape)
        assert box.text() == "45°" and box.internal_value() == 45.0 and dialog.isVisible()
        _key(box, Qt.Key_Escape)  # nothing to undo: the dialog takes it and closes without applying
        assert not dialog.isVisible()
    finally:
        dialog.close()



def test_a_box_entered_and_typed_at_once_keeps_what_was_typed():
    """Spec 016, change of 2026-12-15: a box whose first key comes before its deferred selection (a cell
    opened by a key) does not select what was typed; with no key, it selects as B8 says. The same for
    the boxes of the stereonet and the 3D view."""

    from ogr_coreblock.ui.stereonet.widget import AngleBox
    from ogr_coreblock.ui.view3d.widget import PercentBox

    _app()
    boxes = ((_box(quantity=Quantity.ANGLE, minimum=0.0, maximum=360.0), 125.0), (AngleBox(360.0), 125.0),
             (PercentBox(0.0, 100.0), 25.0))
    for box, value in boxes:
        box.setValue(value)
        QApplication.sendEvent(box, QFocusEvent(QEvent.FocusIn, Qt.OtherFocusReason))
        box.lineEdit().selectAll()  # as the view does when a key opens a cell
        QApplication.sendEvent(box.lineEdit(), QKeyEvent(QEvent.KeyPress, Qt.Key_7, Qt.NoModifier, "7"))
        QApplication.processEvents()  # the deferred selection comes now
        assert box.lineEdit().selectedText() == "", type(box).__name__
        QApplication.sendEvent(box.lineEdit(), QKeyEvent(QEvent.KeyPress, Qt.Key_0, Qt.NoModifier, "0"))
        assert box.lineEdit().text().startswith("70"), (type(box).__name__, box.lineEdit().text())
        QApplication.sendEvent(box, QFocusEvent(QEvent.FocusOut, Qt.OtherFocusReason))
        box.setValue(value)
        QApplication.sendEvent(box, QFocusEvent(QEvent.FocusIn, Qt.MouseFocusReason))
        box.lineEdit().setCursorPosition(1)  # the cursor of a click
        QApplication.processEvents()
        assert box.lineEdit().selectedText() == box.cleanText(), type(box).__name__  # B8: no key, selected


class _Editor(QWidget):
    """The smallest editor a dialog takes: a value box and a table."""

    changed = Signal()

    def __init__(self, box=None):
        super().__init__()
        self.box = box or _box(quantity=Quantity.STRESS, minimum=0.0)
        self.table = QTableWidget(2, 1)
        self.table.setItem(0, 0, QTableWidgetItem("a"))
        lay = QVBoxLayout(self)
        lay.addWidget(self.box)
        lay.addWidget(self.table)
        self.box.valueChanged.connect(self.changed)
        self.box.reason_changed.connect(lambda _r: self.changed.emit())

    def values(self):
        return self.box.internal_value()

    def invalid_reason(self) -> str:
        return self.box.invalid_reason()

    def retranslate(self) -> None:
        pass


def test_apply_emits_the_values_without_closing_and_ok_closes():
    from ogr_coreblock.ui.editors.fields import EditorDialog

    _app()
    editor = _Editor()
    editor.box.set_internal(10.0)
    dialog = EditorDialog(editor, "Test")
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert not dialog.isModal()
        dialog.buttons.button(QDialogButtonBox.Apply).click()
        assert got == [10.0] and dialog.isVisible()
        editor.box.set_internal(20.0)
        dialog.buttons.button(QDialogButtonBox.Ok).click()
        assert got == [10.0, 20.0] and not dialog.isVisible()
        dialog.show()
        editor.box.set_internal(30.0)
        dialog.buttons.button(QDialogButtonBox.Cancel).click()
        assert got == [10.0, 20.0] and not dialog.isVisible()  # RF-4: nothing is applied
    finally:
        dialog.close()


def test_ok_and_apply_are_grey_with_the_reason_while_a_field_is_bad():
    from ogr_coreblock.ui.editors.fields import EditorDialog

    _app()
    box = _box(quantity=Quantity.STRESS, minimum=0.0, include_minimum=False)
    editor = _Editor(box)
    box.set_internal(5.0)
    dialog = EditorDialog(editor, "Test")
    dialog.show()
    try:
        box.set_internal(0.0)
        ok, apply = dialog.buttons.button(QDialogButtonBox.Ok), dialog.buttons.button(QDialogButtonBox.Apply)
        assert not ok.isEnabled() and not apply.isEnabled()
        assert ok.toolTip() == "Must be greater than 0 kPa" and dialog.reason_label.text() == ok.toolTip()
        assert dialog.reason_label.isVisibleTo(dialog)
        got = []
        dialog.applied.connect(got.append)
        _key(dialog, Qt.Key_Return)  # Enter does not accept a bad dialog either
        assert dialog.isVisible() and not got
        box.set_internal(1.0)
        assert ok.isEnabled() and not dialog.reason_label.isVisibleTo(dialog)
        _key(dialog, Qt.Key_Return)  # RF-3: Enter accepts
        assert got == [1.0] and not dialog.isVisible()
    finally:
        dialog.close()


def test_in_a_table_enter_confirms_the_cell_and_escape_closes_only_the_cell():
    from ogr_coreblock.ui.editors.fields import EditorDialog

    _app()
    editor = _Editor()
    dialog = EditorDialog(editor, "Test")
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        table = editor.table
        table.setCurrentCell(0, 0)
        table.editItem(table.item(0, 0))
        assert table.state() == table.State.EditingState
        cell = table.viewport().findChildren(QLineEdit)[-1]
        _key(cell, Qt.Key_Escape)
        assert table.state() != table.State.EditingState and dialog.isVisible()  # only the cell closed
        table.editItem(table.item(0, 0))
        cell = table.viewport().findChildren(QLineEdit)[-1]
        cell.setText("b")
        _key(cell, Qt.Key_Return)
        QApplication.processEvents()
        assert dialog.isVisible() and not got  # the cell is confirmed, the dialog stays open
        assert table.item(0, 0).text() == "b"
    finally:
        dialog.close()


def test_the_reasons_of_the_core_are_said_in_words_of_the_active_language():
    from ogr_ui import i18n

    from ogr_coreblock.orientation import Code
    from ogr_coreblock.ui.editors.reasons import code_text

    previous = i18n.current_language()
    try:
        assert code_text(Code.STANDARD_DEVIATION_INVALID) == "The standard deviation must be greater than 0"
        i18n.set_language("es")
        assert code_text(Code.STANDARD_DEVIATION_INVALID) == "La desviación debe ser mayor que 0"
    finally:
        i18n.set_language(previous)


def test_the_colour_button_offers_the_palette_and_says_its_colour():
    from ogr_coreblock.ui.colours import BLOCK_PALETTE
    from ogr_coreblock.ui.editors.fields import ColourButton

    _app()
    button = ColourButton("#e69f00")
    got = []
    button.colour_changed.connect(got.append)
    actions = [a for a in button.menu().actions() if not a.isSeparator()]
    assert [a.data() for a in actions[:len(BLOCK_PALETTE)]] == list(BLOCK_PALETTE)
    actions[2].trigger()
    assert button.colour() == BLOCK_PALETTE[2] and got == [BLOCK_PALETTE[2]]
    assert button.toolTip() == "Colour: " + BLOCK_PALETTE[2]
    more = actions[-1]
    assert more.text() == "More colours..."
    dialog = button.open_colour_dialog()  # not modal: it does not wait
    try:
        assert dialog.isVisible()
        dialog.colorSelected.emit(dialog.currentColor().fromRgb(0x12, 0x34, 0x56))
        assert button.colour() == "#123456"
    finally:
        dialog.close()


# ------------------------------------------------------------ change of 2026-12-15 (2): RF-30


def test_a_box_gives_back_the_datum_it_was_given_until_it_is_edited():
    from ogr_coreblock.ui.editors import Units, ValueBox
    from ogr_coreblock.units import Quantity, UnitSystem

    _app()
    # the two cases of OGR SupraBlock (2026-12-08): 15 m in feet came back as 15.000000001464 m, and 3 kPa
    # in ksf as 2.99999987 kPa; a dialog accepted untouched changed the datum in its ninth figure
    imperial = Units(UnitSystem.IMPERIAL_KSF)
    for quantity, datum, shown in ((Quantity.LENGTH, 15.0, "49.21259843 ft"), (Quantity.STRESS, 3.0, "0.0626563 ksf")):
        box = ValueBox(quantity=quantity, units=imperial)
        box.set_internal(datum)
        assert box.text() == shown
        converted = imperial.internal(box.value(), quantity)
        assert converted != datum  # what it shows, converted back, is not the datum…
        assert box.internal_value() == datum  # …so it gives the datum (RF-30)
        # the units change: what is shown changes, the datum does not
        box.set_units(Units(UnitSystem.METRIC_MPA))
        box.set_units(imperial)
        assert box.internal_value() == datum
        # edited: what is typed, converted, as before
        box.lineEdit().setText("50")
        box.interpretText()
        assert box.internal_value() == imperial.internal(50.0, quantity) != datum
        # back to what the load showed: the datum again
        box.setValue(float(shown.split()[0]))
        assert box.internal_value() == datum
    # a datum cut to the range is not kept: the box gives what it shows
    box = ValueBox(quantity=Quantity.LENGTH, maximum=10.0)
    box.set_internal(12.0)
    assert box.internal_value() == 10.0


def test_the_box_and_the_dialog_load_neither_the_statistics_nor_the_charts():
    """Change of 2026-12-15 (2), from OGR SupraBlock: importing them cost 1.6–2.1 s (scipy and matplotlib),
    when its window starts in 0.47 s without them. Each editor still loads them when it is imported."""

    import subprocess
    import sys

    probe = ("import sys\n"
             "from ogr_coreblock.ui.editors import {names}\n"
             "heavy = ('scipy', 'matplotlib', 'ogr_coreblock.statistics')\n"
             "print(sorted({{m.split('.')[0] if not m.startswith('ogr_') else m for m in sys.modules "
             "if m.startswith(heavy)}}))\n")
    light = "ValueBox, EditorDialog, Units, ColourButton"
    done = subprocess.run([sys.executable, "-c", probe.format(names=light)], capture_output=True, text=True,
                          check=True)
    assert done.stdout.strip() == "[]", done.stdout
    # an editor that needs them still has them, and every name of the package is still there
    done = subprocess.run([sys.executable, "-c", probe.format(names="DistributionEditor, BoltPropertiesEditor")],
                          capture_output=True, text=True, check=True)
    assert "scipy" in done.stdout and "matplotlib" in done.stdout, done.stdout
    from ogr_coreblock.ui import editors

    assert all(getattr(editors, name) is not None for name in editors.__all__)
    assert set(editors.__all__) <= set(dir(editors)) and editors.model.Units is editors.Units


# ------------------------------------------------------------ change of 2026-12-18: RF-37


def _typed(box, text: str, end) -> None:
    """``text`` typed key by key over the value of ``box``, entered with a click, then ``end``: the box loses
    the focus (``None``) or takes a key."""

    from PySide6.QtTest import QTest

    QApplication.sendEvent(box, QFocusEvent(QEvent.FocusIn, Qt.MouseFocusReason))
    QApplication.processEvents()
    box.lineEdit().selectAll()
    QTest.keyClicks(box.lineEdit(), text)
    if end is None:
        QApplication.sendEvent(box, QFocusEvent(QEvent.FocusOut, Qt.TabFocusReason))
    else:
        QTest.keyClick(box, end)
    QApplication.processEvents()


def test_a_number_out_of_its_range_stays_in_the_box_with_its_reason():
    """Spec 016, change of 2026-12-18 (OGR SupraBlock, its R01-29, RF-2): «-20» in a box of 0°–90° with 4° came
    back as 4° on leaving the box, with «Must be 0° or greater» still on; «150» and Enter came back as 15°, the
    last acceptable number on the way, with no reason. What was written stays, with its reason, and is what the
    box gives; OK and Apply stay grey."""

    from ogr_coreblock.ui.editors.fields import EditorDialog

    box = _box(quantity=Quantity.ANGLE, minimum=0.0, maximum=90.0)
    box.set_internal(4.0)
    dialog = EditorDialog(_Editor(box), "Test")
    dialog.show()
    try:
        _typed(box, "-20", None)
        assert box.text() == "-20°" and box.internal_value() == -20.0
        assert box.invalid_reason() == "Must be 0° or greater" and box.toolTip() == "Must be 0° or greater"
        assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
        assert not dialog.buttons.button(QDialogButtonBox.Apply).isEnabled()
        _typed(box, "150", Qt.Key_Return)
        assert box.text() == "150°" and box.internal_value() == 150.0
        assert box.invalid_reason() == "Must be 90° or less" and dialog.reason_label.text() == "Must be 90° or less"
        assert dialog.isVisible() and not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
        _typed(box, "45", None)  # a good number again: no reason, OK and Apply back
        assert box.text() == "45°" and box.invalid_reason() == ""
        assert dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
    finally:
        dialog.close()


def test_the_arrows_and_a_load_keep_to_the_range_and_escape_undoes_what_was_written():
    """Spec 016, change of 2026-12-18: the arrows (and the wheel) and a value set from code still stop at the
    ends of the range; Escape gives back the value the box had when it was entered (B8); a text that is not a
    number is said as before."""

    box = _box(quantity=Quantity.ANGLE, minimum=0.0, maximum=90.0)
    box.set_internal(90.0)
    box.stepBy(1)
    assert box.text() == "90°" and box.invalid_reason() == ""
    assert not box.stepEnabled() & box.StepEnabledFlag.StepUpEnabled  # the up arrow is grey at the end
    assert box.stepEnabled() & box.StepEnabledFlag.StepDownEnabled
    box.set_internal(0.0)
    box.stepBy(-3)
    assert box.text() == "0°"
    box.stepBy(2)
    assert box.text() == "2°" and box.internal_value() == 2.0
    box.set_internal(120.0)  # a load is cut to the range, and gives what it shows (RF-30)
    assert box.text() == "90°" and box.internal_value() == 90.0
    box.set_range(0.0, 45.0)  # a narrower range cuts the value too
    assert box.text() == "45°" and box.internal_value() == 45.0
    # from out of the range, the arrows go back inside it
    _typed(box, "-20", None)
    box.stepBy(1)
    assert box.text() == "0°" and box.invalid_reason() == ""

    box.set_internal(4.0)
    QApplication.sendEvent(box, QFocusEvent(QEvent.FocusIn, Qt.MouseFocusReason))
    box.lineEdit().setText("-20°")
    assert box.invalid_reason() == "Must be 0° or greater"
    assert _key(box, Qt.Key_Escape)
    assert box.text() == "4°" and box.internal_value() == 4.0 and box.invalid_reason() == ""
    box.lineEdit().setText("1.2.3°")
    assert box.invalid_reason() == "Write a number with a decimal point"
    _key(box, Qt.Key_Escape)
    assert box.text() == "4°"
    # an open end: the end itself is out, and stays written with its reason
    open_end = _box(quantity=Quantity.ANGLE, minimum=0.0, maximum=90.0, include_maximum=False)
    open_end.set_internal(30.0)
    _typed(open_end, "90", None)
    assert open_end.text() == "90°" and open_end.invalid_reason() == "Must be less than 90°"
