# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010: the Fisher distribution of orientations and the normalised planes of
``ogr_coreblock.statistics`` (RF-8, RF-9). The statistical checks of the samples are in
``test_statistics_validation``."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code, plane_normal

NAN = float("nan")


# ------------------------------------------------------------ T5: K and the angular deviation (RF-8)


def test_the_angular_deviation_is_81_degrees_over_the_root_of_k():
    """Butler (1992): θ = 81°/√K; K = 20 gives 18.11°, and θ = 10° (the help's example) K = 65.61."""

    from ogr_coreblock.statistics import fisher_deviation, fisher_k

    deviation = fisher_deviation([20.0, 81.0 ** 2, 65.61])
    assert np.allclose(deviation.value, [81.0 / np.sqrt(20.0), 1.0, 10.0], rtol=1e-15)
    k = fisher_k([10.0, 1.0, 81.0 / np.sqrt(20.0)])
    assert np.allclose(k.value, [65.61, 6561.0, 20.0], rtol=1e-14)


def test_a_dispersion_that_is_not_a_finite_positive_number_has_its_code():
    from ogr_coreblock.statistics import fisher_deviation, fisher_k

    for function in (fisher_k, fisher_deviation):
        result = function([0.0, -1.0, NAN, np.inf, 5.0])
        assert list(result.code[:4]) == [Code.FISHER_DISPERSION_INVALID] * 4
        assert result.valid[4] and np.isnan(result.value[:4]).all()


# ------------------------------------------------------------ T5: the orientations (RF-8)


def _angle(dip, dip_direction, mean_dip, mean_dip_direction):
    """The angle in degrees between the normals of planes, which have no sense: in [0°, 90°]."""

    a = plane_normal(dip, dip_direction).vector
    b = plane_normal(mean_dip, mean_dip_direction).vector
    return np.degrees(np.arccos(np.clip(np.abs(np.sum(a * b, axis=-1)), 0.0, 1.0)))


def test_the_first_probability_zero_gives_the_mean_orientation():
    from ogr_coreblock.statistics import fisher_orientations

    u = [[0.0, 0.0], [0.0, 0.37], [0.0, 0.99]]
    result = fisher_orientations([60.0, 0.0, 90.0], [250.0, 30.0, 10.0], 20.0, u)
    assert result.valid.all()
    assert np.array_equal(result.angle, np.zeros((3, 3)))
    assert np.allclose(result.dip, [[60.0] * 3, [0.0] * 3, [90.0] * 3], atol=1e-12)
    assert np.allclose(result.dip_direction[[0, 2]], [[250.0] * 3, [10.0] * 3], atol=1e-12)


def test_the_angle_with_the_mean_is_the_inverse_of_fisher():
    """Fisher (1953): F(θ) = (e^K − e^(K cos θ))/(e^K − e^(−K)), so 1 − cos θ = −ln(1 − u·(1 − e^(−2K)))/K;
    the planes of the samples are at that angle (planes have no sense: at most 90°)."""

    from ogr_coreblock.statistics import fisher_orientations

    k = 20.0
    u1 = np.array([0.1, 0.3, 0.5, 0.9, 0.999, 1.0])
    u = np.stack([u1, np.linspace(0.0, 0.9, 6)], axis=1)
    result = fisher_orientations(35.0, 120.0, k, u)
    expected = np.degrees(np.arccos(1.0 + np.log(1.0 - u1[:-1] * (1.0 - np.exp(-2.0 * k))) / k))
    assert np.allclose(result.angle[0, :-1], expected, atol=1e-9)
    assert abs(result.angle[0, -1] - 180.0) <= 1e-12, "u = 1 is the opposite of the mean"
    planes = _angle(result.dip[0, :-1], result.dip_direction[0, :-1], 35.0, 120.0)
    assert np.allclose(planes, np.minimum(expected, 180.0 - expected), atol=1e-9)


def test_half_a_turn_of_the_second_probability_is_the_opposite_side_of_the_mean():
    """The two samples sum to a vector along the mean normal (symmetric about the mean, RF-8)."""

    from ogr_coreblock.statistics import fisher_orientations

    u = [[0.6, 0.1], [0.6, 0.6], [0.3, 0.85], [0.3, 0.35]]
    result = fisher_orientations(40.0, 300.0, 15.0, u)
    normals = plane_normal(result.dip[0], result.dip_direction[0]).vector
    mean = plane_normal(40.0, 300.0).vector[0]
    for a, b in ((0, 1), (2, 3)):
        total = normals[a] + normals[b]
        assert np.allclose(np.cross(total, mean), 0.0, atol=1e-12)


def test_a_very_large_k_keeps_the_precision_and_a_very_small_one_is_uniform_on_the_sphere():
    """K = 10¹⁰: θ = 2 arcsin(√(ln 2/(2K))) at u = 1/2, a few 10⁻⁴ degrees, to 1e-12 relative (1 − cos θ
    would lose it); K = 10⁻⁸: cos θ = 1 − 2u, the uniform sphere."""

    from ogr_coreblock.statistics import fisher_orientations

    big = fisher_orientations(30.0, 45.0, 1e10, [[0.5, 0.2]])
    expected = np.degrees(2.0 * np.arcsin(np.sqrt(np.log(2.0) / 2e10)))
    assert abs(big.angle[0, 0] - expected) <= 1e-12 * expected
    u1 = np.array([0.1, 0.25, 0.5, 0.75])
    small = fisher_orientations(30.0, 45.0, 1e-8, np.stack([u1, u1], axis=1))
    assert np.allclose(small.angle[0], np.degrees(np.arccos(1.0 - 2.0 * u1)), atol=1e-5)


def test_bad_mean_orientations_dispersions_and_probabilities_have_their_codes():
    from ogr_coreblock.statistics import fisher_orientations

    result = fisher_orientations([95.0, NAN, 30.0, 30.0, 30.0, 30.0], [10.0, 10.0, 10.0, 10.0, 10.0, 10.0],
                                 [20.0, 20.0, 0.0, 20.0, 20.0, 20.0],
                                 [[[0.5, 0.5]], [[0.5, 0.5]], [[0.5, 0.5]], [[1.5, 0.5]], [[0.5, NAN]], [[0.5, 0.5]]])
    assert list(result.code) == [Code.DIP_OUT_OF_RANGE, Code.DIP_NOT_FINITE, Code.FISHER_DISPERSION_INVALID,
                                 Code.PROBABILITY_INVALID, Code.PROBABILITY_INVALID, Code.OK]
    assert np.isnan(result.dip[:5]).all() and np.isfinite(result.dip[5]).all()


# ------------------------------------------------------------ T5: dip and dip direction apart (RF-9)


def test_sampled_planes_are_normalised_to_the_ranges_of_spec_002():
    """RF-9: the plane of the normal (sin δ sin α, sin δ cos α, cos δ) for any δ: a negative dip is the
    plane dipping the other way, a dip over 90° too, and the dip direction is taken to [0°, 360°)."""

    from ogr_coreblock.statistics import normalize_plane

    dip = [-10.0, 100.0, 30.0, 30.0, 180.0, 90.0, 0.0, 45.0]
    dip_direction = [30.0, 30.0, 370.0, -10.0, 0.0, 400.0, 123.0, 720.0]
    result = normalize_plane(dip, dip_direction)
    assert result.valid.all()
    assert np.allclose(result.dip, [10.0, 80.0, 30.0, 30.0, 0.0, 90.0, 0.0, 45.0], atol=1e-12)
    assert np.allclose(result.dip_direction[[0, 1, 2, 3, 5, 7]], [210.0, 210.0, 10.0, 350.0, 40.0, 0.0], atol=1e-12)
    assert list(result.horizontal) == [False, False, False, False, True, False, True, False]


def test_a_plane_that_is_not_finite_has_its_code():
    from ogr_coreblock.statistics import normalize_plane

    result = normalize_plane([NAN, 30.0, np.inf], [10.0, NAN, 10.0])
    assert list(result.code) == [Code.DIP_NOT_FINITE, Code.DIP_DIRECTION_NOT_FINITE, Code.DIP_NOT_FINITE]
