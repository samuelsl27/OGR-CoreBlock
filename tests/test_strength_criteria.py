# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005: the formulas of the three models, their signs, waviness and limits (RF-1–RF-4,
RF-7–RF-10), on the private functions of ``ogr_coreblock.strength._criteria``."""

from __future__ import annotations

import warnings

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.strength import _criteria

MC, BB, PC = 1, 2, 3
NONE = np.nan  # no maximum angle


def _evaluate(model, params, waviness, sigma, max_angle=NONE):
    """τ, slope, beyond the angle limit, beyond JCS: the arguments spread as batches."""

    arrays, _ = _batch.to_batch((model, 0), (params, (4,)), (waviness, 0), (sigma, 0), (max_angle, 0))
    return _criteria.evaluate(*arrays)


def _tan(degrees):
    return np.tan(np.radians(degrees))


# ------------------------------------------------------------ T2: Mohr-Coulomb and power curve


def test_mohr_coulomb_is_c_plus_sigma_tan_phi():
    sigma = np.array([0.0, 10.0, 250.0])
    tau, slope, *_ = _evaluate(MC, [12.0, 35.0, 0.0, 0.0], 0.0, sigma)
    assert np.allclose(tau, 12.0 + sigma * _tan(35.0), rtol=1e-14)
    assert np.allclose(slope, _tan(35.0), rtol=1e-14)


def test_the_power_curve_is_c_plus_a_times_sigma_plus_d_to_the_b():
    sigma = np.array([0.0, 10.0, 250.0])
    tau, slope, *_ = _evaluate(PC, [0.7, 0.8, 3.0, 5.0], 0.0, sigma)
    assert np.allclose(tau, 3.0 + 0.7 * (sigma + 5.0) ** 0.8, rtol=1e-14)
    assert np.allclose(slope, 0.7 * 0.8 * (sigma + 5.0) ** -0.2, rtol=1e-14)


def test_at_zero_normal_stress_the_strength_is_the_intercept():
    """Spec 005, «Casos límite»: c with Mohr-Coulomb, c + a·d^b with the power curve."""

    tau, *_ = _evaluate([MC, PC], [[12.0, 35.0, 50.0, 0.0], [0.7, 0.5, 3.0, 16.0]], 0.0, 0.0)
    assert np.allclose(tau, [12.0, 3.0 + 0.7 * 4.0], rtol=1e-14)


def test_a_joint_in_tension_has_no_shear_strength_whatever_its_tensile_strength():
    """Spec 005, RF-7: σn < 0 gives τ = 0 and slope 0, also with σt > 0 or d > 0."""

    tau, slope, *_ = _evaluate([MC, PC], [[12.0, 35.0, 50.0, 0.0], [0.7, 1.0, 3.0, 20.0]], 10.0, -1.0)
    assert (tau == 0.0).all() and (slope == 0.0).all()


def test_the_waviness_adds_sigma_tan_i_to_any_model():
    """Spec 005, RF-4 and rule 7: with i = 5° (mean dip 30°, minimum 25°) Δτ = σn · tan 5°, and
    nothing at σn = 0."""

    sigma = np.array([0.0, 40.0, 0.0, 40.0])
    params = [[12.0, 35.0, 0.0, 0.0], [12.0, 35.0, 0.0, 0.0], [0.7, 0.8, 3.0, 5.0], [0.7, 0.8, 3.0, 5.0]]
    flat, flat_slope, *_ = _evaluate([MC, MC, PC, PC], params, 0.0, sigma)
    wavy, wavy_slope, *_ = _evaluate([MC, MC, PC, PC], params, 30.0 - 25.0, sigma)
    assert np.allclose(wavy - flat, sigma * _tan(5.0), rtol=1e-12, atol=0.0)
    assert np.allclose(wavy_slope - flat_slope, _tan(5.0), rtol=1e-12)


def test_the_slope_of_the_power_curve_where_sigma_plus_d_is_zero():
    """Spec 005, «Casos límite»: b < 1 gives an infinite slope; b = 1, a; b > 1, 0."""

    with warnings.catch_warnings():
        warnings.simplefilter("error")  # no warning of NumPy either
        tau, slope, *_ = _evaluate(PC, [[0.7, 0.5, 3.0, 0.0], [0.7, 1.0, 3.0, 0.0], [0.7, 2.0, 3.0, 0.0],
                                        [0.0, 0.5, 3.0, 0.0]], 0.0, 0.0)
    assert np.array_equal(slope, [np.inf, 0.7, 0.0, 0.0])
    assert np.array_equal(tau, [3.0, 3.0, 3.0, 3.0])


def test_the_strength_is_never_negative():
    rng = np.random.default_rng(50)
    n = 1000
    model = rng.choice([MC, PC], n)
    params = np.column_stack([rng.uniform(0.0, 5.0, n), rng.uniform(0.1, 3.0, n),
                              rng.uniform(0.0, 50.0, n), rng.uniform(0.0, 50.0, n)])
    params[model == MC, 1] = rng.uniform(0.0, 89.0, (model == MC).sum())
    tau, *_ = _evaluate(model, params, rng.uniform(0.0, 30.0, n), rng.uniform(-100.0, 1000.0, n))
    assert (tau >= 0.0).all()
