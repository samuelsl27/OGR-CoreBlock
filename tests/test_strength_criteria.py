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


# ------------------------------------------------------------ T3: Barton-Bandis and its limits

BARTON = [10.0, 30000.0, 30.0, 0.0]  # JRC, JCS (kPa), φr: the defaults


def _sigma_at(angle, jrc=10.0, jcs=30000.0, phi_r=30.0):
    """The σn at which JRC · log₁₀(JCS/σn) + φr is ``angle``."""

    return jcs * 10.0 ** (-(angle - phi_r) / jrc)


def test_barton_bandis_is_sigma_tan_of_the_roughness_plus_phi_r():
    """Spec 005, RF-2 (Barton and Choubey 1977; Hoek 2007, eq. 6)."""

    sigma = np.array([10.0, 100.0, 1000.0])
    tau, _, beyond_angle, beyond_jcs = _evaluate(BB, BARTON, 0.0, sigma)
    assert np.allclose(tau, sigma * _tan(10.0 * np.log10(30000.0 / sigma) + 30.0), rtol=1e-14)
    assert not beyond_angle.any() and not beyond_jcs.any()


def test_at_jcs_and_without_roughness_it_is_sigma_tan_phi_r():
    """Spec 005, «Validación numérica»: closed cases σn = JCS and JRC = 0."""

    tau, slope, _, beyond_jcs = _evaluate(BB, [[10.0, 500.0, 30.0, 0.0], [0.0, 500.0, 30.0, 0.0]], 0.0, 500.0)
    assert np.allclose(tau, 500.0 * _tan(30.0), rtol=1e-14)
    assert np.allclose(slope, _tan(30.0), rtol=1e-14)
    assert list(beyond_jcs) == [True, True]
    tau, slope, beyond_angle, beyond_jcs = _evaluate(BB, [0.0, 500.0, 30.0, 0.0], 0.0, [0.0, 1e-300, 50.0])
    assert np.allclose(tau, [0.0, 1e-300 * _tan(30.0), 50.0 * _tan(30.0)], rtol=1e-14, atol=0.0)
    assert np.allclose(slope, _tan(30.0)) and not beyond_angle.any() and not beyond_jcs.any()


def test_above_jcs_the_roughness_term_is_zero_and_the_case_is_marked():
    """Spec 005, RF-10: σn ≥ JCS gives σn · tan φr, never less (φr is the residual angle)."""

    tau, slope, beyond_angle, beyond_jcs = _evaluate(BB, BARTON, 0.0, 60000.0)
    assert np.allclose(tau, 60000.0 * _tan(30.0), rtol=1e-14) and np.allclose(slope, _tan(30.0))
    assert beyond_jcs.all() and not beyond_angle.any()


def test_above_70_degrees_it_is_marked_and_not_limited_unless_asked():
    """Spec 005, RF-9 and rule 7 for the maximum angle: at 75° the formula as it is (as the
    reference programs), marked; with a maximum of 70° (Hoek 2007), σn · tan 70°."""

    sigma = _sigma_at(75.0)
    tau, _, beyond_angle, _ = _evaluate(BB, BARTON, 0.0, sigma)
    assert np.allclose(tau, sigma * _tan(75.0), rtol=1e-12) and beyond_angle.all()
    tau, slope, beyond_angle, _ = _evaluate(BB, BARTON, 0.0, sigma, 70.0)
    assert np.allclose(tau, sigma * _tan(70.0), rtol=1e-12) and beyond_angle.all()
    assert np.allclose(slope, _tan(70.0), rtol=1e-12)
    tau, _, beyond_angle, _ = _evaluate(BB, BARTON, 0.0, _sigma_at(69.0), 70.0)
    assert np.allclose(tau, _sigma_at(69.0) * _tan(69.0), rtol=1e-12) and not beyond_angle.any()


def test_from_90_degrees_without_a_maximum_it_takes_70():
    """Spec 005, RF-9: past the pole of tan() the angle is 70°, marked; with a maximum, the maximum."""

    sigma = _sigma_at(100.0)
    tau, slope, beyond_angle, _ = _evaluate(BB, BARTON, 0.0, [sigma, _sigma_at(90.001)])
    assert np.allclose(tau, [sigma * _tan(70.0), _sigma_at(90.001) * _tan(70.0)], rtol=1e-12)
    assert np.allclose(slope, _tan(70.0)) and beyond_angle.all()
    tau, *_ = _evaluate(BB, BARTON, 0.0, sigma, 80.0)
    assert np.allclose(tau, sigma * _tan(80.0), rtol=1e-12)


def test_at_zero_normal_stress_it_gives_zero_without_warnings():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        tau, slope, beyond_angle, beyond_jcs = _evaluate(BB, BARTON, 5.0, 0.0, [NONE, 60.0])
    assert (tau == 0.0).all() and beyond_angle.all() and not beyond_jcs.any()
    assert np.allclose(slope, [_tan(70.0) + _tan(5.0), _tan(60.0) + _tan(5.0)], rtol=1e-14)


def test_the_slope_is_the_derivative_of_the_curve():
    """Hoek (2007), eq. 11, against a centred numerical derivative, away from the kinks."""

    sigma = np.array([3.0, 10.0, 300.0, 9000.0, 29000.0])
    h = sigma * 1e-6
    _, slope, *_ = _evaluate(BB, BARTON, 3.0, sigma)
    up, *_ = _evaluate(BB, BARTON, 3.0, sigma + h)
    down, *_ = _evaluate(BB, BARTON, 3.0, sigma - h)
    assert np.allclose(slope, (up - down) / (2.0 * h), rtol=1e-6)


# ------------------------------------------------------------ T4: shear_strength


def test_a_batch_of_the_three_models_gives_what_each_case_gives_alone():
    """Spec 005, RF-17 and RF-19: one batch may mix models (the faces of a block)."""

    from ogr_coreblock.strength import shear_strength

    model = [MC, BB, PC, BB, MC]
    params = [[5.0, 30.0, 0.0, np.nan], BARTON, [0.7, 0.8, 3.0, 5.0], [16.9, 96000.0, 29.0, 0.0],
              [0.0, 40.0, 10.0, 0.0]]
    waviness = [0.0, 3.0, 5.0, 0.0, 10.0]
    sigma = [100.0, 1.0, 50.0, 360.0, -5.0]
    batch = shear_strength(model, params, waviness, sigma)
    assert batch.valid.all() and (batch.code == 0).all()
    for i in range(5):
        alone = shear_strength(model[i], params[i], waviness[i], sigma[i])
        for field, a, b in zip(batch._fields, batch, alone):
            assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0]), (i, field)
    assert batch.tau[4] == 0.0 and batch.tau[1] > 0.0


def test_a_bad_datum_has_its_code_and_does_not_touch_the_others():
    """Spec 005, RF-18: the case gets NaN, False and the code of its first bad datum."""

    from ogr_coreblock.orientation import Code
    from ogr_coreblock.strength import shear_strength

    sigma = [100.0, np.nan, 100.0, 100.0, np.inf]
    result = shear_strength(MC, [5.0, 30.0, 0.0, 0.0], 0.0, sigma, max_angle=[np.nan, np.nan, 0.0, 90.0, 70.0])
    assert list(result.code) == [Code.OK, Code.NORMAL_STRESS_NOT_FINITE, Code.MAX_ANGLE_INVALID,
                                 Code.MAX_ANGLE_INVALID, Code.NORMAL_STRESS_NOT_FINITE]
    assert list(result.valid) == [True, False, False, False, False]
    assert np.isnan(result.tau[1:]).all() and not result.beyond_angle_limit.any()
    assert np.isclose(result.tau[0], 5.0 + 100.0 * _tan(30.0), rtol=1e-14)
    bad = shear_strength([MC, 9], [[-1.0, 30.0, 0.0, 0.0], [5.0, 30.0, 0.0, 0.0]], [0.0, 0.0], 1.0)
    assert list(bad.code) == [Code.COHESION_INVALID, Code.STRENGTH_MODEL_UNKNOWN]


def test_the_maximum_angle_moves_the_number_through_the_public_function():
    """Rule 7: ``max_angle`` limits Barton-Bandis above it and changes nothing in the other models."""

    from ogr_coreblock.strength import shear_strength

    sigma = _sigma_at(75.0)
    free = shear_strength([BB, MC], [BARTON, [5.0, 30.0, 0.0, 0.0]], 0.0, sigma)
    held = shear_strength([BB, MC], [BARTON, [5.0, 30.0, 0.0, 0.0]], 0.0, sigma, max_angle=70.0)
    assert held.tau[0] < free.tau[0] and held.tau[1] == free.tau[1]
    assert np.isclose(held.tau[0], sigma * _tan(70.0), rtol=1e-12)


# ------------------------------------------------------------ T5: shear_force


def test_the_force_of_a_face_in_contact_is_tau_at_n_over_a_times_a():
    """Spec 005, RF-11: with Mohr-Coulomb S = c · A + N · tan φ (+ N · tan i)."""

    from ogr_coreblock.strength import shear_force

    result = shear_force([MC, BB], [[10.0, 35.0, 0.0, 0.0], BARTON], [5.0, 0.0], 600.0, [30.0, 30.0], True)
    assert result.valid.all()
    assert np.isclose(result.shear[0], 10.0 * 30.0 + 600.0 * (_tan(35.0) + _tan(5.0)), rtol=1e-14)
    sigma = 20.0
    assert np.allclose(result.normal_stress, [sigma, sigma])
    assert np.isclose(result.shear[1], 30.0 * sigma * _tan(10.0 * np.log10(30000.0 / sigma) + 30.0), rtol=1e-14)


def test_a_face_without_contact_resists_nothing_even_with_cohesion():
    """Spec 005, RF-6, and rule 7 for ``in_contact``; the tensile force is still given (RF-12)."""

    from ogr_coreblock.strength import shear_force

    joint = [10.0, 35.0, 50.0, 0.0]
    touching = shear_force(MC, joint, 0.0, 0.0, 30.0, True)
    apart = shear_force(MC, joint, 0.0, 0.0, 30.0, False)
    assert touching.shear[0] == 300.0 and apart.shear[0] == 0.0
    assert touching.tensile[0] == apart.tensile[0] == 1500.0


def test_the_tensile_force_is_sigma_t_or_d_times_the_area():
    """Spec 005, RF-12: σt · A with Mohr-Coulomb, d · A with the power curve, 0 with Barton-Bandis."""

    from ogr_coreblock.strength import shear_force

    result = shear_force([MC, PC, BB], [[0.0, 35.0, 40.0, 0.0], [0.7, 1.0, 3.0, 25.0], BARTON], 0.0,
                         100.0, 4.0, False)
    assert list(result.tensile) == [160.0, 100.0, 0.0]


def test_a_face_pulled_apart_in_contact_resists_nothing():
    """Spec 005, RF-7: N < 0 gives σn < 0 and S = 0."""

    from ogr_coreblock.strength import shear_force

    result = shear_force(MC, [10.0, 35.0, 50.0, 0.0], 0.0, -10.0, 5.0, True)
    assert result.shear[0] == 0.0 and result.normal_stress[0] == -2.0


def test_a_face_of_no_area_gives_zero_without_dividing():
    """Spec 005, RF-13: A = 0 gives S = 0, tension 0 and σn = 0; A < 0 is bad data."""

    import warnings

    from ogr_coreblock.orientation import Code
    from ogr_coreblock.strength import shear_force

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = shear_force(MC, [10.0, 35.0, 50.0, 0.0], 0.0, [100.0, 100.0, 100.0, np.nan],
                             [0.0, -1.0, np.inf, 1.0], True)
    assert list(result.code) == [Code.OK, Code.AREA_INVALID, Code.AREA_INVALID, Code.NORMAL_FORCE_NOT_FINITE]
    assert result.shear[0] == result.tensile[0] == result.normal_stress[0] == 0.0
    assert np.isnan(result.shear[1:]).all() and np.isnan(result.normal_stress[1:]).all()


# ------------------------------------------------------------ T6: instantaneous and the curve


def test_with_mohr_coulomb_the_instantaneous_parameters_are_c_and_phi():
    """Spec 005, RF-14 and «Validación numérica»: without waviness, cᵢ = c and φᵢ = φ."""

    from ogr_coreblock.strength import instantaneous

    result = instantaneous(MC, [12.0, 35.0, 0.0, 0.0], 0.0, [0.0, 50.0, 400.0])
    assert np.allclose(result.cohesion, 12.0, rtol=1e-12) and np.allclose(result.friction_angle, 35.0, rtol=1e-12)
    wavy = instantaneous(MC, [12.0, 35.0, 0.0, 0.0], 5.0, 50.0)
    assert np.isclose(wavy.friction_angle[0], np.degrees(np.arctan(_tan(35.0) + _tan(5.0))), rtol=1e-12)
    assert np.isclose(wavy.cohesion[0], 12.0, rtol=1e-12)


def test_the_instantaneous_parameters_follow_the_numerical_tangent():
    """Spec 005, RF-14 (Hoek 2007, eq. 10–12): φᵢ = arctan(dτ/dσn), cᵢ = τ − σn · tan φᵢ, against
    a centred numerical derivative, for the three models with waviness."""

    from ogr_coreblock.strength import instantaneous, shear_strength

    model = [MC, BB, PC, BB]
    params = [[5.0, 30.0, 0.0, 0.0], BARTON, [0.7, 0.8, 3.0, 5.0], [16.9, 96000.0, 29.0, 0.0]]
    sigma = np.array([80.0, 120.0, 40.0, 2000.0])
    h = sigma * 1e-6
    result = instantaneous(model, params, 4.0, sigma)
    up = shear_strength(model, params, 4.0, sigma + h).tau
    down = shear_strength(model, params, 4.0, sigma - h).tau
    slope = (up - down) / (2.0 * h)
    assert np.allclose(result.slope, slope, rtol=1e-6)
    assert np.allclose(result.friction_angle, np.degrees(np.arctan(slope)), rtol=1e-6)
    assert np.allclose(result.cohesion, result.tau - sigma * slope, rtol=1e-5)


def test_an_infinite_slope_gives_90_degrees_and_tension_gives_zero():
    """Spec 005, RF-14: the power curve with b < 1 at σn + d = 0 has φᵢ = 90° and cᵢ = τ; σn < 0
    gives φᵢ = 0 and cᵢ = 0."""

    import warnings

    from ogr_coreblock.strength import instantaneous

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = instantaneous(PC, [0.7, 0.5, 3.0, 0.0], 0.0, [0.0, -10.0])
    assert list(result.friction_angle) == [90.0, 0.0] and list(result.cohesion) == [3.0, 0.0]
    assert result.slope[0] == np.inf


def test_the_curve_has_the_points_asked_and_is_the_strength():
    """Spec 005, RF-15, and rule 7 for ``points``."""

    from ogr_coreblock.strength import shear_strength, strength_curve

    curve = strength_curve([MC, BB], [[5.0, 30.0, 0.0, 0.0], BARTON], 2.0, -10.0, 500.0)
    assert curve.normal_stress.shape == curve.tau.shape == (2, 101) and curve.valid.all()
    assert np.allclose(curve.normal_stress[0], np.linspace(-10.0, 500.0, 101))
    for i, (m, p) in enumerate(zip([MC, BB], [[5.0, 30.0, 0.0, 0.0], BARTON])):
        assert np.array_equal(curve.tau[i], shear_strength(m, p, 2.0, curve.normal_stress[i]).tau)
    assert strength_curve(MC, [5.0, 30.0, 0.0, 0.0], 0.0, 0.0, 1.0, points=7).tau.shape == (1, 7)


def test_a_range_of_stresses_that_goes_backwards_is_bad_data():
    from ogr_coreblock.orientation import Code
    from ogr_coreblock.strength import strength_curve

    curve = strength_curve(MC, [5.0, 30.0, 0.0, 0.0], 0.0, [0.0, 10.0, np.nan, 0.0], [10.0, 0.0, 1.0, 0.0])
    assert list(curve.code) == [Code.OK, Code.STRESS_RANGE_INVALID, Code.STRESS_RANGE_INVALID, Code.OK]
    assert np.isnan(curve.tau[1:3]).all() and np.isnan(curve.normal_stress[1:3]).all()
    try:
        strength_curve(MC, [5.0, 30.0, 0.0, 0.0], 0.0, 0.0, 1.0, points=1)
    except ValueError:
        pass
    else:
        raise AssertionError("a curve of one point is the caller's mistake")
