# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The shear strength of the three models and its slope dτ/dσn (spec 005, plan «Decisiones»).

Private: the public functions (``joints.py``) check the data first and call :func:`evaluate`
with the valid cases only. Each formula is evaluated only on the cases of its model (masks), with
σn ≥ 0; the sign rule and the waviness are applied once, for every model.
"""

from __future__ import annotations

import numpy as np

from .models import StrengthModel


def _tan(degrees: np.ndarray) -> np.ndarray:
    return np.tan(np.radians(degrees))


def mohr_coulomb(sigma: np.ndarray, params: np.ndarray):
    """τ = c + σn · tan φ and its slope tan φ (spec 005, RF-1), for σn ≥ 0."""

    c, phi = params[:, 0], params[:, 1]
    slope = _tan(phi)
    return c + sigma * slope, slope


def power_curve(sigma: np.ndarray, params: np.ndarray):
    """τ = c + a · (σn + d)^b (Miller 1988; spec 005, RF-3) and its slope a · b · (σn + d)^(b − 1),
    for σn ≥ 0. Where σn + d = 0 the slope is infinite if b < 1, a if b = 1 and 0 if b > 1 (and 0
    if a = 0)."""

    a, b, c, d = params.T
    s = sigma + d
    tau = c + a * s ** b
    at_zero = s == 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        slope = a * b * s ** (b - 1.0)
    slope = np.where(at_zero, np.select([b < 1.0, b == 1.0], [np.inf, a], 0.0), slope)
    return tau, np.where(a == 0.0, 0.0, slope)


#: The formula of each model: (σn, params) → (τ, slope), and for Barton-Bandis also its marks.
_FORMULAS = {
    StrengthModel.MOHR_COULOMB: mohr_coulomb,
    StrengthModel.POWER_CURVE: power_curve,
}


def evaluate(model, params, waviness, sigma, max_angle):
    """τ, dτ/dσn and the marks «beyond the angle limit» and «beyond JCS» of valid cases.

    All arguments are batches of the same N: ``model`` (N,), ``params`` (N, 4), ``waviness`` (N,)
    in degrees, ``sigma`` (N,) in kPa and ``max_angle`` (N,) in degrees, NaN for none. With
    σn < 0 τ and the slope are 0 (RF-7); with σn ≥ 0, the τ of the model plus σn · tan i (RF-4),
    never below 0 (RF-8)."""

    n = len(sigma)
    tau = np.zeros(n)
    slope = np.zeros(n)
    beyond_angle = np.zeros(n, dtype=bool)
    beyond_jcs = np.zeros(n, dtype=bool)
    loaded = sigma >= 0.0
    for kind, formula in _FORMULAS.items():
        mask = loaded & (model == kind)
        if not mask.any():
            continue
        if kind == StrengthModel.BARTON_BANDIS:
            t, s, angle, jcs = formula(sigma[mask], params[mask], max_angle[mask])
            beyond_angle[mask], beyond_jcs[mask] = angle, jcs
        else:
            t, s = formula(sigma[mask], params[mask])
        tau[mask], slope[mask] = t, s
    wave = np.where(loaded, _tan(waviness), 0.0)
    tau = np.maximum(tau + np.where(loaded, sigma, 0.0) * wave, 0.0)
    return tau, slope + wave, beyond_angle, beyond_jcs
