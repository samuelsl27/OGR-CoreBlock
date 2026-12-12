# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010: the summaries of results of ``ogr_coreblock.statistics`` (RF-15–RF-20). The external
checks are in ``test_statistics_validation``."""

from __future__ import annotations

import math

import numpy as np

from ogr_coreblock.orientation import Code

INF, NAN = float("inf"), float("nan")
NONE, NORMAL, UNIFORM, TRIANGULAR, BETA, EXPONENTIAL, LOGNORMAL, GAMMA = range(1, 9)

#: seven blocks: two infinitely stable, one NaN and one invalid
FS = [0.5, 1.2, INF, NAN, 2.0, 0.9, INF]
VALID = [True, True, True, True, False, True, True]


# ------------------------------------------------------------ T8: statistics and probabilities (RF-15–RF-17)


def test_the_statistics_of_the_valid_finite_values_and_the_counts_apart():
    """RF-16: mean, deviation (n − 1), minimum and maximum of 0.5, 1.2 and 0.9; the two infinitely stable
    and the two invalid (one of them NaN) counted apart."""

    from ogr_coreblock.statistics import value_statistics

    result = value_statistics(FS, VALID)
    finite = np.array([0.5, 1.2, 0.9])
    assert (result.count[0], result.valid_count[0], result.finite_count[0], result.infinite_count[0],
            result.invalid_count[0]) == (7, 5, 3, 2, 2)
    assert abs(result.mean[0] - finite.mean()) <= 1e-15
    assert abs(result.std[0] - finite.std(ddof=1)) <= 1e-15
    assert (result.minimum[0], result.maximum[0]) == (0.5, 1.2)
    assert result.valid[0]


def test_the_infinitely_stable_blocks_do_not_enter_the_mean():
    """Criterion of the spec: a hundred infinitely stable blocks do not move the mean nor the deviation
    of the others (the reference program clips them to 100 and averages them: guide B11)."""

    from ogr_coreblock.statistics import fs_statistics

    few = fs_statistics([0.8, 1.0, 1.4])
    many = fs_statistics([0.8, 1.0, 1.4] + [INF] * 100)
    assert many.mean[0] == few.mean[0] and many.std[0] == few.std[0]
    assert many.infinite_count[0] == 100 and abs(many.infinite_fraction[0] - 100 / 103) <= 1e-15
    assert many.maximum[0] == 1.4


def test_the_probabilities_of_failure_and_of_sliding_by_hand():
    """RF-15: failed (valid, FS < design) over generated, and over valid; infinite FS never fails."""

    from ogr_coreblock.statistics import fs_statistics

    result = fs_statistics(FS, VALID)
    assert result.failed_count[0] == 2
    assert result.probability_of_failure[0] == 2 / 7 and result.probability_of_sliding[0] == 2 / 5
    assert result.invalid_fraction[0] == 2 / 7 and result.infinite_fraction[0] == 2 / 7


def test_the_design_factor_of_safety_moves_the_probabilities():
    """Rule 7: with 1.3 the block of 1.2 fails too."""

    from ogr_coreblock.statistics import fs_statistics

    result = fs_statistics([FS, FS], [VALID, VALID], [1.0, 1.3])
    assert list(result.failed_count) == [2, 3]
    assert list(result.probability_of_failure) == [2 / 7, 3 / 7]


def test_a_bad_design_factor_of_safety_has_its_code():
    from ogr_coreblock.statistics import fs_statistics

    result = fs_statistics([FS] * 4, [VALID] * 4, [0.0, NAN, INF, 1.0])
    assert list(result.code) == [Code.DESIGN_FS_INVALID] * 3 + [Code.OK]
    assert np.isnan(result.probability_of_failure[:3]).all() and np.isnan(result.mean[:3]).all()


def test_the_reliability_index_with_both_hypotheses():
    """RF-17: β = (μ − 1)/σ and β_LN = ln(μ/√(1 + V²))/√(ln(1 + V²)), V = σ/μ; undefined (NaN) with no
    deviation, and the lognormal one with a mean that is not positive."""

    from ogr_coreblock.statistics import reliability_index

    mean, std = np.array([1.5, 0.8, 1.2, -0.5, 1.0, NAN]), np.array([0.25, 0.1, 0.0, 0.3, NAN, 0.2])
    result = reliability_index(mean, std)
    v = std[:2] / mean[:2]
    assert np.allclose(result.normal[:2], (mean[:2] - 1.0) / std[:2], rtol=1e-15)
    assert np.allclose(result.lognormal[:2], np.log(mean[:2] / np.sqrt(1 + v ** 2)) / np.sqrt(np.log(1 + v ** 2)),
                       rtol=1e-14)
    assert np.isnan(result.normal[[2, 4, 5]]).all() and np.isnan(result.lognormal[2:]).all()
    assert abs(result.normal[3] - (-1.5 / 0.3)) <= 1e-15
    assert result.valid.all()


def test_the_factor_of_safety_statistics_carry_both_reliability_indices():
    from ogr_coreblock.statistics import fs_statistics, reliability_index

    result = fs_statistics(FS, VALID)
    expected = reliability_index(result.mean, result.std)
    assert result.reliability_normal[0] == expected.normal[0]
    assert result.reliability_lognormal[0] == expected.lognormal[0]


def test_nothing_is_divided_by_zero():
    """All invalid: probability of failure 0 of 3, of sliding and mean undefined; all infinitely stable:
    both probabilities 0, the mean undefined; no blocks: nothing defined."""

    from ogr_coreblock.statistics import fs_statistics

    invalid = fs_statistics([0.5, 0.7, 2.0], [False, False, False])
    assert invalid.probability_of_failure[0] == 0.0 and math.isnan(invalid.probability_of_sliding[0])
    assert math.isnan(invalid.mean[0]) and math.isnan(invalid.reliability_normal[0])
    stable = fs_statistics([INF, INF])
    assert stable.probability_of_failure[0] == 0.0 and stable.probability_of_sliding[0] == 0.0
    assert math.isnan(stable.mean[0]) and math.isnan(stable.std[0])
    one = fs_statistics([1.5])
    assert one.mean[0] == 1.5 and math.isnan(one.std[0])
    empty = fs_statistics(np.empty(0))
    assert empty.count[0] == 0 and math.isnan(empty.probability_of_failure[0])


def test_m_sets_at_once_are_each_set_alone():
    """RF-20: a result per tunnel segment, say."""

    from ogr_coreblock.statistics import fs_statistics

    rng = np.random.default_rng(3)
    sets = rng.lognormal(0.2, 0.3, (4, 50))
    sets[1, :5] = INF
    valid = rng.random((4, 50)) > 0.1
    together = fs_statistics(sets, valid, [1.0, 1.1, 1.2, 0.9])
    for i in range(4):
        alone = fs_statistics(sets[i], valid[i], [1.0, 1.1, 1.2, 0.9][i])
        for field, a, b in zip(together._fields, together, alone):
            assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), field


# ------------------------------------------------------------ T9: histogram and percentiles (RF-18)

VALUES = [1.0, 2.0, 2.0, 3.0, 4.0, INF, NAN, 9.0]
VALUES_VALID = [True, True, True, True, True, True, True, False]


def test_the_histogram_by_hand():
    """Five valid finite values in three intervals of [1, 4] (the last closed): 1, 2, 2; relative over
    the five; accumulated to the upper edge of each."""

    from ogr_coreblock.statistics import histogram

    result = histogram(VALUES, VALUES_VALID, bins=3)
    assert np.array_equal(result.edges[0], [1.0, 2.0, 3.0, 4.0])
    assert np.array_equal(result.counts[0], [1, 2, 2])
    assert np.allclose(result.relative[0], [0.2, 0.4, 0.4], rtol=1e-15)
    assert np.allclose(result.cumulative[0], [0.2, 0.6, 1.0], rtol=1e-15)
    assert result.valid[0]


def test_thirty_intervals_by_default():
    from ogr_coreblock.statistics import histogram

    result = histogram(np.linspace(0.0, 1.0, 100))
    assert result.edges.shape == (1, 31) and result.counts.shape == (1, 30) and result.counts.sum() == 100


def test_a_range_moves_the_histogram_and_leaves_out_what_is_outside():
    """Rule 7: [0, 2] in two intervals: none in [0, 1), three in [1, 2]; the relative frequency is still
    over the five valid finite values."""

    from ogr_coreblock.statistics import histogram

    result = histogram(VALUES, VALUES_VALID, bins=2, lower=0.0, upper=2.0)
    assert np.array_equal(result.edges[0], [0.0, 1.0, 2.0])
    assert np.array_equal(result.counts[0], [0, 3])
    assert np.allclose(result.relative[0], [0.0, 0.6]) and np.allclose(result.cumulative[0], [0.0, 0.6])
    half = histogram(VALUES, VALUES_VALID, bins=3, upper=7.0)
    assert np.array_equal(half.edges[0], [1.0, 3.0, 5.0, 7.0])


def test_equal_values_a_bad_range_bad_intervals_and_no_values():
    from ogr_coreblock.statistics import histogram

    equal = histogram([2.0, 2.0, 2.0], bins=2)
    assert np.array_equal(equal.edges[0], [1.5, 2.0, 2.5]) and np.array_equal(equal.counts[0], [0, 3])
    bad = histogram([VALUES] * 4, [VALUES_VALID] * 4, bins=2, lower=[3.0, INF, 0.0, NAN], upper=[1.0, 5.0, 0.0, 5.0])
    assert list(bad.code) == [Code.HISTOGRAM_RANGE_INVALID] * 3 + [Code.OK]
    assert np.isnan(bad.edges[:3]).all()
    nothing = histogram([NAN, INF], bins=2)
    assert nothing.code[0] == Code.NOT_ENOUGH_VALUES and np.isnan(nothing.edges).all()
    ranged = histogram([NAN, INF], bins=2, lower=0.0, upper=1.0)
    assert ranged.valid[0] and np.array_equal(ranged.counts[0], [0, 0]) and np.isnan(ranged.relative).all()
    for bins in (0, -1, 2.5, True):
        try:
            histogram(VALUES, bins=bins)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted {bins} intervals")


#: two wedges that tie to 1e-15 (the warning of OGR SupraBlock, 2026-12-12): NumPy cannot cut their
#: range into 30 finite intervals
NEARLY_EQUAL = [0.7002075382097, 0.7002075382097 + 2e-16, 0.7002075382097]


def test_values_equal_but_in_the_last_digit_open_half_a_unit_on_each_side():
    """Spec 010, change of 2026-12-12: a range of the values that cannot be cut into the intervals asked
    for opens half a unit on each side, as values all equal do; the three values in the middle interval.
    Closed solution, no exception and no warning; the set beside it keeps its own histogram."""

    import warnings

    from ogr_coreblock.statistics import histogram

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = histogram([NEARLY_EQUAL, [1.0, 2.0, 3.0]], bins=30)
    low, high = min(NEARLY_EQUAL), max(NEARLY_EQUAL)
    assert list(result.code) == [Code.OK, Code.OK]
    assert result.edges[0, 0] == low - 0.5 and result.edges[0, -1] == high + 0.5
    assert result.counts[0].sum() == 3 and np.count_nonzero(result.counts[0] == 3) == 1
    assert result.cumulative[0, -1] == 1.0
    assert result.edges[1, 0] == 1.0 and result.edges[1, -1] == 3.0
    # rule 7: with one interval NumPy can cut it, and the histogram keeps the range of the values
    one = histogram(NEARLY_EQUAL, bins=1)
    assert one.edges[0, 0] == low and one.edges[0, -1] == high and one.counts[0, 0] == 3


def test_a_range_that_cannot_be_cut_is_a_bad_range_never_an_exception():
    """A range given (one limit or both) too narrow for the intervals, and a range of the values that
    overflows or that half a unit does not open: ``HISTOGRAM_RANGE_INVALID``, without a warning."""

    import warnings

    from ogr_coreblock.statistics import histogram

    low, high = min(NEARLY_EQUAL), max(NEARLY_EQUAL)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        given = histogram([NEARLY_EQUAL] * 3, bins=30, lower=[low, low, NAN], upper=[high, NAN, high])
        huge = histogram([[-1.7e308, 1.7e308], [1e17, 1e17 + 16.0]], bins=30)
    assert list(given.code) == [Code.HISTOGRAM_RANGE_INVALID] * 3
    assert list(huge.code) == [Code.HISTOGRAM_RANGE_INVALID] * 2
    for result in (given, huge):
        assert np.isnan(result.edges).all() and not result.counts.any() and np.isnan(result.relative).all()


def test_percentiles_by_linear_interpolation():
    """Hyndman and Fan (1996), definition 7 (NumPy's): of 1, 2, 2, 3, 4 the 0, 25, 50, 90 and 100
    percentiles are 1, 2, 2, 3.6 and 4; of 1, 2, 3, 4 the median is 2.5."""

    from ogr_coreblock.statistics import percentiles

    result = percentiles(VALUES, VALUES_VALID, [0.0, 25.0, 50.0, 90.0, 100.0])
    assert np.allclose(result.value[0], [1.0, 2.0, 2.0, 3.6, 4.0], rtol=1e-15)
    assert percentiles([1.0, 2.0, 3.0, 4.0], None, [50.0]).value[0, 0] == 2.5


def test_a_bad_percentile_or_no_values_have_their_codes():
    from ogr_coreblock.statistics import percentiles

    result = percentiles([VALUES, VALUES, VALUES, [NAN] * 8], None, [[50.0, -1.0], [101.0, 50.0], [NAN, 1.0], [50.0, 50.0]])
    assert list(result.code) == [Code.PERCENTILE_INVALID] * 3 + [Code.NOT_ENOUGH_VALUES]
    assert np.isnan(result.value).all()


# ------------------------------------------------------------ T10: the best fit (RF-19)


def test_each_candidate_has_the_mean_deviation_and_limits_of_the_sample_and_its_statistic():
    """Hoek (2007), ch. 8: the fit «with the same mean, standard deviation, minimum and maximum»; D of
    each candidate is that of ks_statistic; the best is the smallest."""

    from ogr_coreblock.statistics import best_fit, ks_statistic

    rng = np.random.default_rng(10)
    sample = rng.gamma(4.0, 0.5, 400)
    result = best_fit(sample)
    mean, std = sample.mean(), sample.std(ddof=1)
    expected = [mean, std, mean - sample.min(), sample.max() - mean]
    assert np.allclose(result.params[0], expected, rtol=1e-14)
    for j, kind in enumerate(range(NORMAL, GAMMA + 1)):
        d = ks_statistic(kind, expected, sample).statistic[0]
        assert np.isnan(d) == np.isnan(result.statistic[0, j]), kind
        if not np.isnan(d):
            assert abs(result.statistic[0, j] - d) <= 1e-15, kind
    assert result.kind[0] == NORMAL + int(np.nanargmin(result.statistic[0]))
    assert result.valid[0]


def test_a_candidate_that_cannot_be_defined_or_is_only_positive_with_negative_values_has_no_statistic():
    """Four zeros and a ten: mean 2, below (2a + b)/3, no triangular; its variance does not fit a beta.
    With a negative value, no exponential, lognormal or gamma."""

    from ogr_coreblock.statistics import best_fit

    skewed = best_fit([0.0, 0.0, 0.0, 0.0, 10.0])
    assert np.isnan(skewed.statistic[0, [TRIANGULAR - 2, BETA - 2]]).all()
    assert np.isfinite(skewed.statistic[0, [NORMAL - 2, UNIFORM - 2, EXPONENTIAL - 2]]).all()
    negative = best_fit([-1.0, 0.5, 1.0, 2.0, 2.5, 3.0])
    assert np.isnan(negative.statistic[0, [EXPONENTIAL - 2, LOGNORMAL - 2, GAMMA - 2]]).all()
    assert np.isfinite(negative.statistic[0, NORMAL - 2])


def test_equal_values_are_a_fixed_value_and_no_values_are_not_enough():
    from ogr_coreblock.statistics import best_fit

    result = best_fit([[2.0, 2.0, 2.0, INF], [NAN, INF, NAN, INF], [3.0, NAN, NAN, NAN]])
    assert result.kind[0] == NONE and np.array_equal(result.params[0], [2.0, 0.0, 0.0, 0.0])
    assert np.isnan(result.statistic[0]).all() and result.valid[0]
    assert result.code[1] == Code.NOT_ENOUGH_VALUES and np.isnan(result.params[1]).all()
    assert result.kind[2] == NONE and result.params[2, 0] == 3.0


def test_a_fit_with_no_candidate_defined_is_a_code_never_an_exception():
    """Spec 010, change of 2026-12-13 (the warning of OGR InfraBlock): values whose range overflows have an
    infinite deviation, so no candidate can be defined: ``FIT_UNDEFINED`` with NaN, without a warning, and the set
    beside it keeps its fit. [0, 1e308] does not overflow and still has its fit."""

    import warnings

    from ogr_coreblock.statistics import best_fit

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = best_fit([[-1.5e308, 1.5e308, 0.0], [1e308, -1e308, NAN], [1.0, 2.0, 3.0]])
        wide = best_fit([0.0, 1e308])
    assert list(result.code[:2]) == [Code.FIT_UNDEFINED] * 2 and result.code[2] == Code.OK
    assert not result.valid[:2].any() and (result.kind[:2] == 0).all()
    assert np.isnan(result.params[:2]).all() and np.isnan(result.statistic[:2]).all()
    assert result.kind[2] != NONE and np.isfinite(result.statistic[2]).any()
    assert wide.valid[0] and np.isfinite(wide.statistic[0]).any()
