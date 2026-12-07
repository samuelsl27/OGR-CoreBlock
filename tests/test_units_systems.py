# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012: the quantities, the six systems of units, their symbols and keys, the default system
and the unit weight of water (RF-1–RF-5, RF-10, RF-16)."""

from __future__ import annotations

import numpy as np

#: RF-2: length, force, force per length, stress and unit weight of each system, by its key
TABLE = {
    "metric_mpa": ("m", "MN", "MN/m", "MPa", "MN/m³"),
    "metric_kpa": ("m", "kN", "kN/m", "kPa", "kN/m³"),
    "metric_tonnes": ("m", "tonnes", "tonnes/m", "tonnes/m²", "tonnes/m³"),
    "imperial_tons": ("ft", "tons", "tons/ft", "tons/ft²", "tons/ft³"),
    "imperial_ksf": ("ft", "kips", "kips/ft", "ksf", "kips/ft³"),
    "imperial_psf": ("ft", "lbs", "lbs/ft", "psf", "lbs/ft³"),
}

LABELS = {
    "metric_mpa": "Metric, stress as MPa",
    "metric_kpa": "Metric, stress as kPa",
    "metric_tonnes": "Metric, stress as tonnes/m²",
    "imperial_tons": "Imperial, stress as tons/ft²",
    "imperial_ksf": "Imperial, stress as ksf",
    "imperial_psf": "Imperial, stress as psf",
}


# ------------------------------------------------------------ T1: quantities (RF-1, RF-16)


def test_the_thirteen_quantities_with_their_keys_internal_symbols_and_bases():
    from ogr_coreblock.units import QUANTITIES, Quantity

    expected = {
        "LENGTH": ("length", "m", "LENGTH"),
        "COORDINATE": ("coordinate", "m", "LENGTH"),
        "AREA": ("area", "m²", "AREA"),
        "VOLUME": ("volume", "m³", "VOLUME"),
        "FORCE": ("force", "kN", "FORCE"),
        "WEIGHT": ("weight", "kN", "FORCE"),
        "FORCE_PER_LENGTH": ("force_per_length", "kN/m", "FORCE_PER_LENGTH"),
        "STRESS": ("stress", "kPa", "STRESS"),
        "UNIT_WEIGHT": ("unit_weight", "kN/m³", "UNIT_WEIGHT"),
        "ANGLE": ("angle", "°", "ANGLE"),
        "SAFETY_FACTOR": ("safety_factor", "", "SAFETY_FACTOR"),
        "SCALE": ("scale", "", "SCALE"),
        "DIMENSIONLESS": ("dimensionless", "", "DIMENSIONLESS"),
    }
    assert [q.name for q in Quantity] == list(expected), [q.name for q in Quantity]
    assert [int(q) for q in Quantity] == list(range(1, 14))  # no 0: an array of zeros is nothing
    assert set(QUANTITIES) == set(Quantity)
    for quantity, (key, symbol, base) in expected.items():
        info = QUANTITIES[Quantity[quantity]]
        assert (info.key, info.symbol, info.base) == (key, symbol, Quantity[base]), (quantity, info)


# ------------------------------------------------------------ T1: systems (RF-2–RF-5, RF-16)


def test_the_six_systems_in_the_order_of_the_dialog_with_their_keys_and_names():
    from ogr_coreblock.units import SYSTEMS, UnitSystem

    assert [s.name for s in UnitSystem] == ["METRIC_MPA", "METRIC_KPA", "METRIC_TONNES", "IMPERIAL_TONS",
                                           "IMPERIAL_KSF", "IMPERIAL_PSF"]
    assert [int(s) for s in UnitSystem] == list(range(1, 7))
    assert [SYSTEMS[s].key for s in UnitSystem] == list(TABLE)
    for system in UnitSystem:
        assert system.key == SYSTEMS[system].key and system.label == SYSTEMS[system].label
        assert system.label == LABELS[system.key], system


def test_the_symbols_of_each_system_are_those_of_rf_2():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem

    for system in UnitSystem:
        length, force, per_length, stress, unit_weight = TABLE[system.key]
        square, cube = ("ft²", "ft³") if length == "ft" else ("m²", "m³")
        expected = {Q.LENGTH: length, Q.COORDINATE: length, Q.AREA: square, Q.VOLUME: cube, Q.FORCE: force,
                    Q.WEIGHT: force, Q.FORCE_PER_LENGTH: per_length, Q.STRESS: stress,
                    Q.UNIT_WEIGHT: unit_weight, Q.ANGLE: "°", Q.SAFETY_FACTOR: "", Q.SCALE: "",
                    Q.DIMENSIONLESS: ""}
        for quantity, symbol in expected.items():
            assert system.symbol(quantity) == symbol, (system, quantity, system.symbol(quantity))


def test_angles_and_numbers_without_unit_are_never_converted():
    from ogr_coreblock.units import SYSTEMS, Quantity, UnitSystem

    for system in UnitSystem:
        for quantity in (Quantity.ANGLE, Quantity.SAFETY_FACTOR, Quantity.SCALE, Quantity.DIMENSIONLESS):
            assert SYSTEMS[system].factors[quantity] == 1.0, (system, quantity)


def test_the_internal_system_has_every_factor_one_and_the_internal_symbols():
    from ogr_coreblock.units import QUANTITIES, SYSTEMS, UnitSystem

    info = SYSTEMS[UnitSystem.METRIC_KPA]
    for quantity, about in QUANTITIES.items():
        assert info.factors[quantity] == 1.0 and info.symbols[quantity] == about.symbol, quantity


def test_the_default_system_is_metric_with_stress_in_kpa():
    from ogr_coreblock.units import DEFAULT_SYSTEM, UnitSystem

    assert DEFAULT_SYSTEM is UnitSystem.METRIC_KPA


def test_the_unit_weight_of_water_of_each_system():
    """Help of the ponded water pressure of the slope reference program: «9.81 kN/m3 for metric
    units, 62.4 lbs/ft3 for Imperial Units» (in internal units, kN/m³)."""

    from ogr_coreblock.units import UnitSystem
    from ogr_coreblock.water import WATER_UNIT_WEIGHT

    pcf = 0.45359237 * 9.80665 / 1000.0 / 0.3048 ** 3
    for system in UnitSystem:
        expected = WATER_UNIT_WEIGHT if system.key.startswith("metric") else 62.4 * pcf
        assert abs(system.water_unit_weight - expected) <= 1e-12 * expected, (system, system.water_unit_weight)
    assert WATER_UNIT_WEIGHT == 9.81


def test_the_tables_cannot_be_changed():
    from ogr_coreblock.units import SYSTEMS, Quantity, UnitSystem

    info = SYSTEMS[UnitSystem.IMPERIAL_PSF]
    for table in (info.factors, info.symbols):
        try:
            table[Quantity.LENGTH] = 1.0
        except TypeError:
            continue
        raise AssertionError("a table of a system can be changed")


def test_the_factors_are_positive_and_finite():
    from ogr_coreblock.units import QUANTITIES, SYSTEMS

    for system, info in SYSTEMS.items():
        assert set(info.factors) == set(QUANTITIES) == set(info.symbols), system
        values = np.array(list(info.factors.values()))
        assert np.all(np.isfinite(values)) and np.all(values > 0.0), system


# ------------------------------------------------------------ T3: the quantity of an internal symbol (RF-10)


def test_each_internal_symbol_gives_its_base_quantity():
    from ogr_coreblock.units import Quantity as Q

    expected = {"m": Q.LENGTH, "m²": Q.AREA, "m³": Q.VOLUME, "kN": Q.FORCE, "kN/m": Q.FORCE_PER_LENGTH,
                "kPa": Q.STRESS, "kN/m³": Q.UNIT_WEIGHT, "°": Q.ANGLE, "": Q.DIMENSIONLESS}
    for symbol, quantity in expected.items():
        assert Q.of_unit(symbol) is quantity, (symbol, Q.of_unit(symbol))


def test_the_units_of_the_parameter_tables_of_the_core_are_recognised():
    """Specs 005 and 008: every unit their tables write converts with the quantity it gives, but the
    a of the power curve, kPa^(1−b), which is a stress raised to 1 − b (RF-7) and says so."""

    from ogr_coreblock.strength import MODELS
    from ogr_coreblock.support import BOLT_PARAMETERS
    from ogr_coreblock.units import Quantity, UnitError

    symbols = {p.unit for model in MODELS.values() for p in model.parameters} | {p.unit for p in BOLT_PARAMETERS}
    assert symbols == {"", "°", "kPa", "kPa^(1−b)", "kN", "kN/m", "m"}, symbols
    for symbol in symbols - {"kPa^(1−b)"}:
        Quantity.of_unit(symbol)
    try:
        Quantity.of_unit("kPa^(1−b)")
    except UnitError as exc:
        assert "kPa^(1−b)" in str(exc) and "STRESS" in str(exc) and "power" in str(exc), str(exc)
    else:
        raise AssertionError("a compound unit was taken for a quantity")


def test_a_symbol_of_the_user_or_unknown_is_an_error_that_names_it():
    from ogr_coreblock.units import Quantity, UnitError

    for symbol in ("MPa", "ft", "kN/m2", "deg", None):
        try:
            Quantity.of_unit(symbol)
        except UnitError as exc:
            assert repr(symbol) in str(exc), str(exc)
        else:
            raise AssertionError(f"{symbol!r} gave a quantity")
