# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The options dialog of the stereonet, not modal (spec 014, RF-7 and RF-8).

The same options as the context menu, the axis of the custom grid (trend and plunge, spec 003
RF-13), as the options dialog of the slope reference program, and the shape and the size of the symbols
of the poles and the intersections (change of 2026-12-25, RF-25). OK and Apply give the options to the
widget; Restore Defaults puts back those of RF-8; Cancel and Escape close without applying.
"""

from __future__ import annotations

from dataclasses import fields

from ogr_ui.i18n import tr
from ogr_ui.widgets import NumberBox
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QLabel,
    QRadioButton,
    QVBoxLayout,
)

from ..entry_selection import EntrySelection
from .model import SYMBOL_SIZES, SYMBOLS, StereonetOptions
from .widget import AngleBox, command_text


#: the radio button of each value of an option
_HEMISPHERE_RADIO = {"lower": "lower_hemisphere", "upper": "upper_hemisphere"}
_GRID_RADIO = {"none": "grid_none", "polar": "grid_polar", "equatorial": "grid_equatorial", "custom": "grid_custom"}


def symbol_text(kind) -> str:
    """The name of a symbol of the model in the active language; None is that each intersection keeps its
    own (RF-23)."""

    return {None: tr("Automatic"), "square": tr("Square"), "triangle": tr("Triangle"), "circle": tr("Circle"),
            "diamond": tr("Diamond"), "cross": tr("Cross"), "plus": tr("Plus sign")}[kind]


class SizeBox(NumberBox):
    """A box of the size of a symbol in px, that selects its text on entering (B8)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setDecimals(1)
        self.setRange(*SYMBOL_SIZES)
        self.setSingleStep(1.0)
        self.setSuffix(" px")
        self._entry = EntrySelection(self)

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        self._entry.entered()  # selected after the click, unless a key came first (B8)


class StereonetOptionsDialog(QDialog):
    """Options of a :class:`~.widget.StereonetWidget`, applied to it with OK or Apply."""

    def __init__(self, widget) -> None:
        super().__init__(widget)
        self._widget = widget
        self.setModal(False)
        self.checks = {key: QCheckBox() for key in ("show_planes", "show_poles", "show_intersections",
                                                   "show_failures", "legend")}
        self.radios = {key: QRadioButton() for key in ("equal_angle", "equal_area", "lower_hemisphere",
                                                       "upper_hemisphere", "grid_none", "grid_polar",
                                                       "grid_equatorial", "grid_custom")}
        self.trend = AngleBox(360.0, wrap=True)
        self.plunge = AngleBox(90.0)
        self.plunge.setRange(-90.0, 90.0)

        self._visibility = QGroupBox()
        visibility = QVBoxLayout(self._visibility)
        for key in self.checks:
            visibility.addWidget(self.checks[key])
        self._projection, self._hemisphere, self._grid = QGroupBox(), QGroupBox(), QGroupBox()
        for box, keys in ((self._projection, ("equal_angle", "equal_area")),
                          (self._hemisphere, ("lower_hemisphere", "upper_hemisphere")),
                          (self._grid, ("grid_none", "grid_polar", "grid_equatorial", "grid_custom"))):
            lay = QVBoxLayout(box)
            group = QButtonGroup(box)
            for key in keys:
                lay.addWidget(self.radios[key])
                group.addButton(self.radios[key])
        self._axis = QFormLayout()
        self._grid.layout().addLayout(self._axis)
        self._trend_label, self._plunge_label = QLabel(), QLabel()
        self._axis.addRow(self._trend_label, self.trend)
        self._axis.addRow(self._plunge_label, self.plunge)
        for key in ("grid_none", "grid_polar", "grid_equatorial", "grid_custom"):
            self.radios[key].toggled.connect(self._gate_axis)

        # change of 2026-12-25 (RF-25): the shape and the size of the symbols
        self._symbols = QGroupBox()
        symbols = QFormLayout(self._symbols)
        self.pole_symbol, self.intersection_symbol = QComboBox(), QComboBox()
        for box, kinds in ((self.pole_symbol, SYMBOLS), (self.intersection_symbol, (None, *SYMBOLS))):
            for kind in kinds:
                box.addItem("", kind)
        self.pole_size, self.intersection_size = SizeBox(), SizeBox()
        self._symbol_labels = {}
        for key in ("pole_symbol", "pole_size", "intersection_symbol", "intersection_size"):
            self._symbol_labels[key] = QLabel()
            symbols.addRow(self._symbol_labels[key], getattr(self, key))

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply
                                        | QDialogButtonBox.RestoreDefaults)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.buttons.button(QDialogButtonBox.Apply).clicked.connect(self.apply)
        self.buttons.button(QDialogButtonBox.RestoreDefaults).clicked.connect(self.restore_defaults)

        grid = QGridLayout()
        grid.setSpacing(8)
        grid.addWidget(self._visibility, 0, 0, 2, 1)
        grid.addWidget(self._projection, 0, 1)
        grid.addWidget(self._hemisphere, 1, 1)
        grid.addWidget(self._grid, 0, 2, 2, 1)
        grid.addWidget(self._symbols, 0, 3, 2, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(8)
        outer.addLayout(grid)
        outer.addWidget(self.buttons)
        self.retranslate()

    def retranslate(self) -> None:
        self.setWindowTitle(tr("Stereonet options"))
        self._visibility.setTitle(tr("Visibility"))
        self._projection.setTitle(tr("Projection"))
        self._hemisphere.setTitle(tr("Hemisphere"))
        self._grid.setTitle(tr("Grid"))
        for key, box in self.checks.items():
            box.setText(command_text(key))
        for key, radio in self.radios.items():
            radio.setText(command_text(key))
        self._trend_label.setText(tr("Axis trend"))
        self._plunge_label.setText(tr("Axis plunge"))
        self._symbols.setTitle(tr("Symbols"))
        for key, text in (("pole_symbol", tr("Pole symbol")), ("pole_size", tr("Pole size")),
                          ("intersection_symbol", tr("Intersection symbol")),
                          ("intersection_size", tr("Intersection size"))):
            self._symbol_labels[key].setText(text)
            getattr(self, key).setAccessibleName(text)
        for box in (self.pole_symbol, self.intersection_symbol):
            for k in range(box.count()):
                box.setItemText(k, symbol_text(box.itemData(k)))
        self.intersection_symbol.setToolTip(tr("Automatic: each intersection keeps its own symbol"))
        self._gate_axis()

    def _gate_axis(self, *_args) -> None:
        custom = self.radios["grid_custom"].isChecked()
        why = "" if custom else tr("Only for the custom grid")
        for box in (self.trend, self.plunge):
            box.setEnabled(custom)  # B6: grey, saying why
            box.setToolTip(why)
            box.setStatusTip(why)

    def load(self, options: StereonetOptions) -> None:
        """Show ``options``."""

        for key in self.checks:
            self.checks[key].setChecked(getattr(options, key))
        self.radios[options.method].setChecked(True)
        self.radios[_HEMISPHERE_RADIO[options.hemisphere]].setChecked(True)
        self.radios[_GRID_RADIO[options.grid]].setChecked(True)
        self.trend.setValue(options.grid_trend % 360.0)
        self.plunge.setValue(options.grid_plunge)
        self.pole_symbol.setCurrentIndex(self.pole_symbol.findData(options.pole_symbol))
        # not findData: Qt does not find an item by None
        self.intersection_symbol.setCurrentIndex((None, *SYMBOLS).index(options.intersection_symbol))
        self.pole_size.setValue(options.pole_size)
        self.intersection_size.setValue(options.intersection_size)
        self.checks["show_failures"].setEnabled(self._widget.data().failures_computed)
        self.checks["show_failures"].setToolTip(
            "" if self._widget.data().failures_computed else tr("No failures to show: compute the analysis first"))
        self._gate_axis()

    def options(self) -> StereonetOptions:
        """The options the dialog shows."""

        values = {key: box.isChecked() for key, box in self.checks.items()}
        values["method"] = "equal_area" if self.radios["equal_area"].isChecked() else "equal_angle"
        values["hemisphere"] = "upper" if self.radios["upper_hemisphere"].isChecked() else "lower"
        values["grid"] = next(grid for grid, key in _GRID_RADIO.items() if self.radios[key].isChecked())
        values["grid_trend"] = self.trend.value()
        values["grid_plunge"] = self.plunge.value()
        values["pole_symbol"] = self.pole_symbol.currentData()
        values["pole_size"] = self.pole_size.value()
        values["intersection_symbol"] = self.intersection_symbol.currentData()
        values["intersection_size"] = self.intersection_size.value()
        names = {f.name for f in fields(StereonetOptions)}
        return StereonetOptions(**{k: v for k, v in values.items() if k in names})

    def apply(self) -> None:
        self._widget.set_options(self.options())

    def accept(self) -> None:
        self.apply()
        super().accept()

    def restore_defaults(self) -> None:
        """Back to the options of RF-8, all of them (not applied until OK or Apply)."""

        self.load(StereonetOptions())
