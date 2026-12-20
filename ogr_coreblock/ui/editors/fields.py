# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The pieces every editor shares (spec 016, RF-1–RF-4, RF-22, RF-23; B6, B8).

* :class:`ValueBox`, the number box of OGR-GUI with the unit of the user next to the number, that
  selects its text on entering, undoes with Escape only what was written in it and says why its value
  is not valid while it is written;
* :class:`EditorDialog`, a dialog that is not modal around an editor: Apply, OK and Cancel, OK and
  Apply grey with the reason while the editor has a bad datum, Enter that only confirms a cell being
  edited, Escape that closes only the active editor;
* :class:`ColourButton`, the colour of a property, from the palette of the views or any other;
* :func:`live`, one listener of the language for every editor alive.
"""

from __future__ import annotations

import math
import weakref

import shiboken6
from ogr_ui.disabled_reasons import gate
from ogr_ui.dialog_size import hold_buttons
from ogr_ui.i18n import on_language_changed, tr
from ogr_ui.numbers import read_number
from ogr_ui.themes import theme_color
from ogr_ui.widgets import NumberBox
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QMenu,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.units import Quantity

from ..colours import BLOCK_PALETTE
from ..entry_selection import EntrySelection
from .display import Units, format_cell

# ------------------------------------------------------------ the language, live (RF-23)

_LIVE: "weakref.WeakSet" = weakref.WeakSet()


def _retranslate_all(_language: str) -> None:
    # OGR-GUI stops at the first listener that fails: a widget whose Qt side is gone is dropped here
    for widget in list(_LIVE):
        if not shiboken6.isValid(widget):
            _LIVE.discard(widget)
            continue
        widget.retranslate()


on_language_changed(_retranslate_all)  # one listener for all the editors alive (rule 5)


def live(widget) -> None:
    """Have ``widget.retranslate()`` called when the language changes, for as long as it lives."""

    _LIVE.add(widget)


# ------------------------------------------------------------ the number box (RF-1, RF-2, B8)

#: what an infinite end of a range is in the box (a spin box needs a finite one)
_BIG = 1e15


class ValueBox(NumberBox):
    """A number with the unit of the user next to it (RF-1), in the internal unit for the program.

    It shows what it holds with up to 8 decimals and no trailing zeros, and gives back the internal value
    it was given while that is what it shows (RF-30), so going through a box never rounds a datum (the
    decimals of spec 012 are those of the results). ``minimum`` and ``maximum`` are internal; an open end (``include_…`` false: φ < 90°, JCS > 0) is said in line. ``power`` is
    that of a compound unit (the a of the power curve: 1 − b), whose symbol takes ``compound``
    (``"^(1−b)"``). It selects its text on entering and
    gives Escape back only when nothing is left to undo in it (B8)."""

    #: the reason its value is not valid, empty when it is, each time it changes
    reason_changed = Signal(str)

    def __init__(self, parent=None, *, quantity: Quantity = Quantity.DIMENSIONLESS, units: Units | None = None,
                 minimum: float = -math.inf, maximum: float = math.inf, include_minimum: bool = True,
                 include_maximum: bool = True, power: float = 1.0, compound: str = "") -> None:
        super().__init__(parent)
        self._quantity = quantity
        self._compound = compound
        self._units = units or Units()
        self._power = float(power)
        self._range = (float(minimum), float(maximum), bool(include_minimum), bool(include_maximum))
        self._reason = ""
        # RF-30: the internal value last loaded and the number it showed; while the box shows that
        # number, it gives that value back as it was, not the number converted back
        self._internal: float | None = None
        self._loaded_shown = math.nan
        self.setDecimals(8)
        self.setAccelerated(True)
        self._apply_units()
        self._committed = self.value()
        self.lineEdit().textChanged.connect(self._check)
        # Qt writes a value set from code into the line edit with its signals blocked
        self.valueChanged.connect(self._check)
        self.editingFinished.connect(self._commit)
        self._entry = EntrySelection(self)
        live(self)

    # ---- units
    def _shown(self, value: float) -> float:
        if math.isinf(value):
            return math.copysign(_BIG, value)
        return self._units.shown(value, self._quantity, self._power)

    def _apply_units(self) -> None:
        symbol = self._units.symbol(self._quantity) + self._compound
        self.setSuffix("" if not symbol else symbol if symbol == "°" else " " + symbol)
        # spec 016, change of 2026-12-18 (RF-37): the range of Qt is wide, so that a number written out of
        # the domain stays in the box, with its reason, when the box loses the focus or takes Enter (Qt
        # would put back the last acceptable value, with the signals blocked); the domain is kept by
        # _check, and by the arrows, the wheel and a load, which clip to it (_clip)
        blocked = self.blockSignals(True)
        self.setRange(-_BIG, _BIG)
        self.blockSignals(blocked)

    def _domain_shown(self) -> tuple[float, float]:
        """The ends of the domain as the box shows them, lower first."""

        low, high, _, _ = self._range
        ends = (self._shown(low), self._shown(high))
        return min(ends), max(ends)

    def _clip(self, shown: float) -> float:
        low, high = self._domain_shown()
        return min(max(shown, low), high)

    def stepBy(self, steps: int) -> None:  # noqa: N802 (Qt API)
        # the arrows and the wheel stay inside the domain, as when it was the range of Qt (RF-37)
        self.setValue(self._clip(self.value() + steps * self.singleStep()))
        self.selectAll()

    def stepEnabled(self):  # noqa: N802 (Qt API)
        if self.isReadOnly():
            return QAbstractSpinBox.StepEnabledFlag.StepNone
        low, high = self._domain_shown()
        enabled = QAbstractSpinBox.StepEnabledFlag.StepNone
        if self.value() < high:
            enabled |= QAbstractSpinBox.StepEnabledFlag.StepUpEnabled
        if self.value() > low:
            enabled |= QAbstractSpinBox.StepEnabledFlag.StepDownEnabled
        return enabled

    def set_units(self, units: Units) -> None:
        """Show the value in ``units``; the datum does not change."""

        internal = self.internal_value()
        self._units = units
        self._apply_units()
        self.set_internal(internal)

    def set_power(self, power: float) -> None:
        """The power of a compound unit (the a of the power curve: 1 − b)."""

        self._power = float(power)

    def set_range(self, minimum: float, maximum: float, include_minimum: bool = True,
                  include_maximum: bool = True) -> None:
        """A new internal range (RF-2)."""

        self._range = (float(minimum), float(maximum), bool(include_minimum), bool(include_maximum))
        internal = self.internal_value()
        self._apply_units()
        self.set_internal(internal)

    # ---- value
    def internal_value(self) -> float:
        """The value in the internal unit: the one loaded, exactly, while the box shows what the load
        showed (RF-30: going through a box never rounds a datum); else what it shows, converted."""

        if self._internal is not None and self.value() == self._loaded_shown:
            return self._internal
        return self._units.internal(self.value(), self._quantity, self._power)

    def set_internal(self, value: float) -> None:
        """Show the internal ``value``, without emitting ``valueChanged`` (a load is not an edit)."""

        value = float(value)
        shown = self._shown(value)
        clipped = self._clip(shown)  # a load is cut to the domain, as before RF-37
        blocked = self.blockSignals(True)
        self.setValue(clipped)
        self.blockSignals(blocked)
        # kept only if the box shows it, rounded to its decimals, and not cut to its range
        kept = math.isfinite(value) and clipped == shown and self.value() == round(shown, self.decimals())
        self._internal = value if kept else None
        self._loaded_shown = self.value()
        self._committed = self.value()
        self._check()

    def textFromValue(self, value: float) -> str:  # noqa: N802 (Qt API)
        return format_cell(value, self.decimals())

    def _written(self, value: float) -> str:
        return self.textFromValue(value) + self.suffix()

    # ---- inline check (RF-2)
    def _bound(self, value: float) -> str:
        return format_cell(self._shown(value), 8) + self.suffix()

    def _check(self, *_args) -> None:
        text = self.lineEdit().text()
        body = text[:-len(self.suffix())] if self.suffix() and text.endswith(self.suffix()) else text
        reason = ""
        try:
            value = self._units.internal(read_number(body), self._quantity, self._power)
        except ValueError:
            reason = tr("Write a number with a decimal point")
        else:
            low, high, with_low, with_high = self._range
            if value < low or (value == low and not with_low):
                reason = (tr("Must be %s or greater") if with_low else tr("Must be greater than %s")) % self._bound(low)
            elif value > high or (value == high and not with_high):
                reason = (tr("Must be %s or less") if with_high else tr("Must be less than %s")) % self._bound(high)
        self.setToolTip(reason)
        self.setStyleSheet(f"QAbstractSpinBox {{ border: 1px solid {theme_color('error')}; }}" if reason else "")
        if reason != self._reason:
            self._reason = reason
            self.reason_changed.emit(reason)

    def invalid_reason(self) -> str:
        """Why the value written is not valid, or an empty string."""

        return self._reason

    def retranslate(self) -> None:
        self._reason = None  # say it again in the new language
        self._check()

    # ---- focus and Escape (B8)
    def _commit(self) -> None:
        self._committed = self.value()

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        self._committed = self.value()
        self._entry.entered()  # selected after the click, unless a key opened the cell (B8)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.key() == Qt.Key_Escape:
            written = self._written(self._committed)
            if self.lineEdit().text() != written or self.value() != self._committed:
                self.setValue(self._committed)
                self.lineEdit().setText(written)  # Escape undoes the field only (B8)
                self.selectAll()
                event.accept()
                return
            event.ignore()  # nothing to undo here: the dialog around takes it
            return
        super().keyPressEvent(event)


# ------------------------------------------------------------ the dialog (RF-2–RF-4)


def _editing(widget: QWidget) -> bool:
    """Whether a table or list inside ``widget`` has a cell being edited."""

    return any(view.state() == QAbstractItemView.State.EditingState
               for view in widget.findChildren(QAbstractItemView) if view.isVisible())


class EditorDialog(QDialog):
    """An editor in a dialog that is not modal (RF-3), with Apply, OK and Cancel.

    The editor gives ``values()``, ``invalid_reason()`` (an empty string when its data are valid) and a
    signal ``changed``. Apply emits :attr:`applied` with the values and keeps the dialog open; OK
    emits and closes; Cancel and Escape close without emitting (RF-4: the program applies and can
    undo). While the editor has a bad datum, OK and Apply are grey with the reason in their tooltip and
    under the editor (RF-2, B6). ``title`` gives the title in the active language (a function, so that
    it follows a change of language; a text is taken as an English key for ``tr()``).

    It opens with its whole content in view, at least 480 × 320 px and no taller than the screen, and cannot be made
    smaller; then nothing the content does changes its size or moves its buttons: what does not fit scrolls inside
    :attr:`scroll` (``scroll.widget()`` is :attr:`editor`), and the reason and the buttons stay in view below it
    (spec 016, change of 2026-12-20, RF-38: ``hold_buttons`` of OGR-GUI)."""

    #: the values of the editor, to apply
    applied = Signal(object)

    def __init__(self, editor: QWidget, title, parent=None) -> None:
        super().__init__(parent)
        self.setModal(False)
        self.editor = editor
        self._title = title
        self.reason_label = QLabel()
        self.reason_label.setWordWrap(True)
        self.reason_label.setVisible(False)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.buttons.button(QDialogButtonBox.Apply).clicked.connect(self.apply)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(editor, 1)
        layout.addWidget(self.reason_label)
        layout.addWidget(self.buttons)
        # spec 016, RF-38: the editor in a zone that scrolls, measured with every page of its tabs shown when the
        # dialog is first shown, and a line kept for the reason; the reason and the buttons outside it
        self.scroll = hold_buttons(self, editor, QSize(480, 320), reserve=self.reason_label)
        editor.changed.connect(self._gate)
        live(self)
        self.retranslate()

    def retranslate(self) -> None:
        self.setWindowTitle(self._title() if callable(self._title) else tr(self._title))
        self._gate()

    def _gate(self, *_args) -> str:
        reason = self.editor.invalid_reason()
        for which in (QDialogButtonBox.Ok, QDialogButtonBox.Apply):
            button = self.buttons.button(which)
            button.setEnabled(not reason)
            button.setToolTip(reason)
        self.reason_label.setText(reason)
        self.reason_label.setStyleSheet(f"color: {theme_color('error')};")
        self.reason_label.setVisible(bool(reason))
        return reason

    def apply(self) -> bool:
        """Emit the values, if they are valid; whether it did."""

        if self._gate():
            return False
        self.applied.emit(self.editor.values())
        return True

    def accept(self) -> None:
        if self.apply():
            super().accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        # RF-3: Enter in a cell being edited confirms the cell only (Qt hands the key on to the default
        # button of the dialog once the cell has taken it)
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and _editing(self):
            event.accept()
            return
        super().keyPressEvent(event)


# ------------------------------------------------------------ colour (RF-10, RF-13; B4)


def swatch(colour: str, size: int = 14) -> QIcon:
    """A square of ``colour`` with a dark edge, for lists and menus."""

    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(colour))
    painter = QPainter(pixmap)
    painter.setPen(QColor("#404040"))
    painter.drawRect(0, 0, size - 1, size - 1)
    painter.end()
    return QIcon(pixmap)


class ColourButton(QToolButton):
    """The colour of a property: a menu with the palette of the views (Okabe and Ito 2008, the same as
    the 3D view, B4) and «More colours…», a colour dialog that is not modal."""

    colour_changed = Signal(str)

    def __init__(self, colour: str = "#000000", parent=None) -> None:
        super().__init__(parent)
        self._colour = QColor(colour).name()
        self.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(self)
        self._palette = []
        for value in BLOCK_PALETTE:
            action = menu.addAction(swatch(value), "")
            action.setData(value)
            action.triggered.connect(lambda _checked=False, v=value: self.set_colour(v, emit=True))
            self._palette.append(action)
        menu.addSeparator()
        self._more = menu.addAction("")
        self._more.triggered.connect(self.open_colour_dialog)
        self.setMenu(menu)
        live(self)
        self.retranslate()
        self._show()

    def retranslate(self) -> None:
        for action in self._palette:
            action.setText(tr("Colour %s") % action.data())
        self._more.setText(tr("More colours..."))
        self.setToolTip(tr("Colour: %s") % self._colour)

    def _show(self) -> None:
        self.setIcon(swatch(self._colour, 16))
        self.setToolTip(tr("Colour: %s") % self._colour)

    def colour(self) -> str:
        return self._colour

    def set_colour(self, colour: str, emit: bool = False) -> None:
        self._colour = QColor(colour).name()
        self._show()
        if emit:
            self.colour_changed.emit(self._colour)

    def open_colour_dialog(self) -> QColorDialog:
        """The colour dialog, not modal: it does not wait (AGENTS.md)."""

        dialog = QColorDialog(QColor(self._colour), self)
        dialog.setOption(QColorDialog.DontUseNativeDialog, True)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.colorSelected.connect(lambda c: self.set_colour(c.name(), emit=True))
        dialog.open()
        return dialog


def note_label(text: str = "") -> QLabel:
    """A muted note that wraps (a hint, an over-design warning)."""

    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {theme_color('muted')};")
    return label


__all__ = ["ColourButton", "EditorDialog", "ValueBox", "gate", "live", "note_label", "swatch"]
