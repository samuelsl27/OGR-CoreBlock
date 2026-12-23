# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The decimals of each quantity and how a value is written with its unit (spec 012, RF-12–RF-15).

The figures are written as ``ogr_ui.numbers.format_number`` of OGR-GUI writes them, the one way of
the suite (the owner's decision of 2026-11-28): a decimal point always, no thousands separator,
Python's own format, which never looks at the locale. The core cannot import ``ogr_ui`` (it comes
with the ``[gui]`` extra), so it writes the same and ``tests/test_ui_units.py`` compares them.
"""

from __future__ import annotations

import dataclasses
import functools
import math

import numpy as np

from ogr_coreblock.units.systems import QUANTITIES, SYSTEMS, Quantity, UnitError, UnitSystem, _quantity

#: The most decimals a quantity may have (RF-12).
MAX_DECIMALS = 8


def check_decimals(name: str, value) -> int:
    """``value`` if it is a whole number of decimals from 0 to 8, or :class:`UnitError` naming the
    quantity ``name`` (RF-13)."""

    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or not 0 <= value <= MAX_DECIMALS:
        raise UnitError(f"the decimals of {name} must be a whole number from 0 to {MAX_DECIMALS}, "
                        f"not {value!r}")
    return int(value)


@dataclasses.dataclass(frozen=True)
class Decimals:
    """How many decimals each quantity is written with (RF-12), by the key of each quantity, and those
    of the charts. The defaults are those of the slope reference program (coordinates 2, factor of
    safety 3, charts 4, weight, area, length, force, angle, scale, volume and dimensionless 2); stress,
    unit weight and force per length, which it has not, 2 as the rest (spec 012, «Decisiones»). Those
    are for the internal units; :meth:`of_system` gives those of another system. Each one from 0 to 8,
    checked when made; ``dataclasses.replace`` gives another."""

    length: int = 2
    coordinate: int = 2
    area: int = 2
    volume: int = 2
    force: int = 2
    weight: int = 2
    force_per_length: int = 2
    stress: int = 2
    unit_weight: int = 2
    angle: int = 2
    safety_factor: int = 3
    scale: int = 2
    dimensionless: int = 2
    chart: int = 4

    def __post_init__(self):
        for field in dataclasses.fields(self):
            check_decimals(field.name, getattr(self, field.name))

    def of(self, quantity: Quantity) -> int:
        """The decimals of ``quantity``."""

        return getattr(self, QUANTITIES[_quantity(quantity)].key)

    @classmethod
    def of_system(cls, system: UnitSystem) -> "Decimals":
        """The default decimals of a system of units (RF-12, change of 2026-12-23): for each quantity,
        max(d₀, ⌈d₀ + log₁₀ f⌉), d₀ its default and f one unit of the system in the internal one (1000 kPa
        per MPa), 8 at most. One step of the last decimal is then never larger than one of the internal
        unit with its default (0.01 kPa, 0.01 kN): MPa and MN take 5, tonnes 3, tons/ft² and ksf 4, and
        kPa and the units smaller than the internal one the defaults. They go with the unit and not with
        the value, so the columns of a table stay aligned."""

        try:
            return _of_system(UnitSystem(system))
        except ValueError:
            raise UnitError(f"unknown system: {system!r}") from None


@functools.lru_cache(maxsize=None)
def _of_system(system: UnitSystem) -> Decimals:
    places = {}
    for quantity, factor in SYSTEMS[system].factors.items():
        default = DEFAULT_DECIMALS.of(quantity)
        # the 1e-9 keeps an exact power of ten (1000 kPa per MPa) from going up one more by rounding
        more = math.ceil(default + math.log10(factor) - 1e-9)
        places[QUANTITIES[quantity].key] = min(MAX_DECIMALS, max(default, more))
    return dataclasses.replace(DEFAULT_DECIMALS, **places)


#: The decimals of a new project in the internal units (RF-12); those of a system, ``Decimals.of_system``.
DEFAULT_DECIMALS = Decimals()


def _write_one(value: float, decimals: int, symbol: str) -> str:
    """One value already in the units of the user, with its decimals and its symbol."""

    if math.isnan(value):
        return "—"
    if math.isinf(value):
        return "∞" if value > 0 else "-∞"
    text = format(value, f".{decimals}f")
    if value != 0.0 and float(text) == 0.0:  # no false zero (RF-15): three significant figures
        decimals = min(MAX_DECIMALS, max(decimals, 2 - math.floor(math.log10(abs(value)))))
        text = format(value, f".{decimals}f")
    if float(text) == 0.0:
        text = text.lstrip("-")  # «-0.00» is 0
    if not symbol:
        return text
    return text + symbol if symbol == "°" else f"{text} {symbol}"


def write(values, decimals: int, symbol: str):
    """``values`` (in the units of the user) written with ``decimals`` and ``symbol`` (RF-14,
    RF-15): a ``str`` for a scalar, an array of ``str`` of the same shape for an array."""

    array = np.asarray(values, dtype=float)
    if array.ndim == 0:
        return _write_one(float(array), decimals, symbol)
    out = np.empty(array.shape, dtype=object)
    for index, value in np.ndenumerate(array):
        out[index] = _write_one(float(value), decimals, symbol)
    return out
