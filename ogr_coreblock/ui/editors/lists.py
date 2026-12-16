# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The list of properties of an editor, with its name and colour (spec 016, RF-10, RF-13, RF-22).

The joint and the bolt editors are this list and the fields of the chosen property. The list adds,
deletes, copies the values of one property to another, moves them up and down and shows only those in
use; each command is an action that says why it is grey (RF-22, B6). A property in use, or the last
one, is not deleted (casos límite). The editor edits copies: :meth:`PropertyEditor.values` gives them.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from ogr_ui.columns import fit_list
from ogr_ui.disabled_reasons import gate
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QCursor
from PySide6.QtWidgets import (
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..colours import BLOCK_PALETTE
from .fields import ColourButton, live, swatch
from .model import Units

#: the commands of the list, in the order of its bar and its menu
LIST_COMMANDS = ("add", "delete", "copy_values", "move_up", "move_down", "show_used")


class PropertyEditor(QWidget):
    """The list of properties and the name and colour of the chosen one; a subclass adds its fields in
    :attr:`detail` and says how a property is made, shown, read and checked."""

    changed = Signal()

    def __init__(self, items: Sequence, parent=None, *, units: Units | None = None) -> None:
        super().__init__(parent)
        self.units = units or Units()
        self._items = list(items)
        self._used: set[str] | None = None
        self._loading = False
        self.list = QListWidget()
        self.list.setMinimumWidth(160)
        # as wide as its longest name, each whole in its tooltip (RF-33)
        fit_list(self.list)
        self.list.setMaximumWidth(260)
        self.name = QLineEdit()
        self.colour = ColourButton()
        self.name_reason = QLabel()
        self.name_reason.setWordWrap(True)
        self._name_label = QLabel()
        self.detail = QWidget()

        self._actions: dict[str, QAction] = {}
        for key in LIST_COMMANDS:
            action = QAction(self)
            self._actions[key] = action
        self._actions["show_used"].setCheckable(True)
        self._actions["add"].triggered.connect(lambda: self.add())
        self._actions["delete"].triggered.connect(lambda: self.delete())
        self._actions["move_up"].triggered.connect(lambda: self.move(-1))
        self._actions["move_down"].triggered.connect(lambda: self.move(1))
        self._actions["show_used"].toggled.connect(lambda _on: self._filter())
        # a menu of the other properties, popped up (not run: it does not wait) by the command, so that the
        # command itself can be an entry of the program's menu (RF-22)
        self._copy_menu = QMenu(self)
        self._copy_menu.aboutToShow.connect(self._fill_copy_menu)
        self._actions["copy_values"].triggered.connect(self._pop_copy_menu)

        # two rows of three, so that the column of the list stays narrow
        bar = QGridLayout()
        bar.setSpacing(2)
        for index, key in enumerate(LIST_COMMANDS):
            button = QToolButton()
            button.setDefaultAction(self._actions[key])
            button.setToolButtonStyle(Qt.ToolButtonTextOnly)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            if key == "copy_values":
                self._copy_button = button
            bar.addWidget(button, index // 3, index % 3)
        left = QVBoxLayout()
        left.addWidget(self.list, 1)
        left.addLayout(bar)
        head = QFormLayout()
        name_row = QHBoxLayout()
        name_row.addWidget(self.name, 1)
        name_row.addWidget(self.colour)
        head.addRow(self._name_label, name_row)
        head.addRow("", self.name_reason)
        right = QVBoxLayout()
        right.addLayout(head)
        right.addWidget(self.detail, 1)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(left, 0)
        layout.addLayout(right, 1)

        self.list.currentRowChanged.connect(self._current_changed)
        self.name.textChanged.connect(self._edited)
        self.colour.colour_changed.connect(self._edited)

    def _start(self) -> None:
        """Fill the list and show the first property; the subclass calls it once its fields exist."""

        self._fill_list()
        self.list.setCurrentRow(0 if self._items else -1)
        live(self)
        self.retranslate()

    # ---- what a subclass says
    def new_item(self, key: str, name: str, colour: str):
        raise NotImplementedError

    def new_name(self, number: int) -> str:
        raise NotImplementedError

    def load(self, item) -> None:
        """Show ``item`` in the fields of :attr:`detail`."""

        raise NotImplementedError

    def store(self, item):
        """``item`` with what the fields of :attr:`detail` show."""

        raise NotImplementedError

    def copied(self, source, target):
        """``target`` with the values of ``source`` (all but its key, name and colour)."""

        raise NotImplementedError

    def detail_reason(self, item, current: bool) -> str:
        """Why ``item`` is not valid, or an empty string (``current``: it is the one shown)."""

        return ""

    def kind_reason_texts(self) -> dict[str, str]:
        """The reasons of the commands that name the kind of property."""

        return {"last": tr("A property is always needed")}

    def updated(self) -> None:
        """Called after every edit of the property shown (a chart to redraw)."""

    # ---- texts (RF-23)
    def retranslate(self) -> None:
        texts = {"add": tr("Add"), "delete": tr("Delete"), "copy_values": tr("Copy values to"),
                 "move_up": tr("Move up"), "move_down": tr("Move down"), "show_used": tr("Show only used")}
        for key, action in self._actions.items():
            action.setText(texts[key])
        self._name_label.setText(tr("Name:"))
        self._check_name()
        self._gate()

    # ---- values
    def values(self) -> tuple:
        return tuple(self._items)

    def items(self) -> tuple:
        return tuple(self._items)

    def current_index(self) -> int:
        item = self.list.currentItem()
        return -1 if item is None else int(item.data(Qt.UserRole))

    def current(self):
        index = self.current_index()
        return self._items[index] if index >= 0 else None

    def set_units(self, units: Units) -> None:
        self.units = units

    def set_used(self, keys: Iterable[str]) -> None:
        """The keys of the properties in use: they are not deleted, and «Show only used» shows them."""

        self._used = set(keys)
        self._filter()
        self._gate()

    def invalid_reason(self) -> str:
        reason = self._name_problem()
        if reason:
            return reason
        current = self.current_index()
        for index, item in enumerate(self._items):
            reason = self.detail_reason(item, index == current)
            if reason:
                return f"{item.name}: {reason}"
        return ""

    # ---- the list
    def _fill_list(self) -> None:
        current = self.current_index()
        blocked = self.list.blockSignals(True)
        self.list.clear()
        for index, item in enumerate(self._items):
            row = QListWidgetItem(swatch(item.colour), item.name)
            row.setData(Qt.UserRole, index)
            self.list.addItem(row)
        if 0 <= current < len(self._items):
            self.list.setCurrentRow(current)
        self.list.blockSignals(blocked)
        self._filter()

    def _filter(self) -> None:
        only = self._actions["show_used"].isChecked() and self._used is not None
        for row in range(self.list.count()):
            item = self.list.item(row)
            item.setHidden(only and self._items[row].key not in self._used)
        current = self.list.currentItem()
        if current is None or current.isHidden():
            visible = [r for r in range(self.list.count()) if not self.list.item(r).isHidden()]
            if visible:
                self.list.setCurrentRow(visible[0])
        self._gate()

    def _current_changed(self, row: int) -> None:
        item = self.current()
        if item is None:
            return
        self._loading = True
        self.name.setText(item.name)
        self.colour.set_colour(item.colour)
        self.load(item)
        self._loading = False
        self._check_name()
        self._gate()
        self.updated()
        self.changed.emit()

    def _edited(self, *_args) -> None:
        """A field of the property shown changed: keep it (the fields are the property)."""

        if self._loading:
            return
        index = self.current_index()
        if index < 0:
            return
        item = self.store(self._items[index]).replace(name=self.name.text(), colour=self.colour.colour())
        self._items[index] = item
        row = self.list.item(index)
        row.setText(item.name)
        row.setIcon(swatch(item.colour))
        self._check_name()
        self._gate()
        self.updated()
        self.changed.emit()

    def _name_problem(self) -> str:
        for index, item in enumerate(self._items):
            if not item.name.strip():
                return tr("Give the property a name")
            if any(other.name.strip() == item.name.strip() for other in self._items[:index]):
                return tr("Another property is called «%s»") % item.name.strip()
        return ""

    def _check_name(self) -> None:
        index = self.current_index()
        reason = ""
        if index >= 0:
            mine = self._items[index].name.strip()
            if not mine:
                reason = tr("Give the property a name")
            elif any(other.name.strip() == mine for i, other in enumerate(self._items) if i != index):
                reason = tr("Another property is called «%s»") % mine
        self.name_reason.setText(reason)
        self.name_reason.setStyleSheet(f"color: {theme_color('error')};")
        self.name_reason.setVisible(bool(reason))

    # ---- commands (RF-10, RF-22)
    def actions(self) -> dict[str, QAction]:
        return dict(self._actions)

    def fill_menu(self, menu) -> None:
        for key in ("add", "delete", "copy_values"):
            menu.addAction(self._actions[key])
        menu.addSeparator()
        for key in ("move_up", "move_down", "show_used"):
            menu.addAction(self._actions[key])

    def _gate(self) -> None:
        index = self.current_index()
        count = len(self._items)
        texts = self.kind_reason_texts()
        used = self._used is not None and index >= 0 and self._items[index].key in self._used
        if count <= 1:
            gate(self._actions["delete"], False, texts["last"])
        else:
            gate(self._actions["delete"], not used, texts.get("used", ""))
        gate(self._actions["copy_values"], count > 1, tr("There is no other property"))
        gate(self._actions["move_up"], index > 0, tr("It is already the first"))
        gate(self._actions["move_down"], 0 <= index < count - 1, tr("It is already the last"))
        gate(self._actions["show_used"], self._used is not None, tr("The program has not said which are used"))
        gate(self._actions["add"], True, "")

    def add(self):
        """A new property with the defaults (B1), a free key, name and colour; it is chosen."""

        keys = {item.key for item in self._items}
        number = 1
        while "new-%d" % number in keys:
            number += 1
        names = {item.name for item in self._items}
        count = len(self._items) + 1
        while self.new_name(count) in names:
            count += 1
        taken = {item.colour.lower() for item in self._items}
        colour = next((c for c in BLOCK_PALETTE if c not in taken), BLOCK_PALETTE[len(self._items) % len(BLOCK_PALETTE)])
        item = self.new_item("new-%d" % number, self.new_name(count), colour)
        self._items.append(item)
        self._fill_list()
        self.list.setCurrentRow(len(self._items) - 1)
        self.changed.emit()
        return item

    def delete(self) -> None:
        index = self.current_index()
        if index < 0 or not self._actions["delete"].isEnabled():
            return
        del self._items[index]
        self._fill_list()
        self.list.setCurrentRow(min(index, len(self._items) - 1))
        self._current_changed(self.list.currentRow())
        self.changed.emit()

    def move(self, step: int) -> None:
        index = self.current_index()
        target = index + step
        if index < 0 or not 0 <= target < len(self._items):
            return
        self._items[index], self._items[target] = self._items[target], self._items[index]
        self._fill_list()
        self.list.setCurrentRow(target)
        self.changed.emit()

    def _pop_copy_menu(self) -> QMenu:
        button = self._copy_button
        where = button.mapToGlobal(button.rect().bottomLeft()) if button.isVisible() else QCursor.pos()
        self._copy_menu.popup(where)
        return self._copy_menu

    def _fill_copy_menu(self) -> None:
        self._copy_menu.clear()
        current = self.current()
        for item in self._items:
            if current is not None and item.key == current.key:
                continue
            action = self._copy_menu.addAction(swatch(item.colour), item.name)
            action.triggered.connect(lambda _checked=False, k=item.key: self.copy_values_to(k))

    def copy_values_to(self, key: str) -> None:
        """Copy the values of the property shown to the property ``key`` (RF-10)."""

        source = self.current()
        for index, item in enumerate(self._items):
            if item.key == key and source is not None and item.key != source.key:
                self._items[index] = self.copied(source, item)
        self.changed.emit()
