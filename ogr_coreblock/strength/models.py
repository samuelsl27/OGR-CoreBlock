# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The three strength models of a joint and their parameters (spec 005, RF-1–RF-5, RF-16, RF-18).

A joint property is three arrays (plan 005, «Decisiones»): the model of each case (a
:class:`StrengthModel`), its parameters ``(N, 4)`` in the fixed order of its model, and its
waviness angle ``(N,)``. The slot a model does not use is ignored. Stresses in kPa, angles in
degrees.

The core has no interface texts (AGENTS.md, rule 2): a model and a parameter are named by a key
in English that the interface translates; the formulas are symbols.
"""

from __future__ import annotations

import math
from enum import IntEnum
from typing import NamedTuple

import numpy as np

from ogr_coreblock.orientation.codes import Code


class StrengthModel(IntEnum):
    """The strength model of a joint. There is no model 0: an array left at zero is not a
    Mohr-Coulomb joint by accident (plan 005)."""

    #: τ = c + σn·tan φ, with a tensile strength σt
    MOHR_COULOMB = 1
    #: τ = σn·tan(JRC·log₁₀(JCS/σn) + φr) (Barton and Choubey 1977; Barton and Bandis 1990)
    BARTON_BANDIS = 2
    #: τ = c + a·(σn + d)^b (Miller 1988)
    POWER_CURVE = 3


class ParameterInfo(NamedTuple):
    """One parameter of a model: its key (translated by the interface), its symbol, its unit (an
    empty string when it has none), its range and its default value."""

    key: str
    symbol: str
    unit: str
    minimum: float
    maximum: float
    include_minimum: bool
    include_maximum: bool
    default: float


class ModelInfo(NamedTuple):
    """A model: its key, its formula as text and its parameters in the order of their slots."""

    key: str
    formula: str
    parameters: tuple[ParameterInfo, ...]


#: The number of slots of the parameters of a joint, ``(N, PARAMETER_SLOTS)``.
PARAMETER_SLOTS = 4

#: Above this angle Barton-Bandis «ceases to have any practical meaning» (Hoek 2007, ch. 4).
HOEK_MAX_ANGLE = 70.0

_INF = math.inf


def _angle(key: str, symbol: str, default: float) -> ParameterInfo:
    """An angle in [0°, 90°): its tangent must be finite."""

    return ParameterInfo(key, symbol, "°", 0.0, 90.0, True, False, default)


def _positive(key: str, symbol: str, unit: str, default: float, *, zero: bool = True) -> ParameterInfo:
    return ParameterInfo(key, symbol, unit, 0.0, _INF, zero, False, default)


#: The three models (spec 005, RF-1–RF-3, RF-16) with the defaults of the reference programs
#: (RF-5). The unit of a of the power curve depends on b (kPa^(1−b)); it has none when b = 1.
MODELS: dict[StrengthModel, ModelInfo] = {
    StrengthModel.MOHR_COULOMB: ModelInfo("mohr_coulomb", "τ = c + σn·tan φ", (
        _positive("cohesion", "c", "kPa", 0.0),
        _angle("friction_angle", "φ", 35.0),
        _positive("tensile_strength", "σt", "kPa", 0.0),
    )),
    StrengthModel.BARTON_BANDIS: ModelInfo("barton_bandis", "τ = σn·tan(JRC·log₁₀(JCS/σn) + φr)", (
        _positive("jrc", "JRC", "", 10.0),
        _positive("jcs", "JCS", "kPa", 30000.0, zero=False),
        _angle("residual_friction_angle", "φr", 30.0),
    )),
    StrengthModel.POWER_CURVE: ModelInfo("power_curve", "τ = c + a·(σn + d)^b", (
        _positive("a", "a", "kPa^(1−b)", 0.7),
        _positive("b", "b", "", 1.0, zero=False),
        _positive("cohesion", "c", "kPa", 3.0),
        _positive("d", "d", "kPa", 0.0),
    )),
}

#: The waviness angle i (RF-4; Miller 1988): the mean dip of the joint minus its minimum dip.
WAVINESS = _angle("waviness_angle", "i", 0.0)

#: The waviness term, added to the τ of any model (RF-4).
WAVINESS_FORMULA = "σn·tan i"

#: The codes of each parameter: (not finite, out of range). Only φ of Mohr-Coulomb tells them
#: apart, with the codes it already had in spec 003.
_CODES: dict[tuple[StrengthModel, str], tuple[Code, Code]] = {
    (StrengthModel.MOHR_COULOMB, "cohesion"): (Code.COHESION_INVALID,) * 2,
    (StrengthModel.MOHR_COULOMB, "friction_angle"): (Code.FRICTION_ANGLE_NOT_FINITE,
                                                     Code.FRICTION_ANGLE_OUT_OF_RANGE),
    (StrengthModel.MOHR_COULOMB, "tensile_strength"): (Code.TENSILE_STRENGTH_INVALID,) * 2,
    (StrengthModel.BARTON_BANDIS, "jrc"): (Code.JRC_INVALID,) * 2,
    (StrengthModel.BARTON_BANDIS, "jcs"): (Code.JCS_INVALID,) * 2,
    (StrengthModel.BARTON_BANDIS, "residual_friction_angle"): (Code.RESIDUAL_FRICTION_ANGLE_INVALID,) * 2,
    (StrengthModel.POWER_CURVE, "a"): (Code.POWER_A_INVALID,) * 2,
    (StrengthModel.POWER_CURVE, "b"): (Code.POWER_B_INVALID,) * 2,
    (StrengthModel.POWER_CURVE, "cohesion"): (Code.COHESION_INVALID,) * 2,
    (StrengthModel.POWER_CURVE, "d"): (Code.POWER_D_INVALID,) * 2,
}


def _inside(info: ParameterInfo, value: np.ndarray) -> np.ndarray:
    """Whether the finite ``value`` is inside the range of ``info``."""

    low = value >= info.minimum if info.include_minimum else value > info.minimum
    high = value <= info.maximum if info.include_maximum else value < info.maximum
    return low & high


def check_joints(codes, model: np.ndarray, params: np.ndarray, waviness: np.ndarray) -> None:
    """Give each case of a batch the code of its first bad datum (spec 005, RF-18): its model,
    then its parameters in the order of their slots, then its waviness.

    ``codes`` is the :class:`ogr_coreblock._batch.Codes` of the batch; ``model`` (N,), ``params``
    (N, 4) and ``waviness`` (N,) are already batches of floats. The ranges are those of
    :data:`MODELS` and :data:`WAVINESS`."""

    codes.flag(~np.isin(model, [int(m) for m in StrengthModel]), Code.STRENGTH_MODEL_UNKNOWN)
    with np.errstate(invalid="ignore"):
        for kind, info in MODELS.items():
            of_model = model == kind
            for slot, parameter in enumerate(info.parameters):
                value = params[:, slot]
                finite = np.isfinite(value)
                not_finite, out_of_range = _CODES[(kind, parameter.key)]
                codes.flag(of_model & ~finite, not_finite)
                codes.flag(of_model & finite & ~_inside(parameter, value), out_of_range)
        codes.flag(~(np.isfinite(waviness) & _inside(WAVINESS, waviness)), Code.WAVINESS_INVALID)
