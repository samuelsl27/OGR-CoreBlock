# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The editor of joint properties (spec 016, RF-10–RF-12).

The list of properties with their colour and, of the chosen one, its name, colour, strength model
(spec 005) with its formula and parameters, the waviness angle and the curve τ–σn, redrawn at every
change, with the instantaneous cohesion and friction where the cursor points. A program adds its own
pages (water, continuity) and, in a probabilistic analysis, each parameter has its distribution and
the cohesion and friction of Mohr-Coulomb their correlation. The curve and the tangent are the core's
(``strength_curve``, ``instantaneous``): nothing is computed here. With the largest angle of
Barton-Bandis the program computes with (spec 005, RF-9), they are drawn as it computes (change of
2026-12-15).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np
from ogr_ui.dialog_size import WrappingCheckBox
from ogr_ui.i18n import tr
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.strength import MODELS, WAVINESS, WAVINESS_FORMULA, StrengthModel, instantaneous, strength_curve
from ogr_coreblock.units import Quantity

from ..colours import BLOCK_PALETTE
from .chart import Chart
from .distribution import DistributionDialog
from .fields import EditorDialog, ValueBox, note_label
from .lists import PropertyEditor
from .model import DistributionValue, JointProperty, Units, quantity_of
from .orientations import distribution_summary
from .reasons import code_text

#: the stresses of the chart by default, in kPa (spec 016, «Decisiones»: [SIN FUENTE])
CHART_RANGE = (0.0, 1000.0)
#: points of the curve drawn
_POINTS = 101
_COMPOUND = "^(1−b)"


def model_name(model: StrengthModel) -> str:
    """The name of a strength model in the active language (the names of spec 005)."""

    names = {StrengthModel.MOHR_COULOMB: tr("Mohr-Coulomb"), StrengthModel.BARTON_BANDIS: tr("Barton-Bandis"),
             StrengthModel.POWER_CURVE: tr("Power curve")}
    return names[StrengthModel(model)]


def parameter_name(key: str) -> str:
    """The name of a parameter of a strength model in the active language (spec 005)."""

    names = {
        "cohesion": tr("Cohesion"), "friction_angle": tr("Friction angle"),
        "tensile_strength": tr("Tensile strength"), "jrc": tr("Joint roughness coefficient"),
        "jcs": tr("Joint wall compressive strength"), "residual_friction_angle": tr("Residual friction angle"),
        "a": tr("Parameter a"), "b": tr("Parameter b"), "d": tr("Parameter d"),
        "waviness_angle": tr("Waviness angle"),
    }
    return names.get(key, key)


class _Parameter:
    """The box of one parameter of a model, its label and its distribution button."""

    def __init__(self, info, units: Units) -> None:
        quantity, compound = quantity_of(info.unit)
        self.info = info
        self.quantity = quantity
        self.compound = _COMPOUND if compound else ""
        self.box = ValueBox(quantity=quantity, units=units, minimum=info.minimum, maximum=info.maximum,
                            include_minimum=info.include_minimum, include_maximum=info.include_maximum,
                            compound=self.compound)
        self.label = QLabel()
        self.button = QToolButton()
        self.button.setToolButtonStyle(Qt.ToolButtonTextOnly)

    def caption(self) -> str:
        name = parameter_name(self.info.key)
        return name if name == self.info.symbol or self.info.key in ("a", "b", "d") else f"{name} ({self.info.symbol})"


def _checked_max_angle(value: float | None) -> float | None:
    """The largest angle of Barton-Bandis as the core takes it (spec 005, RF-9): None, or a number in
    (0°, 90°)."""

    if value is None:
        return None
    value = float(value)
    if not 0.0 < value < 90.0:  # NaN too
        raise ValueError(f"the largest angle of Barton-Bandis must be in (0°, 90°), not {value}")
    return value


class JointPropertiesEditor(PropertyEditor):
    """The joint properties (RF-10–RF-12): ``properties`` are :class:`~.model.JointProperty`; ``used`` the
    keys of those the joints use; ``probabilistic`` shows the distributions; ``max_angle`` the largest
    angle of Barton-Bandis in degrees the program computes with, or None (spec 005, RF-9; change of
    2026-12-15). :meth:`values` gives the properties as edited (RF-4)."""

    def __init__(self, properties: Sequence[JointProperty] = (), parent=None, *, units: Units | None = None,
                 used: Iterable[str] | None = None, probabilistic: bool = False,
                 max_angle: float | None = None) -> None:
        self._max_angle = _checked_max_angle(max_angle)
        self._probed: float | None = None  # the normal stress of the last tangent written
        super().__init__(properties, parent, units=units)
        self._probabilistic = probabilistic
        self._pages: list = []
        self._model_label = QLabel()
        self.model_combo = QComboBox()
        for model in MODELS:
            self.model_combo.addItem("", model)
        self.formula = QLabel()
        self.formula.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.stack = QStackedWidget()
        self._parameters: dict[StrengthModel, list[_Parameter]] = {}
        for model, info in MODELS.items():
            page = QWidget()
            grid = QGridLayout(page)
            grid.setContentsMargins(0, 0, 0, 0)
            rows = []
            for row, parameter in enumerate(info.parameters):
                item = _Parameter(parameter, self.units)
                grid.addWidget(item.label, row, 0)
                grid.addWidget(item.box, row, 1)
                grid.addWidget(item.button, row, 2)
                item.box.valueChanged.connect(self._edited)
                item.box.reason_changed.connect(self._reason_changed)
                item.button.clicked.connect(lambda _c=False, m=model, k=parameter.key: self.edit_distribution(m, k))
                rows.append(item)
            grid.setColumnStretch(1, 1)
            self._parameters[model] = rows
            self.stack.addWidget(page)
        self._waviness = _Parameter(WAVINESS, self.units)
        self.waviness = self._waviness.box
        self.waviness.valueChanged.connect(self._edited)
        self.waviness.reason_changed.connect(self._reason_changed)
        self._waviness.button.clicked.connect(lambda: self.edit_distribution(None, "waviness_angle"))
        b_box = self._parameters[StrengthModel.POWER_CURVE][1].box
        b_box.valueChanged.connect(self._power_of_a)
        self.safety_note = note_label()
        self.correlate = WrappingCheckBox()
        self.correlation = ValueBox(minimum=-1.0, maximum=1.0)
        self.correlate.toggled.connect(self._edited)
        self.correlation.valueChanged.connect(self._edited)
        self.correlation.reason_changed.connect(self._reason_changed)

        self.chart = Chart()
        self.stress_from = ValueBox(quantity=Quantity.STRESS, units=self.units)
        self.stress_to = ValueBox(quantity=Quantity.STRESS, units=self.units)
        self.stress_from.set_internal(CHART_RANGE[0])
        self.stress_to.set_internal(CHART_RANGE[1])
        self.stress_from.valueChanged.connect(self._draw)
        self.stress_to.valueChanged.connect(self._draw)
        self._range_label = QLabel()
        self.readout = QLabel()
        self.readout.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.chart.cursor_moved.connect(self._cursor)

        strength = QWidget()
        form = QGridLayout()
        form.addWidget(self._model_label, 0, 0)
        form.addWidget(self.model_combo, 0, 1)
        form.addWidget(self.formula, 1, 0, 1, 3)
        form.addWidget(self.stack, 2, 0, 1, 3)
        form.addWidget(self._waviness.label, 3, 0)
        form.addWidget(self.waviness, 3, 1)
        form.addWidget(self._waviness.button, 3, 2)
        correlation = QHBoxLayout()
        correlation.addWidget(self.correlate)
        correlation.addWidget(self.correlation)
        form.addLayout(correlation, 4, 0, 1, 3)
        form.addWidget(self.safety_note, 5, 0, 1, 3)
        form.setColumnStretch(1, 1)
        chart_range = QHBoxLayout()
        chart_range.addWidget(self._range_label)
        chart_range.addWidget(self.stress_from)
        chart_range.addWidget(QLabel("–"))
        chart_range.addWidget(self.stress_to)
        chart_range.addStretch(1)
        left = QVBoxLayout()
        left.addLayout(form)
        left.addStretch(1)
        right = QVBoxLayout()
        right.addWidget(self.chart, 1)
        right.addLayout(chart_range)
        right.addWidget(self.readout)
        columns = QHBoxLayout(strength)
        columns.addLayout(left, 0)
        columns.addLayout(right, 1)
        self.tabs = QTabWidget()
        self.tabs.addTab(strength, "")
        detail = QVBoxLayout(self.detail)
        detail.setContentsMargins(0, 0, 0, 0)
        detail.addWidget(self.tabs)

        self.model_combo.currentIndexChanged.connect(self._model_changed)
        self._start()
        if used is not None:
            self.set_used(used)
        self.set_probabilistic(probabilistic)

    # ---- texts (RF-23)
    def retranslate(self) -> None:
        super().retranslate()
        if not hasattr(self, "tabs"):
            return
        self._model_label.setText(tr("Strength model:"))
        for index in range(self.model_combo.count()):
            self.model_combo.setItemText(index, model_name(self.model_combo.itemData(index)))
        for item in self._all_parameters():
            item.label.setText(item.caption() + ":")
        self.correlate.setText(tr("Correlate cohesion and friction angle; coefficient:"))
        self._range_label.setText(tr("Normal stress of the chart:"))
        self.tabs.setTabText(0, tr("Strength"))
        for index, page in enumerate(self._pages, 1):
            self.tabs.setTabText(index, page.title())
        self.safety_note.setText(tr("Cohesion and tensile strength only raise the factor of safety: give them only "
                                    "where they can be relied on."))
        self._show_extras()
        self._draw()

    def kind_reason_texts(self) -> dict[str, str]:
        return {"last": tr("A joint property is always needed"),
                "used": tr("Joints use this property: give them another one first")}

    def new_name(self, number: int) -> str:
        return tr("Joint property %d") % number

    def new_item(self, key: str, name: str, colour: str) -> JointProperty:
        return JointProperty.default(key, name, colour)

    def copied(self, source: JointProperty, target: JointProperty) -> JointProperty:
        return source.replace(key=target.key, name=target.name, colour=target.colour)

    # ---- the boxes
    def _all_parameters(self) -> list[_Parameter]:
        return [p for rows in self._parameters.values() for p in rows] + [self._waviness]

    def parameter_boxes(self, model: StrengthModel) -> list[ValueBox]:
        """The boxes of the parameters of ``model``, in the order of spec 005."""

        return [p.box for p in self._parameters[StrengthModel(model)]]

    def distribution_buttons(self, model: StrengthModel) -> list[QToolButton]:
        return [p.button for p in self._parameters[StrengthModel(model)]]

    def set_units(self, units: Units) -> None:
        """Show the values in ``units`` (RF-1); the properties do not change."""

        super().set_units(units)
        self._loading = True
        for item in self._all_parameters():
            item.box.set_units(units)
        for box in (self.stress_from, self.stress_to):
            box.set_units(units)
        self._loading = False
        self._draw()

    def _power_of_a(self, *_args) -> None:
        b = self._parameters[StrengthModel.POWER_CURVE][1].box.internal_value()
        self._parameters[StrengthModel.POWER_CURVE][0].box.set_power(1.0 - b)

    def load(self, item: JointProperty) -> None:
        self.model_combo.setCurrentIndex(self.model_combo.findData(item.model))
        self.stack.setCurrentIndex(list(MODELS).index(item.model))
        for model, rows in self._parameters.items():
            values = item.parameters[model]
            if model == StrengthModel.POWER_CURVE:
                rows[0].box.set_power(1.0 - values[1])
            for row, value in zip(rows, values):
                row.box.set_internal(value)
        self.waviness.set_internal(item.waviness)
        self.correlate.setChecked(item.correlate)
        self.correlation.set_internal(item.correlation)
        for page in self._pages:
            page.load(item)
        self._show_extras(item)

    def store(self, item: JointProperty) -> JointProperty:
        parameters = {model: tuple(row.box.internal_value() for row in rows)
                      for model, rows in self._parameters.items()}
        item = item.replace(model=StrengthModel(self.model_combo.currentData()), parameters=parameters,
                            waviness=self.waviness.internal_value(), correlate=self.correlate.isChecked(),
                            correlation=self.correlation.internal_value())
        for page in self._pages:
            item = page.store(item)
        return item

    def _sync(self) -> None:
        """Keep what the fields show in the property shown (a page of the program has no signal)."""

        index = self.current_index()
        if index >= 0 and not self._loading:
            self._items[index] = self.store(self._items[index]).replace(name=self.name.text(),
                                                                         colour=self.colour.colour())

    def values(self) -> tuple:
        self._sync()
        return super().values()

    def detail_reason(self, item: JointProperty, current: bool) -> str:
        if current:
            boxes = [p.box for p in self._parameters[item.model]] + [self.waviness]
            if item.correlate:
                boxes.append(self.correlation)
            for box in boxes:
                if box.invalid_reason():
                    return box.invalid_reason()
            for page in self._pages:
                if page.invalid_reason():
                    return page.invalid_reason()
        check = instantaneous(int(item.model), item.values(), item.waviness, 0.0, max_angle=self._max_angle)
        return "" if check.valid[0] else code_text(int(check.code[0]))

    def invalid_reason(self) -> str:
        self._sync()
        return super().invalid_reason()

    def _reason_changed(self, *_args) -> None:
        if not self._loading:
            self.changed.emit()

    def _model_changed(self, *_args) -> None:
        model = StrengthModel(self.model_combo.currentData())
        self.stack.setCurrentIndex(list(MODELS).index(model))
        self._edited()

    # ---- what changes with the property shown
    def updated(self) -> None:
        self._show_extras()
        self._draw()

    def _show_extras(self, item: JointProperty | None = None) -> None:
        item = item or self.current()
        if item is None:
            return
        formula = MODELS[item.model].formula + " + " + WAVINESS_FORMULA
        self.formula.setText(formula)
        values = item.values()
        cohesive = {StrengthModel.MOHR_COULOMB: values[0] > 0.0 or values[2] > 0.0,
                    StrengthModel.POWER_CURVE: values[2] > 0.0 or values[3] > 0.0}.get(item.model, False)
        self.safety_note.setVisible(bool(cohesive))  # B11
        mohr = item.model == StrengthModel.MOHR_COULOMB
        self.correlate.setVisible(self._probabilistic and mohr)
        self.correlation.setVisible(self._probabilistic and mohr)
        self.correlation.setEnabled(item.correlate)
        self.correlation.setToolTip("" if item.correlate else
                                    tr("Only when cohesion and friction angle are correlated"))
        for parameter in self._all_parameters():
            parameter.button.setVisible(self._probabilistic)
            value = item.distributions.get(parameter.info.key, DistributionValue())
            parameter.button.setText(distribution_summary(value))
            parameter.button.setToolTip(tr("Statistical distribution of %s") % parameter_name(parameter.info.key))

    def max_angle(self) -> float | None:
        """The largest angle of Barton-Bandis the curve and the tangent take, in degrees, or None."""

        return self._max_angle

    def set_max_angle(self, max_angle: float | None) -> None:
        """Draw the curve and the tangent with the largest angle of Barton-Bandis ``max_angle`` (degrees,
        in (0°, 90°)) or, with None, as the core does without one (spec 005, RF-9). Another value is a
        ``ValueError``."""

        self._max_angle = _checked_max_angle(max_angle)
        self._draw()  # what the program computes with, not a datum: nothing is edited
        if self._probed is not None and self.current() is not None:
            self.probe(self._probed)

    def set_probabilistic(self, probabilistic: bool) -> None:
        """Show the distribution of each parameter and the correlation c–φ (RF-12)."""

        self._probabilistic = bool(probabilistic)
        self._show_extras()

    def edit_distribution(self, model: StrengthModel | None, key: str) -> DistributionDialog:
        """Open the distribution of the parameter ``key`` of the property shown, not modal; its mean is the
        value of the parameter (RF-12)."""

        item = self.current()
        parameter = self._waviness if model is None else next(
            p for p in self._parameters[StrengthModel(model)] if p.info.key == key)
        mean = parameter.box.internal_value()
        value = item.distributions.get(key, DistributionValue()).with_mean(mean)
        power = 1.0 - item.parameters[StrengthModel.POWER_CURVE][1] if parameter.compound else 1.0
        dialog = DistributionDialog(value, self, quantity=parameter.quantity, units=self.units,
                                    label=parameter_name(key), mean_fixed=True, power=power,
                                    compound=parameter.compound)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.applied.connect(lambda v, k=item.key, name=key: self._set_distribution(k, name, v))
        dialog.show()
        return dialog

    def _set_distribution(self, item_key: str, key: str, value: DistributionValue) -> None:
        for index, item in enumerate(self._items):
            if item.key == item_key:
                distributions = dict(item.distributions)
                distributions[key] = value
                self._items[index] = item.replace(distributions=distributions)
        self._show_extras()
        self.changed.emit()

    def add_page(self, page) -> None:
        """A page of the program (RF-12): a widget with ``title()``, ``load(prop)``, ``store(prop)`` (the
        property with what the page shows, in its ``extra``) and ``invalid_reason()``; a ``changed``
        signal, if it has one, is followed."""

        self._pages.append(page)
        self.tabs.addTab(page, page.title())
        if hasattr(page, "changed"):
            page.changed.connect(self._edited)
        item = self.current()
        if item is not None:
            page.load(item)

    # ---- the chart (RF-11)
    def _draw(self, *_args) -> None:
        item = self.current()
        if item is None or not hasattr(self, "chart"):
            return
        low, high = self.stress_from.internal_value(), self.stress_to.internal_value()
        curve = strength_curve(int(item.model), item.values(), item.waviness, low, high, points=_POINTS,
                               max_angle=self._max_angle)
        if not curve.valid[0]:
            self.chart.set_message(code_text(int(curve.code[0])))
            return
        q, units = Quantity.STRESS, self.units
        symbol = units.symbol(q)
        shown_x = np.array([units.shown(v, q) for v in curve.normal_stress[0]])
        shown_y = np.array([units.shown(v, q) for v in curve.tau[0]])
        self.chart.plot([("", shown_x, shown_y, BLOCK_PALETTE[4])],
                        tr("Normal stress σn") + f" ({symbol})", tr("Shear strength τ") + f" ({symbol})")

    def probe(self, stress: float):
        """The tangent to the curve of the property shown at the normal stress ``stress`` (kPa), written
        under the chart (RF-11)."""

        item = self.current()
        self._probed = float(stress)
        result = instantaneous(int(item.model), item.values(), item.waviness, stress, max_angle=self._max_angle)
        if result.valid[0]:
            units, q = self.units, Quantity.STRESS
            self.readout.setText(", ".join((
                "σn = " + units.text(stress, q), "τ = " + units.text(result.tau[0], q),
                "cᵢ = " + units.text(result.cohesion[0], q),
                "φᵢ = " + units.text(result.friction_angle[0], Quantity.ANGLE))))
        else:
            self.readout.setText(code_text(int(result.code[0])))
        return result

    def _cursor(self, x: float) -> None:
        self.probe(self.units.internal(x, Quantity.STRESS))


class JointPropertiesDialog(EditorDialog):
    """The joint properties in a dialog that is not modal: ``applied`` gives the properties (RF-3, RF-4)."""

    def __init__(self, properties: Sequence[JointProperty] = (), parent=None, *, units: Units | None = None,
                 used: Iterable[str] | None = None, probabilistic: bool = False,
                 max_angle: float | None = None) -> None:
        editor = JointPropertiesEditor(properties, units=units, used=used, probabilistic=probabilistic,
                                       max_angle=max_angle)
        super().__init__(editor, lambda: tr("Joint properties"), parent)


__all__ = ["CHART_RANGE", "JointPropertiesDialog", "JointPropertiesEditor", "model_name", "parameter_name"]
