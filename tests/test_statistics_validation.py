# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010: «Validación numérica» — the samples against the theory and the published cases (RF-2–RF-4,
RF-8, RF-10, RF-13, RF-15, RF-17, RF-19). Every statistical check has a fixed seed: the suite is not
random. The reference programs are not named (rule 9)."""

from __future__ import annotations

import numpy as np

NONE, NORMAL, UNIFORM, TRIANGULAR, BETA, EXPONENTIAL, LOGNORMAL, GAMMA = range(1, 9)
NAN = float("nan")


def _draw(kind, params, n, method, seed=10116):
    from ogr_coreblock.statistics import RandomVariable, Sampling

    result = Sampling([RandomVariable("x", kind, params)], method=method, seed=seed).draw(n)
    assert result.valid.all(), result.code
    return result.column("x")


def _critical(n, alpha_1_percent=1.63):
    """Massey (1951): the critical D of the Kolmogorov-Smirnov test at 1 % for a large n, 1.63/√n."""

    return alpha_1_percent / np.sqrt(n)


# ------------------------------------------------------------ truncation and moments (RF-2–RF-4)


def test_monte_carlo_samples_of_a_truncated_normal_have_its_mean_and_deviation():
    """N = 10⁵: the mean within 3σ/√N of that of the truncated normal (Johnson, Kotz and Balakrishnan
    1994, as scipy.stats.truncnorm), the deviation ±2 %, none outside. Hoek (2007), ch. 8: φ 35 ± 5 in
    [15, 70]; and one cut hard and unevenly, 10 ± 4 in [6, 12]."""

    from scipy import stats

    from ogr_coreblock.statistics import SamplingMethod

    n = 100_000
    for mean, std, low, high in ((35.0, 5.0, 15.0, 70.0), (10.0, 4.0, 6.0, 12.0)):
        x = _draw(NORMAL, (mean, std, mean - low, high - mean), n, SamplingMethod.MONTE_CARLO)
        reference = stats.truncnorm((low - mean) / std, (high - mean) / std, mean, std)
        assert abs(x.mean() - reference.mean()) <= 3.0 * reference.std() / np.sqrt(n), (x.mean(), reference.mean())
        assert abs(x.std() / reference.std() - 1.0) <= 0.02
        assert x.min() >= low and x.max() <= high


def test_untruncated_samples_recover_the_mean_and_deviation_they_were_given():
    """RF-3, RF-4: with limits ten deviations away the parameters are those of the variable itself: the
    mean within 3σ/√N and the deviation ±2 % for the normal, the beta (Law and Kelton 1991), the
    lognormal (the mean and deviation of the variable, not of its logarithm) and the gamma; the mean for
    the uniform, the triangular (its mean, not its mode) and the exponential (from 0)."""

    from ogr_coreblock.statistics import SamplingMethod

    n = 100_000
    cases = [
        (NORMAL, (10.0, 2.0, 20.0, 20.0), 10.0, 2.0),
        (BETA, (0.3, 0.1, 0.3, 0.7), 0.3, 0.1),
        (LOGNORMAL, (10.0, 5.0, 10.0, 200.0), 10.0, 5.0),
        (GAMMA, (4.0, 2.0, 4.0, 40.0), 4.0, 2.0),
        (UNIFORM, (9.0, NAN, 3.0, 3.0), 9.0, 6.0 / np.sqrt(12.0)),
        (TRIANGULAR, (1.0, NAN, 1.0, 2.0), 1.0, np.sqrt(9.0 / 18.0)),  # a, b, c = 0, 3, 0: (a² + b² + c² − ab − ac − bc)/18
        (EXPONENTIAL, (2.0, NAN, 2.0, 60.0), 2.0, 2.0),
    ]
    for kind, params, mean, std in cases:
        x = _draw(kind, params, n, SamplingMethod.MONTE_CARLO, seed=kind)
        assert abs(x.mean() - mean) <= 3.0 * std / np.sqrt(n), (kind, x.mean(), mean)
        assert abs(x.std() / std - 1.0) <= 0.02, (kind, x.std(), std)


# ------------------------------------------------------------ Latin Hypercube (RF-10)


def test_latin_hypercube_samples_one_per_stratum_and_pass_the_test_of_their_distribution():
    """McKay et al. (1979): one sample in each interval of probability 1/N; and the Kolmogorov-Smirnov
    test against the truncated distribution does not reject at 1 % (N = 1000)."""

    from ogr_coreblock.statistics import SamplingMethod, distribution_density, ks_statistic

    n = 1000
    cases = [(NORMAL, (35.0, 5.0, 20.0, 35.0)), (UNIFORM, (9.0, NAN, 3.0, 3.0)), (TRIANGULAR, (1.0, NAN, 1.0, 2.0)),
             (BETA, (0.3, 0.1, 0.3, 0.7)), (EXPONENTIAL, (0.08, NAN, 0.08, 0.08)), (LOGNORMAL, (10.0, 5.0, 8.0, 20.0)),
             (GAMMA, (1.0, 0.5, 1.0, 3.0))]
    for kind, params in cases:
        x = _draw(kind, params, n, SamplingMethod.LATIN_HYPERCUBE)
        u = distribution_density(kind, params, x).cdf[0]
        assert sorted(np.floor(u * n).astype(int)) == list(range(n)), kind
        assert ks_statistic(kind, params, x).statistic[0] < _critical(n), kind


# ------------------------------------------------------------ Fisher (RF-8)


def test_fisher_samples_have_their_k_their_mean_and_the_distribution_of_their_angle():
    """Fisher (1953), N = 10⁴ and K = 20, Monte Carlo and Latin Hypercube: K estimated as
    (N − 1)/(N − R) within ±5 %; the mean normal within 0.5° of the given one; the angles with the mean
    pass the Kolmogorov-Smirnov test against F(θ) = (e^K − e^(K cos θ))/(e^K − e^(−K)) at 1 %."""

    from ogr_coreblock.orientation import plane_normal
    from ogr_coreblock.statistics import FisherVariable, Sampling, SamplingMethod

    n, k = 10_000, 20.0
    mean = plane_normal(30.0, 120.0).vector[0]
    for method in SamplingMethod:
        result = Sampling([FisherVariable("J", 30.0, 120.0, k)], method=method).draw(n)
        normals = plane_normal(result.column("J.dip"), result.column("J.dip_direction")).vector
        normals *= np.sign(normals @ mean)[:, np.newaxis]  # the poles to the side of the mean
        resultant = normals.sum(axis=0)
        r = np.linalg.norm(resultant)
        assert abs((n - 1) / (n - r) / k - 1.0) <= 0.05, (method, (n - 1) / (n - r))
        assert np.degrees(np.arccos(min(1.0, resultant @ mean / r))) <= 0.5, method
        cos = np.clip(normals @ mean, -1.0, 1.0)
        f = np.sort((1.0 - np.exp(-k * (1.0 - cos))) / (1.0 - np.exp(-2.0 * k)))
        i = np.arange(1, n + 1)
        d = max(np.max(f - (i - 1) / n), np.max(i / n - f))
        assert d < _critical(n), (method, d)


# ------------------------------------------------------------ correlation (RF-13)


def test_the_rank_correlation_of_cohesion_and_friction_is_the_one_asked():
    """Iman and Conover (1982): N = 1000, ρ = −0.5 (the reference programs' default) between a lognormal
    cohesion and a normal friction: Spearman's rank correlation −0.5 ± 0.05, and Pearson's too for two
    normals (their van der Waerden scores are the variables)."""

    from scipy import stats

    from ogr_coreblock.statistics import Correlation, RandomVariable, Sampling

    pairs = (((LOGNORMAL, (10.0, 4.0, 10.0, 30.0)), (NORMAL, (35.0, 5.0, 15.0, 15.0))),
             ((NORMAL, (10.0, 2.0, 8.0, 8.0)), (NORMAL, (35.0, 5.0, 20.0, 20.0))))
    for (kc, pc), (kp, pp) in pairs:
        result = Sampling([RandomVariable("c", kc, pc), RandomVariable("phi", kp, pp)],
                          correlations=[Correlation("c", "phi")]).draw(1000)
        c, phi = result.column("c"), result.column("phi")
        assert abs(stats.spearmanr(c, phi).statistic + 0.5) <= 0.05
        if kc == NORMAL:
            assert abs(np.corrcoef(c, phi)[0, 1] + 0.5) <= 0.05


# ------------------------------------------------------------ the best fit (RF-19)

#: each kind, its sample (by its parameters), and the kinds that contain it as a particular or limiting
#: case: the beta contains the uniform and the triangular with its mode on a limit and tends to the
#: normal and the gamma; the gamma contains the exponential; the gamma and the lognormal tend to the
#: normal. The triangular has its mode on its minimum (Beta(1, 2)).
FIT_CASES = [
    (NORMAL, (10.0, 1.0, 5.0, 5.0), {NORMAL, BETA, GAMMA, LOGNORMAL}),
    (UNIFORM, (0.5, NAN, 0.5, 0.5), {UNIFORM, BETA}),
    (TRIANGULAR, (1.0 / 3.0, NAN, 1.0 / 3.0, 2.0 / 3.0), {TRIANGULAR, BETA}),
    (BETA, (2.0 / 7.0, np.sqrt(10.0 / 392.0), 2.0 / 7.0, 5.0 / 7.0), {BETA}),
    (EXPONENTIAL, (1.0, NAN, 1.0, 20.0), {EXPONENTIAL, GAMMA, BETA}),
    (LOGNORMAL, (1.0, 1.0, 1.0, 30.0), {LOGNORMAL}),
    (GAMMA, (2.0, np.sqrt(2.0), 2.0, 30.0), {GAMMA, BETA}),
]
#: the triangular with its mode inside (0.3 on [0, 1]): with the mode on a limit, the mode that the
#: mean of a sample gives (3·mean − minimum − maximum) falls outside the limits about half the time
#: and that triangular cannot be defined (RF-6)
INNER_TRIANGLE = (TRIANGULAR, (1.3 / 3.0, NAN, 1.3 / 3.0, 1.0 - 1.3 / 3.0), {TRIANGULAR})


def _fits(kind, params, n=1000):
    from ogr_coreblock.statistics import SamplingMethod, best_fit

    return best_fit(np.stack([_draw(kind, params, n, SamplingMethod.MONTE_CARLO, seed=seed) for seed in range(100)]))


def test_each_kind_fitted_to_its_own_samples_is_not_rejected():
    """Spec, «Ajuste»: 100 Monte Carlo samples of N = 1000 of each kind; its own kind fitted with the
    sample's mean, deviation, minimum and maximum (Hoek 2007) is not rejected at 1 % (D < 1.63/√N,
    Massey 1951) in ≥ 95 of them."""

    for kind, params, _ in [case for case in FIT_CASES if case[0] != TRIANGULAR] + [INNER_TRIANGLE]:
        own = _fits(kind, params).statistic[:, kind - NORMAL]
        assert np.sum(own < _critical(1000)) >= 95, (kind, np.sum(own < _critical(1000)))


def test_the_best_fit_is_the_kind_or_one_that_contains_it():
    """Spec, «Ajuste»: in the same samples the best fit is the kind of the sample or one that contains
    it as a particular or limiting case in ≥ 95 of 100 (the families nest: «Decisiones»)."""

    for kind, params, family in FIT_CASES:
        fit = _fits(kind, params)
        chosen = np.isin(fit.kind, list(family))
        assert np.sum(chosen) >= 95, (kind, np.unique(fit.kind, return_counts=True))


# ------------------------------------------------------------ Hoek (2007), ch. 8: Sau Mau Ping (RF-15, RF-19)

#: Hoek (2007), Practical Rock Engineering, ch. 8, «Factor of safety and probability of failure»: the
#: overall slope of Sau Mau Ping, H = 60 m, ψf = 50°, ψp = 35°, horizontal upper face, γr = 2.6 t/m³,
#: γw = 1.0 t/m³ (forces in tonnes per metre: the factor of safety does not mind)
H, PSI_F, PSI_P, GAMMA_R, GAMMA_W = 60.0, 50.0, 35.0, 2.6, 1.0


def _cot(degrees):
    return 1.0 / np.tan(np.radians(degrees))


def _sau_mau_ping_fs(phi, c, b, fill, alpha):
    """Hoek (2007), «A slope stability problem in Hong Kong», eq. 5–11 (those of spec 007): the plane
    failure with a vertical tension crack at b behind the crest, z = H − (H cot ψf + b) tan ψp, filled
    to zw = fill · z, and a horizontal seismic coefficient α."""

    z = H - (H * _cot(PSI_F) + b) * np.tan(np.radians(PSI_P))
    zw = fill * z
    area = (H - z) / np.sin(np.radians(PSI_P))
    weight = 0.5 * GAMMA_R * H ** 2 * ((1.0 - (z / H) ** 2) * _cot(PSI_P) - _cot(PSI_F))
    u, v = 0.5 * GAMMA_W * zw * area, 0.5 * GAMMA_W * zw ** 2
    s, co = np.sin(np.radians(PSI_P)), np.cos(np.radians(PSI_P))
    resisting = c * area + (weight * (co - alpha * s) - u - v * s) * np.tan(np.radians(phi))
    return resisting / (weight * (s + alpha * co) + v * co)


def test_the_probabilistic_sau_mau_ping_slope_of_hoek():
    """Hoek (2007), ch. 8: φ normal 35 ± 5 in [15, 70]; c normal 10 ± 2 t/m² in [0, 25]; b normal
    15.3 ± 4 m in [0, H(cot ψp − cot ψf)] = [0, 35.34]; the water in the crack exponential with a mean of
    half the crack (zw/z of mean 0.5 in [0, 1]); α exponential of mean 0.08 in [0, 0.16]; Latin
    Hypercube with 5000 samples. Hoek: mean FS 1.34, deviation 0.23, probability of failure 6.4 %, best
    fit beta «with the same mean, standard deviation, minimum and maximum» (here: not rejected at 1 %).
    With the default seed."""

    from ogr_coreblock.statistics import RandomVariable, Sampling, best_fit, fs_statistics

    b_max = H * (_cot(PSI_P) - _cot(PSI_F))
    assert abs(b_max - 35.34) <= 0.005
    plan = Sampling([
        RandomVariable("phi", NORMAL, (35.0, 5.0, 20.0, 35.0)),
        RandomVariable("c", NORMAL, (10.0, 2.0, 10.0, 15.0)),
        RandomVariable("b", NORMAL, (15.3, 4.0, 15.3, b_max - 15.3)),
        RandomVariable("fill", EXPONENTIAL, (0.5, NAN, 0.5, 0.5)),
        RandomVariable("alpha", EXPONENTIAL, (0.08, NAN, 0.08, 0.08)),
    ])
    samples = plan.draw(5000)
    fs = _sau_mau_ping_fs(*(samples.column(name) for name in ("phi", "c", "b", "fill", "alpha")))
    result = fs_statistics(fs)
    assert abs(result.mean[0] - 1.34) <= 0.01, result.mean
    assert abs(result.std[0] - 0.23) <= 0.01, result.std
    assert abs(result.probability_of_failure[0] - 0.064) <= 0.01, result.probability_of_failure
    fit = best_fit(fs)
    assert fit.statistic[0, BETA - NORMAL] < _critical(5000), fit.statistic


# ------------------------------------------------------------ the reliability index (RF-17)


def test_the_lognormal_reliability_index_of_the_probabilistic_tutorial_of_slopes():
    """The probabilistic tutorial of the reference program for slopes prints «mean=1.3523 stdv=4.3512»
    and «RI=-0.5857»: the lognormal reliability index of its help (its normal one would be +0.081)."""

    from ogr_coreblock.statistics import reliability_index

    result = reliability_index(1.3523, 4.3512)
    assert abs(result.lognormal[0] - (-0.5857)) <= 5e-5, result.lognormal
    assert abs(result.normal[0] - 0.0810) <= 5e-5, result.normal
