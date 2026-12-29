# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 016, T4 and T6: the table of joint orientations, off screen.

RF-5 (the columns, the colour of the property, the program's columns), RF-6 (copy, paste, add one, add
N, delete, assign a property), RF-7 (the report of the rows not pasted), RF-8 (the drop-down opens with
one click), RF-9 (the columns of a probabilistic analysis), RF-22 (the commands as actions with their
reason), RF-3 and RF-4 (the dialog).
"""

from __future__ import annotations

import math
import sys

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QComboBox, QDialogButtonBox, QMainWindow

from ogr_coreblock.units import Quantity, UnitSystem


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _properties():
    from ogr_coreblock.ui.editors.model import JointProperty

    return (JointProperty.default("p1", "Strong", "#e69f00"), JointProperty.default("p2", "Weak", "#56b4e9"))


def _rows():
    from ogr_coreblock.ui.editors.model import JointRow

    return (JointRow(45.0, 125.0, "p1"), JointRow(70.0, 225.0, "p2"), JointRow(30.0, 185.0, "p1"),
            JointRow(60.0, 5.0, "p2"))


def _table(rows=None):
    from ogr_coreblock.ui.editors.orientations import JointOrientationTable

    _app()
    table = JointOrientationTable()
    table.set_properties(_properties())
    table.set_rows(_rows() if rows is None else rows)
    table.resize(700, 400)
    return table


def _cell(table, row, column):
    return table.view.model().index(row, column)


def _select(table, rows):
    from PySide6.QtCore import QItemSelectionModel

    selection = table.view.selectionModel()
    selection.clearSelection()
    for row in rows:
        selection.select(_cell(table, row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)


def test_the_table_shows_dip_direction_and_the_property_with_its_colour():
    table = _table()
    model = table.view.model()
    headers = [model.headerData(c, Qt.Horizontal) for c in range(model.columnCount())]
    assert headers == ["Dip (°)", "Dip direction (°)", "Joint property"]
    assert model.data(_cell(table, 0, 0)) == "45" and model.data(_cell(table, 0, 1)) == "125"
    assert model.data(_cell(table, 1, 2)) == "Weak"
    icon = model.data(_cell(table, 1, 2), Qt.DecorationRole)
    assert icon.pixmap(8, 8).toImage().pixelColor(4, 4).name() == "#56b4e9"  # B4: the colour of the property
    assert table.rows() == _rows()  # RF-4: what was given comes back unchanged


def test_editing_a_cell_checks_its_range_and_takes_the_direction_round():
    table = _table()
    model = table.view.model()
    assert not model.setData(_cell(table, 0, 0), 95.0)  # a dip beyond 90°
    assert model.setData(_cell(table, 0, 1), 365.0)
    assert table.rows()[0].dip_direction == 5.0
    assert model.setData(_cell(table, 0, 2), "p2") and table.rows()[0].property == "p2"


def test_the_program_adds_its_own_columns_in_the_units_of_the_user():
    from ogr_coreblock.ui.editors.model import ExtraColumn, JointRow, Units

    table = _table()
    table.set_extra_columns((ExtraColumn("spacing", "Joint spacing", Quantity.LENGTH, 2.4, minimum=0.0),
                             ExtraColumn("use", "Use", None, "yes", choices=(("yes", "Yes"), ("no", "No")))))
    table.set_units(Units(UnitSystem.IMPERIAL_PSF))
    model = table.view.model()
    assert model.headerData(3, Qt.Horizontal) == "Joint spacing (ft)"
    assert model.headerData(4, Qt.Horizontal) == "Use"
    assert table.rows()[0].extra == {"spacing": 2.4, "use": "yes"}  # the defaults for the rows given
    assert model.data(_cell(table, 0, 3)) == "7.87401575"  # 2.4 m in ft
    assert model.data(_cell(table, 0, 4)) == "Yes"
    assert model.setData(_cell(table, 0, 3), 10.0)  # in ft
    assert math.isclose(table.rows()[0].extra["spacing"], 3.048)
    assert not model.setData(_cell(table, 0, 3), -1.0)
    table.set_rows((JointRow(45.0, 125.0, "p1", {"spacing": 1.0}),))
    assert table.rows()[0].extra == {"spacing": 1.0, "use": "yes"}


def test_add_one_row_add_several_and_delete_the_selected():
    table = _table()
    table.actions()["add_row"].trigger()
    assert len(table.rows()) == 5 and table.rows()[-1] == table.rows()[-1].replace(dip=40.0, dip_direction=180.0)
    assert table.rows()[-1].property == "p1"  # B1: a valid row
    table.append_count.setValue(3)
    table.actions()["append_rows"].trigger()
    assert len(table.rows()) == 8
    _select(table, (1, 3))
    table.actions()["delete_rows"].trigger()
    assert [r.dip for r in table.rows()[:2]] == [45.0, 30.0] and len(table.rows()) == 6


def test_assign_a_property_to_the_selected_rows():
    table = _table()
    _select(table, (0, 2))
    table.assign_combo.setCurrentIndex(table.assign_combo.findData("p2"))
    table.actions()["assign_property"].trigger()
    assert [r.property for r in table.rows()] == ["p2", "p2", "p2", "p2"]


def test_commands_without_a_selection_are_grey_saying_why_and_all_are_in_a_menu():
    from ogr_ui.testing import menus

    table = _table()
    _select(table, ())
    actions = table.actions()
    for key in ("delete_rows", "assign_property", "copy"):
        assert not actions[key].isEnabled() and actions[key].statusTip() == "Select rows first"
    _select(table, (0,))
    assert actions["delete_rows"].isEnabled() and actions["delete_rows"].statusTip() == ""
    window = QMainWindow()
    table.fill_menu(window.menuBar().addMenu("Joints"))
    assert not menus.unreachable(window, actions)
    _select(table, ())
    assert not menus.silent_disabled(window)
    assert actions["copy"].shortcut().toString() == "Ctrl+C" and actions["paste"].shortcut().toString() == "Ctrl+V"


def test_copy_gives_the_selected_rows_as_a_spreadsheet_takes_them():
    table = _table()
    _select(table, (0, 1))
    clipboard = QApplication.clipboard()
    previous = clipboard.text()
    try:
        table.actions()["copy"].trigger()
        assert clipboard.text() == "45\t125\tStrong\n70\t225\tWeak\n"
    finally:
        clipboard.setText(previous)  # rule 5


def test_pasting_from_a_spreadsheet_overwrites_from_the_current_cell_and_adds_rows():
    table = _table()
    table.view.setCurrentIndex(_cell(table, 2, 0))
    result = table.paste_text("50,5\t100\tWeak\n\n95\t10\n20\t-10\n35\t40\tStrong\n")
    rows = table.rows()
    assert [(r.dip, r.dip_direction, r.property) for r in rows[2:]] == [
        (50.5, 100.0, "p2"), (20.0, 350.0, "p2"), (35.0, 40.0, "p1")]
    assert rows[:2] == _rows()[:2]
    # RF-7: the bad line is said, with its number and why
    assert [(i.line, i.reason) for i in result.issues] == [(3, "dip_out_of_range")]
    assert table.report_label.text() == "Rows pasted: 3. Not pasted: line 3 (the dip is not from 0° to 90°)."
    # a new row starts as a new row and takes only the cells given
    table.view.setCurrentIndex(_cell(table, 4, 1))
    table.paste_text("7\n8\n")
    assert [(r.dip, r.dip_direction) for r in table.rows()[4:]] == [(35.0, 7.0), (40.0, 8.0)]


def test_paste_reads_the_clipboard():
    table = _table()
    table.view.setCurrentIndex(_cell(table, 0, 0))
    clipboard = QApplication.clipboard()
    previous = clipboard.text()
    try:
        clipboard.setText("10;20;Weak")
        table.actions()["paste"].trigger()
        assert table.rows()[0] == table.rows()[0].replace(dip=10.0, dip_direction=20.0, property="p2")
    finally:
        clipboard.setText(previous)


def test_the_property_drop_down_opens_with_one_click():
    table = _table()
    table.show()
    try:
        QApplication.processEvents()
        rect = table.view.visualRect(_cell(table, 1, 2))
        point = QPointF(rect.center())
        for kind in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease):
            buttons = Qt.LeftButton if kind == QEvent.MouseButtonPress else Qt.NoButton
            QApplication.sendEvent(table.view.viewport(), QMouseEvent(
                kind, point, QPointF(table.view.viewport().mapToGlobal(point.toPoint())), Qt.LeftButton, buttons,
                Qt.NoModifier))
        QApplication.processEvents()
        combos = table.view.viewport().findChildren(QComboBox)
        assert combos and combos[-1].view().isVisible()  # RF-8: open after one click
        combo = combos[-1]
        combo.setCurrentIndex(combo.findData("p1"))
        combo.activated.emit(combo.currentIndex())
        QApplication.processEvents()
        assert table.rows()[1].property == "p1"
    finally:
        table.close()



def _typed_in_a_cell(table, how, text):
    """What the editor of the dip direction of row 1 says after opening it ``how`` and typing ``text``
    key by key, with real events and 20 ms between keys as a person (spec 016, change of 2026-12-15)."""

    from PySide6.QtTest import QTest

    view = table.view
    centre = view.visualRect(_cell(table, 0, 1)).center()
    QTest.mouseClick(view.viewport(), Qt.LeftButton, Qt.NoModifier, centre)
    QTest.qWait(20)
    if how == "double":
        QTest.mouseDClick(view.viewport(), Qt.LeftButton, Qt.NoModifier, centre)
    elif how == "edit key":
        # the edit key of the platform: Qt opens a cell with F2, and with Return on macOS
        # (QAbstractItemView::keyPressEvent, EditKeyPressed)
        key = Qt.Key_Return if sys.platform == "darwin" else Qt.Key_F2
        QTest.keyClick(QApplication.focusWidget(), key)
    QTest.qWait(20)
    def line():  # the line of the editor, whichever of the two has the focus
        widget = QApplication.focusWidget()
        return widget.lineEdit() if hasattr(widget, "lineEdit") else widget

    selected = line().selectedText() if how != "click" else None
    for char in text:
        QTest.keyClick(QApplication.focusWidget(), char)
        QTest.qWait(20)
    return selected, line().text()


def test_a_cell_opened_by_a_key_keeps_that_key_and_one_opened_otherwise_selects_its_value():
    from PySide6.QtTest import QTest

    table = _table()
    table.show()
    try:
        QTest.qWaitForWindowExposed(table)
        for text in ("70", "125.5", "-3"):
            # one click and the first key opens the cell: «70» was «0», «125.5» was «25.5» (B8 changed)
            assert _typed_in_a_cell(table, "click", text) == (None, text + "°")
            QTest.keyClick(QApplication.focusWidget(), Qt.Key_Escape)
            QTest.qWait(20)
            for how in ("double", "edit key"):  # B8 as it was: the value selected whole, then replaced
                assert _typed_in_a_cell(table, how, text) == ("125", text + "°"), how
                QTest.keyClick(QApplication.focusWidget(), Qt.Key_Escape)
                QTest.qWait(20)
    finally:
        table.close()


def _close_list(table, combo) -> None:
    """Close the open list of ``combo`` and give the focus back to it, as the system does on a screen.

    On macOS Qt makes the open list the active window, closes it some 80 ms after being told to (the chosen entry
    flashes) and, off screen, nobody activates the table again: no widget has the focus, and a key sent to it ended
    the process (2026-12-29)."""

    from PySide6.QtTest import QTest

    combo.hidePopup()
    for _ in range(100):
        if not combo.view().isVisible():
            break
        QTest.qWait(20)
    assert not combo.view().isVisible()
    table.activateWindow()
    combo.setFocus()
    QTest.qWait(20)
    assert QApplication.focusWidget() is combo


def test_the_property_reached_with_tab_opens_with_its_list_closed():
    """RF-8 as changed on 2026-12-16 (OGR SupraBlock, R01-14): with real events, a double click on the dip direction
    of row 1 and Tab: the property is being edited with its list closed (it opened and ate the keys); Alt+Down
    opens it, and a click on a property cell still opens it at once."""

    from PySide6.QtTest import QTest

    table = _table()
    table.show()
    try:
        QTest.qWaitForWindowExposed(table)
        view = table.view
        centre = view.visualRect(_cell(table, 0, 1)).center()
        QTest.mouseClick(view.viewport(), Qt.LeftButton, Qt.NoModifier, centre)
        QTest.qWait(20)
        QTest.mouseDClick(view.viewport(), Qt.LeftButton, Qt.NoModifier, centre)
        QTest.qWait(20)
        QTest.keyClick(QApplication.focusWidget(), Qt.Key_Tab)
        QTest.qWait(50)
        assert view.currentIndex() == _cell(table, 0, 2) and view.state() == view.State.EditingState
        combo = QApplication.focusWidget()
        assert isinstance(combo, QComboBox) and not combo.view().isVisible()  # closed: the keys stay in the cell
        QTest.keyClick(combo, Qt.Key_Down, Qt.AltModifier)
        QTest.qWait(50)
        assert combo.view().isVisible()
        _close_list(table, combo)
        QTest.keyClick(combo, Qt.Key_Escape)
        QTest.qWait(20)
        # a click on the property of row 2, Shift+Tab back to its dip direction and Tab again: closed again
        QTest.mouseClick(view.viewport(), Qt.LeftButton, Qt.NoModifier, view.visualRect(_cell(table, 1, 2)).center())
        QTest.qWait(50)
        combo = view.viewport().findChildren(QComboBox)[-1]  # (the focus is in its open list)
        assert view.currentIndex() == _cell(table, 1, 2)
        assert combo.view().isVisible()  # a click opens it, as before (RF-8)
        _close_list(table, combo)
        QTest.keyClick(combo, Qt.Key_Backtab)
        QTest.qWait(50)
        assert view.currentIndex() == _cell(table, 1, 1) and view.state() == view.State.EditingState
        QTest.keyClick(QApplication.focusWidget(), Qt.Key_Tab)
        QTest.qWait(50)
        combo = QApplication.focusWidget()
        assert view.currentIndex() == _cell(table, 1, 2)
        assert isinstance(combo, QComboBox) and not combo.view().isVisible()
    finally:
        table.close()


def _colours_in(image, rect) -> int:
    """How many colours the inside of ``rect`` has in ``image`` (one: only the background of the cell)."""

    inside = rect.adjusted(1, 1, -2, -2)  # without the grid
    return len({image.pixel(x, y) for x in range(inside.left(), inside.right() + 1)
                for y in range(inside.top(), inside.bottom() + 1)})


def test_the_cell_being_edited_does_not_paint_itself_under_its_editor():
    """Spec 016, change of 2026-12-16: under the drop-down, the cell painted its name and its colour again (seen
    twice). In both themes of the suite, the view is drawn without its children (without the editor): the cell
    being edited is only its background, and another cell of the same property still shows its colour and its
    name. (The drop-down paints its own background: by the rule of the theme for ``QComboBox``, and without a
    theme because it fills it.)"""

    from ogr_ui.themes import apply_theme, current_theme

    app = _app()
    previous = current_theme(app)
    try:
        for theme in ("light", "dark"):
            apply_theme(app, theme)
            _check_the_cell_being_edited(theme)
    finally:
        apply_theme(app, previous)


def _check_the_cell_being_edited(theme):
    from PySide6.QtGui import QImage
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QWidget

    table = _table()
    table.show()
    try:
        QTest.qWaitForWindowExposed(table)
        view = table.view
        viewport = view.viewport()

        def drawn():
            image = QImage(viewport.size(), QImage.Format_ARGB32)
            image.fill(0)
            viewport.render(image, renderFlags=QWidget.RenderFlag.DrawWindowBackground)
            return image

        edited, other = view.visualRect(_cell(table, 0, 2)), view.visualRect(_cell(table, 2, 2))  # both «Strong»
        before = drawn()
        assert _colours_in(before, edited) > 1 and _colours_in(before, other) > 1, theme
        QTest.mouseClick(viewport, Qt.LeftButton, Qt.NoModifier, edited.center())
        QTest.qWait(50)
        assert view.state() == view.State.EditingState, theme
        after = drawn()
        assert _colours_in(after, edited) == 1, theme  # it painted its square and its name under the editor
        assert _colours_in(after, other) > 1, theme
        combo = viewport.findChildren(QComboBox)[-1]
        combo.hidePopup()
        QTest.keyClick(combo, Qt.Key_Escape)
        QTest.qWait(20)
        assert view.state() != view.State.EditingState and _colours_in(drawn(), edited) > 1, theme  # as it was
    finally:
        table.close()


def test_a_row_whose_property_is_gone_makes_the_table_invalid():
    table = _table()
    assert table.invalid_reason() == ""
    table.set_properties(_properties()[:1])
    assert table.invalid_reason() == "Row 2: choose a joint property"


def test_the_dialog_applies_the_rows_and_escape_in_a_cell_closes_only_the_cell():
    from ogr_coreblock.ui.editors.orientations import JointOrientationDialog

    _app()
    dialog = JointOrientationDialog(_properties(), _rows())
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert dialog.windowTitle() == "Joint orientations" and not dialog.isModal()
        table = dialog.table
        table.view.edit(_cell(table, 0, 0))
        assert table.view.state() == table.view.State.EditingState
        from ogr_coreblock.ui.editors.fields import ValueBox

        editor = table.view.viewport().findChildren(ValueBox)[-1]
        QApplication.sendEvent(editor.lineEdit(), QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
        QApplication.processEvents()
        assert table.view.state() != table.view.State.EditingState and dialog.isVisible()
        table.view.model().setData(_cell(table, 0, 0), 50.0)
        dialog.buttons.button(QDialogButtonBox.Apply).click()
        assert got and got[-1].rows[0].dip == 50.0 and got[-1].statistics == "none" and dialog.isVisible()
    finally:
        dialog.close()


# ------------------------------------------------------------ T6: a probabilistic analysis (RF-9)


def _headers(table):
    model = table.view.model()
    return [model.headerData(c, Qt.Horizontal) for c in range(model.columnCount())]


def test_the_choice_of_the_statistics_is_always_there_and_grey_with_its_reason():
    """RF-39: what a mode does not use is grey and says why, instead of coming and going."""

    table = _table()
    assert table.statistics() == ("none", "std")
    widgets = (table.method_label, table.method_combo, table.fisher_label, table.fisher_combo)
    assert all(w.isVisibleTo(table) and not w.isEnabled() for w in widgets)
    assert {w.toolTip() for w in widgets} == {w.statusTip() for w in widgets} == {"Only in a probabilistic analysis"}
    table.set_statistics("dip_dip_direction")
    assert [w.isEnabled() for w in widgets] == [True, True, False, False]
    assert [w.toolTip() for w in widgets] == ["", ""] + ["Only with the Fisher distribution"] * 2
    table.set_statistics("fisher")
    assert all(w.isEnabled() and not w.toolTip() for w in widgets)


def test_the_table_is_at_the_same_height_with_every_statistics():
    """RF-39: measured, the table does not move from one kind of analysis to another."""

    table = _table()
    table.resize(900, 400)
    table.show()
    try:
        heights = []
        for statistics in ("none", "dip_dip_direction", "fisher"):
            table.set_statistics(statistics)
            QApplication.processEvents()
            heights.append(table.view.geometry().top())
        assert len(set(heights)) == 1 and heights[0] > 0, heights
    finally:
        table.close()


def test_the_distributions_of_dip_and_dip_direction_open_the_distribution_editor():
    from ogr_coreblock.statistics import Distribution
    from ogr_coreblock.ui.editors.model import DistributionValue

    table = _table()
    table.set_statistics("dip_dip_direction")
    assert _headers(table)[3:] == ["Dip distribution", "Dip direction distribution"]
    assert table.method_combo.isEnabled() and not table.fisher_combo.isEnabled()
    model = table.view.model()
    assert model.data(_cell(table, 0, 3)) == "No distribution"
    table.view.activated.emit(_cell(table, 0, 3))  # Enter or a double click on the cell
    from ogr_coreblock.ui.editors.distribution import DistributionDialog

    dialog = table.findChildren(DistributionDialog)[-1]
    try:
        assert dialog.isVisible() and not dialog.isModal()
        assert dialog.editor.mean.internal_value() == 45.0 and not dialog.editor.mean.isEnabled()
        dialog.editor.set_value(DistributionValue(Distribution.NORMAL, 45.0, 5.0, 15.0, 15.0))
        dialog.buttons.button(QDialogButtonBox.Ok).click()
        assert table.rows()[0].dip_stats == DistributionValue(Distribution.NORMAL, 45.0, 5.0, 15.0, 15.0)
        assert model.data(_cell(table, 0, 3)) == "Normal, σ = 5"
        assert table.rows()[1].dip_stats == DistributionValue()  # the other rows are not touched
    finally:
        dialog.close()


def test_fisher_takes_a_deviation_or_a_k_for_each_row_and_switching_keeps_the_dispersion():
    table = _table()
    table.set_statistics("fisher")
    assert _headers(table)[3:] == ["Std. Dev. (°)"]
    assert table.fisher_combo.isEnabled()
    model = table.view.model()
    assert model.data(_cell(table, 0, 3)) == "—"  # none given: the orientation is fixed
    assert model.setData(_cell(table, 0, 3), 9.0)
    assert not model.setData(_cell(table, 0, 3), 0.0)
    assert table.rows()[0].dispersion == 9.0
    table.fisher_combo.setCurrentIndex(table.fisher_combo.findData("k"))
    # the same dispersion as a K: K = (81°/θ)² (Butler 1992, spec 010)
    assert table.statistics() == ("fisher", "k") and _headers(table)[3:] == ["Fisher K"]
    assert math.isclose(table.rows()[0].dispersion, 81.0, rel_tol=1e-12)
    assert math.isnan(table.rows()[1].dispersion)
    table.method_combo.setCurrentIndex(table.method_combo.findData("dip_dip_direction"))
    assert table.statistics()[0] == "dip_dip_direction" and len(_headers(table)) == 5


def test_the_statistics_of_the_rows_are_kept_when_the_columns_change():
    table = _table()
    table.set_statistics("fisher")
    table.view.model().setData(_cell(table, 2, 3), 4.0)
    table.set_statistics("dip_dip_direction")
    table.set_statistics("fisher")
    assert table.rows()[2].dispersion == 4.0


# ------------------------------------------------------------ change of 2026-12-15 (2): RF-27 to RF-29


def _header(table, row, role=Qt.DisplayRole):
    return table.model.headerData(row, Qt.Vertical, role)


def _pixel(icon):
    """The colour at the middle of an icon, as #rrggbb."""

    return icon.pixmap(14, 14).toImage().pixelColor(7, 7).name()


def test_each_row_may_have_a_colour_beside_its_number():
    table = _table()
    # none given: the number alone, as before
    assert [_header(table, r) for r in range(4)] == ["1", "2", "3", "4"]
    assert _header(table, 0, Qt.DecorationRole) is None
    told = []
    table.model.headerDataChanged.connect(lambda *args: told.append(args))
    table.set_row_colours(["#e69f00", None, "#009e73"])
    assert told == [(Qt.Vertical, 0, 3)]  # the header is painted again
    assert table.row_colours() == ("#e69f00", None, "#009e73")
    assert _pixel(_header(table, 0, Qt.DecorationRole)) == "#e69f00"
    assert _header(table, 1, Qt.DecorationRole) is None  # None: no colour
    assert _pixel(_header(table, 2, Qt.DecorationRole)) == "#009e73"
    assert _header(table, 3, Qt.DecorationRole) is None  # beyond the sequence: no colour
    # the number stays (B4: told apart without colour)
    assert [_header(table, r) for r in range(4)] == ["1", "2", "3", "4"]
    table.set_row_colours(())
    assert _header(table, 0, Qt.DecorationRole) is None


def test_the_rows_deleted_are_told_before_the_change():
    table = _table()
    heard = []
    table.rows_deleted.connect(lambda rows: heard.append(("deleted", list(rows))))
    table.changed.connect(lambda: heard.append(("changed",)))
    _select(table, [3, 1])
    table.delete_rows()
    assert heard == [("deleted", [1, 3]), ("changed",)]
    assert [r.dip for r in table.rows()] == [45.0, 30.0]
    # the command of the menu says it too, and nothing is told when nothing is deleted
    heard.clear()
    _select(table, [0])
    table.actions()["delete_rows"].trigger()
    assert heard == [("deleted", [0]), ("changed",)]
    heard.clear()
    _select(table, [])
    table.delete_rows()
    assert heard == []
    # a new set of rows is not a deletion: the program knows what it gives
    table.set_rows(_rows())
    assert heard == [("changed",)]


def test_the_rows_may_be_numbered_from_another_number():
    from ogr_coreblock.ui.editors.model import JointRow

    table = _table()
    assert table.first_number() == 1
    told = []
    table.model.headerDataChanged.connect(lambda *args: told.append(args))
    table.set_first_number(5)
    assert told == [(Qt.Vertical, 0, 3)]
    assert table.first_number() == 5 and [_header(table, r) for r in range(4)] == ["5", "6", "7", "8"]
    # the reasons that name a row use the same number; the indices of the interface do not change
    table.set_rows(_rows() + (JointRow(50.0, 90.0, "gone"),))
    assert table.invalid_reason() == "Row 9: choose a joint property"
    _select(table, [4])
    assert table.selected_rows() == [4]
    for wrong in (0, -1, 2.0, True, "5"):
        try:
            table.set_first_number(wrong)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{wrong!r} was taken")
    assert table.first_number() == 5
