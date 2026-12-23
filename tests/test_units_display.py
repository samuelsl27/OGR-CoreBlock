# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012: the decimals of each quantity and how a value is written with its unit (RF-12–RF-15).
That the figures are those of ``ogr_ui.numbers`` is checked in ``tests/test_ui_units.py``."""

from __future__ import annotations

import dataclasses

import numpy as np


# ------------------------------------------------------------ T4: decimals (RF-12, RF-13)


def test_the_default_decimals_of_each_quantity_and_of_the_charts():
    from ogr_coreblock.units import DEFAULT_DECIMALS, MAX_DECIMALS, QUANTITIES, Decimals, Quantity

    assert DEFAULT_DECIMALS == Decimals() and MAX_DECIMALS == 8
    expected = {Quantity.SAFETY_FACTOR: 3}
    for quantity in Quantity:
        assert DEFAULT_DECIMALS.of(quantity) == expected.get(quantity, 2), quantity
        assert getattr(DEFAULT_DECIMALS, QUANTITIES[quantity].key) == DEFAULT_DECIMALS.of(quantity)
    assert DEFAULT_DECIMALS.chart == 4
    # one field per quantity and the charts, by the key of each quantity
    assert [f.name for f in dataclasses.fields(Decimals)] == [QUANTITIES[q].key for q in Quantity] + ["chart"]


def test_decimals_from_zero_to_eight_and_nothing_else():
    from ogr_coreblock.units import Decimals, UnitError

    assert Decimals(stress=0, chart=8).stress == 0
    for bad in (-1, 9, 2.5, True, "3", None):
        try:
            Decimals(unit_weight=bad)
        except UnitError as exc:
            assert "unit_weight" in str(exc), str(exc)
        else:
            raise AssertionError(f"decimals {bad!r} were accepted")


def test_decimals_cannot_be_changed_but_replaced():
    from ogr_coreblock.units import DEFAULT_DECIMALS, UnitError

    try:
        DEFAULT_DECIMALS.length = 4
    except dataclasses.FrozenInstanceError:
        pass
    else:
        raise AssertionError("the default decimals changed")
    assert dataclasses.replace(DEFAULT_DECIMALS, length=4).length == 4 and DEFAULT_DECIMALS.length == 2
    try:
        dataclasses.replace(DEFAULT_DECIMALS, force=12)
    except UnitError:
        return
    raise AssertionError("replace let 12 decimals in")


def test_the_default_decimals_of_a_system_go_with_its_units():
    """RF-12, change of 2026-12-23: d = max(d0, ceil(d0 + log10 f)), by hand from the factors: 1000 kPa a
    MPa, 9.80665 kN a tonne-force, 4.448 kN a kip, 8.896 kN a ton, 14.59 kN/m a kip/ft, 29.19 a ton/ft,
    47.88 kPa a ksf, 95.76 a tsf, 157.1 kN/m³ a kip/ft³ and 314.2 a ton/ft³."""

    from ogr_coreblock.units import DEFAULT_DECIMALS, Decimals, UnitError, to_internal
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    by_unit = (Q.FORCE, Q.WEIGHT, Q.FORCE_PER_LENGTH, Q.STRESS, Q.UNIT_WEIGHT)
    expected = {S.METRIC_KPA: (2, 2, 2, 2, 2), S.METRIC_MPA: (5, 5, 5, 5, 5), S.METRIC_TONNES: (3, 3, 3, 3, 3),
                S.IMPERIAL_TONS: (3, 3, 4, 4, 5), S.IMPERIAL_KSF: (3, 3, 4, 4, 5), S.IMPERIAL_PSF: (2, 2, 2, 2, 2)}
    assert set(expected) == set(S)
    for system, places in expected.items():
        decimals = Decimals.of_system(system)
        assert tuple(decimals.of(q) for q in by_unit) == places, system
        assert all(decimals.of(q) == DEFAULT_DECIMALS.of(q) for q in Q if q not in by_unit), system
        assert decimals.chart == DEFAULT_DECIMALS.chart
        # one step of the last decimal is never larger than one of the internal unit
        assert all(to_internal(10.0 ** -decimals.of(q), q, system) <= 0.01 * (1 + 1e-12) for q in by_unit), system
    assert Decimals.of_system(S.METRIC_KPA) == DEFAULT_DECIMALS
    try:
        Decimals.of_system("furlongs")
    except UnitError:
        return
    raise AssertionError("an unknown system has decimals")


def test_a_stress_reads_the_same_in_mpa_as_in_kpa():
    """What the change is for: the water of the reference case is not half a unit away in another system."""

    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    assert S.METRIC_MPA.format(24.17, Q.STRESS) == "0.02417 MPa"
    assert S.METRIC_MPA.format(9.81, Q.UNIT_WEIGHT) == "0.00981 MN/m³"
    assert S.METRIC_MPA.format(6.0, Q.FORCE) == "0.00600 MN"
    assert S.METRIC_MPA.format(27.0, Q.UNIT_WEIGHT) == "0.02700 MN/m³"
    assert S.METRIC_MPA.format(24.17, Q.STRESS, 2) == "0.02 MPa"  # what a program gives, it gets


# ------------------------------------------------------------ T4: writing (RF-14, RF-15)


def test_a_value_with_its_decimals_and_its_unit():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    kpa = S.METRIC_KPA
    assert kpa.format(12.5, Q.FORCE) == "12.50 kN"
    assert kpa.format(45.0, Q.ANGLE) == "45.00°"  # the degree sign is written against the number
    assert kpa.format(1.7512, Q.SAFETY_FACTOR) == "1.751"  # no unit
    assert kpa.format(2.0, Q.SCALE) == "2.00" and kpa.format(0.25, Q.DIMENSIONLESS) == "0.25"
    assert kpa.format(1234567.891, Q.STRESS) == "1234567.89 kPa"  # no thousands separator
    assert S.IMPERIAL_PSF.format(0.08, Q.COORDINATE) == "0.26 ft"  # converted: 0.08 m = 0.2625 ft
    assert S.METRIC_MPA.format(250.0, Q.STRESS) == "0.25000 MPa"
    assert S.IMPERIAL_KSF.format(4.4482216152605, Q.WEIGHT) == "1.000 kips"
    assert S.METRIC_TONNES.format(9.80665, Q.UNIT_WEIGHT) == "1.000 tonnes/m³"


def test_the_decimals_move_the_text():
    """Rule 7: the decimals given change what is written; an integer is the same for any quantity."""

    from ogr_coreblock.units import DEFAULT_DECIMALS
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    kpa = S.METRIC_KPA
    assert kpa.format(3.14159, Q.LENGTH, 4) == "3.1416 m"
    assert kpa.format(3.14159, Q.LENGTH, 0) == "3 m"
    assert kpa.format(3.14159, Q.LENGTH, dataclasses.replace(DEFAULT_DECIMALS, length=5)) == "3.14159 m"
    assert kpa.format(3.14159, Q.COORDINATE, dataclasses.replace(DEFAULT_DECIMALS, length=5)) == "3.14 m"
    assert kpa.format(3.14159, Q.LENGTH, None) == kpa.format(3.14159, Q.LENGTH, DEFAULT_DECIMALS) == "3.14 m"


def test_bad_decimals_given_as_an_integer_are_an_error():
    from ogr_coreblock.units import Quantity, UnitError, UnitSystem

    for bad in (-1, 9, 1.5):
        try:
            UnitSystem.METRIC_KPA.format(1.0, Quantity.VOLUME, bad)
        except UnitError as exc:
            assert "volume" in str(exc), str(exc)
        else:
            raise AssertionError(f"{bad!r} decimals were accepted")


def test_no_minus_zero_infinities_and_nan():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    kpa = S.METRIC_KPA
    assert kpa.format(-0.0, Q.FORCE) == "0.00 kN"
    assert kpa.format(-0.004, Q.FORCE, 0) == "-0.00400 kN"  # not a false zero (RF-15), with its sign
    assert kpa.format(np.inf, Q.SAFETY_FACTOR) == "∞"
    assert kpa.format(-np.inf, Q.FORCE) == "-∞"
    assert kpa.format(np.nan, Q.STRESS) == "—"


def test_a_value_that_is_not_zero_is_never_written_as_zero():
    """RF-15: three significant figures when its decimals would write a zero, up to eight."""

    from ogr_coreblock.units import DEFAULT_DECIMALS
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    mpa = S.METRIC_MPA
    assert mpa.format(S.METRIC_MPA.water_unit_weight, Q.UNIT_WEIGHT, 2) == "0.01 MN/m³"  # not a zero
    assert mpa.format(4.0, Q.FORCE, 2) == "0.00400 MN"
    assert mpa.format(-4.0, Q.FORCE, DEFAULT_DECIMALS) == "-0.00400 MN"
    assert mpa.format(6.0, Q.FORCE, 2) == "0.01 MN"  # 0.006 rounds to 0.01: not a zero
    assert mpa.format(0.001, Q.FORCE) == "0.00000100 MN"  # nor with the five of its system
    assert S.METRIC_KPA.format(1e-12, Q.FORCE) == "0.00000000 kN"  # eight at most
    assert S.METRIC_KPA.format(-1e-12, Q.FORCE) == "0.00000000 kN"
    assert S.METRIC_KPA.format(0.0, Q.FORCE) == "0.00 kN"


def test_an_array_gives_texts_of_its_shape():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    texts = S.METRIC_KPA.format(np.array([[1.0, np.nan], [np.inf, 2.5]]), Q.SAFETY_FACTOR)
    assert isinstance(texts, np.ndarray) and texts.shape == (2, 2)
    assert texts.tolist() == [["1.000", "—"], ["∞", "2.500"]], texts
    assert isinstance(S.METRIC_KPA.format(1.0, Q.LENGTH), str)
    assert S.METRIC_KPA.format([], Q.LENGTH).shape == (0,)


def test_an_unknown_quantity_is_an_error():
    from ogr_coreblock.units import UnitError, UnitSystem

    for bad in (0, 14, "length"):
        try:
            UnitSystem.METRIC_KPA.format(1.0, bad)
        except UnitError as exc:
            assert repr(bad) in str(exc) or str(bad) in str(exc), str(exc)
        else:
            raise AssertionError(f"quantity {bad!r} was written")
