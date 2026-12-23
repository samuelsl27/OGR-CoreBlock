# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""How the editors show a number, without Qt and without the statistics or the charts (spec 016, RF-1;
change of 2026-12-15 (2)): the units of the user and the writing of a cell. ``ValueBox`` and
``EditorDialog`` import only this, so that a program that uses them does not load scipy or matplotlib;
:mod:`.model` gives the same names.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ogr_ui.numbers import format_number

from ogr_coreblock.units import DEFAULT_SYSTEM, Decimals, Quantity, UnitSystem, from_internal, to_internal

# ------------------------------------------------------------ units (RF-1)


@dataclass(frozen=True)
class Units:
    """The units a number is shown in (spec 012): the ``system`` of the user and its ``decimals``,
    by default those of the system (``Decimals.of_system``: change of 2026-12-23 of spec 012). The
    editors take and give internal values; only what is shown is converted."""

    system: UnitSystem = DEFAULT_SYSTEM
    decimals: Optional[Decimals] = None

    def __post_init__(self):
        if self.decimals is None:
            object.__setattr__(self, "decimals", Decimals.of_system(self.system))

    def symbol(self, quantity: Quantity) -> str:
        """The symbol of the unit of ``quantity`` (empty without unit)."""

        return self.system.symbol(quantity)

    def places(self, quantity: Quantity) -> int:
        """The decimals ``quantity`` is shown with."""

        return self.decimals.of(quantity)

    def shown(self, value: float, quantity: Quantity, power: float = 1.0) -> float:
        """An internal ``value`` in the unit of the user (``power``: a compound unit, spec 012 RF-7)."""

        return float(from_internal(value, quantity, self.system, power))

    def internal(self, value: float, quantity: Quantity, power: float = 1.0) -> float:
        """A ``value`` in the unit of the user, in the internal one."""

        return float(to_internal(value, quantity, self.system, power))

    def text(self, value: float, quantity: Quantity) -> str:
        """An internal ``value`` written in the system with its unit (spec 012, RF-14)."""

        return self.system.format(value, quantity, self.decimals)


def format_cell(value: float, decimals: int) -> str:
    """A number as a copied cell is written: a decimal point and no trailing zeros."""

    text = format_number(value, decimals)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


__all__ = ["Units", "format_cell"]
