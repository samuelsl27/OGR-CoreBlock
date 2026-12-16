# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, change of 2026-12-17: columns and lists that read whole (RF-32, RF-33), off screen.

Measured with what OGR-GUI gives the programs to check it (``ogr_ui.testing.columns``: ``cuts``, the measure of
a drop-down, ``interface_fonts``), with the interface font of Windows (off screen on Windows Qt has no font and
every character would be a box of one em), in English and in Spanish, and with the theme of the suite, which pads
the cells. What was cut before the change: the drop-down of the property (88 px of the 132 «Joint Property 1»
needs: the «Joi…y 1» of OGR SupraBlock's review), the number box of a column of the program («123456.75 kPa»: 83
px of 95) and a long name in a list of properties (237 px of 238).
"""

from __future__ import annotations

from contextlib import contextmanager

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QComboBox

from ogr_coreblock.units import Quantity

#: a name of a property of the user longer than the narrowest list (160 px)
LONG = "A rather long name of a property of the user"


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


@contextmanager
def _measured():
    """The theme of the suite and the interface font of Windows, and the language, theme and font as they were
    after (rule 5); yields the languages to look at."""

    from ogr_ui import i18n
    from ogr_ui.testing.columns import interface_fonts
    from ogr_ui.themes import apply_theme, current_theme

    app = _app()
    theme, language = current_theme(app), i18n.current_language()
    apply_theme(app, "light")
    try:
        with interface_fonts() as fonts:
            assert fonts, "no font to measure the columns with"
            yield ("en", "es")
    finally:
        i18n.set_language(language)
        apply_theme(app, theme)


def _shown(window):
    from PySide6.QtTest import QTest

    window.show()
    QTest.qWaitForWindowExposed(window)
    window.resize(window.minimumSizeHint())  # at its smallest: what a program may give it
    QTest.qWait(30)


def _orientations():
    from ogr_coreblock.ui.editors.model import ExtraColumn, JointProperty, JointRow
    from ogr_coreblock.ui.editors.orientations import JointOrientationDialog

    properties = (JointProperty.default("p1", "Joint Property 1", "#e69f00"),
                  JointProperty.default("p2", "Joint Property 2", "#56b4e9"))
    dialog = JointOrientationDialog(properties, (JointRow(45.0, 125.0, "p1"), JointRow(70.0, 225.5, "p2")))
    # a column of the program with a unit: the cell shows «123456.75», its box «123456.75 kPa»
    dialog.table.set_extra_columns((ExtraColumn("water", "Water pressure", Quantity.STRESS, 123456.75),))
    dialog.table.set_statistics("fisher")
    return dialog


def test_the_table_of_orientations_cuts_nothing_and_the_editors_of_its_cells_show_their_value_whole():
    from PySide6.QtTest import QTest
    from ogr_ui import i18n
    from ogr_ui.columns import widget_need
    from ogr_ui.testing.columns import combo_need, cuts

    from ogr_coreblock.ui.editors.fields import ValueBox

    with _measured() as languages:
        for language in languages:
            i18n.set_language(language)
            dialog = _orientations()
            try:
                _shown(dialog)
                view = dialog.table.view
                model = view.model()
                assert cuts(view) == [], (language, cuts(view))
                for column in range(model.columnCount()):
                    kind = model.column(column).kind
                    if kind == "distribution":
                        continue
                    index = model.index(1, column)
                    view.setCurrentIndex(index)
                    view.edit(index)
                    QTest.qWait(50)
                    if kind in ("property", "choice"):
                        editor = view.viewport().findChildren(QComboBox)[-1]
                        editor.hidePopup()
                        need = combo_need(editor)
                    else:
                        editor = view.viewport().findChildren(ValueBox)[-1]
                        need = widget_need(editor)
                    header = model.headerData(column, Qt.Horizontal)
                    assert editor.width() >= need, (language, header, editor.width(), need)
                    view.closePersistentEditor(index)
                    view.setFocus()
                    QTest.qWait(20)
                    view.setCurrentIndex(model.index(0, 0))
                    QTest.qWait(20)
            finally:
                dialog.close()


def test_the_table_of_a_user_bolt_and_that_of_the_factors_cut_nothing():
    from ogr_ui import i18n
    from ogr_ui.testing.columns import cuts

    from ogr_coreblock.ui.editors.bolts import UserBoltTable
    from ogr_coreblock.ui.editors.standards import DesignStandardDialog

    with _measured() as languages:
        for language in languages:
            i18n.set_language(language)
            table = UserBoltTable()
            table.set_points([(0.0, 0.0), (1.5, 120.0), (3.0, 250.0)])
            dialog = DesignStandardDialog(selected="eurocode_7_da1_c1")
            try:
                _shown(table)
                assert cuts(table.table) == [], (language, cuts(table.table))
                _shown(dialog)
                factors = dialog.editor.factors
                assert cuts(factors) == [], (language, cuts(factors))
                assert factors.horizontalScrollBar().maximum() == 0, language  # opened whole, without a bar
            finally:
                table.close()
                dialog.close()


def test_the_lists_of_properties_give_each_name_whole():
    from ogr_ui import i18n
    from ogr_ui.testing.columns import cuts

    from ogr_coreblock.ui.editors.bolts import BoltPropertiesDialog
    from ogr_coreblock.ui.editors.joint_properties import JointPropertiesDialog
    from ogr_coreblock.ui.editors.model import BoltProperty, JointProperty, ShotcreteProperty
    from ogr_coreblock.ui.editors.shotcrete import ShotcretePropertiesDialog

    with _measured() as languages:
        for language in languages:
            i18n.set_language(language)
            for dialog_class, property_class in ((JointPropertiesDialog, JointProperty),
                                                 (BoltPropertiesDialog, BoltProperty),
                                                 (ShotcretePropertiesDialog, ShotcreteProperty)):
                dialog = dialog_class((property_class.default("a", LONG, "#e69f00"),
                                       property_class.default("b", "B", "#56b4e9")))
                try:
                    _shown(dialog)
                    listing = dialog.editor.list
                    assert cuts(listing) == [], (language, dialog_class.__name__, cuts(listing))
                    assert listing.item(0).toolTip() == LONG, dialog_class.__name__
                    assert listing.minimumWidth() >= 160, dialog_class.__name__
                finally:
                    dialog.close()
