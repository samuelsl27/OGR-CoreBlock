# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005: the strength models, their parameters and the codes of bad data (RF-5, RF-16, RF-18)."""

from __future__ import annotations

import math

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.orientation import Code
from ogr_coreblock.strength import (
    HOEK_MAX_ANGLE,
    MODELS,
    PARAMETER_SLOTS,
    WAVINESS,
    WAVINESS_FORMULA,
    ModelInfo,
    ParameterInfo,
    StrengthModel,
)
from ogr_coreblock.strength.models import check_joints

MC, BB, PC = StrengthModel.MOHR_COULOMB, StrengthModel.BARTON_BANDIS, StrengthModel.POWER_CURVE


# ------------------------------------------------------------ the table (RF-5, RF-16)


def test_there_are_three_models_and_none_is_zero():
    assert [int(m) for m in StrengthModel] == [1, 2, 3]
    assert set(MODELS) == set(StrengthModel)
    assert all(isinstance(info, ModelInfo) for info in MODELS.values())


def test_the_parameters_of_each_model_are_in_the_order_of_the_plan():
    keys = {model: [p.key for p in info.parameters] for model, info in MODELS.items()}
    assert keys[MC] == ["cohesion", "friction_angle", "tensile_strength"]
    assert keys[BB] == ["jrc", "jcs", "residual_friction_angle"]
    assert keys[PC] == ["a", "b", "cohesion", "d"]
    assert all(len(info.parameters) <= PARAMETER_SLOTS == 4 for info in MODELS.values())
    assert all(isinstance(p, ParameterInfo) for info in MODELS.values() for p in info.parameters)


def test_the_defaults_are_those_of_the_reference_programs():
    """Spec 005, RF-5: the defaults of the joint-property dialog of the reference program for
    slopes (the one for tunnels agrees on everything but c of Mohr-Coulomb)."""

    defaults = {model: [p.default for p in info.parameters] for model, info in MODELS.items()}
    assert defaults[MC] == [0.0, 35.0, 0.0]
    assert defaults[BB] == [10.0, 30000.0, 30.0]
    assert defaults[PC] == [0.7, 1.0, 3.0, 0.0]
    assert WAVINESS.default == 0.0 and WAVINESS.key == "waviness_angle" and WAVINESS.unit == "°"


def test_every_parameter_has_its_symbol_unit_and_range():
    units = {p.key: p.unit for info in MODELS.values() for p in info.parameters}
    assert units["cohesion"] == units["tensile_strength"] == units["jcs"] == units["d"] == "kPa"
    assert units["friction_angle"] == units["residual_friction_angle"] == "°"
    assert units["jrc"] == units["b"] == ""
    for info in MODELS.values():
        for p in info.parameters:
            assert p.symbol and p.minimum == 0.0
            assert p.minimum <= p.default and (p.default < p.maximum or math.isinf(p.maximum))
    angles = [p for info in MODELS.values() for p in info.parameters if p.unit == "°"] + [WAVINESS]
    assert all(p.maximum == 90.0 and not p.include_maximum for p in angles)
    jcs = MODELS[BB].parameters[1]
    b = MODELS[PC].parameters[1]
    assert not jcs.include_minimum and not b.include_minimum  # JCS > 0 and b > 0


def test_the_formulas_are_texts_with_their_symbols():
    assert MODELS[MC].formula == "τ = c + σn·tan φ"
    assert MODELS[BB].formula == "τ = σn·tan(JRC·log₁₀(JCS/σn) + φr)"
    assert MODELS[PC].formula == "τ = c + a·(σn + d)^b"
    assert WAVINESS_FORMULA == "σn·tan i"
    assert [info.key for info in MODELS.values()] == ["mohr_coulomb", "barton_bandis", "power_curve"]


def test_the_limit_of_hoek_is_70_degrees():
    assert HOEK_MAX_ANGLE == 70.0


# ------------------------------------------------------------ the codes (RF-18)


def _check(model, params, waviness=0.0):
    (model, params, waviness), n = _batch.to_batch((model, 0), (params, (4,)), (waviness, 0))
    codes = _batch.Codes(n)
    check_joints(codes, model, params, waviness)
    return codes.code


def test_good_data_of_every_model_pass():
    params = [[0.0, 35.0, 0.0, np.nan], [10.0, 30000.0, 30.0, np.nan], [0.7, 1.0, 3.0, 0.0]]
    assert (_check([1, 2, 3], params, [0.0, 5.0, 89.9]) == Code.OK).all()


def test_a_model_that_is_not_one_of_the_three_has_its_code():
    params = np.zeros((5, 4))
    code = _check([0, 4, np.nan, 1.5, -1], params)
    assert (code == Code.STRENGTH_MODEL_UNKNOWN).all()


def test_each_bad_parameter_is_named_by_its_code():
    cases = [
        (MC, [-1.0, 35.0, 0.0, 0.0], Code.COHESION_INVALID),
        (MC, [0.0, np.nan, 0.0, 0.0], Code.FRICTION_ANGLE_NOT_FINITE),
        (MC, [0.0, 90.0, 0.0, 0.0], Code.FRICTION_ANGLE_OUT_OF_RANGE),
        (MC, [0.0, -0.1, 0.0, 0.0], Code.FRICTION_ANGLE_OUT_OF_RANGE),
        (MC, [0.0, 35.0, -1.0, 0.0], Code.TENSILE_STRENGTH_INVALID),
        (MC, [0.0, 35.0, np.inf, 0.0], Code.TENSILE_STRENGTH_INVALID),
        (BB, [-1.0, 100.0, 30.0, 0.0], Code.JRC_INVALID),
        (BB, [10.0, 0.0, 30.0, 0.0], Code.JCS_INVALID),
        (BB, [10.0, np.inf, 30.0, 0.0], Code.JCS_INVALID),
        (BB, [10.0, 100.0, 90.0, 0.0], Code.RESIDUAL_FRICTION_ANGLE_INVALID),
        (PC, [-0.1, 1.0, 0.0, 0.0], Code.POWER_A_INVALID),
        (PC, [0.7, 0.0, 0.0, 0.0], Code.POWER_B_INVALID),
        (PC, [0.7, 1.0, -3.0, 0.0], Code.COHESION_INVALID),
        (PC, [0.7, 1.0, 3.0, -1e-9], Code.POWER_D_INVALID),
        (PC, [0.7, 1.0, 3.0, np.nan], Code.POWER_D_INVALID),
    ]
    code = _check([m for m, _, _ in cases], [p for _, p, _ in cases])
    assert list(code) == [c for _, _, c in cases]


def test_the_waviness_has_its_code_and_its_range():
    code = _check([1, 1, 1, 1], np.zeros((4, 4)), [-1.0, 90.0, np.nan, 89.0])
    assert list(code) == [Code.WAVINESS_INVALID] * 3 + [Code.OK]


def test_the_first_bad_datum_wins_and_the_index_is_the_case():
    """RF-18: the code names the datum and its position in the batch is the case."""

    params = [[0.0, 35.0, 0.0, 0.0], [-1.0, 95.0, -1.0, 0.0], [0.0, 35.0, 0.0, 0.0]]
    code = _check([1, 1, 7], params, [0.0, 95.0, 95.0])
    assert list(code) == [Code.OK, Code.COHESION_INVALID, Code.STRENGTH_MODEL_UNKNOWN]


def test_the_slot_a_model_does_not_use_is_ignored():
    code = _check([1, 2], [[0.0, 35.0, 0.0, np.nan], [10.0, 100.0, 30.0, -np.inf]])
    assert (code == Code.OK).all()
