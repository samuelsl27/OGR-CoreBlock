# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The table of joint orientations (spec 016, RF-5–RF-9, RF-22).

Dip, dip direction and joint property of each orientation of a set, the columns a program adds and,
in a probabilistic analysis, the distributions of dip and dip direction or the Fisher dispersion.
Copy and paste as a spreadsheet takes them (RF-6, RF-7), the drop-down of a property opens with one
click (RF-8), and every command is an action with its shortcut and, when grey, its reason (RF-22).
The table edits its own copy of the rows: :meth:`JointOrientationTable.rows` gives them back (RF-4).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
from ogr_ui.columns import fit_columns, fitter_of, widget_need
from ogr_ui.disabled_reasons import gate
from ogr_ui.i18n import tr
from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemDelegate,
    QAbstractItemView,
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.statistics import Distribution
from ogr_coreblock.units import Quantity

from .fields import EditorDialog, ValueBox, live, note_label, swatch
from .model import (
    DistributionValue,
    ExtraColumn,
    JointRow,
    PasteColumn,
    PasteResult,
    Units,
    format_cell,
    parse_rows,
)
from .reasons import paste_text

#: the statistics a probabilistic table shows (RF-9)
STATISTICS = ("none", "dip_dip_direction", "fisher")
#: what the Fisher dispersion of a row is (RF-9): a standard deviation in degrees or a Fisher K
FISHER_OPTIONS = ("std", "k")


class OrientationValues(NamedTuple):
    """What the table gives (RF-4): its ``rows``, and the ``statistics`` and the ``fisher_option`` of a
    probabilistic analysis (RF-9)."""

    rows: tuple[JointRow, ...]
    statistics: str
    fisher_option: str


class _Column(NamedTuple):
    key: str
    #: dip, azimuth, property, number, choice, distribution, dispersion
    kind: str
    extra: ExtraColumn | None = None


def distribution_summary(value: DistributionValue) -> str:
    """A distribution in a cell: «None», or its kind and deviation («Normal, σ = 5»)."""

    from .distribution import distribution_name

    if value.kind == Distribution.NONE:
        return distribution_name(Distribution.NONE)
    text = distribution_name(value.kind)
    from ogr_coreblock.statistics import DISTRIBUTIONS

    if DISTRIBUTIONS[value.kind].uses_std:
        text += ", σ = " + format_cell(value.std, 4)
    return text


class _RowsModel(QAbstractTableModel):
    """The rows of the table and the columns they are shown in."""

    def __init__(self, table) -> None:
        super().__init__(table)
        self._table = table
        self.rows: list[JointRow] = []
        self.columns: list[_Column] = []
        #: the number of the first row (RF-29) and the colour of each row (RF-27), as the program gives them
        self.first_number = 1
        self.row_colours: tuple[str | None, ...] = ()

    # ---- shape
    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802 (Qt API)
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()) -> int:  # noqa: N802 (Qt API)
        return 0 if parent.isValid() else len(self.columns)

    def flags(self, index):
        flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if self.columns[index.column()].kind != "distribution":
            flags |= Qt.ItemIsEditable
        return flags

    def column(self, index: int) -> _Column:
        return self.columns[index]

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # noqa: N802 (Qt API)
        if orientation == Qt.Vertical and role == Qt.DecorationRole:
            # RF-27: a square of the colour of the row beside its number, which stays (B4)
            colour = self.row_colours[section] if section < len(self.row_colours) else None
            return swatch(colour) if colour else None
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Vertical:
            return str(section + self.first_number)
        return self._table.header(self.columns[section])

    # ---- values
    def value(self, row: JointRow, column: _Column):
        """The value of a cell in the units shown (an angle in degrees, a number in the user's unit)."""

        if column.kind == "dip":
            return row.dip
        if column.kind == "azimuth":
            return row.dip_direction
        if column.kind == "property":
            return row.property
        if column.kind == "dispersion":
            return row.dispersion
        if column.kind == "distribution":
            return row.dip_stats if column.key == "dip_stats" else row.dip_direction_stats
        value = row.extra.get(column.key, column.extra.default)
        if column.kind == "number":
            return self._table.units.shown(float(value), column.extra.quantity)
        return value

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row, column = self.rows[index.row()], self.columns[index.column()]
        value = self.value(row, column)
        if role == Qt.EditRole:
            return value
        if role == Qt.DisplayRole:
            if column.kind == "property":
                found = self._table.property_info(value)
                return found[0] if found else ""
            if column.kind == "choice":
                return dict((v, tr(t)) for v, t in column.extra.choices).get(value, str(value))
            if column.kind == "distribution":
                return distribution_summary(value)
            if column.kind == "dispersion":
                return "—" if math.isnan(value) else format_cell(value, 8)
            return format_cell(value, 8)
        if role == Qt.DecorationRole and column.kind == "property":
            found = self._table.property_info(value)
            return swatch(found[1]) if found else None
        if role == Qt.ToolTipRole and column.kind == "property" and not self._table.property_info(value):
            return tr("Choose a joint property")
        return None

    def setData(self, index, value, role=Qt.EditRole) -> bool:  # noqa: N802 (Qt API)
        if role != Qt.EditRole or not index.isValid():
            return False
        row = self._table.updated(self.rows[index.row()], self.columns[index.column()], value)
        if row is None:
            return False
        self.rows[index.row()] = row
        self.dataChanged.emit(index, index)
        self._table.changed.emit()
        return True


class _Delegate(QStyledItemDelegate):
    """The editors of the cells: a number box with its unit and range, or a drop-down that opens at
    once with a click or a key, and closed when reached with Tab (RF-8). The cell being edited paints
    only its background under its editor (spec 016, change of 2026-12-16)."""

    def __init__(self, table) -> None:
        super().__init__(table)
        self._table = table
        self._tabbed = False
        self._editing: QPersistentModelIndex | None = None
        # Tab closes the editor with «edit the next (previous) item» and the view opens the next one at once:
        # connected here, before the view connects its own, the note is taken before that editor is born
        self.closeEditor.connect(self._closing)

    def _closing(self, _editor, hint) -> None:
        if hint in (QAbstractItemDelegate.EditNextItem, QAbstractItemDelegate.EditPreviousItem):
            self._tabbed = True
            # forgotten in this same turn of the loop, also when the cell reached has no editor
            QTimer.singleShot(0, self._forget_tab)

    def _forget_tab(self) -> None:
        self._tabbed = False

    def createEditor(self, parent, option, index):  # noqa: N802 (Qt API)
        tabbed, self._tabbed = self._tabbed, False
        editor = self._editor(parent, self._table.model.column(index.column()), tabbed)
        if editor is not None:
            self._editing = QPersistentModelIndex(index)
        return editor

    def destroyEditor(self, editor, index) -> None:  # noqa: N802 (Qt API)
        self._editing = None
        super().destroyEditor(editor, index)

    def paint(self, painter, option, index) -> None:
        editing = self._editing
        if editing is None or not editing.isValid() or (editing.row(), editing.column()) != (index.row(),
                                                                                              index.column()):
            super().paint(painter, option, index)
            return
        # the cell under its editor: only its background, or its name and colour are seen twice
        option = QStyleOptionViewItem(option)
        self.initStyleOption(option, index)
        option.text = ""
        option.icon = QIcon()
        widget = option.widget
        style = widget.style() if widget is not None else QApplication.style()
        style.drawPrimitive(QStyle.PE_PanelItemViewItem, option, painter, widget)

    def updateEditorGeometry(self, editor, option, index) -> None:  # noqa: N802 (Qt API)
        if isinstance(editor, QComboBox):
            # the whole cell: the drop-down shows its own square, and Qt's rect of the text left room for the
            # square of the cell, which is not seen under it (RF-32; the «Joi…y 1» of OGR SupraBlock's R01-14)
            editor.setGeometry(option.rect)
            return
        super().updateEditorGeometry(editor, option, index)

    def editor_need(self, column_index: int) -> int:
        """The width the editor of a cell of the column needs to show its value whole (RF-32): a drop-down, its
        longest entry with its square; a number box, the value of the row with the longest text, with its unit.
        0 for a column without editor. The table's column fitter takes it as the floor of the column: it
        measures the cells, not the editor the delegate opens."""

        model = self._table.model
        column = model.column(column_index)
        if column.kind == "distribution":
            return 0
        fitter = fitter_of(self._table.view)
        rows = fitter.rows(model) if fitter is not None else range(model.rowCount())
        longest = max(rows, key=lambda r: len(str(model.data(model.index(r, column_index)) or "")), default=None)
        editor = self._editor(None, column, tabbed=True)
        try:
            editor.setFont(self._table.view.viewport().font())
            if longest is not None:
                self.setEditorData(editor, model.index(longest, column_index))
            editor.ensurePolished()  # the padding of the theme's style sheet is there only once polished
            return widget_need(editor)
        finally:
            editor.deleteLater()

    def _editor(self, parent, column, tabbed: bool):
        if column.kind in ("property", "choice"):
            combo = QComboBox(parent)
            combo.setAutoFillBackground(True)  # its own background over the cell
            for value, text, colour in self._table.choices(column):
                if colour:
                    combo.addItem(swatch(colour), text, value)
                else:
                    combo.addItem(text, value)
            combo.activated.connect(lambda _i, c=combo: self._done(c))
            if not tabbed:
                # RF-8: open with the click (or the key) that started it; reached with Tab it stays closed, or
                # its list would eat the keys of the one going from cell to cell (Alt+Down or a click open it)
                QTimer.singleShot(0, combo, combo.showPopup)
            return combo
        if column.kind == "distribution":
            return None
        if column.kind == "dip":
            box = ValueBox(parent, quantity=Quantity.ANGLE, minimum=0.0, maximum=90.0)
        elif column.kind == "azimuth":
            box = ValueBox(parent, quantity=Quantity.ANGLE, minimum=-360.0, maximum=720.0)
        elif column.kind == "dispersion":
            box = ValueBox(parent, minimum=0.0, include_minimum=False)
        else:
            extra = column.extra
            box = ValueBox(parent, quantity=extra.quantity, units=self._table.units, minimum=extra.minimum,
                           maximum=extra.maximum)
        box.setFrame(False)
        return box

    def _done(self, editor) -> None:
        self.commitData.emit(editor)
        self.closeEditor.emit(editor, QStyledItemDelegate.NoHint)

    def setEditorData(self, editor, index) -> None:  # noqa: N802 (Qt API)
        column = self._table.model.column(index.column())
        value = self._table.model.value(self._table.model.rows[index.row()], column)
        if isinstance(editor, QComboBox):
            editor.setCurrentIndex(max(editor.findData(value), 0))
        elif column.kind == "number":
            editor.set_internal(self._table.units.internal(value, column.extra.quantity))
        else:
            editor.set_internal(0.0 if isinstance(value, float) and math.isnan(value) else value)

    def setModelData(self, editor, model, index) -> None:  # noqa: N802 (Qt API)
        if isinstance(editor, QComboBox):
            model.setData(index, editor.currentData())
        elif editor.invalid_reason():
            return  # a bad value is not written (RF-2); the cell keeps its own
        else:
            model.setData(index, editor.value())


class JointOrientationTable(QWidget):
    """The orientations of a joint set (RF-5–RF-9) with their commands (RF-22).

    ``set_properties`` takes the joint properties (anything with ``key``, ``name`` and ``colour``, as
    :class:`~.model.JointProperty`); ``set_rows`` and :meth:`rows` take and give
    :class:`~.model.JointRow`; ``set_extra_columns`` adds the program's columns; ``set_statistics``
    shows the columns of a probabilistic analysis. ``changed`` is emitted at every edit. A program may
    give each row a colour (``set_row_colours``, RF-27), hear which rows are deleted (``rows_deleted``,
    RF-28) and number the rows from another number (``set_first_number``, RF-29)."""

    changed = Signal()
    #: the indices (from 0, in order) of the rows just deleted, before ``changed`` (RF-28)
    rows_deleted = Signal(list)

    def __init__(self, parent=None, *, units: Units | None = None) -> None:
        super().__init__(parent)
        self.units = units or Units()
        self._properties: dict[str, tuple[str, str]] = {}
        self._extra: tuple[ExtraColumn, ...] = ()
        self._statistics = "none"
        self._fisher = "std"
        self._last_paste: PasteResult | None = None
        self.model = _RowsModel(self)
        self.view = QTableView()
        self.view.setModel(self.model)
        self.view.setItemDelegate(_Delegate(self))
        self.view.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.view.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
                                  | QAbstractItemView.AnyKeyPressed)
        # each column as wide as its title, its cells and the editor of its cells, what is left over shared
        # and a scroll instead of a cut (RF-32); the fitter measures a sample of a large table (spec 016,
        # «Rendimiento»)
        fit_columns(self.view)
        self._editor_floors()
        self.view.verticalHeader().setDefaultSectionSize(24)
        self.view.pressed.connect(self._pressed)
        self.view.activated.connect(self._activated)

        self._actions: dict[str, QAction] = {}
        for key, shortcut, slot in (
                ("copy", QKeySequence.Copy, self.copy), ("paste", QKeySequence.Paste, self.paste),
                ("add_row", QKeySequence(Qt.Key_Insert), self.add_row),
                ("append_rows", None, self.append_rows),
                ("delete_rows", QKeySequence.Delete, self.delete_rows),
                ("assign_property", None, self.assign_property)):
            action = QAction(self)
            if shortcut is not None:
                action.setShortcut(QKeySequence(shortcut))
                action.setShortcutContext(Qt.WidgetWithChildrenShortcut)
            action.triggered.connect(lambda _checked=False, s=slot: s())
            self.addAction(action)
            self._actions[key] = action
        self.append_count = QSpinBox()
        self.append_count.setRange(1, 1000)
        self.append_count.setValue(5)
        self.assign_combo = QComboBox()
        self.report_label = note_label()
        self.report_label.setVisible(False)
        self.method_label, self.fisher_label = QLabel(), QLabel()
        self.method_combo, self.fisher_combo = QComboBox(), QComboBox()
        for key in STATISTICS[1:]:
            self.method_combo.addItem("", key)
        for key in FISHER_OPTIONS:
            self.fisher_combo.addItem("", key)
        self.method_combo.currentIndexChanged.connect(self._statistics_chosen)
        self.fisher_combo.currentIndexChanged.connect(self._statistics_chosen)

        bar = QHBoxLayout()
        bar.setSpacing(4)
        for key in ("copy", "paste", "add_row"):
            bar.addWidget(self._button(key))
        bar.addWidget(self._button("append_rows"))
        bar.addWidget(self.append_count)
        bar.addWidget(self._button("delete_rows"))
        bar.addSpacing(12)
        bar.addWidget(self._button("assign_property"))
        bar.addWidget(self.assign_combo, 1)
        stats = QHBoxLayout()
        stats.setSpacing(4)
        for widget in (self.method_label, self.method_combo, self.fisher_label, self.fisher_combo):
            stats.addWidget(widget)
        stats.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(stats)
        layout.addLayout(bar)
        layout.addWidget(self.view, 1)
        layout.addWidget(self.report_label)
        self.view.selectionModel().selectionChanged.connect(self._gate)
        self.model.modelReset.connect(self._gate)
        self.model.modelReset.connect(self._editor_floors)
        self._columns()
        self._show_statistics()
        live(self)
        self.retranslate()

    def _button(self, key: str) -> QToolButton:
        button = QToolButton()
        button.setDefaultAction(self._actions[key])
        button.setToolButtonStyle(Qt.ToolButtonTextOnly)
        return button

    # ---- texts (RF-23)
    def retranslate(self) -> None:
        texts = {
            "copy": tr("Copy"), "paste": tr("Paste"), "add_row": tr("Add row"),
            "append_rows": tr("Append rows:"), "delete_rows": tr("Delete selected rows"),
            "assign_property": tr("Assign property to selected rows:"),
        }
        for key, action in self._actions.items():
            action.setText(texts[key])
        self.append_count.setToolTip(tr("How many rows to append"))
        self.method_label.setText(tr("Statistics:"))
        self.fisher_label.setText(tr("Fisher option:"))
        names = {"dip_dip_direction": tr("Distributions of dip and dip direction"), "fisher": tr("Fisher"),
                 "std": tr("Standard deviation"), "k": tr("Fisher K")}
        for combo in (self.method_combo, self.fisher_combo):
            for index in range(combo.count()):
                combo.setItemText(index, names[combo.itemData(index)])
        self._fill_assign()
        self.model.headerDataChanged.emit(Qt.Horizontal, 0, max(self.model.columnCount() - 1, 0))
        if self.model.rowCount():
            self.model.dataChanged.emit(self.model.index(0, 0),
                                        self.model.index(self.model.rowCount() - 1, self.model.columnCount() - 1))
        self._report()
        self._gate()

    def _editor_floors(self) -> None:
        """Each column with an editor no narrower than that editor needs (RF-32), whatever columns there are."""

        fitter = fitter_of(self.view)
        delegate = self.view.itemDelegate()
        if fitter is None or not isinstance(delegate, _Delegate):
            return
        fitter.floors = {c: (lambda c=c: delegate.editor_need(c)) for c in range(self.model.columnCount())
                         if self.model.column(c).kind != "distribution"}
        fitter.changed()

    def header(self, column: _Column) -> str:
        """The title of a column in the active language, with its unit (B12)."""

        if column.kind == "dip":
            return tr("Dip") + " (°)"
        if column.kind == "azimuth":
            return tr("Dip direction") + " (°)"
        if column.kind == "property":
            return tr("Joint property")
        if column.kind == "distribution":
            return tr("Dip distribution") if column.key == "dip_stats" else tr("Dip direction distribution")
        if column.kind == "dispersion":
            return tr("Fisher K") if self._fisher == "k" else tr("Std. Dev.") + " (°)"
        extra = column.extra
        symbol = self.units.symbol(extra.quantity) if column.kind == "number" else ""
        return tr(extra.title) + (f" ({symbol})" if symbol else "")

    # ---- what the program gives
    def set_properties(self, properties: Sequence) -> None:
        """The joint properties a row can take, each with ``key``, ``name`` and ``colour``."""

        self._properties = {p.key: (p.name, p.colour) for p in properties}
        self._fill_assign()
        self._refresh()

    def property_info(self, key: str) -> tuple[str, str] | None:
        return self._properties.get(key)

    def choices(self, column: _Column) -> list[tuple[object, str, str]]:
        """(value, text, colour) of the drop-down of a column."""

        if column.kind == "property":
            return [(key, name, colour) for key, (name, colour) in self._properties.items()]
        return [(value, tr(text), "") for value, text in column.extra.choices]

    def _fill_assign(self) -> None:
        current = self.assign_combo.currentData()
        self.assign_combo.clear()
        for key, (name, colour) in self._properties.items():
            self.assign_combo.addItem(swatch(colour), name, key)
        index = self.assign_combo.findData(current)
        self.assign_combo.setCurrentIndex(index if index >= 0 else 0)

    def set_extra_columns(self, columns: Sequence[ExtraColumn]) -> None:
        """The program's own columns, after the property (RF-5)."""

        self._extra = tuple(columns)
        rows = self.rows()
        self._columns()
        self.set_rows(rows)

    def set_units(self, units: Units) -> None:
        """Show the program's columns in ``units`` (RF-1); the values do not change."""

        self.units = units
        self._refresh()

    def set_statistics(self, statistics: str, fisher_option: str = "std") -> None:
        """The columns of a probabilistic analysis (RF-9): ``"none"``, ``"dip_dip_direction"`` (the
        distribution of each) or ``"fisher"`` (the dispersion, a deviation in degrees with
        ``fisher_option`` ``"std"`` or a K with ``"k"``)."""

        if statistics not in STATISTICS or fisher_option not in FISHER_OPTIONS:
            raise ValueError("unknown statistics %r or Fisher option %r" % (statistics, fisher_option))
        rows = self.rows()
        if fisher_option != self._fisher:
            rows = self._converted(rows, fisher_option)
        self._statistics, self._fisher = statistics, fisher_option
        self._columns()
        self.set_rows(rows)
        self._show_statistics()

    @staticmethod
    def _converted(rows, fisher_option: str):
        """The dispersion of each row as a K or as a deviation: K = (81°/θ)² (Butler 1992, spec 010), so
        that switching the option keeps the dispersion (RF-9)."""

        from ogr_coreblock.statistics import fisher_deviation, fisher_k

        values = np.array([row.dispersion for row in rows], dtype=float)
        given = ~np.isnan(values)
        if not given.any():
            return rows
        convert = fisher_k if fisher_option == "k" else fisher_deviation
        result = convert(values[given]).value
        values[given] = result
        return tuple(row.replace(dispersion=float(v)) for row, v in zip(rows, values))

    def _show_statistics(self) -> None:
        """The choice of the statistics, always in its place (RF-39): grey with its reason in a deterministic
        analysis, and the option of Fisher also with another method, so that the table below never moves."""

        probabilistic = self._statistics != "none"
        for combo, value in ((self.method_combo, self._statistics), (self.fisher_combo, self._fisher)):
            blocked = combo.blockSignals(True)
            index = combo.findData(value)
            if index >= 0:
                combo.setCurrentIndex(index)
            combo.blockSignals(blocked)
        only = "" if probabilistic else tr("Only in a probabilistic analysis")
        fisher = only or ("" if self._statistics == "fisher" else tr("Only with the Fisher distribution"))
        for widgets, reason in (((self.method_label, self.method_combo), only),
                                ((self.fisher_label, self.fisher_combo), fisher)):
            for widget in widgets:
                gate(widget, not reason, reason)
                widget.setToolTip(reason)  # a dialog has no status bar to say it on

    def _statistics_chosen(self, *_args) -> None:
        if self._statistics == "none":
            return
        self.set_statistics(self.method_combo.currentData(), self.fisher_combo.currentData())

    def statistics(self) -> tuple[str, str]:
        return self._statistics, self._fisher

    def _columns(self) -> None:
        columns = [_Column("dip", "dip"), _Column("dip_direction", "azimuth"), _Column("property", "property")]
        columns += [_Column(c.key, "choice" if c.choices else "number", c) for c in self._extra]
        if self._statistics == "dip_dip_direction":
            columns += [_Column("dip_stats", "distribution"), _Column("dip_direction_stats", "distribution")]
        elif self._statistics == "fisher":
            columns.append(_Column("dispersion", "dispersion"))
        self.model.beginResetModel()
        self.model.columns = columns
        self.model.endResetModel()

    def _refresh(self) -> None:
        self.model.beginResetModel()
        self.model.endResetModel()
        self.changed.emit()

    # ---- rows
    def _complete(self, row: JointRow) -> JointRow:
        extra = {c.key: row.extra.get(c.key, c.default) for c in self._extra}
        return row if dict(row.extra) == extra else row.replace(extra=extra)

    def set_rows(self, rows: Sequence[JointRow]) -> None:
        """Show ``rows``; a program's column a row lacks takes its default."""

        self.model.beginResetModel()
        self.model.rows = [self._complete(row) for row in rows]
        self.model.endResetModel()
        self.changed.emit()

    def rows(self) -> tuple[JointRow, ...]:
        """The rows as they are now (RF-4)."""

        return tuple(self.model.rows)

    def set_row_colours(self, colours: Sequence[str | None]) -> None:
        """A colour ``#rrggbb`` (or ``None``) for each row, shown as a square beside its number (RF-27); a
        row beyond the sequence has none. The table does not keep them with the rows: give them again when
        the rows change."""

        self.model.row_colours = tuple(colours)
        if self.model.rows:
            self.model.headerDataChanged.emit(Qt.Vertical, 0, len(self.model.rows) - 1)

    def row_colours(self) -> tuple[str | None, ...]:
        return self.model.row_colours

    def set_first_number(self, number: int) -> None:
        """Number the rows from ``number`` (RF-29; by default 1): the header and the reasons that name a
        row. The indices of the interface still count from 0. Not an integer ≥ 1: ``ValueError``."""

        if isinstance(number, bool) or not isinstance(number, int) or number < 1:
            raise ValueError(f"the first number of the rows must be an integer from 1, not {number!r}")
        self.model.first_number = number
        if self.model.rows:
            self.model.headerDataChanged.emit(Qt.Vertical, 0, len(self.model.rows) - 1)

    def first_number(self) -> int:
        return self.model.first_number

    def values(self) -> OrientationValues:
        return OrientationValues(self.rows(), self._statistics, self._fisher)

    def invalid_reason(self) -> str:
        """Why the rows cannot be applied (a row without a property), or an empty string."""

        for number, row in enumerate(self.model.rows, self.model.first_number):
            if row.property not in self._properties:
                return tr("Row %d: choose a joint property") % number
        return ""

    def new_row(self) -> JointRow:
        """A valid new row (B1): 40/180, the dip and direction of a new set of the slope reference
        program (capture 051), with the property of the current row or the first one."""

        current = self.view.currentIndex()
        if current.isValid() and current.row() < len(self.model.rows):
            key = self.model.rows[current.row()].property
        else:
            key = next(iter(self._properties), "")
        return self._complete(JointRow(40.0, 180.0, key))

    def updated(self, row: JointRow, column: _Column, value) -> JointRow | None:
        """``row`` with ``value`` (in the units shown) in ``column``, or None if it is not valid."""

        try:
            if column.kind == "dip":
                value = float(value)
                return row.replace(dip=value) if 0.0 <= value <= 90.0 else None
            if column.kind == "azimuth":
                value = float(value)
                return row.replace(dip_direction=value % 360.0) if math.isfinite(value) else None
            if column.kind == "property":
                return row.replace(property=value) if value in self._properties else None
            if column.kind == "dispersion":
                value = float(value)
                return row.replace(dispersion=value) if value > 0.0 or math.isnan(value) else None
            if column.kind == "distribution":
                if not isinstance(value, DistributionValue):
                    return None
                key = "dip_stats" if column.key == "dip_stats" else "dip_direction_stats"
                return row.replace(**{key: value})
            extra = dict(row.extra)
            if column.kind == "choice":
                if value not in [v for v, _ in column.extra.choices]:
                    return None
                extra[column.key] = value
            else:
                internal = self.units.internal(float(value), column.extra.quantity)
                if not column.extra.minimum <= internal <= column.extra.maximum:
                    return None
                extra[column.key] = internal
            return row.replace(extra=extra)
        except (TypeError, ValueError):
            return None

    # ---- the drop-down with one click (RF-8) and the distribution cells (RF-9)
    def _pressed(self, index) -> None:
        if self.model.column(index.column()).kind in ("property", "choice"):
            self.view.setCurrentIndex(index)
            self.view.edit(index)

    def _activated(self, index) -> None:
        if self.model.column(index.column()).kind == "distribution":
            self.edit_distribution(index.row(), self.model.column(index.column()).key)

    def edit_distribution(self, row: int, key: str):
        """Open the distribution of the dip (``key`` ``"dip_stats"``) or of the dip direction of a row in
        the distribution dialog, not modal; what it applies goes to the row (RF-9)."""

        from .distribution import DistributionDialog

        current = self.model.rows[row]
        value = current.dip_stats if key == "dip_stats" else current.dip_direction_stats
        mean = current.dip if key == "dip_stats" else current.dip_direction
        label = tr("Dip") if key == "dip_stats" else tr("Dip direction")
        dialog = DistributionDialog(value.with_mean(mean), quantity=Quantity.ANGLE, parent=self, mean_fixed=True,
                                    label=label)
        column = next(i for i, c in enumerate(self.model.columns) if c.key == key)
        dialog.applied.connect(lambda v, r=row, c=column: self.model.setData(self.model.index(r, c), v))
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.show()
        return dialog

    # ---- commands (RF-6, RF-22)
    def actions(self) -> dict[str, QAction]:
        """The commands by key, for the program's menus and command search."""

        return dict(self._actions)

    def fill_menu(self, menu) -> None:
        """Put the commands in ``menu``."""

        for key in ("copy", "paste"):
            menu.addAction(self._actions[key])
        menu.addSeparator()
        for key in ("add_row", "append_rows", "delete_rows"):
            menu.addAction(self._actions[key])
        menu.addSeparator()
        menu.addAction(self._actions["assign_property"])

    def selected_rows(self) -> list[int]:
        return sorted({index.row() for index in self.view.selectionModel().selectedIndexes()})

    def _gate(self, *_args) -> None:
        selected = bool(self.selected_rows())
        why = tr("Select rows first")
        for key in ("copy", "delete_rows"):
            gate(self._actions[key], selected, why)
        if not self._properties:
            gate(self._actions["assign_property"], False, tr("There are no joint properties"))
        else:
            gate(self._actions["assign_property"], selected, why)
        gate(self._actions["paste"], True, "")
        gate(self._actions["add_row"], True, "")
        gate(self._actions["append_rows"], True, "")

    def add_row(self) -> None:
        self.append_rows(1)

    def append_rows(self, count: int | None = None) -> None:
        count = self.append_count.value() if count is None else int(count)
        first = len(self.model.rows)
        self.model.beginInsertRows(QModelIndex(), first, first + count - 1)
        self.model.rows.extend(self.new_row() for _ in range(count))
        self.model.endInsertRows()
        self.changed.emit()

    def delete_rows(self) -> None:
        rows = set(self.selected_rows())
        if not rows:
            return
        self.model.beginResetModel()
        self.model.rows = [row for i, row in enumerate(self.model.rows) if i not in rows]
        self.model.endResetModel()
        self.rows_deleted.emit(sorted(rows))  # RF-28: which ones, before the change
        self.changed.emit()

    def assign_property(self, key: str | None = None) -> None:
        key = self.assign_combo.currentData() if key is None else key
        if key not in self._properties:
            return
        for i in self.selected_rows():
            self.model.rows[i] = self.model.rows[i].replace(property=key)
        self._refresh()

    # ---- copy and paste (RF-6, RF-7)
    def copy_text(self) -> str:
        """The selected rows as a spreadsheet takes them: a tab between cells, a decimal point."""

        lines = []
        for i in self.selected_rows():
            row = self.model.rows[i]
            cells = []
            for column in self.model.columns:
                if column.kind == "distribution":
                    continue
                value = self.model.value(row, column)
                if column.kind == "property":
                    cells.append((self.property_info(value) or ("",))[0])
                elif column.kind == "choice":
                    cells.append(dict((v, tr(t)) for v, t in column.extra.choices).get(value, str(value)))
                elif column.kind == "dispersion" and math.isnan(value):
                    cells.append("")
                else:
                    cells.append(format_cell(value, 8))
            lines.append("\t".join(cells) + "\n")
        return "".join(lines)

    def copy(self) -> None:
        from PySide6.QtWidgets import QApplication

        text = self.copy_text()
        if text:
            QApplication.clipboard().setText(text)

    def paste(self) -> None:
        from PySide6.QtWidgets import QApplication

        text = QApplication.clipboard().text()
        if text:
            self.paste_text(text)

    def _paste_columns(self) -> list[PasteColumn]:
        out = []
        for column in self.model.columns:
            if column.kind == "dip":
                out.append(PasteColumn(column.key, "dip"))
            elif column.kind == "azimuth":
                out.append(PasteColumn(column.key, "azimuth"))
            elif column.kind == "property":
                names = {name: key for key, (name, _) in self._properties.items()}
                names.update({key: key for key in self._properties})
                out.append(PasteColumn(column.key, "choice", choices=names))
            elif column.kind == "choice":
                choices = {tr(t): v for v, t in column.extra.choices}
                choices.update({t: v for v, t in column.extra.choices})
                choices.update({str(v): v for v, _ in column.extra.choices})
                out.append(PasteColumn(column.key, "choice", choices=choices))
            elif column.kind == "dispersion":
                out.append(PasteColumn(column.key, "number", minimum=0.0))
            elif column.kind == "distribution":
                break  # distributions are not pasted: the cells after them neither
            else:
                extra = column.extra
                shown = [self.units.shown(v, extra.quantity) if math.isfinite(v) else v
                         for v in (extra.minimum, extra.maximum)]
                out.append(PasteColumn(column.key, "number", minimum=shown[0], maximum=shown[1]))
        return out

    def paste_text(self, text: str) -> PasteResult:
        """Paste ``text`` from the current cell, rightwards and downwards: the rows it lands on are
        overwritten in the cells given and new ones are added (RF-6); a line that cannot be read is left
        out and said (RF-7)."""

        current = self.view.currentIndex()
        start_row = current.row() if current.isValid() else len(self.model.rows)
        start_column = current.column() if current.isValid() else 0
        columns = self._paste_columns()
        result = parse_rows(text, columns, start=min(start_column, len(columns)))
        by_key = {c.key: c for c in self.model.columns}
        self.model.beginResetModel()
        for offset, (_line, cells) in enumerate(result.rows):
            target = start_row + offset
            if target >= len(self.model.rows):
                self.model.rows.append(self.new_row())
            row = self.model.rows[target]
            for key, value in cells.items():
                updated = self.updated(row, by_key[key], value)
                row = updated if updated is not None else row
            self.model.rows[target] = row
        self.model.endResetModel()
        self._last_paste = result
        self._report()
        self.changed.emit()
        return result

    def _report(self) -> None:
        result = self._last_paste
        if result is None:
            self.report_label.setVisible(False)
            return
        text = tr("Rows pasted: %d.") % len(result.rows)
        if result.issues:
            lines = "; ".join(tr("line %d (%s)") % (issue.line, paste_text(issue.reason)) for issue in result.issues)
            text += " " + tr("Not pasted: %s.") % lines
        if result.extra_columns:
            text += " " + tr("The columns beyond the last of the table were left out.")
        self.report_label.setText(text)
        self.report_label.setVisible(True)


class JointOrientationDialog(EditorDialog):
    """The table of orientations in a dialog that is not modal (RF-3): ``applied`` gives the rows."""

    def __init__(self, properties: Sequence = (), rows: Sequence[JointRow] = (), parent=None, *,
                 units: Units | None = None, extra_columns: Sequence[ExtraColumn] = ()) -> None:
        self.table = JointOrientationTable(units=units)
        self.table.set_properties(properties)
        if extra_columns:
            self.table.set_extra_columns(extra_columns)
        self.table.set_rows(rows)
        super().__init__(self.table, lambda: tr("Joint orientations"), parent)
