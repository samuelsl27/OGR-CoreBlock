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
from .models import check_joints
from .results import StrengthResult


def _prepare(model, params, waviness, others, max_angle):
    """The batches of a call and its codes: the joint, then ``others`` (``(value, core)`` items,
    each with the code of a NaN), then the maximum angle; the first bad datum wins (RF-18)."""

    max_angle = np.nan if max_angle is None else max_angle
    items = [(value, core) for value, core, _ in others]
    arrays, n = _batch.to_batch((model, 0), (params, (4,)), (waviness, 0), *items, (max_angle, 0))
    codes = _batch.Codes(n)
    check_joints(codes, *arrays[:3])
    for array, (_, _, code) in zip(arrays[3:-1], others):
        codes.not_finite(array, code)
    limit = arrays[-1]
    with np.errstate(invalid="ignore"):
        codes.flag(~np.isnan(limit) & ~((limit > 0.0) & (limit < 90.0)), Code.MAX_ANGLE_INVALID)
    return arrays, codes


def _evaluate(arrays, codes, sigma):
    """τ, slope and the two marks of the valid cases at ``sigma``; zeros elsewhere."""

    model, params, waviness, limit = arrays[0], arrays[1], arrays[2], arrays[-1]
    n = len(model)
    out = [np.zeros(n), np.zeros(n), np.zeros(n, dtype=bool), np.zeros(n, dtype=bool)]
    ok = codes.valid
    for target, value in zip(out, _criteria.evaluate(model[ok], params[ok], waviness[ok], sigma[ok], limit[ok])):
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
    2004, §9.1); τ is never negative. A batch may mix models."""

    arrays, codes = _prepare(model, params, waviness, [(normal_stress, 0, Code.NORMAL_STRESS_NOT_FINITE)],
                             max_angle)
    tau, _, beyond_angle, beyond_jcs = _evaluate(arrays, codes, arrays[3])
    return StrengthResult(codes.nan(tau), codes.false(beyond_angle), codes.false(beyond_jcs),
                          codes.valid, codes.code)
