# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014: the stereonet widget with its commands, its fields and its options dialog, off screen.

RF-7 and RF-9 (each command changes its option and says so), RF-18 (the commands in the program's
menu bar, B7), RF-19 («Show failures» grey with its reason, B6), RF-12 (the fields, B8), RF-7 and
RF-8 (the options dialog, not modal).
"""

from __future__ import annotations

from ogr_ui.testing import menus
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFocusEvent, QKeyEvent
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QMainWindow, QMenu, QVBoxLayout


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _data(failures_computed=True):
    from ogr_coreblock.ui.stereonet import StereonetData, StereoPlane

    return StereonetData(planes=(StereoPlane("j1", "J1", 45.0, 125.0, "#2ca02c", editable=True),
                                 StereoPlane("j2", "J2", 70.0, 225.0, "#1f77b4"),
                                 StereoPlane("j3", "J3", 30.0, 185.0, "#9467bd", editable=True)),
                         failures_computed=failures_computed)


def _widget(data=None, parent=None):
    from ogr_coreblock.ui.stereonet import StereonetWidget

    _app()
    widget = StereonetWidget(parent, data=_data() if data is None else data)
    widget.resize(1200, 700)
    return widget


# ------------------------------------------------------------ T9: commands


def test_each_command_changes_its_option_redraws_and_says_so():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    widget = _widget()
    sent = []
    widget.options_changed.connect(sent.append)
    actions = widget.actions()
    expected = {
        "show_planes": dict(show_planes=False), "show_poles": dict(show_poles=False),
        "show_intersections": dict(show_intersections=False), "show_failures": dict(show_failures=False),
        "legend": dict(legend=False), "equal_area": dict(method="equal_area"),
        "upper_hemisphere": dict(hemisphere="upper"), "grid_polar": dict(grid="polar"),
        "grid_equatorial": dict(grid="equatorial"), "grid_custom": dict(grid="custom"),
    }
    for key, change in expected.items():
        widget.set_options(StereonetOptions())
        sent.clear()
        actions[key].trigger()
        assert widget.options() == StereonetOptions(**change), (key, widget.options())
        assert sent == [widget.options()] and widget.canvas.options() == widget.options()
    widget.set_options(StereonetOptions(method="equal_area", hemisphere="upper", grid="polar"))
    for key, back in (("equal_angle", "method"), ("lower_hemisphere", "hemisphere"), ("grid_none", "grid")):
        actions[key].trigger()
        assert getattr(widget.options(), back) == getattr(StereonetOptions(), back)
    sent.clear()
    widget.set_options(widget.options())
    assert sent == []  # nothing changed, nothing said


def test_the_checks_of_the_commands_follow_the_options():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    widget = _widget()
    actions = widget.actions()
    assert actions["equal_angle"].isChecked() and actions["lower_hemisphere"].isChecked()
    assert actions["grid_none"].isChecked() and actions["legend"].isChecked()  # RF-8
    widget.set_options(StereonetOptions(method="equal_area", grid="custom", legend=False))
    assert actions["equal_area"].isChecked() and not actions["equal_angle"].isChecked()
    assert actions["grid_custom"].isChecked() and not actions["legend"].isChecked()


def test_every_command_can_be_put_in_the_menu_bar_of_the_program():
    _app()
    window = QMainWindow()
    widget = _widget(parent=window)
    window.setCentralWidget(widget)
    widget.fill_menu(window.menuBar().addMenu("Stereonet"))
    assert not menus.unreachable(window, widget.actions())
    assert not menus.silent_disabled(window, widget.actions())
    widget.set_data(_data(failures_computed=False))
    show_failures = widget.actions()["show_failures"]
    assert not show_failures.isEnabled()
    assert show_failures.statusTip() == "No failures to show: compute the analysis first"
    assert not menus.silent_disabled(window, widget.actions())
    widget.set_data(_data())
    assert show_failures.isEnabled() and show_failures.statusTip() == ""
    window.close()


def test_the_context_menu_has_the_same_commands_and_does_not_wait():
    widget = _widget()
    menu = widget.context_menu()
    entries = [a for a in menu.actions() if not a.isSeparator()]
    assert set(entries) == set(widget.actions().values())
    assert isinstance(menu, QMenu)
    widget.show()
    widget._context_menu(widget.canvas.rect().center())  # popup: returns at once
    popups = [w for w in QApplication.topLevelWidgets() if isinstance(w, QMenu) and w.isVisible()]
    assert popups
    for popup in popups:
        popup.close()


def test_copy_puts_the_net_on_the_clipboard():
    app = _app()
    clipboard = app.clipboard()
    previous = clipboard.image()
    try:
        widget = _widget()
        widget.actions()["copy"].trigger()
        image = clipboard.image()
        assert not image.isNull() and image.width() >= 200 and image.height() >= 200
    finally:  # rule 5: the clipboard as it was
        if previous.isNull():
            clipboard.clear()
        else:
            clipboard.setImage(previous)


# ------------------------------------------------------------ T10: fields (RF-12)


def test_the_fields_show_the_editable_planes_and_move_them():
    widget = _widget()
    widget.set_fields_visible(True)
    assert widget.fields_visible() and widget.fields.keys() == ("j1", "j3")
    edited = []
    widget.plane_edited.connect(lambda k, d, a: edited.append((k, d, a)))
    dip, direction = widget.fields.boxes("j3")
    assert (dip.value(), direction.value()) == (30.0, 185.0)
    assert direction.suffix() == "°" and dip.maximum() == 90.0
    dip.setValue(41.5)
    assert widget.data().plane("j3").dip == 41.5 and edited == [("j3", 41.5, 185.0)]
    direction.stepBy(200)  # round the circle: 385 is 25
    assert widget.data().plane("j3").dip_direction == 25.0 and edited[-1] == ("j3", 41.5, 25.0)
    widget.set_fields_visible(False)
    assert not widget.fields_visible()


def test_a_drag_updates_the_fields_without_sending_twice():
    widget = _widget()
    widget.set_fields_visible(True)
    edited, moving = [], []
    widget.plane_edited.connect(lambda k, d, a: edited.append((k, d, a)))
    widget.plane_moving.connect(lambda k, d, a: moving.append((k, d, a)))
    widget.canvas.plane_moving.emit("j1", 50.0, 130.0)  # as the canvas does at each step
    widget.canvas.edit_plane("j1", 50.0, 130.0)
    dip, direction = widget.fields.boxes("j1")
    assert (dip.value(), direction.value()) == (50.0, 130.0)
    assert moving == [("j1", 50.0, 130.0)] and edited == []
    widget.canvas.plane_edited.emit("j1", 50.0, 130.0)
    assert edited == [("j1", 50.0, 130.0)]


def test_a_field_selects_its_text_on_entering_and_escape_undoes_only_the_field():
    _app()
    dialog = QDialog()
    QVBoxLayout(dialog)
    widget = _widget(parent=dialog)
    dialog.layout().addWidget(widget)
    widget.set_fields_visible(True)
    dialog.show()
    dip, _direction = widget.fields.boxes("j1")
    # off screen no window is active, so the focus is given as Qt gives it on a click
    QApplication.sendEvent(dip, QFocusEvent(QEvent.FocusIn, Qt.MouseFocusReason))
    QApplication.processEvents()
    # B8: the whole number is selected (the unit stays), so a «5» typed over «45» gives 5
    assert dip.lineEdit().selectedText() == "45.0" and dip.lineEdit().text() == "45.0°"
    dip.lineEdit().setText("12°")
    QApplication.sendEvent(dip, QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
    assert dip.lineEdit().text() == "45.0°" and dialog.isVisible()
    assert widget.data().plane("j1").dip == 45.0
    QApplication.sendEvent(dip, QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
    assert not dialog.isVisible()  # nothing left to undo: Escape closes the dialog


# ------------------------------------------------------------ T11: the options dialog


def test_the_options_dialog_is_not_modal_and_applies_its_options():
    from ogr_coreblock.ui.stereonet import StereonetOptions, StereonetOptionsDialog

    widget = _widget()
    widget.show()
    dialog = widget.open_options()
    assert isinstance(dialog, StereonetOptionsDialog)
    assert dialog.isVisible() and not dialog.isModal()
    assert dialog.options() == widget.options()
    dialog.radios["equal_area"].setChecked(True)
    dialog.checks["show_poles"].setChecked(False)
    dialog.radios["grid_custom"].setChecked(True)
    dialog.trend.setValue(45.0)
    dialog.plunge.setValue(30.0)
    dialog.buttons.button(QDialogButtonBox.Apply).click()
    assert widget.options() == StereonetOptions(method="equal_area", show_poles=False, grid="custom",
                                                grid_trend=45.0, grid_plunge=30.0)
    assert dialog.isVisible()
    dialog.radios["upper_hemisphere"].setChecked(True)
    dialog.buttons.button(QDialogButtonBox.Cancel).click()
    assert not dialog.isVisible() and widget.options().hemisphere == "lower"
    dialog = widget.open_options()
    dialog.radios["upper_hemisphere"].setChecked(True)
    dialog.buttons.button(QDialogButtonBox.Ok).click()
    assert not dialog.isVisible() and widget.options().hemisphere == "upper"


def test_restore_defaults_and_the_axis_only_for_the_custom_grid():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    widget = _widget(_data(failures_computed=False))
    widget.set_options(StereonetOptions(method="equal_area", grid="polar", legend=False))
    dialog = widget.open_options()
    assert not dialog.trend.isEnabled() and dialog.trend.toolTip() == "Only for the custom grid"
    assert not dialog.checks["show_failures"].isEnabled()
    assert dialog.checks["show_failures"].toolTip() == "No failures to show: compute the analysis first"
    dialog.radios["grid_custom"].setChecked(True)
    assert dialog.trend.isEnabled() and dialog.plunge.isEnabled() and dialog.trend.toolTip() == ""
    dialog.buttons.button(QDialogButtonBox.RestoreDefaults).click()
    assert dialog.options() == StereonetOptions()  # RF-8, all of them
    assert widget.options().method == "equal_area"  # not applied yet
    dialog.close()
