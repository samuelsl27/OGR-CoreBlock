# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011: the statistics of a set of joints and the Terzaghi weights of ``ogr_coreblock.statistics``
(RF-8–RF-10, RF-15)."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code

# ------------------------------------------------------------ T1: the types and the results (RF-15)


def test_the_types_and_constants_of_the_plan():
    from ogr_coreblock.statistics import DEFAULT_CONE_LEVELS, DEFAULT_MIN_BIAS, TraverseKind

    assert [(kind.name, int(kind)) for kind in TraverseKind] == [("LINE", 1), ("PLANE", 2)], "no value 0"
    assert DEFAULT_CONE_LEVELS == (0.6826, 0.9544, 0.9974, 0.5)
    assert DEFAULT_MIN_BIAS == 15.0


def test_the_results_have_the_fields_of_the_plan():
    from ogr_coreblock.statistics import SetStatisticsResult, WeightResult

    assert SetStatisticsResult._fields == (
        "dip", "dip_direction", "trend", "plunge", "count", "weight_sum", "mean_resultant", "resultant", "k",
        "deviation", "variability", "confidence", "valid", "code")
    assert WeightResult._fields == ("weight", "valid", "code")


# ------------------------------------------------------------ T2: set_statistics (RF-8, RF-9)

#: the ten planes of the verification problem of the reference stereonet program (dip, dip direction)
VERIFICATION_PLANES = ((68, 118), (63, 109), (53, 119), (76, 106), (70, 118), (61, 101), (72, 102), (52, 112),
                       (74, 117), (67, 113))


def _normal(dip, dip_direction):
    d, a = np.radians(dip), np.radians(dip_direction)
    return np.array([np.sin(d) * np.sin(a), np.sin(d) * np.cos(a), np.cos(d)])


def _fisher_cdf(theta_deg, kappa):
    """The probability of a pole within θ of the mean, F(θ) = (1 − e^(K(cos θ − 1)))/(1 − e^(−2K))
    (Fisher 1953), written apart from the code."""

    return -np.expm1(kappa * (np.cos(np.radians(theta_deg)) - 1.0)) / -np.expm1(-2.0 * kappa)


def test_the_mean_of_the_verification_problem():
    """The manual of verification of the reference stereonet program, problem 1: the vector mean of ten
    planes is 65.4771/111.4391."""

    from ogr_coreblock.statistics import set_statistics

    dip, dd = np.array(VERIFICATION_PLANES, dtype=float).T
    result = set_statistics(dip, dd, 1.0, 1.0)
    assert result.valid.all() and result.dip.shape == (1,)
    assert abs(result.dip[0] - 65.4771) < 1e-4 and abs(result.dip_direction[0] - 111.4391) < 1e-4
    # the pole is the downward normal of the mean plane (spec 002)
    assert abs(result.plunge[0] - (90.0 - result.dip[0])) < 1e-9
    assert abs(result.trend[0] - (result.dip_direction[0] + 180.0) % 360.0) < 1e-9


def test_poles_near_the_horizontal_on_both_sides_are_brought_to_one_hemisphere():
    """Steep planes dipping both ways: their poles fall on opposite sides of the net. Brought to the
    hemisphere of the main axis they average to a vertical plane, not to a horizontal one."""

    from ogr_coreblock.statistics import set_statistics

    result = set_statistics([84.0, 88.0, 86.0, 85.0], [10.0, 190.0, 10.0, 190.0], 1.0, 1.0)
    assert result.dip[0] > 89.0, result.dip
    assert min(abs(result.dip_direction[0] - 10.0), abs(result.dip_direction[0] - 190.0)) < 1e-9
    assert result.k[0] > 100.0


def test_k_r_and_the_deviation_by_hand():
    """Two poles at 2θ from each other: R = 2 cos θ and K = (N − 1)/(N − R) (Fisher 1953). With
    weights, normalised to N (Diederichs 1990): R̄ = |Σ w n|/Σ w and K = (N − 1)/(N(1 − R̄))."""

    from ogr_coreblock.statistics import set_statistics

    result = set_statistics([30.0, 50.0], [90.0, 90.0], 1.0, 1.0)
    assert result.count[0] == 2.0 and result.weight_sum[0] == 2.0
    assert abs(result.resultant[0] - 2.0 * np.cos(np.radians(10.0))) < 1e-12
    assert abs(result.k[0] - 1.0 / (2.0 - 2.0 * np.cos(np.radians(10.0)))) < 1e-9
    assert abs(result.deviation[0] - 81.0 / np.sqrt(result.k[0])) < 1e-12
    assert abs(result.dip[0] - 40.0) < 1e-12 and abs(result.dip_direction[0] - 90.0) < 1e-12

    weighted = set_statistics([30.0, 50.0], [90.0, 90.0], 1.0, [1.0, 3.0])
    n = _normal(30.0, 90.0) + 3.0 * _normal(50.0, 90.0)
    rbar = np.linalg.norm(n) / 4.0
    assert weighted.count[0] == 2.0 and weighted.weight_sum[0] == 4.0
    assert abs(weighted.mean_resultant[0] - rbar) < 1e-12 and abs(weighted.resultant[0] - 2.0 * rbar) < 1e-12
    assert abs(weighted.k[0] - 1.0 / (2.0 * (1.0 - rbar))) < 1e-6
    assert weighted.dip[0] > 45.0, "the heavier pole pulls the mean"


def test_a_quantity_counts_the_pole_that_many_times():
    from ogr_coreblock.statistics import set_statistics

    twice = set_statistics([30.0, 50.0], [90.0, 90.0], [1.0, 2.0], 1.0)
    repeated = set_statistics([30.0, 50.0, 50.0], [90.0, 90.0, 90.0], 1.0, 1.0)
    for field in ("dip", "dip_direction", "count", "k", "variability", "confidence"):
        assert np.allclose(getattr(twice, field), getattr(repeated, field), rtol=1e-12), field


def test_the_cones_are_the_quantiles_of_fisher():
    """Variability: F(θ; K) = P; confidence of the mean: F(α; K·R) = P (Fisher 1953), at each level."""

    from ogr_coreblock.statistics import DEFAULT_CONE_LEVELS, fisher_orientations, set_statistics

    rng = np.random.default_rng(1100)
    for k in (2.0, 50.0):
        sample = fisher_orientations(40.0, 120.0, k, rng.uniform(size=(30, 2)))
        result = set_statistics(sample.dip[0], sample.dip_direction[0], 1.0, 1.0)
        assert result.variability.shape == (1, 4) and result.confidence.shape == (1, 4)
        for j, level in enumerate(DEFAULT_CONE_LEVELS):
            assert abs(_fisher_cdf(result.variability[0, j], result.k[0]) - level) < 1e-10, (k, level)
            assert abs(_fisher_cdf(result.confidence[0, j], result.k[0] * result.resultant[0]) - level) < 1e-10


def test_the_levels_move_the_cones_and_a_bad_one_has_its_code():
    """Rule 7: the levels asked for are the levels given."""

    from ogr_coreblock.statistics import set_statistics

    dip, dd = np.array(VERIFICATION_PLANES, dtype=float).T
    default = set_statistics(dip, dd, 1.0, 1.0)
    asked = set_statistics(dip, dd, 1.0, 1.0, levels=(0.9,))
    assert asked.variability.shape == (1, 1)
    assert asked.variability[0, 0] != default.variability[0, 0]
    assert default.variability[0, 1] > asked.variability[0, 0] > default.variability[0, 0]
    for level in (0.0, 1.0, 1.5, np.nan):
        bad = set_statistics(dip, dd, 1.0, 1.0, levels=(0.5, level))
        assert not bad.valid[0] and bad.code[0] == Code.PROBABILITY_INVALID, level


def test_one_pole_equal_poles_and_no_poles():
    """N = 1: the mean is the pole and K and the cones are not defined (NaN, the case valid); all the
    poles equal: K is infinite and the cones 0; no pole that counts: NOT_ENOUGH_VALUES."""

    from ogr_coreblock.statistics import set_statistics

    one = set_statistics([65.0], [53.0], 1.0, 1.0)
    assert one.valid[0] and one.count[0] == 1.0
    assert abs(one.dip[0] - 65.0) < 1e-12 and abs(one.dip_direction[0] - 53.0) < 1e-12
    assert np.isnan(one.k[0]) and np.isnan(one.variability).all() and np.isnan(one.confidence).all()

    equal = set_statistics([65.0, 65.0, 65.0], [53.0, 53.0, 53.0], [1.0, 2.0, 1.0], [1.0, 1.0, 3.0])
    assert equal.valid[0] and equal.k[0] == np.inf and equal.deviation[0] == 0.0
    assert (equal.variability == 0.0).all() and (equal.confidence == 0.0).all()

    none = set_statistics([65.0, 20.0], [53.0, 10.0], 0.0, 1.0)
    assert not none.valid[0] and none.code[0] == Code.NOT_ENOUGH_VALUES and np.isnan(none.dip[0])


def test_a_pole_of_quantity_zero_does_not_count_and_is_not_checked():
    """Quantity 0 draws a pole without counting it (RF-3); it also pads sets of different sizes."""

    from ogr_coreblock.statistics import set_statistics

    alone = set_statistics([30.0, 50.0], [90.0, 90.0], 1.0, 1.0)
    padded = set_statistics([30.0, 50.0, np.nan, 10.0], [90.0, 90.0, np.nan, 300.0], [1.0, 1.0, 0.0, 0.0],
                            [1.0, 1.0, np.nan, 1.0])
    assert padded.valid[0]
    for field in ("dip", "dip_direction", "count", "weight_sum", "k", "variability", "confidence"):
        assert np.allclose(getattr(padded, field), getattr(alone, field), rtol=1e-12), field


def test_bad_data_of_a_counted_pole_have_their_codes():
    from ogr_coreblock.statistics import set_statistics

    def code(dip, dd, quantity, weight):
        result = set_statistics(dip, dd, quantity, weight)
        assert not result.valid[0] and np.isnan(result.k[0]) and np.isnan(result.variability).all()
        return result.code[0]

    good = ([30.0, 50.0], [90.0, 90.0])
    assert code(*good, [1.0, -1.0], 1.0) == Code.QUANTITY_INVALID
    assert code(*good, [1.0, np.nan], 1.0) == Code.QUANTITY_INVALID
    assert code(*good, 1.0, [1.0, 0.0]) == Code.TERZAGHI_WEIGHT_INVALID
    assert code(*good, 1.0, [np.inf, 1.0]) == Code.TERZAGHI_WEIGHT_INVALID
    assert code([30.0, np.nan], [90.0, 90.0], 1.0, 1.0) == Code.DIP_NOT_FINITE
    assert code([30.0, 95.0], [90.0, 90.0], 1.0, 1.0) == Code.DIP_OUT_OF_RANGE
    assert code([30.0, 50.0], [90.0, np.nan], 1.0, 1.0) == Code.DIP_DIRECTION_NOT_FINITE


def test_m_sets_at_once_are_each_set_alone():
    from ogr_coreblock.statistics import set_statistics

    dip = np.array([[30.0, 50.0, 40.0], [10.0, 12.0, 0.0]])
    dd = np.array([[90.0, 90.0, 100.0], [200.0, 210.0, 0.0]])
    quantity = np.array([[1.0, 1.0, 2.0], [1.0, 1.0, 0.0]])
    together = set_statistics(dip, dd, quantity, 1.0)
    assert together.dip.shape == (2,) and together.variability.shape == (2, 4)
    for i in range(2):
        alone = set_statistics(dip[i], dd[i], quantity[i], 1.0)
        for field, a, b in zip(together._fields, together, alone):
            assert np.allclose(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (field, i)


def test_the_k_of_ten_thousand_fisher_samples():
    """Samples of spec 010 with K = 20 and N = 10⁴: the estimated K (Fisher 1953) within ±5 % and the
    mean within 0.5°."""

    from ogr_coreblock.statistics import fisher_orientations, set_statistics

    rng = np.random.default_rng(1101)
    sample = fisher_orientations(35.0, 250.0, 20.0, rng.uniform(size=(10_000, 2)))
    result = set_statistics(sample.dip[0], sample.dip_direction[0], 1.0, 1.0)
    assert abs(result.k[0] / 20.0 - 1.0) < 0.05, result.k
    angle = np.degrees(np.arccos(np.clip(_normal(result.dip[0], result.dip_direction[0]) @ _normal(35.0, 250.0),
                                         -1.0, 1.0)))
    assert angle < 0.5, angle


# ------------------------------------------------------------ T3: terzaghi_weights (RF-10)


def test_the_weights_along_a_line_by_hand():
    """W = 1/sin a, a the angle between the plane and the line: sin a = |n·l| (Terzaghi 1965). A
    horizontal line to the North and four planes."""

    from ogr_coreblock.statistics import TraverseKind, terzaghi_weights

    result = terzaghi_weights([90.0, 90.0, 30.0, 90.0], [0.0, 45.0, 0.0, 90.0], TraverseKind.LINE, [0.0, 0.0])
    assert result.valid.all()
    expected = [1.0, np.sqrt(2.0), 2.0, 1.0 / np.sin(np.radians(15.0))]
    assert np.allclose(result.weight, expected, rtol=1e-12, atol=0.0), result.weight


def test_the_weight_over_a_plane_by_hand():
    """Over a plane, a is the angle between the two planes: sin a = |n × m|."""

    from ogr_coreblock.statistics import TraverseKind, terzaghi_weights

    result = terzaghi_weights([0.0, 45.0, 90.0], [0.0, 135.0, 225.0], TraverseKind.PLANE, [45.0, 135.0])
    assert np.allclose(result.weight, [np.sqrt(2.0), 1.0 / np.sin(np.radians(15.0)), 1.0], rtol=1e-12, atol=0.0)


def test_the_minimum_bias_angle_limits_the_weight_and_moves_it():
    """Rule 7: the minimum angle caps the weight at 1/sin a_min, and changing it changes the weight."""

    from ogr_coreblock.statistics import TraverseKind, terzaghi_weights

    parallel = terzaghi_weights(90.0, 90.0, TraverseKind.LINE, [0.0, 0.0], min_bias=30.0)
    assert abs(parallel.weight[0] - 2.0) < 1e-12
    steep = terzaghi_weights(90.0, 45.0, TraverseKind.LINE, [0.0, 0.0], min_bias=[30.0, 60.0])
    assert abs(steep.weight[0] - np.sqrt(2.0)) < 1e-12, "above the minimum, it does not act"
    assert abs(steep.weight[1] - 1.0 / np.sin(np.radians(60.0))) < 1e-12


def test_bad_data_of_a_weight_have_their_codes():
    from ogr_coreblock.statistics import TraverseKind, terzaghi_weights

    def code(*args, **kwargs):
        result = terzaghi_weights(*args, **kwargs)
        assert not result.valid[0] and np.isnan(result.weight[0])
        return result.code[0]

    line = TraverseKind.LINE
    assert code(np.nan, 0.0, line, [0.0, 0.0]) == Code.DIP_NOT_FINITE
    assert code(100.0, 0.0, line, [0.0, 0.0]) == Code.DIP_OUT_OF_RANGE
    assert code(10.0, np.nan, line, [0.0, 0.0]) == Code.DIP_DIRECTION_NOT_FINITE
    assert code(10.0, 0.0, 3, [0.0, 0.0]) == Code.TRAVERSE_KIND_UNKNOWN
    assert code(10.0, 0.0, line, [np.nan, 0.0]) == Code.TREND_NOT_FINITE
    assert code(10.0, 0.0, line, [0.0, 95.0]) == Code.PLUNGE_OUT_OF_RANGE
    assert code(10.0, 0.0, TraverseKind.PLANE, [-5.0, 0.0]) == Code.DIP_OUT_OF_RANGE
    for angle in (0.0, -1.0, 91.0, np.nan):
        assert code(10.0, 0.0, line, [0.0, 0.0], min_bias=angle) == Code.BIAS_ANGLE_INVALID, angle
