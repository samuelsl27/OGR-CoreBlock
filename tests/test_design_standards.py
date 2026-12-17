# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009: the partial factors, the design standards and the results of ``ogr_coreblock.design``
(RF-1–RF-3, RF-5–RF-7, RF-14, RF-15)."""

from __future__ import annotations

import math

import numpy as np

# ------------------------------------------------------------ T1: the factors (RF-1, RF-15)

#: RF-1: key, symbol, group and whether it divides, in the order of the spec
SPEC_FACTORS = (
    ("permanent_unfavourable", "γG", "permanent_actions", False),
    ("permanent_favourable", "γG", "permanent_actions", False),
    ("variable_unfavourable", "γQ", "variable_actions", False),
    ("variable_favourable", "γQ", "variable_actions", False),
    ("effective_cohesion", "γc′", "material_parameters", True),
    ("shearing_resistance", "γφ′", "material_parameters", True),
    ("weight_density", "γγ", "material_parameters", True),
    ("shear_strength_other_models", "", "material_parameters", True),
    ("earth_resistance", "γRe", "resistance", True),
    ("anchorage_tensile_and_plate", "γa", "anchorage", True),
    ("anchorage_bond", "γa", "anchorage", True),
    ("anchorage_shear", "γa", "anchorage", True),
    ("seismic_coefficient", "", "seismic", False),
    ("water_pressure", "", "water", False),
    ("shotcrete_shear_strength", "", "shotcrete", True),
)


def test_the_factors_are_the_fifteen_of_the_spec_in_its_order():
    from ogr_coreblock.design import FACTOR_SLOTS, FACTORS, Factor

    assert FACTOR_SLOTS == len(FACTORS) == len(Factor) == 15
    assert tuple((f.key, f.symbol, f.group, f.divides) for f in FACTORS) == SPEC_FACTORS
    for factor in Factor:
        assert FACTORS[factor].key == factor.name.lower(), factor
    assert [int(f) for f in Factor] == list(range(15))


def test_only_the_favourable_variable_factor_may_be_zero():
    from ogr_coreblock.design import FACTORS, Factor

    assert [f.key for f in FACTORS if f.zero_allowed] == [FACTORS[Factor.VARIABLE_FAVOURABLE].key]


def test_the_classes_of_a_load_have_no_zero():
    from ogr_coreblock.design import LoadAction, LoadEffect

    assert {k.name: int(k) for k in LoadAction} == {"PERMANENT": 1, "VARIABLE": 2}
    assert {k.name: int(k) for k in LoadEffect} == {"UNFAVOURABLE": 1, "FAVOURABLE": 2, "NEUTRAL": 3}


def test_the_results_have_the_fields_of_the_plan():
    from ogr_coreblock.design import BoltDesignResult, DesignValueResult, JointDesignResult

    assert JointDesignResult._fields == ("params", "waviness", "strength_factor", "valid", "code")
    assert DesignValueResult._fields == ("value", "valid", "code")
    assert BoltDesignResult._fields == ("params", "table", "valid", "code")


# ------------------------------------------------------------ T2: the standards (RF-2, RF-3, RF-5–RF-7, RF-14)

#: RF-3: the predefined standards of Eurocode 7 for slopes, by key, as the table of the spec (in the
#: order of Factor). The source and the screenshots are checked in ``test_design_validation``.
EUROCODE_7 = {
    "eurocode_7_da1_c1": (1.35, 1.0, 1.5, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.1, 1.1, 1.1, 1.0, 1.0, 1.0),
    "eurocode_7_da1_c2": (1.0, 1.0, 1.3, 0.0, 1.25, 1.25, 1.0, 1.25, 1.0, 1.1, 1.1, 1.1, 1.0, 1.0, 1.0),
    "eurocode_7_da2": (1.35, 1.0, 1.5, 0.0, 1.0, 1.0, 1.0, 1.0, 1.1, 1.1, 1.1, 1.1, 1.0, 1.0, 1.0),
    "eurocode_7_da3": (1.0, 1.0, 1.3, 0.0, 1.25, 1.25, 1.0, 1.25, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0),
}


def test_the_predefined_standards_are_none_the_four_of_eurocode_7_and_bs_8006():
    """RF-2, RF-3 and RF-4 (change of 2026-12-17): BS 8006-1:2010, section 7, the last one, so that no row of
    the lists of the programs moves; its values are checked in ``test_design_validation``."""

    from ogr_coreblock.design import NONE, STANDARDS

    assert list(STANDARDS) == ["none", *EUROCODE_7, "bs_8006_1_2010_section_7"]
    assert STANDARDS["none"] is NONE
    assert NONE.factors == (1.0,) * 15 and NONE.predefined and NONE.name == "none"
    for key, factors in EUROCODE_7.items():
        standard = STANDARDS[key]
        assert standard.name == key and standard.predefined, key
        assert standard.factors == factors, key


def test_a_factor_is_found_by_its_key_or_its_position():
    from ogr_coreblock.design import STANDARDS, Factor, FactorError

    da2 = STANDARDS["eurocode_7_da2"]
    assert da2.factor("earth_resistance") == da2.factor(Factor.EARTH_RESISTANCE) == 1.1
    try:
        da2.factor("undrained_strength")
    except FactorError as error:
        assert error.key == "undrained_strength"
    else:
        raise AssertionError("an unknown key must be refused")


def test_the_standards_cannot_be_changed():
    from ogr_coreblock.design import NONE, STANDARDS

    for attempt in (lambda: setattr(NONE, "factors", (2.0,) * 15), lambda: setattr(NONE, "name", "x"),
                    lambda: STANDARDS.__setitem__("none", NONE), lambda: STANDARDS.pop("none")):
        try:
            attempt()
        except (AttributeError, TypeError):
            pass
        else:
            raise AssertionError("a predefined standard must be read-only (RF-5)")
    assert isinstance(NONE.factors, tuple)


def test_a_user_standard_starts_from_its_base_with_a_unique_name():
    from ogr_coreblock.design import STANDARDS, Factor

    base = STANDARDS["eurocode_7_da1_c2"]
    mine = base.derive("Mine", existing=["Mine", "Mine (2)", "Other"], earth_resistance=1.2)
    assert mine.name == "Mine (3)" and not mine.predefined
    expected = list(base.factors)
    expected[Factor.EARTH_RESISTANCE] = 1.2
    assert mine.factors == tuple(expected)
    assert base.factors[Factor.EARTH_RESISTANCE] == 1.0  # the base is not touched
    assert base.derive("Fresh").name == "Fresh" and base.derive("Fresh").factors == base.factors


def test_a_unique_name_adds_the_first_free_number():
    from ogr_coreblock.design import DesignStandard

    assert DesignStandard.unique_name("A", []) == "A"
    assert DesignStandard.unique_name("A", ["A"]) == "A (2)"
    assert DesignStandard.unique_name("A", ["A", "A (2)", "A (4)"]) == "A (3)"
    assert DesignStandard.unique_name("  B  ", ["B"]) == "B (2)"
    try:
        DesignStandard.unique_name("   ", [])
    except ValueError:
        pass
    else:
        raise AssertionError("a standard needs a name")


def test_a_bad_factor_is_refused_with_its_key():
    from ogr_coreblock.design import NONE, DesignStandard, FactorError

    for key, value in (("earth_resistance", 0.0), ("effective_cohesion", -1.0), ("water_pressure", math.nan),
                       ("seismic_coefficient", math.inf), ("permanent_favourable", 0.0),
                       ("variable_favourable", -0.1)):
        try:
            NONE.derive("Bad", **{key: value})
        except FactorError as error:
            assert error.key == key and (error.value == value or math.isnan(value)), (key, error)
        else:
            raise AssertionError(f"{key} = {value} must be refused (RF-7)")
    assert NONE.derive("Zero", variable_favourable=0.0).factors[3] == 0.0  # Eurocode 7 sets it to 0
    try:
        NONE.derive("Unknown", undrained_strength=1.4)
    except FactorError as error:
        assert error.key == "undrained_strength"
    else:
        raise AssertionError("an unknown factor must be refused")
    try:
        DesignStandard("Short", (1.0,) * 14)
    except FactorError as error:
        assert error.key is None
    else:
        raise AssertionError("a standard needs its fifteen factors")


def test_the_first_bad_factor_is_told_without_an_exception():
    from ogr_coreblock.design import DesignStandard

    factors = [1.0] * 15
    assert DesignStandard.invalid_factor(factors) is None
    factors[8] = -1.0
    factors[12] = 0.0
    assert DesignStandard.invalid_factor(factors) == "earth_resistance"
    assert DesignStandard.invalid_factor({"water_pressure": 0.0}) == "water_pressure"
    assert DesignStandard.invalid_factor({"nonsense": 1.0}) == "nonsense"
    assert DesignStandard.invalid_factor({"variable_favourable": 0.0}) is None


def test_only_the_standard_none_gives_a_factor_of_safety():
    from ogr_coreblock.design import NONE, STANDARDS

    assert not NONE.over_design
    assert all(STANDARDS[key].over_design for key in EUROCODE_7)
    ones = NONE.derive("All ones")
    assert ones.factors == NONE.factors and ones.over_design  # a chosen standard, even if neutral


def test_the_factors_of_a_standard_as_an_array_for_the_calculations():
    from ogr_coreblock.design import STANDARDS

    values = STANDARDS["eurocode_7_da2"].values
    assert isinstance(values, np.ndarray) and values.shape == (15,) and values.dtype == float
    assert tuple(values) == EUROCODE_7["eurocode_7_da2"]
    values[0] = 9.0  # a copy: the standard stays as it was
    assert STANDARDS["eurocode_7_da2"].factors[0] == 1.35
