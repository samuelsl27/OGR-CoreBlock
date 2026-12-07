# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010: the distributions of ``ogr_coreblock.statistics`` and the results of the spec (RF-1–RF-7,
RF-21, RF-22)."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code

# ------------------------------------------------------------ T1: the table and the results (RF-1, RF-22)

#: RF-1: key, uses the standard deviation, only positive; in the order of the spec
SPEC_DISTRIBUTIONS = (
    ("none", False, False),
    ("normal", True, False),
    ("uniform", False, False),
    ("triangular", False, False),
    ("beta", True, False),
    ("exponential", False, True),
    ("lognormal", True, True),
    ("gamma", True, True),
)


def test_the_distributions_are_the_eight_of_the_spec_in_its_order():
    from ogr_coreblock.statistics import DISTRIBUTION_SLOTS, DISTRIBUTIONS, Distribution, DistributionInfo

    assert [kind.name for kind in Distribution] == [
        "NONE", "NORMAL", "UNIFORM", "TRIANGULAR", "BETA", "EXPONENTIAL", "LOGNORMAL", "GAMMA"]
    assert [int(kind) for kind in Distribution] == list(range(1, 9)), "no value 0, as StrengthModel"
    assert tuple(DISTRIBUTIONS) == tuple(Distribution)
    for kind, (key, uses_std, positive) in zip(Distribution, SPEC_DISTRIBUTIONS):
        info = DISTRIBUTIONS[kind]
        assert isinstance(info, DistributionInfo)
        assert (info.key, info.uses_std, info.positive) == (key, uses_std, positive), kind
    assert DISTRIBUTION_SLOTS == ("mean", "std", "relative_minimum", "relative_maximum")


def test_the_table_cannot_be_changed():
    from ogr_coreblock.statistics import DISTRIBUTIONS, Distribution

    try:
        DISTRIBUTIONS[Distribution.NORMAL] = None
    except TypeError:
        pass
    else:
        raise AssertionError("the table of distributions can be changed")


def test_the_results_have_the_fields_of_the_plan():
    from ogr_coreblock import statistics as s

    tail = ("valid", "code")
    assert s.DistributionCheckResult._fields == ("minimum", "maximum", "mass", *tail)
    assert s.ParametersResult._fields == ("params", *tail)
    assert s.DensityResult._fields == ("pdf", "cdf", *tail)
    assert s.QuantileResult._fields == ("value", *tail)
    assert s.KsResult._fields == ("statistic", "count", *tail)
    assert s.DispersionResult._fields == ("value", *tail)
    assert s.FisherSampleResult._fields == ("dip", "dip_direction", "angle", *tail)
    assert s.SampleResult._fields == ("names", "values", "seed", "method", *tail)
    counts = ("count", "valid_count", "finite_count", "infinite_count", "invalid_count", "mean", "std",
              "minimum", "maximum")
    assert s.ValueStatisticsResult._fields == (*counts, *tail)
    assert s.FsStatisticsResult._fields == (
        *counts, "failed_count", "probability_of_failure", "probability_of_sliding", "infinite_fraction",
        "invalid_fraction", "reliability_normal", "reliability_lognormal", *tail)
    assert s.ReliabilityResult._fields == ("normal", "lognormal", *tail)
    assert s.HistogramResult._fields == ("edges", "counts", "relative", "cumulative", *tail)
    assert s.PercentileResult._fields == ("value", *tail)
    assert s.BestFitResult._fields == ("kind", "params", "statistic", *tail)


# ------------------------------------------------------------ T2: limits, checks and 3σ (RF-2–RF-6)

NONE, NORMAL, UNIFORM, TRIANGULAR, BETA, EXPONENTIAL, LOGNORMAL, GAMMA = range(1, 9)
NAN = float("nan")


def test_the_limits_are_the_mean_minus_and_plus_the_relative_ones():
    """RF-2: minimum = mean − relative minimum, maximum = mean + relative maximum (Hoek 2007: φ 35 ± 5 in
    [15, 70] is relative 20 and 35)."""

    from ogr_coreblock.statistics import check_distribution

    result = check_distribution([NORMAL, UNIFORM, GAMMA], [[35.0, 5.0, 20.0, 35.0], [10.0, NAN, 4.0, 2.0],
                                                           [10.0, 3.0, 10.0, 15.0]])
    assert result.valid.all(), result.code
    assert np.allclose(result.minimum, [15.0, 6.0, 0.0])
    assert np.allclose(result.maximum, [70.0, 12.0, 25.0])


def test_a_fixed_value_is_none_or_both_relative_limits_zero():
    """RF-2: «Ninguna» uses only its mean; any kind with both relative limits 0 is the mean, whatever its
    other parameters."""

    from ogr_coreblock.statistics import check_distribution

    result = check_distribution([NONE, NORMAL, BETA, LOGNORMAL], [[7.0, NAN, NAN, NAN], [3.0, -1.0, 0.0, 0.0],
                                                                  [2.0, 5.0, 0.0, 0.0], [-4.0, 1.0, 0.0, 0.0]])
    assert result.valid.all(), result.code
    assert np.array_equal(result.minimum, [7.0, 3.0, 2.0, -4.0])
    assert np.array_equal(result.maximum, result.minimum)
    assert np.array_equal(result.mass, [1.0, 1.0, 1.0, 1.0])


def test_the_mass_is_the_probability_of_the_parent_between_the_limits():
    """RF-7: a normal 0 ± 1 truncated to [−1, 2]: Φ(2) − Φ(−1); one-sided at the mean: 1/2; uniform,
    triangular and beta live on their limits: 1; a lognormal with a negative minimum starts at 0."""

    from scipy import stats

    from ogr_coreblock.statistics import check_distribution

    result = check_distribution([NORMAL, NORMAL, UNIFORM, TRIANGULAR, BETA, LOGNORMAL],
                                [[0.0, 1.0, 1.0, 2.0], [0.0, 1.0, 0.0, 50.0], [1.0, NAN, 1.0, 1.0],
                                 [1.0, NAN, 1.0, 2.0], [0.5, 0.2, 0.5, 0.5], [1.0, 0.5, 3.0, 1e9]])
    assert result.valid.all(), result.code
    assert abs(result.mass[0] - (stats.norm.cdf(2.0) - stats.norm.cdf(-1.0))) <= 1e-15
    assert abs(result.mass[1] - 0.5) <= 1e-15
    assert np.array_equal(result.mass[2:5], [1.0, 1.0, 1.0])
    assert abs(result.mass[5] - 1.0) <= 1e-12


def test_each_reason_of_rf_6_has_its_code():
    from ogr_coreblock.statistics import check_distribution

    cases = [
        (9.0, [1.0, 1.0, 1.0, 1.0], Code.DISTRIBUTION_UNKNOWN),
        (2.5, [1.0, 1.0, 1.0, 1.0], Code.DISTRIBUTION_UNKNOWN),
        (NAN, [1.0, 1.0, 1.0, 1.0], Code.DISTRIBUTION_UNKNOWN),
        (NORMAL, [NAN, 1.0, 1.0, 1.0], Code.DISTRIBUTION_PARAMETER_NOT_FINITE),
        (NORMAL, [1.0, np.inf, 1.0, 1.0], Code.DISTRIBUTION_PARAMETER_NOT_FINITE),
        (UNIFORM, [1.0, NAN, NAN, 1.0], Code.DISTRIBUTION_PARAMETER_NOT_FINITE),
        (NONE, [NAN, 1.0, 1.0, 1.0], Code.DISTRIBUTION_PARAMETER_NOT_FINITE),
        (NORMAL, [1.0, 1.0, -1.0, 1.0], Code.RELATIVE_LIMIT_NEGATIVE),
        (UNIFORM, [1.0, NAN, 1.0, -0.5], Code.RELATIVE_LIMIT_NEGATIVE),
        (NORMAL, [1.0, 0.0, 1.0, 1.0], Code.STANDARD_DEVIATION_INVALID),
        (GAMMA, [1.0, -2.0, 1.0, 1.0], Code.STANDARD_DEVIATION_INVALID),
        (BETA, [1.0, 0.0, 1.0, 1.0], Code.STANDARD_DEVIATION_INVALID),
        (LOGNORMAL, [0.0, 1.0, 1.0, 1.0], Code.MEAN_NOT_POSITIVE),
        (GAMMA, [-1.0, 1.0, 1.0, 1.0], Code.MEAN_NOT_POSITIVE),
        (EXPONENTIAL, [-1.0, NAN, 1.0, 1.0], Code.MEAN_NOT_POSITIVE),
        (TRIANGULAR, [1.0, NAN, 0.1, 2.0], Code.TRIANGULAR_MODE_OUTSIDE),
        (TRIANGULAR, [1.0, NAN, 2.0, 0.1], Code.TRIANGULAR_MODE_OUTSIDE),
        (BETA, [1.0, 1.0, 1.0, 1.0], Code.BETA_MOMENTS_INVALID),
        (BETA, [1.0, 0.1, 0.0, 1.0], Code.BETA_MOMENTS_INVALID),
        (NORMAL, [0.0, 1e-300, 0.0, 1e-310], Code.OK),
        (NORMAL, [0.0, 1.0, 0.0, 1e-320], Code.TRUNCATION_EMPTY),
    ]
    good = (NORMAL, [35.0, 5.0, 20.0, 35.0])
    kinds = [good[0]] + [kind for kind, _, _ in cases] + [good[0]]
    params = [good[1]] + [p for _, p, _ in cases] + [good[1]]
    result = check_distribution(kinds, params)
    assert result.code[0] == Code.OK and result.code[-1] == Code.OK
    for (kind, p, code), got, valid, low in zip(cases, result.code[1:-1], result.valid[1:-1], result.minimum[1:-1]):
        assert got == code, (kind, p, Code(got), code)
        assert valid == (code == Code.OK)
        assert np.isnan(low) != valid


def test_the_triangular_and_the_beta_accept_their_extreme_means():
    """RF-3: the triangular with its mode on a limit (mean (2a + b)/3, a left triangle); the beta with a
    variance just below (μ − a)(b − μ)."""

    from ogr_coreblock.statistics import check_distribution

    result = check_distribution([TRIANGULAR, TRIANGULAR, BETA], [[1.0, NAN, 1.0, 2.0], [2.0, NAN, 2.0, 1.0],
                                                                 [1.0, 0.999, 1.0, 1.0]])
    assert result.valid.all(), result.code


def test_three_sigma_sets_the_relative_limits_to_three_deviations():
    """RF-5: three deviations (three means in the exponential, whose deviation is its mean); the kinds
    without a deviation do not change; the result is checked as any distribution."""

    from ogr_coreblock.statistics import three_sigma

    params = [[35.0, 5.0, 1.0, 2.0], [10.0, 2.0, 0.0, 0.0], [2.0, NAN, 1.0, 1.0], [5.0, NAN, 1.0, 1.0],
              [1.0, NAN, 0.5, 0.5], [7.0, NAN, NAN, NAN], [10.0, 0.0, 1.0, 1.0]]
    result = three_sigma([NORMAL, LOGNORMAL, EXPONENTIAL, UNIFORM, TRIANGULAR, NONE, GAMMA], params)
    expected = [[35.0, 5.0, 15.0, 15.0], [10.0, 2.0, 6.0, 6.0], [2.0, NAN, 6.0, 6.0], [5.0, NAN, 1.0, 1.0],
                [1.0, NAN, 0.5, 0.5], [7.0, NAN, NAN, NAN]]
    assert np.array_equal(result.params[:6], expected, equal_nan=True)
    assert result.valid[:6].all()
    assert result.code[6] == Code.STANDARD_DEVIATION_INVALID and np.isnan(result.params[6]).all()


# ------------------------------------------------------------ T3: density, distribution function, inverse (RF-7)

#: one valid distribution of each random kind, on limits that truncate the unbounded ones
SOME = [
    (NORMAL, [35.0, 5.0, 20.0, 5.0]),
    (UNIFORM, [10.0, NAN, 4.0, 2.0]),
    (TRIANGULAR, [2.0, NAN, 1.5, 2.0]),
    (BETA, [0.3, 0.15, 0.3, 0.7]),
    (EXPONENTIAL, [0.08, NAN, 0.08, 0.08]),
    (LOGNORMAL, [10.0, 5.0, 8.0, 20.0]),
    (GAMMA, [1.0, 2.0, 1.0, 50.0]),
]


def test_the_density_integrates_one_between_the_limits_and_is_zero_outside():
    from ogr_coreblock.statistics import check_distribution, distribution_density

    for kind, params in SOME[:-1]:  # the gamma of SOME has an infinite density at 0
        limits = check_distribution(kind, params)
        low, high = limits.minimum[0], limits.maximum[0]
        x = np.linspace(low, high, 200001)
        result = distribution_density(kind, params, x)
        assert result.valid[0], (kind, result.code)
        pdf, cdf = result.pdf[0], result.cdf[0]
        area = np.sum((pdf[1:] + pdf[:-1]) / 2.0 * np.diff(x))
        assert abs(area - 1.0) <= 1e-3, (kind, area)
        assert cdf[0] == 0.0 and cdf[-1] == 1.0, kind
        assert np.all(np.diff(cdf) >= 0.0), kind
        outside = distribution_density(kind, params, [low - 1.0, limits.maximum[0] + 1.0])
        assert np.array_equal(outside.pdf[0], [0.0, 0.0]) and np.array_equal(outside.cdf[0], [0.0, 1.0])


def test_the_triangular_and_the_truncated_exponential_are_their_closed_forms():
    """RF-3: F(x) = (x − a)²/((b − a)(c − a)) up to the mode c and 1 − (b − x)²/((b − a)(b − c)) after;
    the exponential of mean μ on [a, b]: (e^(−a/μ) − e^(−x/μ))/(e^(−a/μ) − e^(−b/μ))."""

    from ogr_coreblock.statistics import distribution_density

    a, b, mean = 0.5, 4.0, 2.0
    c = 3.0 * mean - a - b
    x = np.linspace(a, b, 101)
    expected = np.where(x <= c, (x - a) ** 2 / ((b - a) * (c - a)), 1.0 - (b - x) ** 2 / ((b - a) * (b - c)))
    got = distribution_density(TRIANGULAR, [mean, NAN, mean - a, b - mean], x).cdf[0]
    assert np.max(np.abs(got - expected)) <= 1e-12
    mu, a, b = 0.08, 0.0, 0.16
    x = np.linspace(a, b, 101)
    expected = (np.exp(-a / mu) - np.exp(-x / mu)) / (np.exp(-a / mu) - np.exp(-b / mu))
    got = distribution_density(EXPONENTIAL, [mu, NAN, mu - a, b - mu], x)
    assert np.max(np.abs(got.cdf[0] - expected)) <= 1e-12
    density = np.exp(-x / mu) / mu / (np.exp(-a / mu) - np.exp(-b / mu))
    assert np.max(np.abs(got.pdf[0] - density) / density) <= 1e-12


def test_the_inverse_is_the_inverse_of_the_distribution_function_and_stays_inside():
    """RF-2: the value of each probability, inside [minimum, maximum], u = 0 and 1 on the limits exactly;
    the lognormal case starts above its median (its upper tail)."""

    from ogr_coreblock.statistics import check_distribution, distribution_density, distribution_quantile

    u = np.concatenate([[0.0, 1e-12, 1e-6], np.linspace(0.01, 0.99, 99), [1 - 1e-6, 1.0]])
    for kind, params in SOME + [(LOGNORMAL, [1.0, 3.0, 0.0, 50.0])]:
        limits = check_distribution(kind, params)
        value = distribution_quantile(kind, params, u)
        assert value.valid[0], (kind, value.code)
        v = value.value[0]
        assert v[0] == limits.minimum[0] and v[-1] == limits.maximum[0], kind
        assert np.all((v >= limits.minimum[0]) & (v <= limits.maximum[0])), kind
        assert np.all(np.diff(v) >= 0.0), kind
        back = distribution_density(kind, params, v[1:-1]).cdf[0]
        assert np.max(np.abs(back - u[1:-1])) <= 1e-9, (kind, np.max(np.abs(back - u[1:-1])))


def test_a_fixed_value_has_its_step_and_its_value():
    from ogr_coreblock.statistics import distribution_density, distribution_quantile

    density = distribution_density([NONE, NORMAL], [[7.0, NAN, NAN, NAN], [3.0, 1.0, 0.0, 0.0]], [2.0, 3.0, 7.0, 8.0])
    assert np.isnan(density.pdf).all() and density.valid.all()
    assert np.array_equal(density.cdf, [[0.0, 0.0, 1.0, 1.0], [0.0, 1.0, 1.0, 1.0]])
    value = distribution_quantile([NONE, NORMAL], [[7.0, NAN, NAN, NAN], [3.0, 1.0, 0.0, 0.0]], [0.0, 0.5, 1.0])
    assert np.array_equal(value.value, [[7.0] * 3, [3.0] * 3])


def test_bad_probabilities_and_bad_distributions_have_their_codes():
    from ogr_coreblock.statistics import distribution_density, distribution_quantile

    value = distribution_quantile([NORMAL, NORMAL, NORMAL, BETA], [[1.0, 1.0, 1.0, 1.0]] * 3 + [[1.0, 1.0, 1.0, 1.0]],
                                  [[0.5, 1.5], [0.5, NAN], [0.2, 0.7], [0.5, 0.5]])
    assert list(value.code) == [Code.PROBABILITY_INVALID, Code.PROBABILITY_INVALID, Code.OK, Code.BETA_MOMENTS_INVALID]
    assert np.isnan(value.value[[0, 1, 3]]).all() and np.isfinite(value.value[2]).all()
    density = distribution_density(9, [1.0, 1.0, 1.0, 1.0], [0.0, NAN])
    assert density.code[0] == Code.DISTRIBUTION_UNKNOWN and np.isnan(density.cdf).all()
    nan_point = distribution_density(NORMAL, [1.0, 1.0, 1.0, 1.0], [0.0, NAN])
    assert nan_point.valid[0] and np.isnan(nan_point.cdf[0, 1]) and np.isnan(nan_point.pdf[0, 1])


# ------------------------------------------------------------ T4: the Kolmogorov-Smirnov statistic (RF-21)


def test_the_statistic_of_a_small_sample_by_hand():
    """Massey (1951): D = max over the sorted values of F(xᵢ) − (i − 1)/n and i/n − F(xᵢ). Uniform on
    [0, 1] and the values 0.1, 0.4, 0.45, 0.9: F = x; the largest gap is 3/4 − 0.45 = 0.30."""

    from ogr_coreblock.statistics import ks_statistic

    result = ks_statistic(UNIFORM, [0.5, NAN, 0.5, 0.5], [0.9, 0.1, 0.45, 0.4])
    assert result.valid[0] and result.count[0] == 4
    assert abs(result.statistic[0] - 0.30) <= 1e-15


def test_nan_values_do_not_count_and_no_value_is_not_enough():
    from ogr_coreblock.statistics import ks_statistic

    result = ks_statistic([UNIFORM, UNIFORM, NORMAL], [[0.5, NAN, 0.5, 0.5], [0.5, NAN, 0.5, 0.5], [0.0, 0.0, 1.0, 1.0]],
                          [[0.9, NAN, 0.45, 0.4], [NAN, NAN, NAN, NAN], [0.1, 0.2, 0.3, 0.4]])
    assert result.count[0] == 3 and abs(result.statistic[0] - max(0.4, 1 / 3 - 0.0, 0.9 - 2 / 3)) <= 1e-12
    assert result.code[1] == Code.NOT_ENOUGH_VALUES and np.isnan(result.statistic[1])
    assert result.code[2] == Code.STANDARD_DEVIATION_INVALID


def test_the_statistic_is_between_zero_and_one_and_falls_with_a_good_sample():
    """A sample of 2000 from the distribution itself (by its inverse at stratified probabilities) has a
    D below 1/2000 + the rounding; values all outside the limits have D = 1."""

    from ogr_coreblock.statistics import distribution_quantile, ks_statistic

    for kind, params in SOME:
        u = (np.arange(2000) + 0.5) / 2000
        sample = distribution_quantile(kind, params, u).value[0]
        d = ks_statistic(kind, params, sample).statistic[0]
        assert 0.0 < d <= 0.5 / 2000 + 1e-9, (kind, d)
        far = ks_statistic(kind, params, np.full(10, 1e9)).statistic[0]
        assert far == 1.0, kind
