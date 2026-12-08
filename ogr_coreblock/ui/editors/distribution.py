# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The editor of a statistical distribution (spec 016, RF-18, RF-19).

The kind, the mean, the standard deviation and the relative limits of a datum (spec 010), the absolute
limits beside them, «3σ», and the truncated density between the limits with the mean marked. The
limits, the density and «3σ» are the core's (``check_distribution``, ``distribution_density``,
``three_sigma``); a code of the core is said next to the field at fault and leaves the chart empty
with it (RF-19). The values are in the internal unit of the datum; the editor shows them in the unit
of the user (RF-1).
"""

from __future__ import annotations

import numpy as np
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ogr_coreblock.orientation import Code
from ogr_coreblock.statistics import DISTRIBUTIONS, Distribution, check_distribution, distribution_density, \
    three_sigma
from ogr_coreblock.units import Quantity

from ..colours import BLOCK_PALETTE
from .chart import Chart
from .fields import EditorDialog, ValueBox, live
from .model import DistributionValue, Units
from .reasons import code_text

#: the field each code of the core is about (RF-19)
_FIELD_OF_CODE = {
    Code.STANDARD_DEVIATION_INVALID: "std",
    Code.BETA_MOMENTS_INVALID: "std",
    Code.MEAN_NOT_POSITIVE: "mean",
    Code.TRIANGULAR_MODE_OUTSIDE: "mean",
    Code.DISTRIBUTION_PARAMETER_NOT_FINITE: "mean",
    Code.RELATIVE_LIMIT_NEGATIVE: "relative_minimum",
    Code.TRUNCATION_EMPTY: "relative_minimum",
}
#: points of the density drawn
_POINTS = 201


def distribution_name(kind: Distribution) -> str:
    """The name of a kind of distribution in the active language (the names of spec 010)."""

    names = {
        Distribution.NONE: tr("No distribution"), Distribution.NORMAL: tr("Normal"), Distribution.UNIFORM: tr("Uniform"),
        Distribution.TRIANGULAR: tr("Triangular"), Distribution.BETA: tr("Beta"),
        Distribution.EXPONENTIAL: tr("Exponential"), Distribution.LOGNORMAL: tr("Lognormal"),
        Distribution.GAMMA: tr("Gamma"),
    }
    return names[Distribution(kind)]


class DistributionEditor(QWidget):
    """The distribution of one datum (RF-18, RF-19).

    ``quantity`` is that of the datum (its unit; ``power`` and ``compound`` those of a compound unit, as
    :class:`~.fields.ValueBox`), ``label`` its name in the active language (the title of the axis),
    ``mean_fixed`` keeps the mean as given (the datum's own value, grey with its reason)."""

    changed = Signal()

    def __init__(self, value: DistributionValue = DistributionValue(), parent=None, *,
                 quantity: Quantity = Quantity.DIMENSIONLESS, units: Units | None = None, label: str = "",
                 mean_fixed: bool = False, power: float = 1.0, compound: str = "") -> None:
        super().__init__(parent)
        self._quantity = quantity
        self._power = power
        self._compound = compound
        self._units = units or Units()
        self._label = label
        self._mean_fixed = mean_fixed
        self._loading = False
        self.kind = QComboBox()
        unit = {"quantity": quantity, "units": self._units, "power": power, "compound": compound}
        self.mean = ValueBox(**unit)
        self.std = ValueBox(minimum=0.0, **unit)
        self.relative_minimum = ValueBox(minimum=0.0, **unit)
        self.relative_maximum = ValueBox(minimum=0.0, **unit)
        self.three_sigma_button = QPushButton()
        self.minimum_label, self.maximum_label = QLabel(), QLabel()
        self.reasons = {key: QLabel() for key in ("kind", "mean", "std", "relative_minimum", "relative_maximum")}
        for reason in self.reasons.values():
            reason.setWordWrap(True)
        self._labels = {key: QLabel() for key in ("kind", "mean", "std", "relative_minimum", "relative_maximum")}
        self.chart = Chart()

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        rows = (("kind", self.kind), ("mean", self.mean), ("std", self.std),
                ("relative_minimum", self.relative_minimum), ("relative_maximum", self.relative_maximum))
        for row, (key, widget) in enumerate(rows):
            grid.addWidget(self._labels[key], row, 0)
            grid.addWidget(widget, row, 1)
            grid.addWidget(self.reasons[key], row, 3)
        grid.addWidget(self.three_sigma_button, 2, 2)
        grid.addWidget(self.minimum_label, 3, 2)
        grid.addWidget(self.maximum_label, 4, 2)
        grid.setColumnStretch(3, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(grid)
        layout.addWidget(self.chart, 1)

        for kind in DISTRIBUTIONS:
            self.kind.addItem("", kind)
        self.kind.currentIndexChanged.connect(self._update)
        for box in (self.mean, self.std, self.relative_minimum, self.relative_maximum):
            box.valueChanged.connect(self._update)
            box.reason_changed.connect(self._update)
        self.three_sigma_button.clicked.connect(self.apply_three_sigma)
        live(self)
        self.set_value(value)
        self.retranslate()

    # ---- texts (RF-23)
    def retranslate(self) -> None:
        for index in range(self.kind.count()):
            self.kind.setItemText(index, distribution_name(self.kind.itemData(index)))
        texts = {"kind": tr("Distribution:"), "mean": tr("Mean:"), "std": tr("Std. Dev.:"),
                 "relative_minimum": tr("Rel. min:"), "relative_maximum": tr("Rel. max:")}
        for key, label in self._labels.items():
            label.setText(texts[key])
        self.three_sigma_button.setText(tr("3σ"))
        self.three_sigma_button.setToolTip(tr("Both relative limits three standard deviations from the mean"))
        self._update()

    # ---- values
    def set_units(self, units: Units) -> None:
        self._units = units
        for box in (self.mean, self.std, self.relative_minimum, self.relative_maximum):
            box.set_units(units)
        self._update()

    def set_value(self, value: DistributionValue) -> None:
        """Show ``value`` (internal units)."""

        self._loading = True
        self.kind.setCurrentIndex(max(self.kind.findData(Distribution(value.kind)), 0))
        self.mean.set_internal(value.mean)
        self.std.set_internal(value.std)
        self.relative_minimum.set_internal(value.relative_minimum)
        self.relative_maximum.set_internal(value.relative_maximum)
        self._loading = False
        self._update()

    def value(self) -> DistributionValue:
        """The distribution shown, in internal units."""

        return DistributionValue(Distribution(self.kind.currentData()), self.mean.internal_value(),
                                 self.std.internal_value(), self.relative_minimum.internal_value(),
                                 self.relative_maximum.internal_value())

    def values(self) -> DistributionValue:
        return self.value()

    def apply_three_sigma(self) -> None:
        """Both relative limits three standard deviations from the mean (spec 010, RF-5)."""

        value = self.value()
        result = three_sigma(int(value.kind), value.params)
        if not result.valid[0]:
            self._update()
            return
        params = result.params[0]
        self._loading = True
        self.relative_minimum.set_internal(params[2])
        self.relative_maximum.set_internal(params[3])
        self._loading = False
        self._update()

    # ---- checks and chart (RF-18, RF-19)
    def _field_reason(self) -> tuple[str, str]:
        """The field at fault and its reason, or two empty strings."""

        for key, box in (("mean", self.mean), ("std", self.std), ("relative_minimum", self.relative_minimum),
                         ("relative_maximum", self.relative_maximum)):
            if box.isEnabled() and box.invalid_reason():
                return key, box.invalid_reason()
        value = self.value()
        check = check_distribution(int(value.kind), value.params)
        if check.valid[0]:
            return "", ""
        code = Code(int(check.code[0]))
        return _FIELD_OF_CODE.get(code, "kind"), code_text(code)

    def invalid_reason(self) -> str:
        return self._field_reason()[1]

    def _gate(self, kind: Distribution) -> None:
        info = DISTRIBUTIONS[kind]
        no_std = tr("This distribution has no standard deviation")
        fixed = tr("No distribution: the datum is its mean")
        self.std.setEnabled(info.uses_std)
        self.std.setToolTip("" if info.uses_std else fixed if kind == Distribution.NONE else no_std)
        for box in (self.relative_minimum, self.relative_maximum):
            box.setEnabled(kind != Distribution.NONE)
            box.setToolTip(fixed if kind == Distribution.NONE else "")
        sigma = info.uses_std or kind == Distribution.EXPONENTIAL
        self.three_sigma_button.setEnabled(sigma)
        if not sigma:
            self.three_sigma_button.setToolTip(fixed if kind == Distribution.NONE else no_std)
        else:
            self.three_sigma_button.setToolTip(tr("Both relative limits three standard deviations from the mean"))
        self.mean.setEnabled(not self._mean_fixed)
        if self._mean_fixed:
            self.mean.setToolTip(tr("The mean is the value of the datum"))

    def _update(self, *_args) -> None:
        if self._loading:
            return
        kind = Distribution(self.kind.currentData())
        self._gate(kind)
        field, reason = self._field_reason()
        for key, label in self.reasons.items():
            label.setText(reason if key == field else "")
            label.setStyleSheet(f"color: {theme_color('error')};")
        value = self.value()
        check = check_distribution(int(kind), value.params)
        units, q = self._units, self._quantity
        if check.valid[0]:
            self.minimum_label.setText(tr("Minimum: %s") % self._text(check.minimum[0]))
            self.maximum_label.setText(tr("Maximum: %s") % self._text(check.maximum[0]))
        else:
            self.minimum_label.setText(tr("Minimum: %s") % "—")
            self.maximum_label.setText(tr("Maximum: %s") % "—")
        if reason:
            self.chart.set_message(reason)
        elif kind == Distribution.NONE:
            self.chart.set_message(tr("No distribution: the datum is its mean"))
        else:
            self._draw(value, check.minimum[0], check.maximum[0])
        self.changed.emit()

    def _shown(self, value: float) -> float:
        return self._units.shown(value, self._quantity, self._power)

    def _text(self, value: float) -> str:
        """An internal value with its unit, as a box writes it."""

        if self._power == 1.0 and not self._compound:
            return self._units.text(value, self._quantity)
        return self.mean.textFromValue(self._shown(value)) + self.mean.suffix()

    def _draw(self, value: DistributionValue, low: float, high: float) -> None:
        x = np.linspace(low, high, _POINTS)
        density = distribution_density(int(value.kind), value.params, x)
        units, q = self._units, self._quantity
        # a density per internal unit is k per unit shown, k the internal value of one unit shown
        per_unit = units.internal(1.0, q, self._power)
        shown = np.array([self._shown(v) for v in x])
        symbol = units.symbol(q) + self._compound
        name = self._label or tr("Value")
        xlabel = f"{name} ({symbol})" if symbol else name
        self.chart.plot([("", shown, density.pdf[0] * per_unit, BLOCK_PALETTE[4])], xlabel,
                        tr("Probability density"),
                        marks=[(self._shown(low), theme_color("muted"), tr("Minimum")),
                               (self._shown(value.mean), BLOCK_PALETTE[5], tr("Mean")),
                               (self._shown(high), theme_color("muted"), tr("Maximum"))])


class DistributionDialog(EditorDialog):
    """The distribution editor in a dialog that is not modal: ``applied`` gives the
    :class:`~.model.DistributionValue` (RF-3, RF-4)."""

    def __init__(self, value: DistributionValue = DistributionValue(), parent=None, *,
                 quantity: Quantity = Quantity.DIMENSIONLESS, units: Units | None = None, label: str = "",
                 mean_fixed: bool = False, power: float = 1.0, compound: str = "") -> None:
        editor = DistributionEditor(value, quantity=quantity, units=units, label=label, mean_fixed=mean_fixed,
                                    power=power, compound=compound)
        super().__init__(editor, lambda: tr("Statistical distribution"), parent)
        self.editor.chart.setMinimumSize(360, 220)


__all__ = ["DistributionDialog", "DistributionEditor", "distribution_name"]
