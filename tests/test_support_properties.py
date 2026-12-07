# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008: the types of ``ogr_coreblock.support``, its table of bolt types and its results (RF-9,
RF-15, RF-20)."""

from __future__ import annotations

import math

import numpy as np


def test_the_enumerations_have_the_values_of_the_plan():
    from ogr_coreblock.support import BoltFailure, BoltType, DeformationMode, EfficiencyMethod

    assert {k.name: int(k) for k in BoltType} == {
        "SIMPLE": 1, "MECHANICAL": 2, "GROUTED": 3, "CABLE": 4, "SPLIT_SET": 5, "SWELLEX": 6, "USER_DEFINED": 7}
    assert {k.name: int(k) for k in EfficiencyMethod} == {"NONE": 0, "COSINE": 1, "LINEAR": 2, "BINARY": 3}
    assert {k.name: int(k) for k in DeformationMode} == {
        "NONE": 0, "A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6}
    assert {k.name: int(k) for k in BoltFailure} == {
        "NONE": 0, "PULLOUT": 1, "TENSILE": 2, "STRIPPING": 3, "SHEAR": 4, "COMPRESSION": 5, "USER_DEFINED": 6,
        "SIMPLE_FORCE": 7}


def test_the_slots_of_the_parameters():
    from ogr_coreblock.support import BOLT_PARAMETER_SLOTS, BOLT_PARAMETERS

    assert BOLT_PARAMETER_SLOTS == 6
    assert [(p.key, p.symbol, p.unit) for p in BOLT_PARAMETERS] == [
        ("tensile_capacity", "T", "kN"), ("plate_capacity", "P", "kN"), ("anchor_capacity", "A", "kN"),
        ("bond_strength", "B", "kN/m"), ("bonded_length", "Lb", "m"), ("shear_capacity", "S", "kN")]


def test_the_default_values_of_each_type_are_those_of_the_spec():
    """RF-9: the «default capacity values» of table 2.1.5 of the verification manual of the slope wedge
    program (kN, kN/m, m; the bonded length infinite is the whole bolt)."""

    from ogr_coreblock.support import BOLT_TYPES, BoltType

    inf = math.inf
    expected = {
        BoltType.SIMPLE: ("simple_bolt_force", (0,), (100.0, 0.0, 0.0, 0.0, inf, 0.0)),
        BoltType.MECHANICAL: ("mechanically_anchored", (0, 1, 2), (100.0, 100.0, 100.0, 0.0, inf, 10.0)),
        BoltType.GROUTED: ("grouted_dowel", (0, 1, 3, 4), (240.0, 100.0, 0.0, 340.0, inf, 20.0)),
        BoltType.CABLE: ("cable_bolt", (0, 1, 3), (200.0, 100.0, 0.0, 340.0, inf, 20.0)),
        BoltType.SPLIT_SET: ("split_set", (0, 1, 3), (100.0, 50.0, 0.0, 30.0, inf, 10.0)),
        BoltType.SWELLEX: ("swellex", (0, 1, 3), (100.0, 50.0, 0.0, 120.0, inf, 10.0)),
        BoltType.USER_DEFINED: ("user_defined", (), (0.0, 0.0, 0.0, 0.0, inf, 0.0)),
    }
    assert set(BOLT_TYPES) == set(BoltType)
    for kind, (key, slots, defaults) in expected.items():
        info = BOLT_TYPES[kind]
        assert (info.key, info.slots, info.defaults) == (key, slots, defaults), kind


def test_the_defaults_of_shotcrete_are_those_of_the_slope_program():
    """RF-17: thickness 0.1 m, shear strength 1000 kPa and unit weight 26 kN/m³ (capture 105)."""

    from ogr_coreblock.support import SHOTCRETE_STRENGTH, SHOTCRETE_THICKNESS, SHOTCRETE_UNIT_WEIGHT

    assert (SHOTCRETE_THICKNESS, SHOTCRETE_STRENGTH, SHOTCRETE_UNIT_WEIGHT) == (0.1, 1000.0, 26.0)


def test_the_results_have_the_fields_of_the_plan():
    from ogr_coreblock.support import (BoltCrossingResult, BoltForceResult, CapacityResult, PressureForceResult,
                                       ShotcreteResult)

    assert BoltCrossingResult._fields == (
        "inside", "anchored", "face", "normal", "entry", "exit", "reason", "valid", "code")
    assert CapacityResult._fields == ("capacity", "failure", "valid", "code")
    assert BoltForceResult._fields == (
        "capacity", "efficiency", "deformation", "failure", "magnitude", "force", "active", "passive", "valid",
        "code")
    assert ShotcreteResult._fields == ("perimeter", "capacity", "force", "weight", "area", "valid", "code")
    assert PressureForceResult._fields == ("force", "active", "passive", "valid", "code")


def test_the_enumerations_are_integers_the_batches_can_hold():
    from ogr_coreblock.support import BoltType

    assert np.asarray([BoltType.GROUTED, BoltType.CABLE]).dtype.kind == "i"
