# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, change of 2026-12-20 (RF-38): the dialogs of the editors do not change their size nor move their
buttons while their content changes.

The criterion of OGR SupraBlock's request (its R01-39): each dialog, through its pages, lists, check boxes and option
buttons, at the size it opens with and shrunk to its minimum, in English and in Spanish: the size of the dialog and
the place of OK stay; it opens without a scroll bar and cannot be made smaller than that; a row of 600 px that
appears in the shrunk dialog gives a scroll bar and OK stays; a content taller than the screen opens inside it with
the bar; the reason of a bad datum does not move OK.

Measured with the font of the interface (Segoe UI 9 on Windows): without one, Qt off screen draws the text with an
icon font and the sizes say nothing; skipped then, with the reason.
"""

from __future__ import annotations

import unittest
from contextlib import contextmanager

from PySide6.QtCore import QPoint, QSize, Signal
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QGroupBox, QLabel, QRadioButton,
                               QScrollArea, QTabWidget, QVBoxLayout, QWidget)


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


@contextmanager
def _measured():
    """The font of the interface, or the test skipped with its reason."""

    from ogr_ui.testing.columns import interface_fonts

    _app()
    with interface_fonts() as fonts:
        if not fonts:
            raise unittest.SkipTest("no text font off screen: the sizes of the dialogs would say nothing")
        yield


@contextmanager
def _language(code: str):
    from ogr_ui.i18n import current_language, set_language

    previous = current_language()
    set_language(code)
    try:
        yield
    finally:
        set_language(previous)


def _settle() -> None:
    for _ in range(4):
        _app().processEvents()


def _dialogs() -> dict:
    """The seven dialogs of the core, each a function that makes one with data that show its parts."""

    from ogr_coreblock.support.properties import BoltType
    from ogr_coreblock.ui.editors import (BoltPropertiesDialog, DesignStandardDialog, DistributionDialog,
                                          JointOrientationDialog, JointPropertiesDialog, ShotcreteDialog,
                                          ShotcretePropertiesDialog)
    from ogr_coreblock.statistics import Distribution
    from ogr_coreblock.ui.editors.model import (BoltProperty, DistributionValue, JointProperty, JointRow, Shotcrete,
                                                ShotcreteProperty)

    joints = (JointProperty.default("p1", "Strong", "#e69f00"), JointProperty.default("p2", "Weak", "#56b4e9"),
              JointProperty.default("p3", "Clay", "#009e73"))
    return {
        "joint properties": lambda: JointPropertiesDialog(joints),
        "joint orientations": lambda: JointOrientationDialog(joints[:2], (JointRow(45.0, 125.0, "p1"),
                                                                          JointRow(70.0, 225.0, "p2"))),
        "bolt properties": lambda: BoltPropertiesDialog((
            BoltProperty.default("b1", "Bolt 1", "#0072b2"),
            BoltProperty.default("b2", "Bolt 2", "#d55e00").replace(kind=BoltType.GROUTED))),
        "shotcrete": lambda: ShotcreteDialog(Shotcrete(thickness=0.2)),
        "shotcrete properties": lambda: ShotcretePropertiesDialog((
            ShotcreteProperty.default("s1", "Shotcrete 1", "#c9a227"),)),
        "distribution": lambda: DistributionDialog(DistributionValue(Distribution.NORMAL, 35.0, 2.0, 6.0, 6.0)),
        "design standard": lambda: DesignStandardDialog(selected="eurocode_7_da1_c1"),
    }


def _open(make) -> QDialog:
    dialog = make()
    dialog.show()
    _settle()
    return dialog


def _close(dialog: QDialog) -> None:
    dialog.close()
    dialog.deleteLater()
    _settle()


def _ok(dialog):
    from PySide6.QtWidgets import QDialogButtonBox

    return dialog.buttons.button(QDialogButtonBox.Ok)


def _place(dialog) -> tuple:
    """The size of the dialog and where its OK is, inside it."""

    _settle()
    return dialog.size().toTuple(), _ok(dialog).mapTo(dialog, QPoint(0, 0)).toTuple()


def _walk(dialog) -> list:
    """The place of the dialog and of its OK through every page, list, check box and option button it shows."""

    seen = [("open", _place(dialog))]

    def mark(what: str) -> None:
        seen.append((what, _place(dialog)))

    pages = [None] + [lambda t=tabs, i=i: t.setCurrentIndex(i)
                      for tabs in dialog.findChildren(QTabWidget) for i in range(tabs.count())]
    for page in pages:
        if page is not None:
            page()
            mark("page")
        for combo in [c for c in dialog.findChildren(QComboBox) if c.isVisible() and c.isEnabled() and c.count()]:
            start = combo.currentIndex()
            for index in list(range(combo.count())) + [start]:
                combo.setCurrentIndex(index)
                mark(f"list {combo.itemText(index)!r}")
        for box in [b for b in dialog.findChildren(QCheckBox) if b.isVisible() and b.isEnabled()]:
            for _ in range(2):
                box.click()
                mark(f"check box {box.text()!r}")
        for group in [g for g in dialog.findChildren(QGroupBox) if g.isCheckable() and g.isVisible() and g.isEnabled()]:
            for _ in range(2):
                group.setChecked(not group.isChecked())
                mark(f"group {group.title()!r}")
        for radio in [r for r in dialog.findChildren(QRadioButton) if r.isVisible() and r.isEnabled()]:
            radio.click()
            mark(f"option {radio.text()!r}")
    return seen


def _moved(seen: list) -> list:
    """What moved the dialog or its OK, as (what, before, after)."""

    return [(what, seen[i - 1][1], place) for i, (what, place) in enumerate(seen) if i and place != seen[i - 1][1]]


def _shrink(dialog) -> None:
    """As small as the user can make it."""

    dialog.resize(1, 1)
    _settle()


def _scroll_of(widget: QWidget):
    parent = widget.parentWidget()
    while parent is not None and not isinstance(parent, QScrollArea):
        parent = parent.parentWidget()
    return parent


def _whole(dialog) -> bool:
    """Whether the editor is all in view: no scroll bar, and the whole editor inside the zone that shows it. (Not by
    ``visibleRegion``: a chart that paints itself leaves its rectangle out of the region of the editor.)"""

    scroll = dialog.scroll
    if scroll.verticalScrollBar().maximum() or scroll.horizontalScrollBar().maximum():
        return False
    return scroll.viewport().rect().contains(dialog.editor.geometry())


def _every_dialog(language: str) -> None:
    with _measured(), _language(language):
        moved = {}
        for name, make in _dialogs().items():
            dialog = _open(make)
            at_open = _moved(_walk(dialog))
            _shrink(dialog)
            shrunk = _moved(_walk(dialog))
            if at_open or shrunk:
                moved[name] = (at_open[:2], shrunk[:2])
            _close(dialog)
        assert not moved, moved


def test_no_dialog_changes_its_size_nor_moves_ok_through_its_options():
    """RF-38: every dialog of the core, at the size it opens with and shrunk to its minimum, through every option."""

    _every_dialog("en")


def test_no_dialog_changes_its_size_nor_moves_ok_in_spanish():
    """RF-38: the same in Spanish, whose texts are longer and wrap on more lines."""

    _every_dialog("es")


def test_every_dialog_opens_whole_at_least_480_by_320_and_cannot_be_made_smaller():
    """RF-38: no scroll bar at opening, at least the size it always started from; shrunk as far as it goes, the
    content is still all in view. The editor is the dialog's ``editor``, inside its ``scroll``."""

    with _measured():
        for name, make in _dialogs().items():
            dialog = _open(make)
            assert dialog.scroll.widget() is dialog.editor, name
            assert dialog.width() >= 480 and dialog.height() >= 320, (name, dialog.size())
            assert _whole(dialog), (name, "at opening")
            _shrink(dialog)
            assert _whole(dialog), (name, "shrunk")
            _close(dialog)


def test_joint_properties_open_as_wide_as_after_showing_every_tab():
    """RF-38: the editor of joint properties asks for more width the first time a page of its tabs is shown (+646 px
    measured off screen); the dialog opens with it, so visiting the tabs widens nothing."""

    with _measured():
        dialog = _open(_dialogs()["joint properties"])
        before = _place(dialog)
        for tabs in dialog.findChildren(QTabWidget):
            for index in range(tabs.count()):
                tabs.setCurrentIndex(index)
                assert _place(dialog) == before, (index, before, _place(dialog))
        _close(dialog)


def _bad(dialog) -> None:
    """A datum of ``dialog.editor`` made bad, so that the reason under the editor appears."""

    from ogr_coreblock.ui.editors.fields import ValueBox

    for box in [b for b in dialog.editor.findChildren(ValueBox) if b.isVisible() and b.isEnabled()]:
        for text in ("-1e9", "1e12"):
            box.lineEdit().selectAll()
            box.lineEdit().insert(text)
            box.lineEdit().editingFinished.emit()
            _settle()
            if dialog.editor.invalid_reason():
                return
    raise AssertionError(f"no datum of {dialog.windowTitle()} could be made bad")


def test_the_reason_of_a_bad_datum_leaves_the_buttons_where_they_were():
    """RF-38, RF-2: the reason appears under the editor, with the dialog at its minimum, and OK stays; the reason in
    view, outside the zone that scrolls."""

    with _measured():
        for name in ("joint properties", "bolt properties", "shotcrete", "distribution"):
            dialog = _open(_dialogs()[name])
            _shrink(dialog)
            before = _place(dialog)
            _bad(dialog)
            label = dialog.reason_label
            assert label.isVisible() and label.text(), name
            assert _place(dialog) == before, (name, before, _place(dialog))
            assert dialog.rect().contains(label.geometry()), (name, label.geometry(), dialog.rect())
            assert _scroll_of(label) is None, name
            _close(dialog)


class _Growing(QWidget):
    """An editor with a row of 600 px that appears on demand, and a reason that can be set."""

    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        first = QLabel("The rows any editor has")
        first.setMinimumHeight(240)
        layout.addWidget(first)
        self.row = QLabel("A row that appears")
        self.row.setMinimumHeight(600)
        self.row.hide()
        layout.addWidget(self.row)
        self.reason = ""

    def values(self) -> dict:
        return {}

    def invalid_reason(self) -> str:
        return self.reason


def _reached(scroll, widget: QWidget) -> bool:
    """Whether scrolling to the end puts the bottom of ``widget`` in view."""

    bar = scroll.verticalScrollBar()
    for _ in range(2):
        bar.setValue(bar.maximum())
        _settle()
    bottom = widget.mapTo(scroll.viewport(), QPoint(0, widget.height())).y()
    return 0 <= bottom <= scroll.viewport().height()


def test_a_content_that_no_longer_fits_scrolls_and_the_buttons_stay():
    """RF-38: a row of 600 px appears in a dialog shrunk to its minimum: a scroll bar, OK where it was and the row
    reached by scrolling; a reason then, under the editor and in view."""

    from ogr_coreblock.ui.editors import EditorDialog

    with _measured():
        editor = _Growing()
        dialog = _open(lambda: EditorDialog(editor, "Growing"))
        _shrink(dialog)
        before = _place(dialog)
        editor.row.show()
        editor.changed.emit()
        assert _place(dialog) == before
        scroll = dialog.scroll
        assert scroll.verticalScrollBar().isVisible() and scroll.verticalScrollBar().maximum() > 0
        assert _reached(scroll, editor.row)
        editor.reason = "A reason long enough to take a whole line under the editor, and some more words after it"
        editor.changed.emit()
        assert _place(dialog) == before
        label = dialog.reason_label
        assert label.isVisible() and dialog.rect().contains(label.geometry()), (label.geometry(), dialog.rect())
        _close(dialog)


def test_a_content_taller_than_the_screen_opens_inside_it_with_a_scroll_bar():
    """RF-38: a dialog whose content is taller than the screen opens within it, with the scroll bar."""

    from ogr_coreblock.ui.editors import EditorDialog

    class Tall(QWidget):
        changed = Signal()

        def __init__(self) -> None:
            super().__init__()
            layout = QVBoxLayout(self)
            self.inner = QWidget()
            layout.addWidget(self.inner)

        def values(self) -> dict:
            return {}

        def invalid_reason(self) -> str:
            return ""

    with _measured():
        tall = Tall()
        dialog = EditorDialog(tall, "Tall")
        room = dialog.screen().availableGeometry().height()
        tall.inner.setMinimumSize(300, room + 400)
        dialog.show()
        _settle()
        assert dialog.height() <= room
        assert dialog.scroll.verticalScrollBar().maximum() > 0
        _close(dialog)


def test_the_size_the_user_gives_is_kept_through_the_options():
    """RF-38: made larger by hand, the dialog keeps that size whatever its content does."""

    with _measured():
        for name in ("joint properties", "bolt properties"):
            dialog = _open(_dialogs()[name])
            dialog.resize(dialog.size() + QSize(90, 70))
            _settle()
            given = dialog.size()
            assert not _moved(_walk(dialog)), name
            assert dialog.size() == given
            _close(dialog)
