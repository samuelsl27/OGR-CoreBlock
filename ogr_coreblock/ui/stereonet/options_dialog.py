# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The options dialog of the stereonet, not modal (spec 014, RF-7 and RF-8).

The same options as the context menu, and the axis of the custom grid (trend and plunge, spec 003
RF-13), as the options dialog of the slope reference program. OK and Apply give the options to the
widget; Restore Defaults puts back those of RF-8; Cancel and Escape close without applying.
"""

from __future__ import annotations

from dataclasses import fields

from ogr_ui.i18n import tr
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QLabel,
    QRadioButton,
    QVBoxLayout,
)

from .model import StereonetOptions
from .widget import AngleBox, command_text


#: the radio button of each value of an option
_HEMISPHERE_RADIO = {"lower": "lower_hemisphere", "upper": "upper_hemisphere"}
_GRID_RADIO = {"none": "grid_none", "polar": "grid_polar", "equatorial": "grid_equatorial", "custom": "grid_custom"}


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
