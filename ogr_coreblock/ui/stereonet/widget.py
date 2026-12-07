# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The stereonet widget a program places in its window or in a dialog (spec 014).

It holds the canvas (:class:`~.canvas.StereonetCanvas`) and, when the program asks, the fields of the
editable planes beside it (RF-12). Its commands are named actions (RF-18) that make its context menu
and that the program puts in its own menu bar (B7). It never changes the program's model: it says
what changed with signals, and the program keeps the undo (B9).
"""

from __future__ import annotations

import weakref
from dataclasses import replace
from typing import Optional

import shiboken6

from ogr_ui.disabled_reasons import gate
from ogr_ui.i18n import on_language_changed, tr
from ogr_ui.widgets import NumberBox
from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QMenu, QVBoxLayout, QWidget

from .canvas import StereonetCanvas
from .model import StereonetData, StereonetOptions
from .scene import snap

_LIVE: "weakref.WeakSet" = weakref.WeakSet()


def _retranslate_all(_language: str) -> None:
    # OGR-GUI stops at the first listener that fails: a widget whose Qt side is gone (closed and
    # deleted while Python still holds it) is dropped here, and does not stop the others
    for widget in list(_LIVE):
        if not shiboken6.isValid(widget):
            _LIVE.discard(widget)
            continue
        widget.retranslate()


on_language_changed(_retranslate_all)  # one listener for all the widgets alive (rule 5)

#: (key, option, value) of the checkable commands; value None is a switch of a boolean option
_COMMANDS = (
    ("show_planes", "show_planes", None),
    ("show_poles", "show_poles", None),
    ("show_intersections", "show_intersections", None),
    ("show_failures", "show_failures", None),
    ("equal_angle", "method", "equal_angle"),
    ("equal_area", "method", "equal_area"),
    ("lower_hemisphere", "hemisphere", "lower"),
    ("upper_hemisphere", "hemisphere", "upper"),
    ("legend", "legend", None),
    ("grid_none", "grid", "none"),
    ("grid_polar", "grid", "polar"),
    ("grid_equatorial", "grid", "equatorial"),
    ("grid_custom", "grid", "custom"),
)
#: the groups of the menu, separated by a line, as in the reference programs
MENU_GROUPS = (
    ("show_planes", "show_poles", "show_intersections", "show_failures"),
    ("equal_angle", "equal_area"),
    ("lower_hemisphere", "upper_hemisphere"),
    ("legend", "grid_none", "grid_polar", "grid_equatorial", "grid_custom"),
    ("copy", "options"),
)


def command_text(key: str) -> str:
    """The text of a command in the active language (RF-17)."""

    texts = {
        "show_planes": tr("Show planes"),
        "show_poles": tr("Show poles"),
        "show_intersections": tr("Show intersections"),
        "show_failures": tr("Show failures"),
        "equal_angle": tr("Equal angle"),
        "equal_area": tr("Equal area"),
        "lower_hemisphere": tr("Lower hemisphere"),
        "upper_hemisphere": tr("Upper hemisphere"),
        "legend": tr("Show legend"),
        "grid_none": tr("No grid"),
        "grid_polar": tr("Polar grid"),
        "grid_equatorial": tr("Equatorial grid"),
        "grid_custom": tr("Custom grid"),
        "copy": tr("Copy to clipboard"),
        "options": tr("Stereonet options..."),
    }
    return texts[key]


class AngleBox(NumberBox):
    """A box of an angle in degrees, one decimal, step 1° (RF-12), that selects its text on entering
    and gives Escape back only when there is nothing to undo in it (B8). With ``wrap`` it is an
    azimuth: the arrows go round [0°, 360°) and 360° is written 0°."""

    def __init__(self, top: float, wrap: bool = False, parent=None) -> None:
        super().__init__(parent)
        self._wrap = wrap
        self.setDecimals(1)
        self.setRange(0.0, top)
        self.setSingleStep(1.0)
        self.setSuffix("°")
        self.setKeyboardTracking(False)  # a value is sent when it is committed, not at each key
        self.setAccelerated(True)

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        # after Qt has placed the cursor of the click; tied to the box, so a box closed before
        # the timer fires is not touched
        QTimer.singleShot(0, self, self.selectAll)

    def stepBy(self, steps: int) -> None:  # noqa: N802 (Qt API)
        if self._wrap:
            self.setValue((self.value() + steps * self.singleStep()) % 360.0)
        else:
            super().stepBy(steps)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.key() == Qt.Key_Escape:
            written = self.textFromValue(self.value()) + self.suffix()
            if self.lineEdit().text() != written:
                self.lineEdit().setText(written)  # Escape undoes the field only (B8)
                self.selectAll()
                event.accept()
                return
            event.ignore()  # nothing to undo here: the dialog around takes it
            return
        super().keyPressEvent(event)


class _Fields(QWidget):
    """The fields of the editable planes (RF-12)."""

    def __init__(self, owner: "StereonetWidget") -> None:
        super().__init__(owner)
        self._owner = owner
        self._rows: dict = {}
        self._keys: tuple = ()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)
        self._grid = QGridLayout()
        self._grid.setHorizontalSpacing(8)
        self._grid.setVerticalSpacing(4)
        outer.addLayout(self._grid)
        outer.addStretch(1)
        self._dip_header = QLabel(tr("Dip"))
        self._direction_header = QLabel(tr("Dip direction"))
        self._grid.addWidget(self._dip_header, 0, 1)
        self._grid.addWidget(self._direction_header, 0, 2)

    def retranslate(self) -> None:
        self._dip_header.setText(tr("Dip"))
        self._direction_header.setText(tr("Dip direction"))

    def boxes(self, key: str) -> tuple:
        return self._rows[key][1:]

    def keys(self) -> tuple:
        return self._keys

    def show_data(self, data: StereonetData) -> None:
        editable = tuple(p.key for p in data.planes if p.editable)
        if editable != self._keys:
            for label, dip, direction in self._rows.values():
                for w in (label, dip, direction):
                    self._grid.removeWidget(w)
                    w.setParent(None)
            self._rows = {}
            for row, key in enumerate(editable, start=1):
                label = QLabel()
                dip = AngleBox(90.0)
                direction = AngleBox(360.0, wrap=True)
                dip.valueChanged.connect(lambda _v, k=key: self._changed(k))
                direction.valueChanged.connect(lambda _v, k=key: self._changed(k))
                self._grid.addWidget(label, row, 0)
                self._grid.addWidget(dip, row, 1)
                self._grid.addWidget(direction, row, 2)
                self._rows[key] = (label, dip, direction)
            self._keys = editable
        for key in editable:
            plane = data.plane(key)
            self.set_values(key, plane.dip, plane.dip_direction)
            self._rows[key][0].setText(plane.name)

    def set_values(self, key: str, dip: float, dip_direction: float) -> None:
        """Show an orientation without sending it back (a drag, RF-12)."""

        if key not in self._rows:
            return
        _label, dip_box, direction_box = self._rows[key]
        for box, value in ((dip_box, dip), (direction_box, dip_direction % 360.0)):
            box.blockSignals(True)
            box.setValue(value)
            box.blockSignals(False)

    def _changed(self, key: str) -> None:
        _label, dip_box, direction_box = self._rows[key]
        dip, direction = snap(dip_box.value(), direction_box.value(), free=True)
        self._owner._field_edited(key, dip, direction)


class StereonetWidget(QWidget):
    """The stereonet with its commands, its options and, optionally, its fields (spec 014).

    Signals: ``options_changed(StereonetOptions)`` (RF-9), ``plane_moving(key, dip, dip_direction)``
    during a drag, ``plane_edited(key, dip, dip_direction)`` when a drag ends or a field changes
    (RF-11, RF-12), ``item_clicked(key)`` (RF-14), ``status_text(text)`` for the program's status bar
    (RF-10)."""

    options_changed = Signal(object)
    plane_moving = Signal(str, float, float)
    plane_edited = Signal(str, float, float)
    item_clicked = Signal(str)
    status_text = Signal(str)

    def __init__(self, parent=None, data: Optional[StereonetData] = None,
                 options: Optional[StereonetOptions] = None) -> None:
        super().__init__(parent)
        self.canvas = StereonetCanvas(self)
        self.fields = _Fields(self)
        self.fields.hide()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.fields, 0)
        self._dialog = None
        self._actions = self._build_actions()
        self.canvas.setContextMenuPolicy(Qt.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(self._context_menu)
        self.canvas.plane_moving.connect(self._moving)
        self.canvas.plane_edited.connect(self._edited)
        self.canvas.item_clicked.connect(self.item_clicked)
        self.canvas.status_text.connect(self.status_text)
        if options is not None:
            self.canvas.set_options(options)
        self.set_data(data if data is not None else StereonetData())
        self._sync_actions()
        _LIVE.add(self)

    # ------------------------------------------------------------ data and options

    def data(self) -> StereonetData:
        return self.canvas.data()

    def set_data(self, data: StereonetData) -> None:
        self.canvas.set_data(data)
        self.fields.show_data(data)
        self._gate_failures()

    def options(self) -> StereonetOptions:
        return self.canvas.options()

    def set_options(self, options: StereonetOptions) -> None:
        """Change the options; if they change, redraw and emit ``options_changed`` (RF-9)."""

        if options == self.canvas.options():
            return
        self.canvas.set_options(options)
        self._sync_actions()
        self.options_changed.emit(options)

    def set_fields_visible(self, visible: bool) -> None:
        """Show the fields of the editable planes beside the net (RF-12)."""

        self.fields.setVisible(bool(visible))

    def fields_visible(self) -> bool:
        return not self.fields.isHidden()

    # ------------------------------------------------------------ commands (RF-7, RF-18, RF-19)

    def _build_actions(self) -> dict:
        actions = {}
        groups = {}
        for key, option, value in _COMMANDS:
            action = QAction(command_text(key), self)
            action.setCheckable(True)
            if value is not None:
                group = groups.setdefault(option, QActionGroup(self))
                group.setExclusive(True)
                group.addAction(action)
            action.triggered.connect(lambda checked, o=option, v=value: self._command(o, v, checked))
            actions[key] = action
        actions["copy"] = QAction(command_text("copy"), self)
        actions["copy"].triggered.connect(self.copy_to_clipboard)
        actions["options"] = QAction(command_text("options"), self)
        actions["options"].triggered.connect(self.open_options)
        return actions

    def actions(self) -> dict:  # noqa: D401 (Qt has actions() too; this is ours, by key)
        """The commands by key (RF-18), for the program's menus; the same as the context menu."""

        return dict(self._actions)

    def fill_menu(self, menu: QMenu) -> QMenu:
        """Put the commands in ``menu`` (the program's «Stereonet» menu, or the context menu)."""

        for k, group in enumerate(MENU_GROUPS):
            if k:
                menu.addSeparator()
            for key in group:
                menu.addAction(self._actions[key])
        return menu

    def context_menu(self) -> QMenu:
        return self.fill_menu(QMenu(self))

    def _context_menu(self, pos) -> None:
        menu = self.context_menu()
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(self.canvas.mapToGlobal(pos))  # popup, not exec: nothing waits (AGENTS.md)

    def _command(self, option: str, value, checked: bool) -> None:
        self.set_options(replace(self.options(), **{option: checked if value is None else value}))

    def _sync_actions(self) -> None:
        options = self.canvas.options()
        for key, option, value in _COMMANDS:
            action = self._actions[key]
            action.blockSignals(True)
            action.setChecked(getattr(options, option) if value is None else getattr(options, option) == value)
            action.blockSignals(False)

    def _gate_failures(self) -> None:
        gate(self._actions["show_failures"], self.data().failures_computed,
             tr("No failures to show: compute the analysis first"))

    def retranslate(self) -> None:
        """Say the commands and the fields in the language just chosen (RF-17)."""

        for key, action in self._actions.items():
            action.setText(command_text(key))
        self._gate_failures()
        self.fields.retranslate()
        if self._dialog is not None:
            self._dialog.retranslate()
        self.canvas.update()

    # ------------------------------------------------------------ edits

    def _moving(self, key: str, dip: float, dip_direction: float) -> None:
        self.fields.set_values(key, dip, dip_direction)
        self.plane_moving.emit(key, dip, dip_direction)

    def _edited(self, key: str, dip: float, dip_direction: float) -> None:
        self.fields.set_values(key, dip, dip_direction)
        self.plane_edited.emit(key, dip, dip_direction)

    def _field_edited(self, key: str, dip: float, dip_direction: float) -> None:
        plane = self.data().plane(key)
        if (plane.dip, plane.dip_direction) == (dip, dip_direction):
            return
        self.canvas.edit_plane(key, dip, dip_direction)
        self.fields.set_values(key, dip, dip_direction)
        self.plane_edited.emit(key, dip, dip_direction)

    # ------------------------------------------------------------ options dialog and output

    def open_options(self):
        """Open the options dialog, not modal (RF-7); returns it."""

        from .options_dialog import StereonetOptionsDialog

        if self._dialog is None:
            self._dialog = StereonetOptionsDialog(self)
        self._dialog.load(self.options())
        self._dialog.show()
        self._dialog.raise_()
        return self._dialog

    def copy_to_clipboard(self):
        return self.canvas.copy_to_clipboard()

    def render_image(self, width: int, height: int, dpi: float = 96.0):
        return self.canvas.render_image(width, height, dpi)

    def save_image(self, path, width: int, height: int, dpi: float = 96.0) -> None:
        self.canvas.save_image(path, width, height, dpi)

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.type() == QEvent.LanguageChange:
            self.retranslate()
        super().changeEvent(event)
