# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, change of 2026-12-14: the runner deletes each window with what it owns (RF-15, RF-52).

OGR SupraBlock saw a process die now and then when the cleanup between tests deleted the menu of a
toolbar that does not fit before its window. The crash did not reproduce here, so these tests check
what the cleanup deletes and that the window takes its menus with it, not the crash itself.

Reference: Qt's documentation of ``QObject``, «Object Trees & Ownership»: an object deletes its
children when it is deleted.
"""

from __future__ import annotations

from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QMainWindow, QToolBar, QVBoxLayout,
                               QWidget)

from ogr_coreblock.testing import _suite


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _leave_windows(destroyed: set[str]) -> dict[str, list]:
    """What a test may leave open: the case of the notice and its neighbours. Each object says its
    name in ``destroyed`` when Qt deletes it."""

    app = _app()

    def watch(name, obj):
        obj.destroyed.connect(lambda *_: destroyed.add(name))

    # a toolbar that does not fit, inside a page (in a toolbar area of a main window it widens
    # instead), so that Qt creates the menu of what does not fit
    charts = QMainWindow()
    charts.resize(200, 200)
    page = QWidget()
    toolbar = QToolBar()
    QVBoxLayout(page).addWidget(toolbar)
    for i in range(8):
        toolbar.addAction(f"Action number {i}")
    charts.setCentralWidget(page)
    charts.show()

    # a menu bar and a combo box opened once
    main = QMainWindow()
    main.menuBar().addMenu("File").addAction("Open")
    combo = QComboBox()
    combo.addItems(["a", "b", "c"])
    main.setCentralWidget(combo)
    main.show()
    app.processEvents()
    combo.showPopup()
    app.processEvents()
    combo.hidePopup()

    dialog = QDialog(main)  # a dialog with a window as its parent
    dialog.show()
    hidden = QWidget()  # a window without a parent, hidden by the test
    hidden.show()
    hidden.hide()
    app.processEvents()

    roots = [charts, main, hidden]
    owned = [w for w in QApplication.topLevelWidgets() if w.parent() is not None]
    for name, obj in (("charts", charts), ("main", main), ("hidden", hidden), ("dialog", dialog)):
        watch(name, obj)
    for i, obj in enumerate(owned):
        watch(f"owned {i} {type(obj).__name__}", obj)
    return {"roots": roots, "owned": owned}


def test_the_case_of_the_notice_exists_qt_lists_menus_owned_by_a_window():
    # without this, the other tests would prove nothing: Qt gives the menus as top-level widgets
    destroyed: set[str] = set()
    left = _leave_windows(destroyed)
    menus = [type(w).__name__ for w in left["owned"]]
    assert "QMenu" in menus, menus
    overflow = [w for w in left["owned"] if w.parent().objectName() == "qt_toolbar_ext_button"]
    assert overflow, menus  # the menu of the toolbar that does not fit
    _suite.cleanup_windows()


def test_only_the_windows_without_a_parent_are_deleted_by_the_cleanup():
    # RF-15, RF-52
    destroyed: set[str] = set()
    left = _leave_windows(destroyed)
    to_delete = _suite._windows_to_delete()
    assert all(w.parent() is None for w in to_delete), [type(w).__name__ for w in to_delete]
    assert set(map(id, to_delete)) == set(map(id, left["roots"])), [type(w).__name__ for w in to_delete]
    owned = set(map(id, left["owned"]))
    assert not owned & set(map(id, to_delete))
    _suite.cleanup_windows()


def test_after_the_cleanup_no_window_is_left_and_each_menu_went_with_its_window():
    # RF-15, RF-52
    destroyed: set[str] = set()
    left = _leave_windows(destroyed)
    expected = {"charts", "main", "hidden", "dialog"} | {
        f"owned {i} {type(w).__name__}" for i, w in enumerate(left["owned"])}
    _suite.cleanup_windows()
    assert QApplication.topLevelWidgets() == [], QApplication.topLevelWidgets()
    assert destroyed == expected, sorted(expected - destroyed)
