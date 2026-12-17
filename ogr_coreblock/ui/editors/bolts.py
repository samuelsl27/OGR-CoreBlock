# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The editor of bolt properties and of a user-defined bolt (spec 016, RF-13–RF-16).

The list of bolt properties with their colour and, of the chosen one, its type with a drawing, the
parameters of that type (spec 008) with their defaults, whether it is active (Method A) or passive
(Method B), its orientation efficiency and its shear capacity, and its force diagram along a bolt of a
given length with the failure mode that governs each stretch (``force_diagram`` of the core). A
user-defined bolt has a table distance–capacity with its chart, read from and written to CSV. A tab
shows, read-only, the anchorage factors of the active design standard (spec 009).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

import numpy as np
from ogr_ui.columns import fit_columns
from ogr_ui.disabled_reasons import gate
from ogr_ui.i18n import tr
from ogr_ui.numbers import read_number
from ogr_ui.themes import theme_color
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QKeySequence, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.design import NONE, DesignStandard
from ogr_coreblock.support import BOLT_PARAMETERS, BOLT_TYPES, BoltFailure, BoltType, EfficiencyMethod, force_diagram
from ogr_coreblock.units import Quantity

from ..colours import BLOCK_PALETTE
from .chart import Chart
from .fields import EditorDialog, ValueBox, live, note_label
from .lists import PropertyEditor
from .model import (
    BoltProperty,
    PasteColumn,
    TableFileError,
    Units,
    format_cell,
    parse_rows,
    read_table_csv,
    table_problem,
    write_table_csv,
)
from .reasons import code_text, paste_text, table_file_text, table_text
from .standards import ANCHORAGE, FactorsTable, FactorUses, standard_name

#: the length of the bolt of the diagram by default, in m: the default bolt length of the dialogue of
#: bolt patterns of the slope reference program (analysis of its interface, `03`)
DIAGRAM_LENGTH = 15.0
#: points of the diagram drawn
_POINTS = 201
#: the slots that have a box of their own (the shear capacity has its own check box)
_SLOTS = tuple(p.key for p in BOLT_PARAMETERS[:5])
#: the colour of each failure mode in the diagram (Okabe and Ito 2008, as the views)
_FAILURE_COLOURS = {BoltFailure.PULLOUT: BLOCK_PALETTE[5], BoltFailure.TENSILE: BLOCK_PALETTE[4],
                    BoltFailure.STRIPPING: BLOCK_PALETTE[0], BoltFailure.SHEAR: BLOCK_PALETTE[2],
                    BoltFailure.COMPRESSION: BLOCK_PALETTE[6], BoltFailure.USER_DEFINED: BLOCK_PALETTE[1],
                    BoltFailure.SIMPLE_FORCE: BLOCK_PALETTE[4], BoltFailure.NONE: BLOCK_PALETTE[7]}


def bolt_type_name(kind: BoltType) -> str:
    """The name of a bolt type in the active language (the names of spec 008)."""

    names = {BoltType.SIMPLE: tr("Simple bolt force"), BoltType.MECHANICAL: tr("Mechanically anchored"),
             BoltType.GROUTED: tr("Grouted dowel"), BoltType.CABLE: tr("Cable bolt"),
             BoltType.SPLIT_SET: tr("Split set"), BoltType.SWELLEX: tr("Swellex"),
             BoltType.USER_DEFINED: tr("User-defined")}
    return names[BoltType(kind)]


def failure_name(failure: BoltFailure) -> str:
    """The name of a failure mode of a bolt (spec 008)."""

    names = {BoltFailure.NONE: "", BoltFailure.PULLOUT: tr("Pullout"), BoltFailure.TENSILE: tr("Tensile"),
             BoltFailure.STRIPPING: tr("Stripping"), BoltFailure.SHEAR: tr("Shear"),
             BoltFailure.COMPRESSION: tr("Compression"), BoltFailure.USER_DEFINED: tr("User-defined"),
             BoltFailure.SIMPLE_FORCE: tr("Simple bolt force")}
    return names[BoltFailure(failure)]


def efficiency_name(method: EfficiencyMethod) -> str:
    names = {EfficiencyMethod.COSINE: tr("Cosine Tension/Shear"), EfficiencyMethod.LINEAR: tr("Linear Tension/Shear"),
             EfficiencyMethod.BINARY: tr("Binary (1 in modes A–D, 0 in E and F)")}
    return names[EfficiencyMethod(method)]


def slot_name(key: str, kind: BoltType) -> str:
    if key == "tensile_capacity" and kind == BoltType.SIMPLE:
        return tr("Force")
    names = {"tensile_capacity": tr("Tensile capacity"), "plate_capacity": tr("Plate capacity"),
             "anchor_capacity": tr("Anchor capacity"), "bond_strength": tr("Bond strength"),
             "bonded_length": tr("Bonded length"), "shear_capacity": tr("Shear capacity")}
    return names[key]


def bolt_picture(kind: BoltType, width: int = 150, height: int = 46) -> QPixmap:
    """A drawing of a bolt of ``kind`` from the rock face (RF-13): its plate, its bar, and where it is held —
    the anchor at the end, the grout of its bonded length, the split or the swollen tube, the force of a
    simple bolt, or the curve of a user-defined one."""

    pixmap = QPixmap(width, height)
    pixmap.fill(QColor(theme_color("canvas_bg")))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    ink, grout, accent = QColor(theme_color("ink")), QColor(BLOCK_PALETTE[7]), QColor(BLOCK_PALETTE[5])
    face, end, middle = 16.0, width - 8.0, height / 2.0
    painter.setPen(QPen(ink, 1.5))
    painter.drawLine(QPointF(face, 2), QPointF(face, height - 2))  # the rock face
    for y in range(4, height - 2, 7):
        painter.drawLine(QPointF(face, y), QPointF(face + 5, y + 5))
    if kind == BoltType.SIMPLE:
        painter.setPen(QPen(accent, 3))
        painter.drawLine(QPointF(face + 4, middle), QPointF(end, middle))
        painter.drawLine(QPointF(end, middle), QPointF(end - 10, middle - 7))
        painter.drawLine(QPointF(end, middle), QPointF(end - 10, middle + 7))
        painter.end()
        return pixmap
    painter.setBrush(ink)
    painter.drawRect(QRectF(face - 5, middle - 10, 4, 20))  # the plate
    if kind in (BoltType.GROUTED, BoltType.CABLE):
        start = face + (end - face) * (0.55 if kind == BoltType.GROUTED else 0.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(grout)
        painter.drawRect(QRectF(start, middle - 6, end - start, 12))
    painter.setPen(QPen(ink, 2.5 if kind != BoltType.CABLE else 1.2))
    painter.setBrush(Qt.NoBrush)
    if kind == BoltType.CABLE:
        for offset in (-2.0, 0.0, 2.0):
            painter.drawLine(QPointF(face, middle + offset), QPointF(end, middle + offset))
    elif kind == BoltType.SPLIT_SET:
        painter.drawLine(QPointF(face, middle - 4), QPointF(end, middle - 4))
        painter.drawLine(QPointF(face, middle + 4), QPointF(end - 30, middle + 4))
        painter.drawLine(QPointF(end - 24, middle + 4), QPointF(end, middle + 4))
    elif kind == BoltType.SWELLEX:
        painter.drawLine(QPointF(face, middle), QPointF(face + 10, middle))
        for x in np.arange(face + 10, end - 8, 16.0):
            painter.drawEllipse(QRectF(x, middle - 6, 16, 12))
    else:
        painter.drawLine(QPointF(face, middle), QPointF(end, middle))
    if kind == BoltType.MECHANICAL:
        path = QPainterPath(QPointF(end - 14, middle - 3))
        path.lineTo(end, middle - 8)
        path.lineTo(end, middle + 8)
        path.lineTo(end - 14, middle + 3)
        path.closeSubpath()
        painter.setBrush(accent)
        painter.drawPath(path)
    elif kind == BoltType.USER_DEFINED:
        painter.setPen(QPen(accent, 2))
        path = QPainterPath(QPointF(face + 20, middle + 14))
        path.cubicTo(QPointF(face + 45, middle - 20), QPointF(face + 75, middle - 14), QPointF(end, middle - 16))
        painter.drawPath(path)
    painter.end()
    return pixmap


# ------------------------------------------------------------ the user-defined bolt (RF-15)


class UserBoltTable(QWidget):
    """The table distance–capacity of a user-defined bolt and its chart (RF-15). The values are internal
    (m, kN); they are shown in the units of the user. Import and export in CSV
    (:func:`~.model.read_table_csv`). ``show_chart`` false hides the chart (the bolt editor draws the
    table in its force diagram)."""

    changed = Signal()

    def __init__(self, parent=None, *, units: Units | None = None, show_chart: bool = True) -> None:
        super().__init__(parent)
        self.units = units or Units()
        self._filling = False
        self.table = QTableWidget(0, 2)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        fit_columns(self.table)  # each column whole, what is left over shared (RF-32)
        self.table.itemChanged.connect(self._edited)
        self.table.itemSelectionChanged.connect(self._gate)
        self.chart = Chart()
        self.chart.setMinimumSize(260, 180)
        self.message_label = QLabel()
        self.message_label.setWordWrap(True)
        self._actions: dict[str, QAction] = {}
        for key, slot, shortcut in (("add_point", self.add_point, None),
                                    ("delete_points", self.delete_points, QKeySequence.Delete),
                                    ("paste_points", self.paste, QKeySequence.Paste),
                                    ("import_csv", lambda: self.open_file_dialog("import_csv"), None),
                                    ("export_csv", lambda: self.open_file_dialog("export_csv"), None)):
            action = QAction(self)
            action.triggered.connect(lambda _c=False, s=slot: s())
            if shortcut is not None:
                action.setShortcut(QKeySequence(shortcut))
                action.setShortcutContext(Qt.WidgetWithChildrenShortcut)
                self.addAction(action)
            self._actions[key] = action
        bar = QHBoxLayout()
        bar.setSpacing(2)
        for key in self._actions:
            button = QToolButton()
            button.setDefaultAction(self._actions[key])
            button.setToolButtonStyle(Qt.ToolButtonTextOnly)
            bar.addWidget(button)
        bar.addStretch(1)
        left = QVBoxLayout()
        left.addLayout(bar)
        left.addWidget(self.table, 1)
        left.addWidget(self.message_label)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(left, 1)
        layout.addWidget(self.chart, 1)
        # in the bolt editor the force diagram beside it is this table along the bolt: one chart is enough
        self.chart.setVisible(show_chart)
        live(self)
        self.retranslate()

    def retranslate(self) -> None:
        texts = {"add_point": tr("Add point"), "delete_points": tr("Delete selected points"),
                 "paste_points": tr("Paste"), "import_csv": tr("Import..."), "export_csv": tr("Export...")}
        for key, action in self._actions.items():
            action.setText(texts[key])
        self.table.setHorizontalHeaderLabels([
            tr("Distance") + f" ({self.units.symbol(Quantity.LENGTH)})",
            tr("Capacity") + f" ({self.units.symbol(Quantity.FORCE)})"])
        self._draw()
        self._gate()

    def actions(self) -> dict[str, QAction]:
        return dict(self._actions)

    def fill_menu(self, menu) -> None:
        for action in self._actions.values():
            menu.addAction(action)

    def _gate(self) -> None:
        gate(self._actions["delete_points"], bool(self.table.selectionModel().selectedRows()),
             tr("Select points first"))
        for key in ("add_point", "paste_points", "import_csv", "export_csv"):
            gate(self._actions[key], True, "")

    # ---- values
    def set_units(self, units: Units) -> None:
        points = self.points()
        self.units = units
        self.set_points(points)
        self.retranslate()

    def set_points(self, points: Sequence[tuple[float, float]]) -> None:
        """Show the internal ``points`` (distance in m, capacity in kN)."""

        self._filling = True
        self.table.setRowCount(len(points))
        for row, (distance, capacity) in enumerate(points):
            for column, (value, quantity) in enumerate(((distance, Quantity.LENGTH), (capacity, Quantity.FORCE))):
                self.table.setItem(row, column, QTableWidgetItem(format_cell(self.units.shown(value, quantity), 8)))
        self._filling = False
        self._edited()

    def _read(self) -> tuple[list[tuple[float, float]], str]:
        points, reason = [], ""
        for row in range(self.table.rowCount()):
            try:
                values = [read_number(self.table.item(row, c).text() if self.table.item(row, c) else "")
                          for c in (0, 1)]
            except ValueError:
                reason = reason or tr("Row %d: write a number with a decimal point") % (row + 1)
                continue
            points.append((self.units.internal(values[0], Quantity.LENGTH),
                           self.units.internal(values[1], Quantity.FORCE)))
        return points, reason

    def points(self) -> tuple[tuple[float, float], ...]:
        """The internal points whose cells are numbers."""

        return tuple(self._read()[0])

    def invalid_reason(self) -> str:
        points, reason = self._read()
        if reason:
            return reason
        problem = table_problem(points)
        return table_text(problem) if problem else ""

    def values(self) -> tuple[tuple[float, float], ...]:
        return self.points()

    def _edited(self, *_args) -> None:
        if self._filling:
            return
        self._draw()
        self.changed.emit()

    def _draw(self) -> None:
        points = self.points()
        if len(points) < 1:
            self.chart.set_message(table_text("too_few_points"))
            return
        x = [self.units.shown(d, Quantity.LENGTH) for d, _ in points]
        y = [self.units.shown(c, Quantity.FORCE) for _, c in points]
        self.chart.plot([("", x, y, BLOCK_PALETTE[1])],
                        tr("Distance") + f" ({self.units.symbol(Quantity.LENGTH)})",
                        tr("Capacity") + f" ({self.units.symbol(Quantity.FORCE)})")

    # ---- commands
    def add_point(self) -> None:
        """A point one metre past the last, with its capacity (the first at 0, 0)."""

        points = list(self.points())
        points.append((points[-1][0] + 1.0, points[-1][1]) if points else (0.0, 0.0))
        self.set_points(points)

    def delete_points(self) -> None:
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()}, reverse=True)
        for row in rows:
            self.table.removeRow(row)
        self._edited()

    def paste(self) -> None:
        from PySide6.QtWidgets import QApplication

        text = QApplication.clipboard().text()
        if text:
            self.paste_text(text)

    def paste_text(self, text: str) -> None:
        """Paste points from a spreadsheet from the current row (the first if none), overwriting and
        adding rows; the lines that cannot be read are said."""

        result = parse_rows(text, (PasteColumn("distance", "number", minimum=0.0),
                                   PasteColumn("capacity", "number", minimum=0.0)))
        start = self.table.currentRow() if self.table.selectionModel().hasSelection() else 0
        start = max(start, 0)
        self._filling = True
        for offset, (_line, cells) in enumerate(result.rows):
            row = start + offset
            if row >= self.table.rowCount():
                self.table.insertRow(row)
                for column in (0, 1):
                    self.table.setItem(row, column, QTableWidgetItem("0"))
            for column, key in enumerate(("distance", "capacity")):
                if key in cells:
                    self.table.item(row, column).setText(format_cell(cells[key], 8))
        self._filling = False
        issues = "; ".join(tr("line %d (%s)") % (i.line, paste_text(i.reason)) for i in result.issues)
        self.message_label.setText(tr("Not pasted: %s.") % issues if issues else "")
        self._edited()

    def import_csv(self, path) -> str:
        """Read the table of a CSV (RF-15); an empty string, or why it could not be read (nothing is then
        imported)."""

        try:
            with open(path, encoding="utf-8-sig") as handle:
                points = read_table_csv(handle.read(), self.units)
        except TableFileError as error:
            reason = table_file_text(error.reason, error.line)
        except OSError as error:
            reason = tr("The file cannot be read: %s") % error.strerror
        else:
            self.set_points(points)
            self.message_label.setText("")
            return ""
        self.message_label.setText(reason)
        self.message_label.setStyleSheet(f"color: {theme_color('error')};")
        return reason

    def export_csv(self, path) -> None:
        """Write the table to a CSV (RF-15), in the units shown."""

        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(write_table_csv(self.points(), self.units))

    def open_file_dialog(self, key: str) -> QFileDialog:
        """The file dialog of «Import...» or «Export...», not modal: it does not wait (AGENTS.md)."""

        dialog = QFileDialog(self, tr("Import...") if key == "import_csv" else tr("Export..."))
        dialog.setNameFilter(tr("CSV files (*.csv)"))
        dialog.setDefaultSuffix("csv")
        dialog.setOption(QFileDialog.DontUseNativeDialog, True)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        if key == "import_csv":
            dialog.setFileMode(QFileDialog.ExistingFile)
            dialog.fileSelected.connect(self.import_csv)
        else:
            dialog.setAcceptMode(QFileDialog.AcceptSave)
            dialog.fileSelected.connect(self.export_csv)
        dialog.open()
        return dialog


# ------------------------------------------------------------ the bolt properties (RF-13, RF-14, RF-16)


class _Slot:
    def __init__(self, key: str, units: Units) -> None:
        unit = next(p.unit for p in BOLT_PARAMETERS if p.key == key)
        self.key = key
        self.label = QLabel()
        self.box = ValueBox(quantity=Quantity.of_unit(unit), units=units, minimum=0.0)


class BoltPropertiesEditor(PropertyEditor):
    """The bolt properties (RF-13–RF-16): ``bolts`` are :class:`~.model.BoltProperty`; ``used`` the keys of
    those the patterns use; ``standard`` the active design standard. :meth:`values` gives the properties as
    edited (RF-4). With ``application=False`` the row of the force application is not shown and every
    property is passive (RF-25: in a tunnel bolts are always passive). ``factor_uses``: what the program says
    each anchorage factor acts on, under the table of the tab of design factors (RF-34 to RF-36)."""

    def __init__(self, bolts: Sequence[BoltProperty] = (), parent=None, *, units: Units | None = None,
                 used: Iterable[str] | None = None, standard: DesignStandard = NONE,
                 application: bool = True, factor_uses: FactorUses | None = None) -> None:
        self._application = bool(application)
        if not self._application:  # RF-25: the editor gives what the program can use
            bolts = [bolt.replace(active=False) for bolt in bolts]
        super().__init__(bolts, parent, units=units)
        self._standard = standard
        self._kind_label = QLabel()
        self.kind_combo = QComboBox()
        for kind in BOLT_TYPES:
            self.kind_combo.addItem("", kind)
        self.picture = QLabel()
        self._application_label = QLabel()
        self.application = QComboBox()
        self.application.addItem("", True)
        self.application.addItem("", False)
        self.use_efficiency = QCheckBox()
        self.efficiency = QComboBox()
        for method in (EfficiencyMethod.COSINE, EfficiencyMethod.LINEAR, EfficiencyMethod.BINARY):
            self.efficiency.addItem("", method)
        self.parameter_rows = {key: _Slot(key, self.units) for key in _SLOTS}
        self.whole_length = QCheckBox()
        self.use_shear = QCheckBox()
        self.shear = ValueBox(quantity=Quantity.FORCE, units=self.units, minimum=0.0)
        self.passive_note = note_label()
        self.user_table = UserBoltTable(units=self.units, show_chart=False)
        self._length_label = QLabel()
        self.diagram_length = ValueBox(quantity=Quantity.LENGTH, units=self.units, minimum=0.0, include_minimum=False)
        self.diagram_length.set_internal(DIAGRAM_LENGTH)
        self.chart = Chart()

        grid = QGridLayout()
        row = 0
        grid.addWidget(self._kind_label, row, 0)
        grid.addWidget(self.kind_combo, row, 1)
        grid.addWidget(self.picture, row, 2, 2, 1)
        row += 1
        grid.addWidget(self._application_label, row, 0)
        grid.addWidget(self.application, row, 1)
        self._application_label.setVisible(self._application)
        self.application.setVisible(self._application)
        row += 1
        grid.addWidget(self.use_efficiency, row, 0)
        grid.addWidget(self.efficiency, row, 1)
        for key in _SLOTS:
            row += 1
            grid.addWidget(self.parameter_rows[key].label, row, 0)
            grid.addWidget(self.parameter_rows[key].box, row, 1)
            if key == "bonded_length":
                grid.addWidget(self.whole_length, row, 2)
        row += 1
        grid.addWidget(self.use_shear, row, 0)
        grid.addWidget(self.shear, row, 1)
        grid.setColumnStretch(1, 1)
        left = QVBoxLayout()
        left.addLayout(grid)
        left.addWidget(self.user_table, 1)
        left.addWidget(self.passive_note)
        left.addStretch(0)
        length = QHBoxLayout()
        length.addWidget(self._length_label)
        length.addWidget(self.diagram_length)
        length.addStretch(1)
        right = QVBoxLayout()
        right.addWidget(self.chart, 1)
        right.addLayout(length)
        general = QWidget()
        columns = QHBoxLayout(general)
        columns.addLayout(left, 1)
        columns.addLayout(right, 1)
        self.factors_page = QWidget()
        self.factors = FactorsTable(ANCHORAGE, factor_uses=factor_uses)
        self._factors_note = note_label()
        factors = QVBoxLayout(self.factors_page)
        factors.addWidget(self._factors_note)
        factors.addWidget(self.factors, 1)
        factors.addWidget(self.factors.use_note)  # hidden without factor_uses (RF-36)
        self.tabs = QTabWidget()
        self.tabs.addTab(general, "")
        self.tabs.addTab(self.factors_page, "")
        detail = QVBoxLayout(self.detail)
        detail.setContentsMargins(0, 0, 0, 0)
        detail.addWidget(self.tabs)

        self.kind_combo.currentIndexChanged.connect(self._kind_changed)
        for widget in (self.application, self.efficiency):
            widget.currentIndexChanged.connect(self._edited)
        for check in (self.use_efficiency, self.whole_length, self.use_shear):
            check.toggled.connect(self._edited)
        for slot in self.parameter_rows.values():
            slot.box.valueChanged.connect(self._edited)
            slot.box.reason_changed.connect(self._reason_changed)
        self.shear.valueChanged.connect(self._edited)
        self.shear.reason_changed.connect(self._reason_changed)
        self.user_table.changed.connect(self._edited)
        self.diagram_length.valueChanged.connect(self._draw)
        self.factors.set_standard(standard)
        self._start()
        if used is not None:
            self.set_used(used)

    # ---- texts (RF-23)
    def retranslate(self) -> None:
        super().retranslate()
        if not hasattr(self, "tabs"):
            return
        self._kind_label.setText(tr("Bolt type:"))
        for index in range(self.kind_combo.count()):
            self.kind_combo.setItemText(index, bolt_type_name(self.kind_combo.itemData(index)))
        self._application_label.setText(tr("Force application:"))
        self.application.setItemText(0, tr("Active (Method A)"))
        self.application.setItemText(1, tr("Passive (Method B)"))
        self.use_efficiency.setText(tr("Bolt orientation efficiency:"))
        for index in range(self.efficiency.count()):
            self.efficiency.setItemText(index, efficiency_name(self.efficiency.itemData(index)))
        self.whole_length.setText(tr("Whole length"))
        self.use_shear.setText(tr("Shear capacity:"))
        self._length_label.setText(tr("Bolt length of the diagram:"))
        self.passive_note.setText(tr("Passive (Method B): the bolt force is counted among the resisting forces, so it "
                                     "only raises the factor of safety."))
        self._factors_note.setText(tr("The anchorage factors of the active design standard divide the capacities of "
                                      "the bolt. The standard is chosen in the settings of the project."))
        # its headers, names and what each factor acts on in the new language (RF-23, RF-35)
        self.factors.retranslate()
        self.tabs.setTabText(0, tr("General"))
        self._show_standard()
        self._show_kind()
        self._draw()

    def _show_standard(self) -> None:
        self.tabs.setTabText(1, tr("Design factors (%s)") % standard_name(self._standard))

    def kind_reason_texts(self) -> dict[str, str]:
        return {"last": tr("A bolt property is always needed"),
                "used": tr("Bolt patterns use this property: give them another one first")}

    def new_name(self, number: int) -> str:
        return tr("Bolt property %d") % number

    def new_item(self, key: str, name: str, colour: str) -> BoltProperty:
        item = BoltProperty.default(key, name, colour)
        return item if self._application else item.replace(active=False)

    def application_shown(self) -> bool:
        """Whether the editor offers the active application (RF-25)."""

        return self._application

    def copied(self, source: BoltProperty, target: BoltProperty) -> BoltProperty:
        return source.replace(key=target.key, name=target.name, colour=target.colour)

    # ---- the fields
    def set_units(self, units: Units) -> None:
        super().set_units(units)
        self._loading = True
        for slot in self.parameter_rows.values():
            slot.box.set_units(units)
        for box in (self.shear, self.diagram_length):
            box.set_units(units)
        self.user_table.set_units(units)
        self._loading = False
        self._draw()

    def set_standard(self, standard: DesignStandard) -> None:
        """The active design standard, whose anchorage factors the tab shows (RF-16)."""

        self._standard = standard
        self.factors.set_standard(standard)
        self._show_standard()

    def _load_parameters(self, item: BoltProperty) -> None:
        values = item.parameters[item.kind]
        for index, key in enumerate(_SLOTS):
            value = values[index]
            if key == "bonded_length":
                self.whole_length.setChecked(math.isinf(value))
                value = self.diagram_length.internal_value() if math.isinf(value) else value
            self.parameter_rows[key].box.set_internal(value)
        self.shear.set_internal(values[5])

    def load(self, item: BoltProperty) -> None:
        self.kind_combo.setCurrentIndex(self.kind_combo.findData(item.kind))
        self.application.setCurrentIndex(0 if item.active else 1)
        self.use_efficiency.setChecked(item.use_efficiency)
        self.efficiency.setCurrentIndex(max(self.efficiency.findData(item.efficiency), 0))
        self.use_shear.setChecked(item.use_shear)
        self._load_parameters(item)
        self.user_table.blockSignals(True)
        self.user_table.set_points(item.table)
        self.user_table.blockSignals(False)
        self._show_kind(item)

    def store(self, item: BoltProperty) -> BoltProperty:
        kind = BoltType(self.kind_combo.currentData())
        values = [self.parameter_rows[key].box.internal_value() for key in _SLOTS] + [self.shear.internal_value()]
        if self.whole_length.isChecked():
            values[4] = math.inf
        parameters = dict(item.parameters)
        parameters[kind] = tuple(values)
        return item.replace(kind=kind, parameters=parameters, active=self._application and bool(self.application.currentData()),
                            use_efficiency=self.use_efficiency.isChecked(),
                            efficiency=EfficiencyMethod(self.efficiency.currentData()),
                            use_shear=self.use_shear.isChecked(), table=self.user_table.points())

    def _kind_changed(self, *_args) -> None:
        if self._loading:
            return
        index = self.current_index()
        if index < 0:
            return
        # the boxes still show the old type: show the new type's own parameters before keeping them
        item = self._items[index].replace(kind=BoltType(self.kind_combo.currentData()))
        self._items[index] = item
        self._loading = True
        self._load_parameters(item)
        self._loading = False
        self._edited()

    def _reason_changed(self, *_args) -> None:
        if not self._loading:
            self.changed.emit()

    def detail_reason(self, item: BoltProperty, current: bool) -> str:
        if current:
            boxes = [self.parameter_rows[k].box for k in _SLOTS
                     if self.parameter_rows[k].box.isEnabled() and k in self._used_slots(item.kind)]
            if item.use_shear and item.kind != BoltType.SIMPLE:
                boxes.append(self.shear)
            for box in boxes:
                if box.invalid_reason():
                    return box.invalid_reason()
            if item.kind == BoltType.USER_DEFINED and self.user_table.invalid_reason():
                return self.user_table.invalid_reason()
        if item.kind == BoltType.USER_DEFINED:
            problem = table_problem(item.table)
            if problem:
                return table_text(problem)
        result = force_diagram(int(item.kind), item.values(), 1.0, [0.0, 1.0], item.table_array())
        return "" if result.valid[0] else code_text(int(result.code[0]))

    @staticmethod
    def _used_slots(kind: BoltType) -> tuple[str, ...]:
        return tuple(BOLT_PARAMETERS[i].key for i in BOLT_TYPES[kind].slots)

    def _show_kind(self, item: BoltProperty | None = None) -> None:
        item = item or self.current()
        if item is None:
            return
        kind = item.kind
        used = self._used_slots(kind)
        for key, slot in self.parameter_rows.items():
            slot.label.setVisible(key in used)
            slot.box.setVisible(key in used)
            slot.label.setText(slot_name(key, kind) + ":")
        bonded = "bonded_length" in used
        self.whole_length.setVisible(bonded)
        whole = self.whole_length.isChecked()
        self.parameter_rows["bonded_length"].box.setEnabled(not whole)
        self.parameter_rows["bonded_length"].box.setToolTip(tr("Bonded along its whole length") if whole else "")
        simple = kind == BoltType.SIMPLE
        for widget in (self.use_efficiency, self.efficiency, self.use_shear, self.shear):
            widget.setVisible(not simple)
        self.efficiency.setEnabled(item.use_efficiency)
        self.efficiency.setToolTip("" if item.use_efficiency else tr("Only when the orientation efficiency is used"))
        self.shear.setEnabled(item.use_shear)
        self.shear.setToolTip("" if item.use_shear else tr("Only when the shear capacity is used"))
        self.user_table.setVisible(kind == BoltType.USER_DEFINED)
        # B11; without the choice (RF-25) there is nothing to explain
        self.passive_note.setVisible(self._application and not item.active)
        self.picture.setPixmap(bolt_picture(kind))
        self.picture.setToolTip(bolt_type_name(kind))

    def updated(self) -> None:
        self._show_kind()
        self._draw()

    # ---- the diagram (RF-14)
    def diagram(self):
        """The force diagram of the property shown: distances from the head (m), capacities (kN) and failure
        modes, at 201 points along the bolt of the diagram."""

        x, result = self._diagram()
        return x, result.capacity[0], result.failure[0]

    def _diagram(self):
        item = self.current()
        length = self.diagram_length.internal_value()
        x = np.linspace(0.0, length, _POINTS)
        return x, force_diagram(int(item.kind), item.values(), length, x, item.table_array())

    def _draw(self, *_args) -> None:
        if self.current() is None or not hasattr(self, "chart"):
            return
        x, result = self._diagram()
        capacity, failure = result.capacity[0], result.failure[0]
        if not result.valid[0]:
            self.chart.set_message(code_text(int(result.code[0])))
            return
        units = self.units
        shown_x = np.array([units.shown(v, Quantity.LENGTH) for v in x])
        shown_y = np.array([units.shown(v, Quantity.FORCE) for v in capacity])
        series, named = [], set()
        start = 0
        for end in range(1, len(x) + 1):
            if end == len(x) or failure[end] != failure[start]:
                mode = BoltFailure(int(failure[start]))
                label = failure_name(mode) if mode not in named else ""
                named.add(mode)
                stop = min(end + 1, len(x))  # joined to the next stretch
                series.append((label, shown_x[start:stop], shown_y[start:stop], _FAILURE_COLOURS[mode]))
                start = end
        self.chart.plot(series, tr("Distance from the head") + f" ({units.symbol(Quantity.LENGTH)})",
                        tr("Tensile capacity") + f" ({units.symbol(Quantity.FORCE)})")


class BoltPropertiesDialog(EditorDialog):
    """The bolt properties in a dialog that is not modal: ``applied`` gives the properties (RF-3, RF-4);
    ``factor_uses`` as :class:`BoltPropertiesEditor`."""

    def __init__(self, bolts: Sequence[BoltProperty] = (), parent=None, *, units: Units | None = None,
                 used: Iterable[str] | None = None, standard: DesignStandard = NONE,
                 application: bool = True, factor_uses: FactorUses | None = None) -> None:
        editor = BoltPropertiesEditor(bolts, units=units, used=used, standard=standard, application=application,
                                      factor_uses=factor_uses)
        super().__init__(editor, lambda: tr("Bolt properties"), parent)


__all__ = ["DIAGRAM_LENGTH", "BoltPropertiesDialog", "BoltPropertiesEditor", "UserBoltTable", "bolt_picture",
           "bolt_type_name", "efficiency_name", "failure_name"]
