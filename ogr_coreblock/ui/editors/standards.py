# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The design standard and its partial factors (spec 016, RF-16, RF-20, RF-21).

:class:`FactorsTable` shows the partial factors of a standard (spec 009) with their group, name,
symbol and whether they multiply or divide; read-only for a predefined standard and for the tab of the
bolt editor (RF-16), editable for a standard of the user. :class:`DesignStandardEditor` is the list of
standards (none, the four of Eurocode 7, BS 8006-1:2010 section 7, those of the user) with that table, the
warning that the factor of safety becomes an over-design factor, and the commands to add (from a chosen
standard), delete, import and export (``StandardsFile`` of spec 009).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from typing import NamedTuple

from ogr_ui.columns import fit_columns, fit_list, fitter_of
from ogr_ui.disabled_reasons import gate
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.design import FACTORS, NONE, STANDARDS, DesignStandard, FactorError, StandardFileError, \
    StandardsFile

from .fields import EditorDialog, live, note_label
from .model import format_cell
from .reasons import standard_file_text


def standard_name(standard: DesignStandard) -> str:
    """The name of a standard in the active language: a predefined one by its key (the names of spec 009),
    one of the user as it was given."""

    if not standard.predefined:
        return standard.name
    names = {
        "none": tr("No standard"),
        "eurocode_7_da1_c1": tr("Eurocode 7, Design Approach 1, Combination 1"),
        "eurocode_7_da1_c2": tr("Eurocode 7, Design Approach 1, Combination 2"),
        "eurocode_7_da2": tr("Eurocode 7, Design Approach 2"),
        "eurocode_7_da3": tr("Eurocode 7, Design Approach 3"),
        "bs_8006_1_2010_section_7": tr("BS 8006-1:2010, Section 7 (reinforced slopes)"),
    }
    return names.get(standard.name, standard.name)


def group_name(group: str) -> str:
    """The name of a group of partial factors (spec 009)."""

    names = {
        "permanent_actions": tr("Permanent actions"), "variable_actions": tr("Variable actions"),
        "material_parameters": tr("Material parameters"), "resistance": tr("Resistance"),
        "anchorage": tr("Anchorage"), "seismic": tr("Seismic"), "water": tr("Water"),
        "shotcrete": tr("Shotcrete"),
    }
    return names.get(group, group)


def factor_name(key: str) -> str:
    """The name of a partial factor (spec 009)."""

    names = {
        "permanent_unfavourable": tr("Unfavourable"), "permanent_favourable": tr("Favourable"),
        "variable_unfavourable": tr("Unfavourable"), "variable_favourable": tr("Favourable"),
        "effective_cohesion": tr("Effective cohesion"),
        "shearing_resistance": tr("Coefficient of shearing resistance"),
        "weight_density": tr("Weight density"), "shear_strength_other_models": tr("Shear strength (other models)"),
        "earth_resistance": tr("Earth resistance"), "anchorage_tensile_and_plate": tr("Tensile and plate strength"),
        "anchorage_bond": tr("Bond strength"), "anchorage_shear": tr("Shear strength"),
        "seismic_coefficient": tr("Seismic coefficient"), "water_pressure": tr("Water pressure"),
        "shotcrete_shear_strength": tr("Shotcrete shear strength"),
    }
    return names.get(key, key)


#: the factors of the anchorage, those that act on a bolt (spec 009, RF-13)
ANCHORAGE = tuple(i for i, info in enumerate(FACTORS) if info.group == "anchorage")


#: what a program says each partial factor acts on (RF-34): by the key of ``FACTORS``, a function that gives the
#: text in the active language
FactorUses = Mapping[str, Callable[[], str]]


class FactorsTable(QTableWidget):
    """The partial factors ``rows`` (their slots, all by default) of a standard: group, factor, symbol,
    «×» or «÷» and value (RF-16, RF-20). Only the values are edited, and only when ``set_editable``.

    ``factor_uses`` (RF-34 to RF-36, change of 2026-12-17 (2)): what the program says each factor acts on, a
    function per key of ``FACTORS`` that gives the text in the active language, called again on ``retranslate``.
    Its text is the tooltip of the cells of its row («×»/«÷» keeps its own) and, for the chosen row, the text
    of :attr:`use_note`, a line that wraps and asks for no width, which the editor puts under the table.
    Without it the table is as before and :attr:`use_note` stays hidden; a key without a function has no text."""

    #: a value was edited
    edited = Signal()

    def __init__(self, rows: Sequence[int] | None = None, parent=None, *,
                 factor_uses: FactorUses | None = None) -> None:
        super().__init__(parent)
        self._rows = tuple(range(len(FACTORS))) if rows is None else tuple(rows)
        self._standard = NONE
        self._editable = False
        self._filling = False
        self._uses = dict(factor_uses) if factor_uses is not None else None
        self._use_texts = [""] * len(self._rows)
        #: the line of what the chosen factor acts on (RF-34): for the editor to put under the table
        self.use_note = note_label()
        self.use_note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        # as wide as the layout gives it and as high as its lines there: it never widens the dialog (RF-31, RF-32)
        policy = QSizePolicy(QSizePolicy.Ignored, QSizePolicy.Minimum)
        policy.setHeightForWidth(True)
        self.use_note.setSizePolicy(policy)
        if self._uses is None:
            self.use_note.hide()  # RF-36: no line
        self.setColumnCount(5)
        self.setRowCount(len(self._rows))
        self.verticalHeader().setVisible(False)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        # each column as wide as its title and its cells, what is left over shared (RF-32)
        fit_columns(self)
        self.itemChanged.connect(self._changed)
        self.currentCellChanged.connect(self._show_use)
        self.retranslate()

    def retranslate(self) -> None:
        self.setHorizontalHeaderLabels([tr("Group"), tr("Partial factor"), tr("Symbol"), tr("Acts"), tr("Value")])
        self._fill()  # asks the program for its texts again, in the language now active (RF-35)

    def editable(self) -> bool:
        return self._editable

    def set_editable(self, editable: bool) -> None:
        self._editable = bool(editable)
        self._fill()

    def set_standard(self, standard: DesignStandard) -> None:
        self._standard = standard
        self._fill()

    def _use_text(self, key: str) -> str:
        function = self._uses.get(key) if self._uses is not None else None
        return function() if function is not None else ""

    def _fill(self) -> None:
        self._filling = True
        self._use_texts = [self._use_text(FACTORS[slot].key) for slot in self._rows]
        for row, slot in enumerate(self._rows):
            info = FACTORS[slot]
            cells = (group_name(info.group), factor_name(info.key), info.symbol, "÷" if info.divides else "×",
                     format_cell(self._standard.factors[slot], 8))
            for column, text in enumerate(cells):
                item = self.item(row, column)
                if item is None:
                    item = QTableWidgetItem()
                    self.setItem(row, column, item)
                item.setText(text)
                flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
                if column == 4 and self._editable:
                    flags |= Qt.ItemIsEditable
                item.setFlags(flags)
                if column == 3:
                    item.setToolTip(tr("Divides the value it acts on") if info.divides
                                    else tr("Multiplies the value it acts on"))
                    item.setTextAlignment(Qt.AlignCenter)
                else:
                    item.setToolTip(self._use_texts[row])
        self._filling = False
        self._show_use()
        self._hold_width()

    def _show_use(self, *_args) -> None:
        """The line under the table: what the chosen factor acts on, or a hint to choose one (RF-34, RF-36)."""

        if self._uses is None:
            return
        row = self.currentRow()
        self.use_note.setText(self._use_texts[row] if 0 <= row < len(self._use_texts)
                              else tr("Choose a partial factor to see what it acts on"))
        # two lines at least, so that the table does not jump as the row changes
        self.use_note.setMinimumHeight(2 * self.use_note.fontMetrics().lineSpacing())

    def _hold_width(self) -> None:
        """No narrower than its columns, as the fitter measures them: the dialog opens with every factor whole
        and without a scroll bar (RF-32)."""

        fitter = fitter_of(self)
        if fitter is None:
            return
        fitter.changed()
        width = fitter.content_width()
        self.setMinimumWidth(width + self.verticalScrollBar().sizeHint().width() + 2 * self.frameWidth())

    def showEvent(self, event) -> None:  # noqa: N802 (Qt API)
        # once polished, with the padding of the theme: the fitter has measured again by now (its filter runs
        # first), and the dialog takes its size after its children are shown
        self._hold_width()
        super().showEvent(event)

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.StyleChange):
            self._hold_width()

    def _changed(self, item) -> None:
        if not self._filling and item.column() == 4:
            self.edited.emit()

    def values(self) -> dict[str, float | str]:
        """The values written, by the key of their factor; a text that is not a number stays a text."""

        from ogr_ui.numbers import read_number

        out = {}
        for row, slot in enumerate(self._rows):
            text = self.item(row, 4).text()
            try:
                out[FACTORS[slot].key] = read_number(text)
            except ValueError:
                out[FACTORS[slot].key] = text
        return out

    def invalid_reason(self) -> str:
        """Why a value written is not a partial factor (spec 009, RF-7), or an empty string."""

        values = self.values()
        for row, slot in enumerate(self._rows):
            key = FACTORS[slot].key
            value = values[key]
            name = group_name(FACTORS[slot].group) + ", " + factor_name(key)
            if isinstance(value, str) or DesignStandard.invalid_factor({key: value}) is not None:
                if isinstance(value, str) or not math.isfinite(value):
                    return tr("%s: write a number with a decimal point") % name
                if FACTORS[slot].zero_allowed:
                    return tr("%s: must be 0 or greater") % name
                return tr("%s: must be greater than 0") % name
        return ""


# ------------------------------------------------------------ the editor of standards (RF-20, RF-21)


#: the narrowest the list of standards is, whatever its names (RF-31)
LIST_WIDTH = 220


class StandardChoice(NamedTuple):
    """What the editor of standards gives (RF-4): the ``standards`` of the user and the one ``selected``."""

    standards: tuple[DesignStandard, ...]
    selected: DesignStandard


class DesignStandardEditor(QWidget):
    """The design standards (RF-20, RF-21): the predefined ones of spec 009 and ``standards``, those of the
    user; ``selected`` is the name (or key) of the active one. ``factor_uses``: what the program says each factor
    acts on, under the table of factors (:class:`FactorsTable`, RF-34 to RF-36)."""

    changed = Signal()

    def __init__(self, standards: Sequence[DesignStandard] = (), selected: str = "none", parent=None, *,
                 factor_uses: FactorUses | None = None) -> None:
        super().__init__(parent)
        self._user = [s for s in standards if not s.predefined]
        self._draft_reason = ""
        self._loading = False
        self.list = QListWidget()
        self.list.setMinimumWidth(LIST_WIDTH)
        self.base_combo = QComboBox()
        self._base_label = QLabel()
        self.name = QLineEdit()
        self._name_label = QLabel()
        self.over_design_note = note_label()
        self.factors = FactorsTable(factor_uses=factor_uses)
        self.factors.setMinimumHeight(300)  # most of the fifteen factors in sight
        self.message_label = QLabel()
        self.message_label.setWordWrap(True)
        self._actions: dict[str, QAction] = {}
        for key, slot in (("add", self.add), ("delete", self.delete),
                          ("import", lambda: self.open_file_dialog("import")),
                          ("export", lambda: self.open_file_dialog("export"))):
            action = QAction(self)
            action.triggered.connect(lambda _c=False, s=slot: s())
            self._actions[key] = action
        bar = QHBoxLayout()
        bar.setSpacing(2)
        for key in self._actions:
            button = QToolButton()
            button.setDefaultAction(self._actions[key])
            button.setToolButtonStyle(Qt.ToolButtonTextOnly)
            bar.addWidget(button)
        bar.addStretch(1)
        base = QHBoxLayout()
        base.addWidget(self._base_label)
        base.addWidget(self.base_combo, 1)
        left = QVBoxLayout()
        left.addWidget(self.list, 1)
        left.addLayout(base)
        left.addLayout(bar)
        left.addWidget(self.message_label)
        form = QFormLayout()
        form.addRow(self._name_label, self.name)
        right = QVBoxLayout()
        right.addLayout(form)
        right.addWidget(self.over_design_note)
        right.addWidget(self.factors, 1)
        right.addWidget(self.factors.use_note)  # hidden without factor_uses (RF-36)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(left, 0)
        layout.addLayout(right, 1)
        self.list.currentRowChanged.connect(self._show)
        self.name.textChanged.connect(self._edited)
        self.factors.edited.connect(self._edited)
        self._fill()
        # as wide as its longest name (never less than LIST_WIDTH) and each whole in its tooltip, measured
        # again as the names, the language, the letter or the style change (RF-31, RF-33)
        fit_list(self.list)
        names = [s.name for s in self._all()]
        self.list.setCurrentRow(names.index(selected) if selected in names else 0)
        live(self)
        self.retranslate()

    # ---- texts (RF-23)
    def retranslate(self) -> None:
        texts = {"add": tr("Add"), "delete": tr("Delete"), "import": tr("Import..."), "export": tr("Export...")}
        for key, action in self._actions.items():
            action.setText(texts[key])
        self._base_label.setText(tr("Start from:"))
        self._name_label.setText(tr("Name:"))
        self.over_design_note.setText(tr("With a design standard the factor of safety is an over-design factor: "
                                         "it must be greater than 1."))
        self.factors.retranslate()
        self._fill()
        self._show_current()

    # ---- the standards
    def _all(self) -> list[DesignStandard]:
        return list(STANDARDS.values()) + self._user

    def _fill(self) -> None:
        row = self.list.currentRow()
        blocked = self.list.blockSignals(True)
        self.list.clear()
        for standard in self._all():
            self.list.addItem(QListWidgetItem(standard_name(standard)))
        self.list.setCurrentRow(max(row, 0))
        self.list.blockSignals(blocked)
        base = self.base_combo.currentIndex()
        self.base_combo.clear()
        for standard in self._all():
            self.base_combo.addItem(standard_name(standard))
        self.base_combo.setCurrentIndex(max(base, 0))

    def current(self) -> DesignStandard:
        return self._all()[max(self.list.currentRow(), 0)]

    def values(self) -> StandardChoice:
        return StandardChoice(tuple(self._user), self.current())

    def _show(self, *_args) -> None:
        self._draft_reason = ""
        self._show_current()
        self.changed.emit()

    def _show_current(self) -> None:
        standard = self.current()
        self._loading = True
        self.name.setText(standard_name(standard))
        self._loading = False
        self.name.setEnabled(not standard.predefined)
        self.name.setToolTip(tr("A predefined standard cannot be changed: add one from it") if standard.predefined
                             else "")
        self.factors.set_editable(not standard.predefined)
        self.factors.set_standard(standard)
        self.over_design_note.setVisible(standard.over_design)
        self._gate()

    def _edited(self, *_args) -> None:
        """A name or a factor of the standard of the user shown changed: keep it if it is valid."""

        if self._loading:
            return
        index = self.list.currentRow() - len(STANDARDS)
        if index < 0:
            return
        self._draft_reason = self.factors.invalid_reason() or self._name_problem(index)
        if not self._draft_reason:
            factors = self.factors.values()
            try:
                standard = DesignStandard(self.name.text().strip(), tuple(factors[i.key] for i in FACTORS))
            except (FactorError, ValueError):
                self._draft_reason = tr("Give the standard a name")
            else:
                self._user[index] = standard
                self.list.item(self.list.currentRow()).setText(standard.name)
        self.changed.emit()

    def _name_problem(self, index: int) -> str:
        name = self.name.text().strip()
        if not name:
            return tr("Give the standard a name")
        others = [standard_name(s) for s in STANDARDS.values()] + [s.name for s in STANDARDS.values()]
        others += [s.name for i, s in enumerate(self._user) if i != index]
        if name in others:
            return tr("Another standard is called «%s»") % name
        return ""

    def invalid_reason(self) -> str:
        return self._draft_reason

    # ---- commands (RF-21, RF-22)
    def actions(self) -> dict[str, QAction]:
        return dict(self._actions)

    def fill_menu(self, menu) -> None:
        for action in self._actions.values():
            menu.addAction(action)

    def _gate(self) -> None:
        gate(self._actions["delete"], not self.current().predefined, tr("A predefined standard cannot be deleted"))
        gate(self._actions["export"], bool(self._user), tr("There are no standards of the user to export"))
        gate(self._actions["add"], True, "")
        gate(self._actions["import"], True, "")

    def _taken(self) -> list[str]:
        return [s.name for s in self._all()] + [standard_name(s) for s in STANDARDS.values()]

    def add(self) -> DesignStandard:
        """A standard of the user from the one chosen in «Start from» (spec 009, RF-6); it is chosen."""

        base = self._all()[max(self.base_combo.currentIndex(), 0)]
        standard = base.derive(tr("New standard"), self._taken())
        self._user.append(standard)
        self._fill()
        self.list.setCurrentRow(len(self._all()) - 1)
        self.changed.emit()
        return standard

    def delete(self) -> None:
        index = self.list.currentRow() - len(STANDARDS)
        if index < 0:
            return
        del self._user[index]
        self._fill()
        self.list.setCurrentRow(0)
        self._show()

    def import_file(self, path) -> str:
        """Add the standards of a file (spec 009, RF-8, RF-10); an empty string, or why it is refused (then
        nothing is added)."""

        try:
            with open(path, encoding="utf-8") as handle:
                result = StandardsFile.read(handle.read(), self._taken())
        except StandardFileError as error:
            reason = standard_file_text(error.reason)
        except (OSError, UnicodeDecodeError) as error:
            reason = tr("The file cannot be read: %s") % (getattr(error, "strerror", None) or str(error))
        else:
            self._user.extend(result.standards)
            self._fill()
            text = tr("Imported: %d.") % len(result.standards)
            if result.renamed:
                pairs = ", ".join("«%s» → «%s»" % pair for pair in result.renamed)
                text += " " + tr("Renamed: %s.") % pairs
            self.message_label.setText(text)
            self.message_label.setStyleSheet("")
            self._gate()
            self.changed.emit()
            return ""
        self.message_label.setText(reason)
        self.message_label.setStyleSheet(f"color: {theme_color('error')};")
        return reason

    def export_file(self, path) -> None:
        """Write the standards of the user to a file (spec 009, RF-8)."""

        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(StandardsFile.write(self._user))

    def open_file_dialog(self, key: str) -> QFileDialog:
        """The file dialog of «Import...» or «Export...», not modal: it does not wait (AGENTS.md)."""

        dialog = QFileDialog(self, tr("Import...") if key == "import" else tr("Export..."))
        dialog.setNameFilter(tr("Design standards (*.json)"))
        dialog.setDefaultSuffix("json")
        dialog.setOption(QFileDialog.DontUseNativeDialog, True)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        if key == "import":
            dialog.setFileMode(QFileDialog.ExistingFile)
            dialog.fileSelected.connect(self.import_file)
        else:
            dialog.setAcceptMode(QFileDialog.AcceptSave)
            dialog.fileSelected.connect(self.export_file)
        dialog.open()
        return dialog


class DesignStandardDialog(EditorDialog):
    """The design standards in a dialog that is not modal: ``applied`` gives a :class:`StandardChoice`;
    ``factor_uses`` as :class:`DesignStandardEditor`."""

    def __init__(self, standards: Sequence[DesignStandard] = (), selected: str = "none", parent=None, *,
                 factor_uses: FactorUses | None = None) -> None:
        super().__init__(DesignStandardEditor(standards, selected, factor_uses=factor_uses),
                         lambda: tr("Design standard"), parent)
