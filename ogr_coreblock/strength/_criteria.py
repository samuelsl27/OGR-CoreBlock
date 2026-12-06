# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The shear strength of the three models and its slope dτ/dσn (spec 005, plan «Decisiones»).

Private: the public functions (``joints.py``) check the data first and call :func:`evaluate`
with the valid cases only. Each formula is evaluated only on the cases of its model (masks), with
σn ≥ 0; the sign rule and the waviness are applied once, for every model.
"""

from __future__ import annotations

import numpy as np

from .models import HOEK_MAX_ANGLE, StrengthModel

#: The factor of the slope of Barton-Bandis: d(JRC · log₁₀(JCS/σn))/dσn in degrees is
#: −JRC / (σn ln 10), and the degrees turn into radians (Hoek 2007, eq. 11).
_DEGREES_PER_DECADE = np.pi / (180.0 * np.log(10.0))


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


def barton_bandis(sigma: np.ndarray, params: np.ndarray, max_angle: np.ndarray):
    """τ = σn · tan θ with θ = JRC · log₁₀(JCS/σn) + φr (Barton and Choubey 1977; Barton and Bandis
    1990; Hoek 2007, eq. 6), its slope (Hoek 2007, eq. 11) and its marks, for σn ≥ 0.

    Spec 005: with JRC = 0, θ = φr (RF-2); with σn ≥ JCS the roughness term is 0 and the case is
    marked (RF-10); θ above 70° is marked and, without a maximum angle, only limited (to 70°) from
    90° on, past the pole of tan(); with a maximum angle, θ is at most that (RF-9). Where θ does
    not vary with σn (limited, σn ≥ JCS, JRC = 0) the slope is tan θ: the right-hand derivative."""

    jrc, jcs, phi_r = params[:, 0], params[:, 1], params[:, 2]
    rough = jrc > 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        decades = np.where(sigma > 0.0, np.log10(jcs / sigma), np.inf)  # σn = 0: an infinite θ
        beyond_jcs = sigma >= jcs
        decades = np.maximum(decades, 0.0)
        raw = phi_r + np.where(rough, jrc * decades, 0.0)  # JRC = 0 never meets 0 · ∞
    beyond_angle = raw > HOEK_MAX_ANGLE
    limit = np.where(np.isnan(max_angle), np.where(raw >= 90.0, HOEK_MAX_ANGLE, np.inf), max_angle)
    theta = np.minimum(raw, limit)
    fixed = (theta < raw) | (decades == 0.0) | ~rough
    t = _tan(theta)
    slope = np.where(fixed, t, t - jrc * _DEGREES_PER_DECADE * (1.0 + t * t))
    return sigma * t, slope, beyond_angle, beyond_jcs


#: The formula of each model: (σn, params) → (τ, slope), and for Barton-Bandis also its marks.
_FORMULAS = {
    StrengthModel.MOHR_COULOMB: mohr_coulomb,
    StrengthModel.BARTON_BANDIS: barton_bandis,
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
        # index arrays and take/put: several times faster than boolean masks on 10⁶ cases
        cases = np.flatnonzero(loaded & (model == kind))
        if not len(cases):
            continue
        values, rows = sigma.take(cases), params.take(cases, axis=0)
        if kind == StrengthModel.BARTON_BANDIS:
            t, s, angle, jcs = formula(values, rows, max_angle.take(cases))
            beyond_angle.put(cases, angle)
            beyond_jcs.put(cases, jcs)
        else:
            t, s = formula(values, rows)
        tau.put(cases, t)
        slope.put(cases, s)
    wave = np.where(loaded, _tan(waviness), 0.0)
    tau = np.maximum(tau + np.where(loaded, sigma, 0.0) * wave, 0.0)
    return tau, slope + wave, beyond_angle, beyond_jcs
