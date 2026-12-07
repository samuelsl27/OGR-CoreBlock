# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The design values of the data of a block, in batches (spec 009, RF-11–RF-13, RF-16, RF-19).

The partial factors are applied before the calculation, to give the design values the calculation
uses (EN 1997-1:2004, 2.4; as the help of the reference programs says and their tutorials of design
with Eurocode 7 rebuild by hand): the program calls these functions and then specs 006 and 008 with
what they give. ``factors`` is (15,) or (N, 15) in the order of
:class:`~ogr_coreblock.design.Factor`, or a :class:`~ogr_coreblock.design.DesignStandard`. A datum
is checked as its own spec checks it, and the factors after it (the order of the arguments). A
factor equal to 1 gives back its datum to the bit (RF-2).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.orientation.codes import Code
from ogr_coreblock.strength import StrengthModel
from ogr_coreblock.strength.models import check_joints
from ogr_coreblock.support.properties import (
    ANCHOR,
    BOLT_PARAMETER_SLOTS,
    BOND,
    PLATE,
    SHEAR,
    TENSILE,
    bad_parameters,
    bad_table,
    known_kind,
)

from .results import BoltDesignResult, DesignValueResult, JointDesignResult
from .standards import FACTOR_SLOTS, FACTORS, DesignStandard, Factor, LoadAction, LoadEffect

_ZERO_ALLOWED = np.array([info.zero_allowed for info in FACTORS])


def _values(factors):
    """The factors of a call: those of a :class:`DesignStandard`, or the array as it is."""

    return factors.values if isinstance(factors, DesignStandard) else factors


def _check_factors(codes: _batch.Codes, factors: np.ndarray) -> None:
    """``FACTOR_INVALID`` for a case with a factor NaN, infinite or not positive (RF-7, RF-19); the
    favourable variable one may be 0."""

    with np.errstate(invalid="ignore"):
        good = np.isfinite(factors) & np.where(_ZERO_ALLOWED, factors >= 0.0, factors > 0.0)
    codes.flag(~good.all(axis=1), Code.FACTOR_INVALID)


def _reduce_angle(angle: np.ndarray, factor: np.ndarray) -> np.ndarray:
    """arctan(tan angle / factor) in degrees; the angle itself where the factor is 1 (arctan(tan φ)
    does not always give φ back to the bit)."""

    reduced = np.degrees(np.arctan(np.tan(np.radians(angle)) / factor))
    return np.where(factor == 1.0, angle, reduced)


def design_joint(model, params, waviness, factors) -> JointDesignResult:
    """The design joint property (spec 009, RF-11), for spec 006.

    Mohr-Coulomb: c / γc′, σt / γc′ and φ_d = arctan(tan φ / γφ′) (EN 1997-1:2004, 2.4.6.2 and table
    A.4: γc′ on c′, γφ′ on tan φ′); the waviness i, friction added to the joint (Miller 1988), by the
    same γφ′. Barton-Bandis and the power curve keep their parameters and their waviness: their whole
    strength is divided by the factor of the «other models». Every model has its whole strength, shear
    and tension, divided by γRe (EN 1997-1, table A.14), as the tutorials of design of the reference
    programs rebuild it: (N tan φ + c) / γRe. What is divided as a whole comes out as
    ``strength_factor``, to pass per face to ``block_equilibrium``.

    ``model`` (N,), ``params`` (N, 4) and ``waviness`` (N,) in degrees, as spec 005 takes them;
    ``factors`` (N, 15) or (15,). Bad joint data have the codes of spec 005.

    Units: the parameters as spec 005 (stresses in kPa, angles in degrees); the waviness in degrees;
    ``factors`` and ``strength_factor`` without unit."""

    (model, params, waviness, factors), n = _batch.to_batch(
        (model, 0), (params, (4,)), (waviness, 0), (_values(factors), (FACTOR_SLOTS,)))
    codes = _batch.Codes(n)
    check_joints(codes, model, params, waviness)
    _check_factors(codes, factors)
    ok = codes.valid

    out_params = np.array(params, dtype=float)
    out_waviness = np.array(waviness, dtype=float)
    divisor = np.ones(n)
    mc = np.flatnonzero(ok & (model == StrengthModel.MOHR_COULOMB))
    if len(mc):
        cohesion, friction = factors[mc, Factor.EFFECTIVE_COHESION], factors[mc, Factor.SHEARING_RESISTANCE]
        out_params[mc, 0] = params[mc, 0] / cohesion
        out_params[mc, 1] = _reduce_angle(params[mc, 1], friction)
        out_params[mc, 2] = params[mc, 2] / cohesion
        out_waviness[mc] = _reduce_angle(waviness[mc], friction)
    divisor[ok] = factors[ok, Factor.EARTH_RESISTANCE]
    other = np.flatnonzero(ok & (model != StrengthModel.MOHR_COULOMB))
    divisor[other] = factors[other, Factor.SHEAR_STRENGTH_OTHER_MODELS] * divisor[other]
    return JointDesignResult(codes.nan(out_params), codes.nan(out_waviness), codes.nan(divisor), codes.valid,
                             codes.code)


def _value(codes: _batch.Codes, value: np.ndarray, factor: np.ndarray) -> DesignValueResult:
    """``value`` times ``factor`` (one per case), NaN in the invalid cases."""

    shape = (-1,) + (1,) * (value.ndim - 1)
    with np.errstate(invalid="ignore"):  # a bad case (∞ · 0) is NaN anyway
        out = np.where(codes.valid.reshape(shape), value * factor.reshape(shape), np.nan)
    return DesignValueResult(out, codes.valid, codes.code)


def design_weight(weight, factors) -> DesignValueResult:
    """The design weight of a block (spec 009, RF-12): W · γG,unfavourable / γγ, kN.

    The whole weight takes the factor of the unfavourable permanent actions: it destabilises and
    stabilises the block at once, and the actions of a single source take one factor (EN 1997-1:2004,
    2.4.2(9)P, note), as the tutorials of design of the reference programs do (the unit weight ×1.35
    in DA2). ``weight`` (N,) kN, as spec 006 takes it; a weight NaN, infinite or negative is
    ``WEIGHT_INVALID``.

    Units: ``weight`` and the value in kN; ``factors`` without unit."""

    (weight, factors), n = _batch.to_batch((weight, 0), (_values(factors), (FACTOR_SLOTS,)))
    codes = _batch.Codes(n)
    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(weight) & (weight >= 0.0)), Code.WEIGHT_INVALID)
    _check_factors(codes, factors)
    with np.errstate(divide="ignore", invalid="ignore"):  # a bad factor: the case is NaN anyway
        factor = factors[:, Factor.PERMANENT_UNFAVOURABLE] / factors[:, Factor.WEIGHT_DENSITY]
    # γG / γγ with both 1 is 1: the weight comes back to the bit (RF-2)
    return _value(codes, weight, factor)


#: the factor of each class of load: (action, effect) → Factor; a neutral load takes none
_LOAD_FACTORS = {
    (LoadAction.PERMANENT, LoadEffect.UNFAVOURABLE): Factor.PERMANENT_UNFAVOURABLE,
    (LoadAction.PERMANENT, LoadEffect.FAVOURABLE): Factor.PERMANENT_FAVOURABLE,
    (LoadAction.VARIABLE, LoadEffect.UNFAVOURABLE): Factor.VARIABLE_UNFAVOURABLE,
    (LoadAction.VARIABLE, LoadEffect.FAVOURABLE): Factor.VARIABLE_FAVOURABLE,
}


def design_load(force, action, effect, factors) -> DesignValueResult:
    """The design value of an external load (spec 009, RF-12): the force times the factor of its
    class, γG or γQ, unfavourable or favourable (EN 1997-1:2004, table A.3); a neutral load takes none.
    The program classifies each load, per case, as the dialogues of loads of the reference program
    for slopes let the user do («Load Action and Load Effect»): the core does not decide whether a load
    destabilises the block.

    ``force`` (N, 3) kN; ``action`` (N,) :class:`LoadAction`; ``effect`` (N,) :class:`LoadEffect`. A
    force NaN or infinite is ``FORCE_NOT_FINITE``; an unknown class, ``LOAD_ACTION_UNKNOWN`` or
    ``LOAD_EFFECT_UNKNOWN``.

    Units: ``force`` and the value in kN; ``factors``, ``action`` and ``effect`` without unit."""

    (force, action, effect, factors), n = _batch.to_batch(
        (force, 1), (action, 0), (effect, 0), (_values(factors), (FACTOR_SLOTS,)))
    codes = _batch.Codes(n)
    codes.not_finite(force, Code.FORCE_NOT_FINITE)
    codes.flag(~np.isin(action, [int(a) for a in LoadAction]), Code.LOAD_ACTION_UNKNOWN)
    codes.flag(~np.isin(effect, [int(e) for e in LoadEffect]), Code.LOAD_EFFECT_UNKNOWN)
    _check_factors(codes, factors)
    factor = np.ones(n)
    for (kind, sign), slot in _LOAD_FACTORS.items():
        cases = (action == kind) & (effect == sign)
        factor[cases] = factors[cases, slot]
    return _value(codes, force, factor)


def design_water(force, factors) -> DesignValueResult:
    """The design force of the water on a block (spec 009, RF-12): the force times the factor of the
    water pressure, a row of the dialogues of the reference programs (1 in their Eurocode 7; EN
    1997-1:2004, 2.4.6.1, lets the design water be set by a margin on its level instead). ``force``
    (N, 3) kN, the sum spec 007 gives; NaN or infinite is ``FORCE_NOT_FINITE``.

    Units: ``force`` and the value in kN; ``factors`` without unit."""

    (force, factors), n = _batch.to_batch((force, 1), (_values(factors), (FACTOR_SLOTS,)))
    codes = _batch.Codes(n)
    codes.not_finite(force, Code.FORCE_NOT_FINITE)
    _check_factors(codes, factors)
    return _value(codes, force, factors[:, Factor.WATER_PRESSURE])


def design_seismic(coefficient, factors) -> DesignValueResult:
    """The design seismic coefficient (spec 009, RF-12): the coefficient k times its factor, for
    spec 006. ``coefficient`` (N,); NaN, infinite or negative is ``SEISMIC_COEFFICIENT_INVALID``.

    Units: the coefficient (a fraction of the weight), the value and ``factors`` without unit."""

    (coefficient, factors), n = _batch.to_batch((coefficient, 0), (_values(factors), (FACTOR_SLOTS,)))
    codes = _batch.Codes(n)
    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(coefficient) & (coefficient >= 0.0)), Code.SEISMIC_COEFFICIENT_INVALID)
    _check_factors(codes, factors)
    return _value(codes, coefficient, factors[:, Factor.SEISMIC_COEFFICIENT])


def design_bolts(kind, params, table, factors) -> BoltDesignResult:
    """The design properties of M bolts (spec 009, RF-13), for spec 008, which takes them already
    divided (its RF-19: each capacity is linear in its parameters).

    The anchorage factors γa (EN 1997-1:2004, table A.12; the rows «Anchorage» of the dialogues of
    the reference programs): the tensile capacity T (the force F of a simple bolt), the plate capacity
    P and the capacities of the table of a user-defined bolt by the tensile and plate one; the anchor
    capacity A and the bond strength B, the two pullouts, by the bond one; the shear capacity S by the
    shear one. The bonded length Lb is a length: unchanged.

    ``kind`` (N, M) :class:`~ogr_coreblock.support.BoltType`, ``params`` (N, M, 6) in the order of
    ``BOLT_PARAMETERS`` and ``table`` (N, M, K, 2) or None, as spec 008 takes them (a datum per bolt
    (M, …) is spread to the N cases); bad bolts have the codes of spec 008.

    Units: the parameters and ``table`` as spec 008 (capacities in kN, the bond strength in kN/m, lengths and
    distances in m); ``factors`` without unit."""

    shape = np.shape(params)
    if len(shape) not in (2, 3) or shape[-1] != BOLT_PARAMETER_SLOTS:
        raise ValueError(f"params must be (M, 6) or (N, M, 6), got shape {shape}")
    m = shape[-2]
    if table is None:
        table = np.full((m, 2, 2), np.nan)
    if len(np.shape(table)) not in (3, 4) or np.shape(table)[-1] != 2:
        raise ValueError(f"table must be (M, K, 2) or (N, M, K, 2), got shape {np.shape(table)}")
    k = np.shape(table)[-2]
    (kind, params, table, factors), n = _batch.to_batch(
        (kind, (m,)), (params, (m, BOLT_PARAMETER_SLOTS)), (table, (m, k, 2)), (_values(factors), (FACTOR_SLOTS,)))
    codes = _batch.Codes(n)
    codes.flag(~known_kind(kind).all(axis=1), Code.BOLT_TYPE_UNKNOWN)
    codes.flag(bad_parameters(kind, params, np.zeros((n, m), dtype=bool)).any(axis=1), Code.BOLT_PARAMETER_INVALID)
    codes.flag(bad_table(kind, table).any(axis=1), Code.BOLT_TABLE_INVALID)
    _check_factors(codes, factors)

    tensile = factors[:, Factor.ANCHORAGE_TENSILE_AND_PLATE, None]
    bond = factors[:, Factor.ANCHORAGE_BOND, None]
    out = np.array(params, dtype=float)
    out_table = np.array(table, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):  # a bad factor: the case is NaN anyway
        out[..., TENSILE] = params[..., TENSILE] / tensile
        out[..., PLATE] = params[..., PLATE] / tensile
        out[..., ANCHOR] = params[..., ANCHOR] / bond
        out[..., BOND] = params[..., BOND] / bond
        out[..., SHEAR] = params[..., SHEAR] / factors[:, Factor.ANCHORAGE_SHEAR, None]
        out_table[..., 1] = table[..., 1] / tensile[..., None]
    valid = codes.valid
    out[~valid] = np.nan
    out_table[~valid] = np.nan
    return BoltDesignResult(out, out_table, valid, codes.code)


def design_shotcrete(strength, factors) -> DesignValueResult:
    """The design shear strength of shotcrete (spec 009, RF-13), kPa: τ divided by its factor, a row
    of the dialogues of the reference programs (1 in their Eurocode 7). ``strength`` per face,
    (N, m) or (m,), as spec 008 takes it; NaN, infinite or negative is ``SHOTCRETE_INVALID``.

    Units: ``strength`` and the value in kPa; ``factors`` without unit."""

    shape = np.shape(strength)
    if len(shape) not in (1, 2):
        raise ValueError(f"strength must be (m,) or (N, m), got shape {shape}")
    m = shape[-1]
    (strength, factors), n = _batch.to_batch((strength, (m,)), (_values(factors), (FACTOR_SLOTS,)))
    codes = _batch.Codes(n)
    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(strength) & (strength >= 0.0)).all(axis=1), Code.SHOTCRETE_INVALID)
    _check_factors(codes, factors)
    with np.errstate(divide="ignore", invalid="ignore"):  # a bad factor: the case is NaN anyway
        value = strength / factors[:, Factor.SHOTCRETE_SHEAR_STRENGTH, None]
    value[~codes.valid] = np.nan
    return DesignValueResult(value, codes.valid, codes.code)
