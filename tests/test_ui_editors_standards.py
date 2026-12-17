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
                              "Eurocode 7, Design Approach 3", "BS 8006-1:2010, Section 7 (reinforced slopes)",
                              "Mine"]
    assert editor.values().selected == STANDARDS["none"]


def test_the_name_of_bs_8006_section_7_in_spanish():
    """Spec 009, change of 2026-12-17: the name of the new predefined standard is translated."""

    from ogr_ui import i18n

    from ogr_coreblock.design import STANDARDS
    from ogr_coreblock.ui.editors.standards import standard_name

    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        assert standard_name(STANDARDS["bs_8006_1_2010_section_7"]) == "BS 8006-1:2010, sección 7 (taludes reforzados)"
    finally:
        i18n.set_language(previous)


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
        assert sum("8006" in n for n in names) == 1, names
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


# ------------------------------------------------------------ what each factor acts on (change of 2026-12-17 (2))

#: what a program would say of each factor (OGR SupraBlock, R01-20): one per key but the water, which it leaves
#: without a text
USES = {
    "permanent_unfavourable": "the whole weight and the permanent loads that destabilise",
    "permanent_favourable": "the permanent loads that stabilise",
    "variable_unfavourable": "the variable loads that destabilise",
    "variable_favourable": "the variable loads that stabilise; 0 removes them",
    "effective_cohesion": "c and the tensile strength of Mohr-Coulomb",
    "shearing_resistance": "tan φ and tan i of Mohr-Coulomb",
    "weight_density": "the weight of the block",
    "shear_strength_other_models": "the strength of Barton-Bandis and of the power curve",
    "earth_resistance": "the whole strength of each face, with any model",
    "anchorage_tensile_and_plate": "the tensile and plate capacities of a bolt",
    "anchorage_bond": "the bond and the anchor of a bolt",
    "anchorage_shear": "the shear capacity of a bolt",
    "seismic_coefficient": "the seismic coefficient",
    "shotcrete_shear_strength": "the shear strength of the shotcrete; not in toppling",
}


def _uses(calls=None):
    """``factor_uses`` of a program: a function per key that gives its text, counting its calls in ``calls``."""

    def text(key):
        def give():
            if calls is not None:
                calls[key] = calls.get(key, 0) + 1
            return USES[key]
        return give

    return {key: text(key) for key in USES}


def _placed(table):
    """A widget with the table and its line under it, as an editor puts them: whether the line shows."""

    from PySide6.QtWidgets import QVBoxLayout, QWidget

    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.addWidget(table)
    layout.addWidget(table.use_note)
    return holder


def _row_of(table, key):
    from ogr_coreblock.design import FACTORS

    return [FACTORS[slot].key for slot in table._rows].index(key)


def test_without_what_each_factor_acts_on_the_table_is_as_before():
    """RF-36: without ``factor_uses`` there is no line under the table and only «×»/«÷» has a tooltip."""

    from ogr_coreblock.ui.editors.standards import FactorsTable

    _app()
    table = FactorsTable()
    holder = _placed(table)
    assert not table.use_note.isVisibleTo(holder)
    for row in range(table.rowCount()):
        for column in (0, 1, 2, 4):
            assert table.item(row, column).toolTip() == "", (row, column)
        assert table.item(row, 3).toolTip() in ("Divides the value it acts on", "Multiplies the value it acts on")
    table.setCurrentCell(0, 1)
    assert not table.use_note.isVisibleTo(holder)


def test_the_table_tells_what_each_factor_acts_on_in_its_tooltip_and_in_the_line_of_the_chosen_row():
    """RF-34 and RF-36: the tooltip of the cells of each row is its text (not that of «×»/«÷», which keeps its
    own); the line says the text of the chosen row, nothing for a key without a text, and asks to choose a row
    when there is none."""

    from ogr_coreblock.ui.editors.standards import FactorsTable

    _app()
    table = FactorsTable(factor_uses=_uses())
    holder = _placed(table)
    assert table.use_note.isVisibleTo(holder)
    assert table.use_note.wordWrap()
    assert table.currentRow() < 0
    assert table.use_note.text() == "Choose a partial factor to see what it acts on"
    for key, text in USES.items():
        row = _row_of(table, key)
        for column in (0, 1, 2, 4):
            assert table.item(row, column).toolTip() == text, (key, column)
        assert table.item(row, 3).toolTip() in ("Divides the value it acts on", "Multiplies the value it acts on")
        table.setCurrentCell(row, 1)
        assert table.use_note.text() == text, key
    water = _row_of(table, "water_pressure")
    assert all(table.item(water, column).toolTip() == "" for column in (0, 1, 2, 4))
    table.setCurrentCell(water, 4)
    assert table.use_note.text() == ""
    # a new standard keeps the row chosen and its text
    table.setCurrentCell(_row_of(table, "earth_resistance"), 0)
    table.set_standard(STANDARDS["eurocode_7_da2"])
    assert table.use_note.text() == USES["earth_resistance"]


def test_the_texts_of_what_each_factor_acts_on_are_asked_again_in_another_language():
    """RF-35: on ``retranslate`` the functions of the program are called again, and the line and the tooltips
    take what they give now; the line that asks to choose a row is translated."""

    from ogr_ui import i18n

    from ogr_coreblock.ui.editors.standards import FactorsTable

    _app()
    language = {"now": "en"}
    calls = {}
    uses = {key: (lambda key=key: f"{language['now']}: {USES[key]}") for key in USES}
    counted = _uses(calls)
    uses["anchorage_bond"] = lambda: f"{language['now']}: " + counted["anchorage_bond"]()
    previous = i18n.current_language()
    try:
        table = FactorsTable(factor_uses=uses)
        before = calls["anchorage_bond"]
        bond = _row_of(table, "anchorage_bond")
        table.setCurrentCell(bond, 1)
        assert table.use_note.text() == "en: " + USES["anchorage_bond"]
        language["now"] = "es"
        i18n.set_language("es")
        table.retranslate()
        assert calls["anchorage_bond"] > before
        assert table.use_note.text() == "es: " + USES["anchorage_bond"]
        assert table.item(bond, 1).toolTip() == "es: " + USES["anchorage_bond"]
        table.setCurrentCell(-1, -1)
        assert table.use_note.text() == "Elige un coeficiente para ver a qué se aplica"
    finally:
        i18n.set_language(previous)


def test_the_rows_of_the_anchorage_tell_what_they_act_on():
    """RF-34: the table of the tab of the bolt editor (its three anchorage rows) with the same texts."""

    from ogr_coreblock.design import FACTORS
    from ogr_coreblock.ui.editors.standards import ANCHORAGE, FactorsTable

    _app()
    table = FactorsTable(ANCHORAGE, factor_uses=_uses())
    assert table.rowCount() == 3
    for row, slot in enumerate(ANCHORAGE):
        assert table.item(row, 1).toolTip() == USES[FACTORS[slot].key]
        table.setCurrentCell(row, 4)
        assert table.use_note.text() == USES[FACTORS[slot].key]


#: the longest text of the draft of OGR SupraBlock (R01-20_plan.md, «Borrador de los textos de RF-2»), and as
#: long in English: a line that wraps three times in the dialog
LONGEST = {
    "es": "La resistencia a corte de la gunita, en la plana y la cuña (en el vuelco la gunita no se aplica). En el "
          "Eurocódigo 7 vale 1: la norma no trata la gunita",
    "en": "The shear strength of the shotcrete, in plane and wedge failure (in toppling the shotcrete does not act). "
          "In Eurocode 7 it is 1: the standard does not treat shotcrete",
}


def _by_language(prefix=""):
    """``factor_uses`` whose texts depend on the active language, as those of a program."""

    from ogr_ui import i18n

    return {key: (lambda key=key: f"{prefix}{i18n.current_language()}: {USES[key]}") for key in USES}


def test_the_editor_of_standards_puts_what_each_factor_acts_on_under_its_table():
    """RF-34 and RF-36 in the editor: with ``factor_uses`` the line is under the table and says the text of the
    chosen factor; without it there is no line."""

    from ogr_coreblock.ui.editors.standards import DesignStandardEditor

    _app()
    plain = _editor()
    assert not plain.factors.use_note.isVisibleTo(plain)
    editor = DesignStandardEditor((), "eurocode_7_da2", factor_uses=_uses())
    editor.resize(900, 560)
    editor.show()
    try:
        note, table = editor.factors.use_note, editor.factors
        assert note.isVisibleTo(editor)
        assert note.geometry().top() >= table.geometry().bottom()
        assert note.geometry().left() == table.geometry().left()
        table.setCurrentCell(_row_of(table, "earth_resistance"), 1)
        assert note.text() == USES["earth_resistance"]
        _choose(editor, "No standard")
        assert table.item(_row_of(table, "earth_resistance"), 1).toolTip() == USES["earth_resistance"]
    finally:
        editor.close()


def test_the_editor_and_the_dialog_of_standards_ask_for_the_texts_again_when_the_language_changes():
    """RF-35: the editor is live (RF-23): a new language calls the functions of the program again."""

    from ogr_ui import i18n

    from ogr_coreblock.ui.editors.standards import DesignStandardDialog

    _app()
    previous = i18n.current_language()
    dialog = DesignStandardDialog((), "none", factor_uses=_by_language())
    try:
        table = dialog.editor.factors
        bond = _row_of(table, "anchorage_bond")
        table.setCurrentCell(bond, 1)
        assert table.use_note.text() == "en: " + USES["anchorage_bond"]
        i18n.set_language("es")
        assert table.use_note.text() == "es: " + USES["anchorage_bond"]
        assert table.item(bond, 4).toolTip() == "es: " + USES["anchorage_bond"]
    finally:
        i18n.set_language(previous)
        dialog.close()


def test_what_each_factor_acts_on_does_not_widen_the_dialog_of_standards():
    """RF-34 (change of 2026-12-17 (2)), RF-31 and RF-32: with the longest text of OGR SupraBlock on every factor,
    in English and in Spanish and with the fonts of Windows, the dialog is no wider than without texts and fits a
    screen of 1366 × 768."""

    from ogr_ui import i18n

    previous = i18n.current_language()
    try:
        with _real_fonts():
            for language in ("en", "es"):
                i18n.set_language(language)
                _check_the_line_does_not_widen(language)
    finally:
        i18n.set_language(previous)


def _check_the_line_does_not_widen(language):
    from PySide6.QtTest import QTest

    from ogr_coreblock.ui.editors.standards import DesignStandardDialog

    def measured(**kwargs):
        dialog = DesignStandardDialog((_mine(),), "eurocode_7_da2", **kwargs)
        dialog.show()
        try:
            QTest.qWaitForWindowExposed(dialog)
            table = dialog.editor.factors
            table.setCurrentCell(_row_of(table, "shotcrete_shear_strength"), 1)
            QTest.qWait(20)
            dialog.resize(dialog.minimumSizeHint())
            QTest.qWait(20)
            note = table.use_note
            if kwargs:
                assert note.text() == LONGEST[language]
                # the whole text in sight, wrapped in the width it is given
                need = note.heightForWidth(note.width())
                assert note.height() >= need, (language, note.height(), need)
            return dialog.minimumSizeHint(), dialog.sizeHint()
        finally:
            dialog.close()

    plain_min, plain_hint = measured()
    uses = {key: (lambda: LONGEST[language]) for key in USES}
    long_min, long_hint = measured(factor_uses=uses)
    assert long_min.width() == plain_min.width(), (language, long_min.width(), plain_min.width())
    assert long_hint.width() == plain_hint.width(), (language, long_hint.width(), plain_hint.width())
    assert long_min.width() <= 1366 and long_min.height() <= 768, (language, long_min)
