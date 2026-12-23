# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The quantities and the six systems of units of the user (spec 012, RF-1–RF-5, RF-16).

The core computes in internal units (kN, kPa, m, kN/m³, degrees) and never converts (RF-11): the
programs convert at their edge (interface, API, MCP server) with the tables of this module. A value
in the units of a system is ``internal = user · factor``.

The factors come from three exact definitions, collected in NIST SP 811 (2008), appendix B: the
international foot, 0.3048 m; the pound, 0.45359237 kg; and the standard acceleration of gravity
g_n = 9.80665 m/s² (CGPM 1901), which turns a mass into its weight. The metric «tonnes» are
tonnes-force (1000 kg · g_n), the imperial «tons» short tons-force (2000 lbf), a kip 1000 lbf.

The keys and symbols are those the rest of the suite already uses for these six systems, so a file
and a screen say the same in every program; this package depends on no other of the suite for them
(the owner's decision of 2026-12-06).
"""

from __future__ import annotations

from enum import IntEnum
from types import MappingProxyType
from typing import Mapping, NamedTuple


class UnitError(ValueError):
    """A call the units do not understand: a quantity or a system that does not exist, a power that is
    not finite, decimals out of range, an unknown symbol (spec 012, RF-9, RF-10, RF-13). It names
    what it did not recognise."""


#: The international foot, in m (exact).
FOOT = 0.3048
#: The standard acceleration of gravity, m/s² (exact; CGPM 1901).
STANDARD_GRAVITY = 9.80665
#: The pound-force, in kN: 0.45359237 kg · g_n (exact).
POUND_FORCE = 0.45359237 * STANDARD_GRAVITY / 1000.0
#: The tonne-force, in kN: 1000 kg · g_n (exact).
TONNE_FORCE = STANDARD_GRAVITY


class Quantity(IntEnum):
    """A physical quantity of the programs (RF-1). There is no quantity 0: an array left at zero is
    not a length by accident. ``COORDINATE`` and ``WEIGHT`` have the units of ``LENGTH`` and
    ``FORCE`` but their own decimals (RF-12)."""

    LENGTH = 1
    COORDINATE = 2
    AREA = 3
    VOLUME = 4
    FORCE = 5
    WEIGHT = 6
    FORCE_PER_LENGTH = 7
    #: stress and pressure
    STRESS = 8
    UNIT_WEIGHT = 9
    ANGLE = 10
    SAFETY_FACTOR = 11
    SCALE = 12
    DIMENSIONLESS = 13

    @classmethod
    def of_unit(cls, symbol: str) -> "Quantity":
        """The quantity of an internal unit as the parameter tables of the core write it (``"kPa"``,
        ``"°"``, ``"kN/m"``, ``""`` without unit…), to convert their parameters (spec 012, RF-10): the
        base one (``LENGTH``, not ``COORDINATE``). A compound unit (the ``"kPa^(1−b)"`` of the a of
        the power curve, spec 005) or any other symbol raise :class:`UnitError`; the compound one
        converts as ``STRESS`` with ``power=1 − b``."""

        if isinstance(symbol, str) and symbol in _OF_UNIT:
            return _OF_UNIT[symbol]
        if isinstance(symbol, str) and "^" in symbol:
            raise UnitError(f"{symbol!r} is a compound unit: convert it as its base quantity with a power "
                            "(kPa^(1−b): STRESS with power 1 − b)")
        raise UnitError(f"not an internal unit: {symbol!r}")


class QuantityInfo(NamedTuple):
    """A quantity: its key (stable, for files and for the translation of the interface), its internal
    symbol (empty when it has no unit) and the quantity whose unit it has."""

    key: str
    symbol: str
    base: Quantity


#: The thirteen quantities (RF-1).
QUANTITIES: Mapping[Quantity, QuantityInfo] = MappingProxyType({
    Quantity.LENGTH: QuantityInfo("length", "m", Quantity.LENGTH),
    Quantity.COORDINATE: QuantityInfo("coordinate", "m", Quantity.LENGTH),
    Quantity.AREA: QuantityInfo("area", "m²", Quantity.AREA),
    Quantity.VOLUME: QuantityInfo("volume", "m³", Quantity.VOLUME),
    Quantity.FORCE: QuantityInfo("force", "kN", Quantity.FORCE),
    Quantity.WEIGHT: QuantityInfo("weight", "kN", Quantity.FORCE),
    Quantity.FORCE_PER_LENGTH: QuantityInfo("force_per_length", "kN/m", Quantity.FORCE_PER_LENGTH),
    Quantity.STRESS: QuantityInfo("stress", "kPa", Quantity.STRESS),
    Quantity.UNIT_WEIGHT: QuantityInfo("unit_weight", "kN/m³", Quantity.UNIT_WEIGHT),
    Quantity.ANGLE: QuantityInfo("angle", "°", Quantity.ANGLE),
    Quantity.SAFETY_FACTOR: QuantityInfo("safety_factor", "", Quantity.SAFETY_FACTOR),
    Quantity.SCALE: QuantityInfo("scale", "", Quantity.SCALE),
    Quantity.DIMENSIONLESS: QuantityInfo("dimensionless", "", Quantity.DIMENSIONLESS),
})

#: The base quantity of each internal symbol; a number without unit is DIMENSIONLESS (RF-10).
_OF_UNIT = {info.symbol: quantity for quantity, info in QUANTITIES.items() if info.base is quantity
            and info.symbol}
_OF_UNIT[""] = Quantity.DIMENSIONLESS


class UnitSystem(IntEnum):
    """A system of units of the user, in the order of the dialog of the reference programs (RF-2)."""

    METRIC_MPA = 1
    METRIC_KPA = 2
    METRIC_TONNES = 3
    IMPERIAL_TONS = 4
    IMPERIAL_KSF = 5
    IMPERIAL_PSF = 6

    @property
    def key(self) -> str:
        """The stable key of the system (``"metric_kpa"``): what a project file keeps (RF-16)."""

        return SYSTEMS[self].key

    @property
    def label(self) -> str:
        """The name of the system in English, as the reference programs write it; the interface
        translates it by its key (RF-16)."""

        return SYSTEMS[self].label

    @property
    def water_unit_weight(self) -> float:
        """The default unit weight of water of the system, in kN/m³ (RF-5)."""

        return SYSTEMS[self].water_unit_weight

    def symbol(self, quantity: Quantity) -> str:
        """The symbol of the unit of ``quantity`` in this system (empty when it has none); symbols are
        never translated."""

        return SYSTEMS[self].symbols[_quantity(quantity)]

    def format(self, values, quantity: Quantity, decimals=None):
        """Internal ``values`` written in this system (spec 012, RF-14, RF-15): converted, with the
        decimals of ``quantity``, a decimal point and no thousands separator (as
        ``ogr_ui.numbers.format_number``), a space and the symbol of its unit (the degree sign
        against the number; nothing without unit). Rounded only here; «-0.00» is written «0.00»;
        ∞ and -∞, and «—» for NaN, without unit. A value that is not zero but would be written as
        zero gets the decimals of three significant figures, up to 8.

        ``decimals``: a :class:`Decimals`, a whole number from 0 to 8 or ``None`` (those of this
        system, ``Decimals.of_system``: change of 2026-12-23).
        A ``str`` for a scalar, an array of ``str`` of the same shape for an array.

        Units: ``values`` in the internal unit of ``quantity``."""

        from ogr_coreblock.units.convert import from_internal
        from ogr_coreblock.units.display import Decimals, check_decimals, write

        quantity = _quantity(quantity)
        if decimals is None:
            decimals = Decimals.of_system(self)
        places = decimals.of(quantity) if isinstance(decimals, Decimals) else \
            check_decimals(QUANTITIES[quantity].key, decimals)
        return write(from_internal(values, quantity, self), places, self.symbol(quantity))


class SystemInfo(NamedTuple):
    """A system: its key, its name in English, the symbol and the factor of each quantity
    (``internal = user · factor``), and its default unit weight of water in kN/m³."""

    key: str
    label: str
    symbols: Mapping[Quantity, str]
    factors: Mapping[Quantity, float]
    water_unit_weight: float


def _quantity(value) -> Quantity:
    """``value`` as a :class:`Quantity`, or :class:`UnitError` naming it."""

    try:
        return Quantity(value)
    except (ValueError, TypeError):
        raise UnitError(f"unknown quantity: {value!r}") from None


def _system(length: tuple[str, float], force: tuple[str, float], stress: str, unit_weight: str,
            key: str, label: str, water: float) -> SystemInfo:
    """A system from its unit of length and of force (symbol, factor): area, volume, force per length,
    stress and unit weight follow from them. Angles are degrees and the rest has no unit."""

    (l_symbol, l_factor), (f_symbol, f_factor) = length, force
    symbols = {
        Quantity.LENGTH: l_symbol, Quantity.COORDINATE: l_symbol, Quantity.AREA: l_symbol + "²",
        Quantity.VOLUME: l_symbol + "³", Quantity.FORCE: f_symbol, Quantity.WEIGHT: f_symbol,
        Quantity.FORCE_PER_LENGTH: f"{f_symbol}/{l_symbol}", Quantity.STRESS: stress,
        Quantity.UNIT_WEIGHT: unit_weight, Quantity.ANGLE: "°", Quantity.SAFETY_FACTOR: "",
        Quantity.SCALE: "", Quantity.DIMENSIONLESS: "",
    }
    factors = {
        Quantity.LENGTH: l_factor, Quantity.COORDINATE: l_factor, Quantity.AREA: l_factor ** 2,
        Quantity.VOLUME: l_factor ** 3, Quantity.FORCE: f_factor, Quantity.WEIGHT: f_factor,
        Quantity.FORCE_PER_LENGTH: f_factor / l_factor, Quantity.STRESS: f_factor / l_factor ** 2,
        Quantity.UNIT_WEIGHT: f_factor / l_factor ** 3, Quantity.ANGLE: 1.0, Quantity.SAFETY_FACTOR: 1.0,
        Quantity.SCALE: 1.0, Quantity.DIMENSIONLESS: 1.0,
    }
    return SystemInfo(key, label, MappingProxyType(symbols), MappingProxyType(factors), water)


#: 9.81 kN/m³ in the metric systems, 62.4 lbf/ft³ in the imperial ones (RF-5): the help of the ponded
#: water pressure of the slope reference program; the same 9.81 as ``WATER_UNIT_WEIGHT`` (spec 007).
_WATER_METRIC = 9.81
_WATER_IMPERIAL = 62.4 * POUND_FORCE / FOOT ** 3

_METRE = ("m", 1.0)
_FOOT = ("ft", FOOT)

#: The six systems (RF-2, RF-3), with the units of the help of the reference programs: tonnes of
#: 1000 kg, tons of 2000 lbs, kips of 1000 lbs.
SYSTEMS: Mapping[UnitSystem, SystemInfo] = MappingProxyType({
    UnitSystem.METRIC_MPA: _system(_METRE, ("MN", 1000.0), "MPa", "MN/m³",
                                   "metric_mpa", "Metric, stress as MPa", _WATER_METRIC),
    UnitSystem.METRIC_KPA: _system(_METRE, ("kN", 1.0), "kPa", "kN/m³",
                                   "metric_kpa", "Metric, stress as kPa", _WATER_METRIC),
    UnitSystem.METRIC_TONNES: _system(_METRE, ("tonnes", TONNE_FORCE), "tonnes/m²", "tonnes/m³",
                                      "metric_tonnes", "Metric, stress as tonnes/m²", _WATER_METRIC),
    UnitSystem.IMPERIAL_TONS: _system(_FOOT, ("tons", 2000.0 * POUND_FORCE), "tons/ft²", "tons/ft³",
                                      "imperial_tons", "Imperial, stress as tons/ft²", _WATER_IMPERIAL),
    UnitSystem.IMPERIAL_KSF: _system(_FOOT, ("kips", 1000.0 * POUND_FORCE), "ksf", "kips/ft³",
                                     "imperial_ksf", "Imperial, stress as ksf", _WATER_IMPERIAL),
    UnitSystem.IMPERIAL_PSF: _system(_FOOT, ("lbs", POUND_FORCE), "psf", "lbs/ft³",
                                     "imperial_psf", "Imperial, stress as psf", _WATER_IMPERIAL),
})

#: The system of a new project in both programs: the internal one (RF-4; the owner's decision of
#: 2026-12-06).
DEFAULT_SYSTEM = UnitSystem.METRIC_KPA
