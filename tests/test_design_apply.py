# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009: the design values of the data of a block and the divisor of the strength of spec 006
(RF-11–RF-13, RF-18, RF-19), and that every partial factor moves the number where it acts (AGENTS.md,
rule 7)."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.geometry import code_half_spaces
from ogr_coreblock.orientation import Code, line_vector, plane_normal
from ogr_coreblock.strength import StrengthModel

MC, BB, PC = StrengthModel.MOHR_COULOMB, StrengthModel.BARTON_BANDIS, StrengthModel.POWER_CURVE


def _tan(degrees):
    return np.tan(np.radians(degrees))


def _factors(**changes):
    """The factors of «none» with ``changes`` by key, as an array."""

    from ogr_coreblock.design import NONE

    return NONE.derive("test", **changes).values


# ------------------------------------------------------------ T4: the divisor of the strength in spec 006 (RF-18)

#: the roof wedge of the worked example of the tunnel theory manual (as test_mechanics_validation):
#: three joints 45/0, 45/60, 45/300, code 011; it falls
ROOF_UP = plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector


def _roof(tension=0.0):
    normals = code_half_spaces(ROOF_UP, np.zeros(3), 0b111).normals[0]
    params = np.array([[0.0, 35.0, tension, 0.0]] * 3)
    return normals, params


def _plane(dip=40.0, friction=30.0, cohesion=0.0):
    """A block on one face dipping ``dip`` toward the south, of 10 m² and 100 kN."""

    normal = -plane_normal(dip, 180.0).vector[None]
    return normal, 10.0, MC, np.array([[cohesion, friction, 0.0, 0.0]]), 0.0, 100.0


def test_without_the_divisor_spec_006_does_not_change_and_a_divisor_of_one_neither():
    from ogr_coreblock.mechanics import block_equilibrium

    args = _plane(cohesion=5.0)
    plain = block_equilibrium(*args)
    for one in (None, 1.0, [1.0], [[1.0]]):
        result = block_equilibrium(*args, strength_factor=one)
        for field, a, b in zip(plain._fields, plain, result):
            assert np.array_equal(a, b, equal_nan=True), (one, field)


def test_the_divisor_divides_the_shear_resistance_of_its_face():
    from ogr_coreblock.mechanics import block_equilibrium

    args = _plane(cohesion=5.0)
    plain = block_equilibrium(*args)
    divided = block_equilibrium(*args, strength_factor=1.1)
    assert abs(divided.shear_resistance[0, 0] - plain.shear_resistance[0, 0] / 1.1) <= 1e-12
    assert abs(divided.fs[0] - plain.fs[0] / 1.1) <= 1e-12
    assert divided.normal_force[0, 0] == plain.normal_force[0, 0]


def test_each_face_has_its_own_divisor():
    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    normals = -plane_normal([45.0, 70.0], [125.0, 225.0]).vector
    params = np.array([[0.0, 35.0, 0.0, 0.0], [10.0, 30.0, 0.0, 0.0]])
    plain = block_equilibrium(normals, [50.0, 40.0], MC, params, 0.0, 6385.71)
    assert plain.mode[0] == FailureMode.SLIDING_TWO
    first = block_equilibrium(normals, [50.0, 40.0], MC, params, 0.0, 6385.71, strength_factor=[1.25, 1.0])
    both = block_equilibrium(normals, [50.0, 40.0], MC, params, 0.0, 6385.71, strength_factor=[1.25, 1.25])
    s = plain.shear_resistance[0]
    assert abs(first.resisting_force[0] - (s[0] / 1.25 + s[1])) <= 1e-9
    assert abs(both.fs[0] - plain.fs[0] / 1.25) <= 1e-12
    assert plain.fs[0] > first.fs[0] > both.fs[0]


def test_the_divisor_divides_the_tension_of_a_falling_block():
    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    normals, params = _roof(tension=20.0)
    plain = block_equilibrium(normals, 5.5114, MC, params, 0.0, 9.1125)
    divided = block_equilibrium(normals, 5.5114, MC, params, 0.0, 9.1125, strength_factor=1.1)
    assert plain.mode[0] == FailureMode.FALLS and plain.fs_falling[0] > 0.0
    assert abs(divided.fs_falling[0] - plain.fs_falling[0] / 1.1) <= 1e-12
    assert np.allclose(divided.tensile_resistance[0], plain.tensile_resistance[0] / 1.1, rtol=1e-12, atol=0.0)


def test_the_required_pressure_grows_with_the_divisor_and_gives_the_design_factor():
    from ogr_coreblock.mechanics import block_equilibrium

    args = _plane()
    exposed = 10.0 * line_vector(180.0, 0.0).vector[0]  # a face looking south, out of the slope
    plain = block_equilibrium(*args, exposed=exposed, design_fs=1.0)
    divided = block_equilibrium(*args, exposed=exposed, design_fs=1.0, strength_factor=1.2)
    assert divided.required_pressure[0] > plain.required_pressure[0] > 0.0
    check = block_equilibrium(*args, passive=-divided.required_pressure[0] * exposed, strength_factor=1.2)
    assert abs(check.fs[0] - 1.0) <= 1e-9


def test_a_bad_divisor_is_refused_without_touching_the_other_cases():
    from ogr_coreblock.mechanics import block_equilibrium

    normal, area, model, params, waviness, weight = _plane()
    factor = np.array([[1.0], [np.nan], [0.0], [-1.0], [np.inf], [2.0]])
    result = block_equilibrium(np.repeat(normal, 6, axis=0), area, model, params, waviness, weight,
                               strength_factor=factor)
    assert list(result.code) == [0] + [Code.STRENGTH_FACTOR_INVALID] * 4 + [0]
    assert np.isnan(result.fs[1:5]).all() and abs(result.fs[5] - result.fs[0] / 2.0) <= 1e-12


# ------------------------------------------------------------ T5: the design joint (RF-11)


def test_mohr_coulomb_with_m2_is_the_hand_calculation():
    """c = 10 kPa, φ = 35° with M2 (γc′ = γφ′ = 1.25): 8 kPa and arctan(tan 35°/1.25) = 29.256°
    (spec 009, «Validación numérica»); the tensile strength with γc′ and the waviness with γφ′."""

    from ogr_coreblock.design import STANDARDS, design_joint

    result = design_joint(MC, [10.0, 35.0, 5.0, 0.0], 10.0, STANDARDS["eurocode_7_da1_c2"])
    assert result.valid[0] and result.code[0] == 0
    c, phi, tension, unused = result.params[0]
    assert abs(c - 8.0) <= 1e-12 and abs(tension - 4.0) <= 1e-12 and unused == 0.0
    assert abs(_tan(phi) - _tan(35.0) / 1.25) <= 1e-12 and abs(phi - 29.256) <= 0.0005
    assert abs(_tan(result.waviness[0]) - _tan(10.0) / 1.25) <= 1e-12
    assert result.strength_factor[0] == 1.0


def test_the_earth_resistance_is_the_divisor_of_every_model():
    from ogr_coreblock.design import STANDARDS, design_joint

    joints = ([MC, BB, PC], [[10.0, 35.0, 5.0, 0.0], [10.0, 30000.0, 30.0, 0.0], [0.7, 0.9, 3.0, 2.0]],
              [0.0, 5.0, 5.0])
    result = design_joint(*joints, STANDARDS["eurocode_7_da2"])
    assert np.array_equal(result.params, joints[1]) and np.array_equal(result.waviness, joints[2])
    assert np.allclose(result.strength_factor, [1.1, 1.1, 1.1], rtol=0.0, atol=0.0)


def test_barton_bandis_and_the_power_curve_are_divided_as_a_whole():
    from ogr_coreblock.design import design_joint

    joints = ([BB, PC], [[10.0, 30000.0, 30.0, 0.0], [0.7, 0.9, 3.0, 2.0]], [5.0, 5.0])
    result = design_joint(*joints, _factors(shear_strength_other_models=1.3, earth_resistance=1.2,
                                            effective_cohesion=2.0, shearing_resistance=2.0))
    assert np.array_equal(result.params, joints[1]) and np.array_equal(result.waviness, joints[2])
    assert np.allclose(result.strength_factor, 1.3 * 1.2, rtol=1e-15, atol=0.0)


def test_with_every_factor_one_the_joint_is_the_same_to_the_bit():
    from ogr_coreblock.design import NONE, design_joint

    rng = np.random.default_rng(9)
    n = 1000
    model = rng.integers(1, 4, n)
    params = np.stack([rng.uniform(0.0, 50.0, n), rng.uniform(0.0, 89.0, n), rng.uniform(0.0, 50.0, n),
                       rng.uniform(0.0, 20.0, n)], axis=1)
    params[model == BB, 1] = rng.uniform(1e3, 1e5, (model == BB).sum())
    waviness = rng.uniform(0.0, 89.0, n)
    result = design_joint(model, params, waviness, NONE)
    assert np.array_equal(result.params, params) and np.array_equal(result.waviness, waviness)
    assert (result.strength_factor == 1.0).all()


def test_each_factor_of_the_joint_moves_its_number():
    """Rule 7: γc′ moves c and σt; γφ′ moves φ and i; the factor of the other models and γRe move the
    divisor (and, through spec 006, the factor of safety); none moves what is not its own."""

    from ogr_coreblock.design import design_joint
    from ogr_coreblock.mechanics import block_equilibrium

    mc = (MC, [10.0, 35.0, 5.0, 0.0], 10.0)
    base = design_joint(*mc, _factors())
    cohesion = design_joint(*mc, _factors(effective_cohesion=2.0))
    assert np.array_equal(cohesion.params[0, [1, 3]], base.params[0, [1, 3]])
    assert np.allclose(cohesion.params[0, [0, 2]], [5.0, 2.5], rtol=1e-15, atol=0.0)
    friction = design_joint(*mc, _factors(shearing_resistance=2.0))
    assert friction.params[0, 1] < base.params[0, 1] and friction.waviness[0] < base.waviness[0]
    assert np.array_equal(friction.params[0, [0, 2]], base.params[0, [0, 2]])

    normal, area, _, _, _, weight = _plane(dip=35.0)
    bb = (BB, [10.0, 30000.0, 25.0, 0.0], 0.0)
    for key in ("shear_strength_other_models", "earth_resistance"):
        joint = design_joint(*bb, _factors(**{key: 1.25}))
        assert joint.strength_factor[0] == 1.25, key
        plain = block_equilibrium(normal, area, BB, bb[1], 0.0, weight)
        designed = block_equilibrium(normal, area, BB, joint.params, joint.waviness, weight,
                                     strength_factor=joint.strength_factor)
        assert abs(designed.fs[0] - plain.fs[0] / 1.25) <= 1e-12, key
    assert design_joint(*mc, _factors(shear_strength_other_models=1.25)).strength_factor[0] == 1.0


def test_bad_joints_and_bad_factors_have_their_codes():
    from ogr_coreblock.design import design_joint

    good = _factors()
    bad = _factors()
    bad[8] = 0.0
    result = design_joint([MC, 9, MC, BB, MC], [[1.0, 35.0, 0.0, 0.0], [1.0, 35.0, 0.0, 0.0],
                                                [1.0, 95.0, 0.0, 0.0], [1.0, 0.0, 30.0, 0.0],
                                                [1.0, 35.0, 0.0, 0.0]],
                          0.0, np.stack([good, good, good, good, bad]))
    assert list(result.code) == [0, Code.STRENGTH_MODEL_UNKNOWN, Code.FRICTION_ANGLE_OUT_OF_RANGE,
                                 Code.JCS_INVALID, Code.FACTOR_INVALID]
    assert np.isnan(result.params[1:]).all() and np.isnan(result.strength_factor[1:]).all()
    assert result.valid[0] and not result.valid[1:].any()
    nan = _factors()
    nan[3] = -0.5  # the favourable variable factor may be 0, not negative
    assert design_joint(MC, [1.0, 35.0, 0.0, 0.0], 0.0, nan).code[0] == Code.FACTOR_INVALID


# ------------------------------------------------------------ T6: the actions (RF-12)


def test_the_weight_takes_the_unfavourable_permanent_factor_whole_and_the_weight_density():
    """The single source principle as the tutorials of design of the reference programs apply it:
    the whole unit weight ×1.35 in DA2; γγ divides it."""

    from ogr_coreblock.design import STANDARDS, design_weight

    assert abs(design_weight(80.258, STANDARDS["eurocode_7_da2"]).value[0] - 80.258 * 1.35) <= 1e-12
    assert design_weight(80.258, STANDARDS["eurocode_7_da1_c2"]).value[0] == 80.258
    weight = design_weight([100.0, 100.0], np.stack([_factors(permanent_unfavourable=1.2),
                                                     _factors(permanent_unfavourable=1.2, weight_density=1.5)]))
    assert np.allclose(weight.value, [120.0, 80.0], rtol=1e-15, atol=0.0)
    assert design_weight(100.0, _factors(permanent_favourable=2.0, variable_unfavourable=2.0)).value[0] == 100.0


def test_a_load_takes_the_factor_of_its_class():
    from ogr_coreblock.design import LoadAction, LoadEffect, design_load

    force = np.array([3.0, -4.0, 12.0])
    factors = _factors(permanent_unfavourable=1.35, permanent_favourable=0.9, variable_unfavourable=1.5,
                       variable_favourable=0.5)
    classes = [(LoadAction.PERMANENT, LoadEffect.UNFAVOURABLE, 1.35), (LoadAction.PERMANENT, LoadEffect.FAVOURABLE, 0.9),
               (LoadAction.VARIABLE, LoadEffect.UNFAVOURABLE, 1.5), (LoadAction.VARIABLE, LoadEffect.FAVOURABLE, 0.5),
               (LoadAction.PERMANENT, LoadEffect.NEUTRAL, 1.0), (LoadAction.VARIABLE, LoadEffect.NEUTRAL, 1.0)]
    action, effect, expected = (np.array(column) for column in zip(*classes))
    result = design_load(force, action, effect, factors)
    assert result.valid.all() and result.value.shape == (6, 3)
    assert np.array_equal(result.value, expected[:, None] * force)


def test_a_favourable_variable_load_vanishes_with_eurocode_7():
    from ogr_coreblock.design import STANDARDS, LoadAction, LoadEffect, design_load

    result = design_load([10.0, 0.0, -5.0], LoadAction.VARIABLE, LoadEffect.FAVOURABLE, STANDARDS["eurocode_7_da2"])
    assert np.array_equal(result.value[0], [0.0, 0.0, -0.0])


def test_water_and_the_seismic_coefficient_take_their_own_factors():
    from ogr_coreblock.design import NONE, design_seismic, design_water

    water = design_water([1.0, 2.0, 3.0], _factors(water_pressure=1.2, permanent_unfavourable=2.0))
    assert np.allclose(water.value[0], [1.2, 2.4, 3.6], rtol=1e-15, atol=0.0)
    assert np.array_equal(design_water([1.0, 2.0, 3.0], NONE).value[0], [1.0, 2.0, 3.0])
    seismic = design_seismic([0.1, 0.0], _factors(seismic_coefficient=1.5, variable_unfavourable=2.0))
    assert np.allclose(seismic.value, [0.15, 0.0], rtol=1e-15, atol=0.0)


def test_each_factor_of_the_actions_moves_the_factor_of_safety():
    """Rule 7: on a block of spec 006 with a load of each class, water and a seismic coefficient,
    each factor of the actions changes the factor of safety."""

    from ogr_coreblock.design import (LoadAction, LoadEffect, design_load, design_seismic, design_water,
                                      design_weight)
    from ogr_coreblock.mechanics import block_equilibrium

    normal, area, model, params, waviness, weight = _plane(dip=35.0, friction=40.0, cohesion=2.0)
    push = np.array([0.0, -20.0, 0.0])  # down the dip (toward the south)
    hold = np.array([0.0, 15.0, 0.0])
    water = np.array([0.0, -5.0, 8.0])

    def fs(factors):
        loads = (design_load(push, LoadAction.PERMANENT, LoadEffect.UNFAVOURABLE, factors).value
                 + design_load(hold, LoadAction.PERMANENT, LoadEffect.FAVOURABLE, factors).value
                 + design_load(push, LoadAction.VARIABLE, LoadEffect.UNFAVOURABLE, factors).value
                 + design_load(hold, LoadAction.VARIABLE, LoadEffect.FAVOURABLE, factors).value
                 + design_water(water, factors).value)
        return block_equilibrium(normal, area, model, params, waviness, design_weight(weight, factors).value,
                                 loads, seismic=design_seismic(0.1, factors).value).fs[0]

    plain = fs(_factors())
    for key in ("permanent_unfavourable", "permanent_favourable", "variable_unfavourable", "variable_favourable",
                "weight_density", "water_pressure", "seismic_coefficient"):
        assert fs(_factors(**{key: 1.3})) != plain, key


def test_bad_actions_have_their_codes():
    from ogr_coreblock.design import design_load, design_seismic, design_water, design_weight

    good, bad = _factors(), _factors()
    bad[0] = np.nan
    weight = design_weight([1.0, -1.0, np.nan, 1.0], np.stack([good, good, good, bad]))
    assert list(weight.code) == [0, Code.WEIGHT_INVALID, Code.WEIGHT_INVALID, Code.FACTOR_INVALID]
    assert np.isnan(weight.value[1:]).all()
    load = design_load([[1.0, 0.0, 0.0], [np.inf, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 0.0, 0.0]],
                       [1, 1, 0, 1, 1], [1, 1, 1, 4, 1], np.stack([good, good, good, good, bad]))
    assert list(load.code) == [0, Code.FORCE_NOT_FINITE, Code.LOAD_ACTION_UNKNOWN, Code.LOAD_EFFECT_UNKNOWN,
                               Code.FACTOR_INVALID]
    assert np.isnan(load.value[1:]).all() and not np.isnan(load.value[0]).any()
    assert design_water([np.nan, 0.0, 0.0], good).code[0] == Code.FORCE_NOT_FINITE
    seismic = design_seismic([-0.1, np.nan, 0.2], good)
    assert list(seismic.code) == [Code.SEISMIC_COEFFICIENT_INVALID] * 2 + [0]


# ------------------------------------------------------------ T7: bolts and shotcrete (RF-13)

INF = np.inf


def _bolts():
    """Three bolts (spec 008): grouted (T, P, B, Lb, S), mechanically anchored (T, P, A, S) and simple
    (F), and the table of none."""

    from ogr_coreblock.support import BoltType

    kind = np.array([BoltType.GROUTED, BoltType.MECHANICAL, BoltType.SIMPLE])
    params = np.array([[240.0, 100.0, 0.0, 340.0, 4.0, 20.0],
                       [100.0, 120.0, 90.0, 0.0, INF, 10.0],
                       [150.0, 0.0, 0.0, 0.0, INF, 0.0]])
    return kind, params


def test_each_capacity_of_a_bolt_takes_its_anchorage_factor():
    from ogr_coreblock.design import design_bolts

    kind, params = _bolts()
    result = design_bolts(kind, params, None, _factors(anchorage_tensile_and_plate=1.2, anchorage_bond=1.5,
                                                       anchorage_shear=2.0))
    assert result.valid[0] and result.params.shape == (1, 3, 6)
    expected = params.copy()
    expected[:, [0, 1]] /= 1.2
    expected[:, [2, 3]] /= 1.5
    expected[:, 5] /= 2.0
    assert np.allclose(result.params[0], expected, rtol=1e-15, atol=0.0)
    assert np.array_equal(result.params[0, :, 4], params[:, 4])  # the bonded length is a length


def test_the_table_of_a_user_defined_bolt_takes_the_tensile_factor():
    from ogr_coreblock.design import design_bolts
    from ogr_coreblock.support import BoltType

    table = np.array([[[0.0, 50.0], [2.0, 100.0], [np.nan, np.nan]]])
    result = design_bolts([BoltType.USER_DEFINED], np.zeros((1, 6)), table,
                          _factors(anchorage_tensile_and_plate=1.25, anchorage_bond=3.0))
    assert np.array_equal(result.table[0, 0, :2, 0], [0.0, 2.0])
    assert np.allclose(result.table[0, 0, :2, 1], [40.0, 80.0], rtol=1e-15, atol=0.0)
    assert np.isnan(result.table[0, 0, 2]).all()


def test_the_capacity_of_spec_008_is_divided_in_each_failure_mode():
    """With every anchorage factor 1.1 (Eurocode 7), each failure mode of the diagram of spec 008 —
    pullout, tensile, stripping of a grouted dowel; anchor, bar, plate of a mechanically anchored
    bolt; a simple force— gives its capacity / 1.1 and keeps its mode (spec 008, RF-19)."""

    from ogr_coreblock.design import STANDARDS, design_bolts
    from ogr_coreblock.support import BoltFailure, BoltType, bolt_capacity

    da1 = STANDARDS["eurocode_7_da1_c1"]
    cases = [  # kind, params, Lw, La, L, mode
        (BoltType.GROUTED, [240.0, 100.0, 0.0, 340.0, INF, 0.0], 3.0, 0.2, 5.0, BoltFailure.PULLOUT),
        (BoltType.GROUTED, [240.0, 100.0, 0.0, 340.0, INF, 0.0], 1.5, 3.0, 5.0, BoltFailure.TENSILE),
        (BoltType.GROUTED, [240.0, 100.0, 0.0, 340.0, INF, 0.0], 0.1, 4.8, 5.0, BoltFailure.STRIPPING),
        (BoltType.MECHANICAL, [100.0, 120.0, 90.0, 0.0, INF, 0.0], 1.0, 2.0, 5.0, BoltFailure.PULLOUT),
        (BoltType.MECHANICAL, [80.0, 120.0, 90.0, 0.0, INF, 0.0], 1.0, 2.0, 5.0, BoltFailure.TENSILE),
        (BoltType.MECHANICAL, [100.0, 60.0, 90.0, 0.0, INF, 0.0], 1.0, 2.0, 5.0, BoltFailure.STRIPPING),
        (BoltType.SIMPLE, [150.0, 0.0, 0.0, 0.0, INF, 0.0], 1.0, 2.0, 5.0, BoltFailure.SIMPLE_FORCE),
    ]
    for kind, params, inside, anchored, length, mode in cases:
        plain = bolt_capacity([kind], [params], [inside], [anchored], [length])
        designed = design_bolts([kind], [params], None, da1)
        factored = bolt_capacity([kind], designed.params[0], [inside], [anchored], [length])
        assert plain.failure[0, 0] == factored.failure[0, 0] == mode, (kind, mode, plain.failure, factored.failure)
        assert abs(factored.capacity[0, 0] - plain.capacity[0, 0] / 1.1) <= 1e-12 * plain.capacity[0, 0], mode


def test_each_anchorage_factor_moves_the_capacity_or_the_shear():
    """Rule 7: the tensile and plate factor moves a bar that breaks, the bond factor a dowel that
    pulls out, the shear factor the shear capacity a bolt applies in mode D (spec 008)."""

    from ogr_coreblock.design import design_bolts
    from ogr_coreblock.support import BoltType, bolt_capacity, bolt_forces

    def capacity(kind, params, inside, anchored, key):
        designed = design_bolts([kind], [params], None, _factors(**{key: 1.3})).params[0]
        return (bolt_capacity([kind], [params], [inside], [anchored], [5.0]).capacity[0, 0],
                bolt_capacity([kind], designed, [inside], [anchored], [5.0]).capacity[0, 0])

    grouted = [240.0, 100.0, 0.0, 340.0, INF, 20.0]
    for key, inside, anchored in (("anchorage_tensile_and_plate", 1.5, 3.0), ("anchorage_bond", 3.0, 0.2)):
        plain, factored = capacity(BoltType.GROUTED, grouted, inside, anchored, key)
        assert abs(factored - plain / 1.3) <= 1e-12 * plain, key

    # a block sliding south on a joint 30/180; a bolt from the north, across the joint, getting longer
    s = line_vector(180.0, 30.0).vector[0]
    normal = plane_normal(30.0, 180.0).vector[0]
    bolt = line_vector(0.0, 30.0).vector[0]
    designed = design_bolts([BoltType.GROUTED], [grouted], None, _factors(anchorage_shear=1.3)).params[0]
    forces = [bolt_forces([BoltType.GROUTED], p, [1.5], [3.0], [5.0], [bolt], [normal], s, shear=True)
              for p in ([grouted], designed)]
    assert abs(forces[1].magnitude[0, 0] - forces[0].magnitude[0, 0] / 1.3) <= 1e-12 * 20.0


def test_the_shotcrete_takes_its_own_factor():
    from ogr_coreblock.design import NONE, design_shotcrete

    result = design_shotcrete([1000.0, 500.0], _factors(shotcrete_shear_strength=1.25, earth_resistance=2.0))
    assert result.value.shape == (1, 2) and np.allclose(result.value[0], [800.0, 400.0], rtol=1e-15, atol=0.0)
    assert np.array_equal(design_shotcrete([1000.0, 500.0], NONE).value[0], [1000.0, 500.0])


def test_bad_bolts_and_bad_shotcrete_have_their_codes():
    from ogr_coreblock.design import design_bolts, design_shotcrete
    from ogr_coreblock.support import BoltType

    good, bad = _factors(), _factors()
    bad[9] = -1.0
    kind = np.array([[BoltType.GROUTED], [9], [BoltType.GROUTED], [BoltType.USER_DEFINED], [BoltType.GROUTED]])
    params = np.tile([240.0, 100.0, 0.0, 340.0, INF, 20.0], (5, 1, 1))
    params[2, 0, 0] = -5.0
    table = np.tile(np.array([[0.0, 1.0], [2.0, 3.0]]), (5, 1, 1, 1))
    table[3, 0, 1, 0] = -1.0  # distances that do not grow
    result = design_bolts(kind, params, table, np.stack([good, good, good, good, bad]))
    assert list(result.code) == [0, Code.BOLT_TYPE_UNKNOWN, Code.BOLT_PARAMETER_INVALID, Code.BOLT_TABLE_INVALID,
                                 Code.FACTOR_INVALID]
    assert np.isnan(result.params[1:]).all() and np.isnan(result.table[1:]).all()
    shotcrete = design_shotcrete([[1.0, 2.0], [-1.0, 2.0], [1.0, np.nan], [1.0, 2.0]], np.stack([good] * 3 + [bad]))
    assert list(shotcrete.code) == [0, Code.SHOTCRETE_INVALID, Code.SHOTCRETE_INVALID, Code.FACTOR_INVALID]
    bad_shot = _factors()
    bad_shot[14] = 0.0
    assert design_shotcrete([1.0], bad_shot).code[0] == Code.FACTOR_INVALID
