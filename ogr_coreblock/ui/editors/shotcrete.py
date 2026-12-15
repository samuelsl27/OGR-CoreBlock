# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The shotcrete dialog (spec 016, RF-17) and the list of shotcrete properties (RF-26).

Thickness, shear strength and unit weight (spec 008), in the units of the user, and a help that
estimates the shear strength from the 28-day compressive strength f'c with the simplified form of
CSA A23.3, τ = 0.2·√f'c in MPa (:func:`~.model.shotcrete_strength_from_compressive`): spec 008 left
it to this dialogue as a way to choose the datum; it is not part of the calculation.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from ogr_ui.i18n import tr
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFormLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ogr_coreblock.units import Quantity

from .fields import EditorDialog, ValueBox, live, note_label
from .lists import PropertyEditor
from .model import Shotcrete, ShotcreteProperty, Units, shotcrete_strength_from_compressive

#: the formula of the help, symbols the same in every language
CSA_FORMULA = "τ = 0.2·√f'c (MPa)"
#: the compressive strength of the help by default, in kPa: the example of the help of the tunnel
#: reference program (35 MPa unreinforced shotcrete)
COMPRESSIVE = 35000.0


class ShotcreteEditor(QWidget):
    """The shotcrete (RF-17); :meth:`values` gives a :class:`~.model.Shotcrete` in internal units."""

    changed = Signal()

    def __init__(self, value: Shotcrete = Shotcrete(), parent=None, *, units: Units | None = None) -> None:
        super().__init__(parent)
        self.units = units or Units()
        self.thickness = ValueBox(quantity=Quantity.LENGTH, units=self.units, minimum=0.0)
        self.strength = ValueBox(quantity=Quantity.STRESS, units=self.units, minimum=0.0)
        self.unit_weight = ValueBox(quantity=Quantity.UNIT_WEIGHT, units=self.units, minimum=0.0)
        self.compressive = ValueBox(quantity=Quantity.STRESS, units=self.units, minimum=0.0)
        self.compressive.set_internal(COMPRESSIVE)
        self.estimate_button = QPushButton()
        self.formula = note_label()
        self._labels = [QLabel() for _ in range(4)]
        self._help = QGroupBox()
        form = QFormLayout()
        for label, box in zip(self._labels, (self.thickness, self.strength, self.unit_weight)):
            form.addRow(label, box)
        help_row = QHBoxLayout()
        help_row.addWidget(self._labels[3])
        help_row.addWidget(self.compressive, 1)
        help_row.addWidget(self.estimate_button)
        help_layout = QVBoxLayout(self._help)
        help_layout.addLayout(help_row)
        help_layout.addWidget(self.formula)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addWidget(self._help)
        layout.addStretch(1)
        for box in (self.thickness, self.strength, self.unit_weight):
            box.valueChanged.connect(self.changed)
            box.reason_changed.connect(lambda _r: self.changed.emit())
        self.estimate_button.clicked.connect(self.estimate)
        self.set_value(value)
        live(self)
        self.retranslate()

    def retranslate(self) -> None:
        for label, text in zip(self._labels, (tr("Thickness:"), tr("Shear strength:"), tr("Unit weight:"),
                                              tr("Compressive strength f'c:"))):
            label.setText(text)
        self._help.setTitle(tr("Estimate the shear strength"))
        self.estimate_button.setText(tr("Estimate"))
        self.formula.setText(CSA_FORMULA + ": " + tr("the simplified form of the standard CSA A23.3, an "
                                                         "estimate to check against the specification of the "
                                                         "shotcrete."))

    def set_units(self, units: Units) -> None:
        self.units = units
        for box in (self.thickness, self.strength, self.unit_weight, self.compressive):
            box.set_units(units)

    def set_value(self, value: Shotcrete) -> None:
        self.thickness.set_internal(value.thickness)
        self.strength.set_internal(value.strength)
        self.unit_weight.set_internal(value.unit_weight)
        self.changed.emit()

    def values(self) -> Shotcrete:
        return Shotcrete(self.thickness.internal_value(), self.strength.internal_value(),
                         self.unit_weight.internal_value())

    def invalid_reason(self) -> str:
        for box in (self.thickness, self.strength, self.unit_weight):
            if box.invalid_reason():
                return box.invalid_reason()
        return ""

    def estimate(self) -> None:
        """Put in the shear strength the estimate from the compressive strength (CSA A23.3)."""

        strength = shotcrete_strength_from_compressive(self.compressive.internal_value())
        self.strength.set_internal(strength)
        self.changed.emit()


class ShotcreteDialog(EditorDialog):
    """The shotcrete in a dialog that is not modal: ``applied`` gives the :class:`~.model.Shotcrete`."""

    def __init__(self, value: Shotcrete = Shotcrete(), parent=None, *, units: Units | None = None) -> None:
        super().__init__(ShotcreteEditor(value, units=units), lambda: tr("Shotcrete properties"), parent)


# ------------------------------------------------------------ the shotcrete properties (RF-26)


class ShotcretePropertiesEditor(PropertyEditor):
    """The shotcrete properties (RF-26): the list with a name and a colour each (RF-10) and, of the one
    chosen, the :class:`ShotcreteEditor` (RF-17). ``properties`` are :class:`~.model.ShotcreteProperty`;
    ``used`` the keys of those the support uses, which cannot be deleted. :meth:`values` gives the
    properties as edited (RF-4)."""

    def __init__(self, properties: Sequence[ShotcreteProperty] = (), parent=None, *, units: Units | None = None,
                 used: Iterable[str] | None = None) -> None:
        super().__init__(properties, parent, units=units)
        self.shotcrete = ShotcreteEditor(units=self.units)
        layout = QVBoxLayout(self.detail)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.shotcrete)
        self.shotcrete.changed.connect(self._edited)
        self._start()
        if used is not None:
            self.set_used(used)

    def kind_reason_texts(self) -> dict[str, str]:
        return {"last": tr("A shotcrete property is always needed"),
                "used": tr("The support uses this property: give it another one first")}

    def new_name(self, number: int) -> str:
        return tr("Shotcrete property %d") % number

    def new_item(self, key: str, name: str, colour: str) -> ShotcreteProperty:
        return ShotcreteProperty.default(key, name, colour)

    def copied(self, source: ShotcreteProperty, target: ShotcreteProperty) -> ShotcreteProperty:
        return source.replace(key=target.key, name=target.name, colour=target.colour)

    def set_units(self, units: Units) -> None:
        super().set_units(units)
        self._loading = True
        self.shotcrete.set_units(units)
        self._loading = False

    def load(self, item: ShotcreteProperty) -> None:
        self.shotcrete.set_value(item.shotcrete())

    def store(self, item: ShotcreteProperty) -> ShotcreteProperty:
        return item.with_shotcrete(self.shotcrete.values())

    def detail_reason(self, item: ShotcreteProperty, current: bool) -> str:
        return self.shotcrete.invalid_reason() if current else ""


class ShotcretePropertiesDialog(EditorDialog):
    """The shotcrete properties in a dialog that is not modal: ``applied`` gives the properties (RF-3, RF-4)."""

    def __init__(self, properties: Sequence[ShotcreteProperty] = (), parent=None, *, units: Units | None = None,
                 used: Iterable[str] | None = None) -> None:
        editor = ShotcretePropertiesEditor(properties, units=units, used=used)
        super().__init__(editor, lambda: tr("Shotcrete properties"), parent)
