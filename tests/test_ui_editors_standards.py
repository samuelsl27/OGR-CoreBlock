# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T11: the editor of design standards, off screen.

RF-20 (the list of standards —none, predefined, of the user— and the table of partial factors of the
chosen one with its group, symbol and «×» or «÷», read-only for the predefined; the warning of the
over-design factor) and RF-21 (add from a chosen standard, edit, delete, import and export the standards
of the user; the renamed ones are said). The values are those of spec 009 (EN 1997-1, annex A).
"""

from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from PySide6.QtWidgets import QApplication, QDialogButtonBox, QMainWindow

from ogr_coreblock.design import STANDARDS, DesignStandard


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _mine():
    return STANDARDS["eurocode_7_da2"].derive("Mine")


def _editor(standards=(), selected="none"):
    from ogr_coreblock.ui.editors.standards import DesignStandardEditor

    _app()
    editor = DesignStandardEditor(standards, selected)
    editor.resize(900, 560)
    return editor


def _names(editor):
    return [editor.list.item(i).text() for i in range(editor.list.count())]


def _choose(editor, name):
    editor.list.setCurrentRow(_names(editor).index(name))


def test_the_list_has_none_the_predefined_standards_and_those_of_the_user():
    editor = _editor((_mine(),))
    assert _names(editor) == ["No standard", "Eurocode 7, Design Approach 1, Combination 1",
                              "Eurocode 7, Design Approach 1, Combination 2", "Eurocode 7, Design Approach 2",
                              "Eurocode 7, Design Approach 3", "Mine"]
    assert editor.values().selected == STANDARDS["none"]


def test_a_predefined_standard_is_read_only_with_its_factors_and_the_over_design_warning():
    editor = _editor()
    assert not editor.over_design_note.isVisibleTo(editor)
    _choose(editor, "Eurocode 7, Design Approach 1, Combination 1")
    table = editor.factors
    assert table.rowCount() == 15 and not table.editable()
    assert [table.item(r, 4).text() for r in range(15)] == [
        "1.35", "1", "1.5", "0", "1", "1", "1", "1", "1", "1.1", "1.1", "1.1", "1", "1", "1"]
    assert (table.item(0, 0).text(), table.item(0, 1).text(), table.item(0, 2).text(), table.item(0, 3).text()) == (
        "Permanent actions", "Unfavourable", "γG", "×")
    assert table.item(4, 3).text() == "÷"
    assert editor.over_design_note.isVisibleTo(editor)
    assert editor.over_design_note.text().startswith("With a design standard the factor of safety is an over-design")
    assert not editor.name.isEnabled()
    assert editor.name.toolTip() == "A predefined standard cannot be changed: add one from it"
    assert editor.values().selected == STANDARDS["eurocode_7_da1_c1"]


def test_add_from_a_chosen_standard_gives_a_unique_name():
    editor = _editor()
    editor.base_combo.setCurrentIndex(editor.base_combo.findText("Eurocode 7, Design Approach 2"))
    editor.actions()["add"].trigger()
    editor.actions()["add"].trigger()
    standards = editor.values().standards
    assert [s.name for s in standards] == ["New standard", "New standard (2)"]
    assert standards[0].factors == STANDARDS["eurocode_7_da2"].factors and not standards[0].predefined
    assert editor.values().selected.name == "New standard (2)"
    assert editor.factors.editable() and editor.name.isEnabled()


def test_a_standard_of_the_user_is_edited_and_a_bad_factor_or_name_is_refused_with_its_reason():
    editor = _editor((_mine(),))
    _choose(editor, "Mine")
    editor.factors.item(0, 4).setText("1.4")
    assert editor.values().standards[0].factors[0] == 1.4
    editor.factors.item(3, 4).setText("0")  # the favourable variable factor may be 0 (spec 009)
    assert editor.invalid_reason() == ""
    editor.factors.item(0, 4).setText("0")
    assert editor.invalid_reason() == "Permanent actions, Unfavourable: must be greater than 0"
    assert editor.values().standards[0].factors[0] == 1.4  # the last valid one is kept
    editor.factors.item(0, 4).setText("1,4")
    assert editor.invalid_reason() == "Permanent actions, Unfavourable: write a number with a decimal point"
    editor.factors.item(0, 4).setText("1.3")
    editor.name.setText("Eurocode 7, Design Approach 2")
    assert editor.invalid_reason() == "Another standard is called «Eurocode 7, Design Approach 2»"
    editor.name.setText("Ours")
    assert editor.invalid_reason() == "" and editor.values().standards[0].name == "Ours"
    assert editor.list.currentItem().text() == "Ours"


def test_delete_a_standard_of_the_user_but_not_a_predefined_one():
    from ogr_ui.testing import menus

    editor = _editor((_mine(),))
    delete = editor.actions()["delete"]
    assert not delete.isEnabled() and delete.statusTip() == "A predefined standard cannot be deleted"
    assert editor.actions()["export"].isEnabled()
    _choose(editor, "Mine")
    delete.trigger()
    assert editor.values().standards == () and editor.values().selected == STANDARDS["none"]
    assert not editor.actions()["export"].isEnabled()
    assert editor.actions()["export"].statusTip() == "There are no standards of the user to export"
    window = QMainWindow()
    editor.fill_menu(window.menuBar().addMenu("Standards"))
    assert not menus.unreachable(window, editor.actions()) and not menus.silent_disabled(window)


def test_export_and_import_the_standards_of_the_user_saying_which_are_renamed():
    editor = _editor((_mine(),))
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "standards.json")
    editor.export_file(path)
    assert editor.import_file(path) == ""
    assert [s.name for s in editor.values().standards] == ["Mine", "Mine (2)"]
    assert editor.message_label.text() == "Imported: 1. Renamed: «Mine» → «Mine (2)»."
    bad = os.path.join(folder, "bad.json")
    with open(bad, "w", encoding="utf-8") as handle:
        handle.write("{}")
    assert editor.import_file(bad) == "The file is not a file of design standards"
    assert len(editor.values().standards) == 2


def test_import_and_export_open_file_dialogs_that_do_not_wait():
    editor = _editor((_mine(),))
    for key in ("import", "export"):
        dialog = editor.open_file_dialog(key)
        try:
            assert dialog.isVisible()
        finally:
            dialog.close()


def test_the_dialog_applies_the_standards_and_the_one_chosen():
    from ogr_coreblock.ui.editors.standards import DesignStandardDialog

    _app()
    dialog = DesignStandardDialog((_mine(),), "Mine")
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert dialog.windowTitle() == "Design standard" and not dialog.isModal()
        assert dialog.editor.values().selected.name == "Mine"
        dialog.buttons.button(QDialogButtonBox.Ok).click()
        assert got[-1].selected == _mine() and got[-1].standards == (_mine(),)
        assert isinstance(got[-1].selected, DesignStandard)
    finally:
        dialog.close()


@contextmanager
def _real_fonts():
    """Qt with the interface font of Windows (Segoe UI, 9 pt), and as it was after (rule 5). Off screen on Windows
    Qt has no font and measures every character as a box of one em: no width would be a measure of the dialog."""

    from PySide6.QtGui import QFont, QFontDatabase

    application = _app()
    added, font = [], application.font()
    if not QFontDatabase.families():
        folder = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        added = [QFontDatabase.addApplicationFont(str(folder / name)) for name in ("segoeui.ttf", "segoeuib.ttf")
                 if (folder / name).exists()]
        application.setFont(QFont("Segoe UI", 9))
    try:
        assert QFontDatabase.families(), "no font to measure the dialog with"
        yield
    finally:
        if added:
            application.setFont(font)
        for index in added:
            if index >= 0:
                QFontDatabase.removeApplicationFont(index)


def test_the_list_of_standards_gives_each_name_whole():
    """RF-31 (change of 2026-12-16, OGR SupraBlock R01-14): in English and in Spanish, in the dialog at its smallest,
    every name fits the list («... Combination 1» and «... 2» were cut before the number, the same), its tooltip is
    the name, and the dialog still fits a screen of 1366 px; a longer name of the user widens the list."""

    from ogr_ui import i18n

    previous = i18n.current_language()
    try:
        with _real_fonts():
            for language in ("en", "es"):
                i18n.set_language(language)
                _check_the_names_fit(language)
    finally:
        i18n.set_language(previous)


def _check_the_names_fit(language):
    from PySide6.QtTest import QTest

    from ogr_coreblock.ui.editors.standards import DesignStandardDialog

    dialog = DesignStandardDialog((_mine(),))
    dialog.show()
    try:
        QTest.qWaitForWindowExposed(dialog)
        dialog.resize(dialog.minimumSizeHint())
        QTest.qWait(20)
        listing = dialog.editor.list
        names = _names(dialog.editor)
        assert sum("combina" in n.lower() for n in names) == 2, names
        room = listing.viewport().width()
        # the list holds its names by its own minimum, not by the width its neighbours lend it («Start from»
        # is as wide as its longest name here, and a program may narrow it): the room left by the frame and
        # the scroll bar at the list's minimum
        own = listing.minimumWidth() - 2 * listing.frameWidth() - listing.verticalScrollBar().sizeHint().width()
        for row, name in enumerate(names):
            assert listing.fontMetrics().horizontalAdvance(name) + 8 <= own, (language, name, own)
            assert listing.fontMetrics().horizontalAdvance(name) + 8 <= room, (language, name, room)
            assert listing.item(row).toolTip() == name
        assert dialog.minimumSizeHint().width() <= 1366, (language, dialog.minimumSizeHint().width())
        # a name of the user longer than all: the list grows to it
        _choose(dialog.editor, "Mine")
        long = "A standard of the user with a much longer name than any of Eurocode 7"
        dialog.editor.name.setText(long)
        QTest.qWait(20)
        dialog.resize(dialog.minimumSizeHint())
        QTest.qWait(20)
        assert listing.fontMetrics().horizontalAdvance(long) + 8 <= listing.viewport().width(), language
        assert listing.item(listing.currentRow()).toolTip() == long
    finally:
        dialog.close()
