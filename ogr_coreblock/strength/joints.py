# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The shear strength of joints, in batches (spec 005).

Every function takes a joint property as three arrays —``model`` (N,) of
:class:`~ogr_coreblock.strength.StrengthModel`, ``params`` (N, 4) in the order of
:data:`~ogr_coreblock.strength.MODELS` and ``waviness`` (N,) in degrees— and, by name,
``max_angle``: the largest angle of Barton-Bandis in degrees, per case, in (0°, 90°); NaN or
``None`` for none (spec 005, RF-9). Normal stress positive in compression, in kPa.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.orientation.codes import Code

from . import _criteria
from .models import StrengthModel, check_joints
from .results import ForceResult, InstantaneousResult, StrengthCurveResult, StrengthResult


def _prepare(model, params, waviness, others, max_angle, together=None):
    """The batches of a call and its codes: the joint, then ``others``, then the maximum angle;
    the first bad datum wins (RF-18). Each of ``others`` is ``(value, core, code, bad)``: a NaN or
    infinite value gets ``code``, and so does a value where ``bad`` (a function, or None) is True.
    ``together`` (a function of the arrays of ``others``, or None) gives ``(mask, code)`` for what
    is wrong between them, checked before the maximum angle."""

    max_angle = np.nan if max_angle is None else max_angle
    items = [(value, core) for value, core, _, _ in others]
    arrays, n = _batch.to_batch((model, 0), (params, (4,)), (waviness, 0), *items, (max_angle, 0))
    codes = _batch.Codes(n)
    check_joints(codes, *arrays[:3])
    for array, (_, _, code, bad) in zip(arrays[3:-1], others):
        codes.not_finite(array, code)
        if bad is not None:
            with np.errstate(invalid="ignore"):
                codes.flag(bad(array), code)
    if together is not None:
        with np.errstate(invalid="ignore"):
            codes.flag(*together(*arrays[3:-1]))
    limit = arrays[-1]
    with np.errstate(invalid="ignore"):
        codes.flag(~np.isnan(limit) & ~((limit > 0.0) & (limit < 90.0)), Code.MAX_ANGLE_INVALID)
    return arrays, codes


def _evaluate(arrays, codes, sigma):
    """τ, slope and the two marks of the valid cases at ``sigma``; zeros elsewhere."""

    joint = (arrays[0], arrays[1], arrays[2], sigma, arrays[-1])
    ok = codes.valid
    if ok.all():  # the usual batch: no copies
        return list(_criteria.evaluate(*joint))
    n = len(sigma)
    out = [np.zeros(n), np.zeros(n), np.zeros(n, dtype=bool), np.zeros(n, dtype=bool)]
    for target, value in zip(out, _criteria.evaluate(*(a[ok] for a in joint))):
        target[ok] = value
    return out


def shear_strength(model, params, waviness, normal_stress, *, max_angle=None) -> StrengthResult:
    """The shear strength τ (kPa) of joints at a normal stress σn (kPa) (spec 005, RF-1–RF-10,
    RF-17–RF-19).

    - Mohr-Coulomb: τ = c + σn · tan φ.
    - Barton-Bandis: τ = σn · tan(JRC · log₁₀(JCS/σn) + φr) (Barton and Choubey 1977; Barton and
      Bandis 1990; Hoek 2007, ch. 4, eq. 6). Not limited at 70° unless ``max_angle`` says so, as
      the reference programs; marked above 70° (Hoek 2007) and limited to 70° from 90° on; with
      σn ≥ JCS the roughness term is 0, marked.
    - Power curve: τ = c + a · (σn + d)^b (Miller 1988).

    Any model adds the waviness σn · tan i (Miller 1988). σn < 0 gives τ = 0 (Brady and Brown
    2004, §9.1); τ is never negative. A batch may mix models.

    Units: stresses (σn, τ, c, σt, JCS, d) in kPa; angles (φ, φr, the waviness, ``max_angle``) in degrees; JRC
    and b without unit; the a of the power curve in kPa^(1−b)."""

    arrays, codes = _prepare(model, params, waviness, [(normal_stress, 0, Code.NORMAL_STRESS_NOT_FINITE, None)],
                             max_angle)
    tau, _, beyond_angle, beyond_jcs = _evaluate(arrays, codes, arrays[3])
    return StrengthResult(codes.nan(tau), codes.false(beyond_angle), codes.false(beyond_jcs),
                          codes.valid, codes.code)


def shear_force(model, params, waviness, normal_force, area, in_contact, *, max_angle=None) -> ForceResult:
    """The forces of joint faces from their normal force N (kN) and area A (m²) (spec 005,
    RF-6, RF-11–RF-13).

    ``shear`` S = τ(σn) · A with σn = N / A, the way the theory manuals of wedges of the reference
    programs evaluate each face (with Mohr-Coulomb S = c · A + N · tan φ, Hoek and Bray 1981);
    zero when the face is not ``in_contact`` (a truthy value per case: the block has left the
    joint, cohesion included) and when A = 0, without dividing. ``tensile`` is the tensile force
    the face can give, σt · A with Mohr-Coulomb, d · A with the power curve and 0 with
    Barton-Bandis, with or without contact: spec 006 projects it on the faces the block leaves.
    ``normal_stress`` is N / A (0 when A = 0). A negative area is bad data; see
    :func:`shear_strength` for the models, the marks and ``max_angle``.

    Units: forces (N, S, the tensile force) in kN; the area in m²; stresses in kPa; the parameters as
    :func:`shear_strength`."""

    contact = np.asarray(in_contact, dtype=bool)
    arrays, codes = _prepare(model, params, waviness, [
        (normal_force, 0, Code.NORMAL_FORCE_NOT_FINITE, None),
        (area, 0, Code.AREA_INVALID, lambda a: a < 0.0),
        (contact, 0, Code.OK, None),
    ], max_angle)
    model, params, force, area, contact = arrays[0], arrays[1], arrays[3], arrays[4], arrays[5] != 0.0
    has_area = codes.valid & (area > 0.0)
    sigma = np.zeros(len(area))
    sigma[has_area] = force[has_area] / area[has_area]
    tau, _, beyond_angle, beyond_jcs = _evaluate(arrays, codes, sigma)
    acting = has_area & contact
    shear = np.zeros(len(area))
    shear[acting] = tau[acting] * area[acting]
    tensile = np.select([model == StrengthModel.MOHR_COULOMB, model == StrengthModel.POWER_CURVE],
                        [params[:, 2], params[:, 3]], 0.0) * np.where(codes.valid, area, 0.0)
    return ForceResult(codes.nan(shear), codes.nan(tensile), codes.nan(sigma),
                       codes.false(beyond_angle & acting), codes.false(beyond_jcs & acting),
                       codes.valid, codes.code)


def instantaneous(model, params, waviness, normal_stress, *, max_angle=None) -> InstantaneousResult:
    """The instantaneous cohesion and friction of joints at a normal stress σn (kPa): the tangent
    to the curve the calculation uses, waviness included (spec 005, RF-14; Hoek 2007, ch. 4,
    eq. 10–12).

    ``slope`` dτ/dσn (Barton-Bandis: Hoek 2007, eq. 11), ``friction_angle`` φᵢ = arctan(dτ/dσn) and
    ``cohesion`` cᵢ = τ − σn · tan φᵢ. Where the curve has a kink (70°, JCS, the maximum angle) the
    slope is the right-hand one; where it is infinite (the power curve with b < 1 at σn + d = 0)
    φᵢ = 90° and cᵢ = τ; with σn < 0, τ = 0 and φᵢ = cᵢ = 0. See :func:`shear_strength` for the
    models and ``max_angle``.

    Units: stresses (σn, τ, cᵢ) in kPa; φᵢ in degrees; the slope dτ/dσn without unit; the parameters as
    :func:`shear_strength`."""

    arrays, codes = _prepare(model, params, waviness, [(normal_stress, 0, Code.NORMAL_STRESS_NOT_FINITE, None)],
                             max_angle)
    sigma = arrays[3]
    tau, slope, _, _ = _evaluate(arrays, codes, sigma)
    friction = np.degrees(np.arctan(slope))
    with np.errstate(invalid="ignore"):  # σn = 0 with an infinite slope: cᵢ = τ
        cohesion = np.where(sigma == 0.0, tau, tau - sigma * slope)
    return InstantaneousResult(codes.nan(tau), codes.nan(slope), codes.nan(friction), codes.nan(cohesion),
                               codes.valid, codes.code)


def strength_curve(model, params, waviness, stress_min, stress_max, *, points: int = 101,
                   max_angle=None) -> StrengthCurveResult:
    """The curve τ(σn) of joints at ``points`` equally spaced stresses from ``stress_min`` to
    ``stress_max`` (kPa), for drawing it (spec 005, RF-15): the same τ as :func:`shear_strength`,
    with its limits and τ = 0 for σn < 0. A range that is not finite or goes backwards is bad data;
    fewer than two points is the caller's mistake (``ValueError``).

    Units: stresses (σn, τ) in kPa; the parameters as :func:`shear_strength`."""

    points = int(points)
    if points < 2:
        raise ValueError(f"a curve needs at least two points, got {points}")
    arrays, codes = _prepare(model, params, waviness, [
        (stress_min, 0, Code.STRESS_RANGE_INVALID, None),
        (stress_max, 0, Code.STRESS_RANGE_INVALID, None),
    ], max_angle, together=lambda low, high: (high < low, Code.STRESS_RANGE_INVALID))
    model, params, waviness, low, high, limit = arrays
    n = len(model)
    ok = codes.valid
    fraction = np.linspace(0.0, 1.0, points)
    sigma = np.zeros((n, points))
    sigma[ok] = low[ok, None] + (high[ok] - low[ok])[:, None] * fraction
    tau = np.zeros((n, points))
    if ok.any():
        spread = [np.repeat(a[ok], points, axis=0) for a in (model, params, waviness, limit)]
        values = _criteria.evaluate(spread[0], spread[1], spread[2], sigma[ok].ravel(), spread[3])[0]
        tau[ok] = values.reshape(-1, points)
    return StrengthCurveResult(codes.nan(sigma), codes.nan(tau), codes.valid, codes.code)
