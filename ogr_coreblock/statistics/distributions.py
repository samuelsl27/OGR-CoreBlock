# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The statistical distributions of the random variables (spec 010, RF-1–RF-7, RF-21).

A distribution is a kind (:class:`Distribution`) and four parameters, ``params`` (4,) in the order of
``DISTRIBUTION_SLOTS``: the mean, the standard deviation, and the relative minimum and maximum, the
distances from the mean to the limits (RF-1, RF-2). Each is reduced to its untruncated distribution
(the "parent", from SciPy) and the interval [minimum, maximum] it is truncated to (plan 010).
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import IntEnum
from types import MappingProxyType
from typing import NamedTuple

import numpy as np
from scipy import stats

from .. import _batch
from ..orientation.codes import Code
from .results import DensityResult, DistributionCheckResult, KsResult, ParametersResult, QuantileResult


class Distribution(IntEnum):
    """The kinds of distribution (RF-1). No value 0, as :class:`~ogr_coreblock.strength.StrengthModel`."""

    #: a fixed value, the mean
    NONE = 1
    NORMAL = 2
    UNIFORM = 3
    TRIANGULAR = 4
    BETA = 5
    EXPONENTIAL = 6
    LOGNORMAL = 7
    GAMMA = 8


class DistributionInfo(NamedTuple):
    """A kind of distribution: its key (the interface translates it), whether it uses the standard
    deviation and whether it lives only on positive values (RF-1)."""

    key: str
    uses_std: bool
    positive: bool


#: The kinds of distribution, in their order (RF-1); read-only.
DISTRIBUTIONS: Mapping[Distribution, DistributionInfo] = MappingProxyType({
    Distribution.NONE: DistributionInfo("none", False, False),
    Distribution.NORMAL: DistributionInfo("normal", True, False),
    Distribution.UNIFORM: DistributionInfo("uniform", False, False),
    Distribution.TRIANGULAR: DistributionInfo("triangular", False, False),
    Distribution.BETA: DistributionInfo("beta", True, False),
    Distribution.EXPONENTIAL: DistributionInfo("exponential", False, True),
    Distribution.LOGNORMAL: DistributionInfo("lognormal", True, True),
    Distribution.GAMMA: DistributionInfo("gamma", True, True),
})

#: The four parameters of a distribution, in their order (RF-1).
DISTRIBUTION_SLOTS = ("mean", "std", "relative_minimum", "relative_maximum")

#: The kinds that use the standard deviation, and those that live only on positive values (RF-1)
_USES_STD = [int(kind) for kind, info in DISTRIBUTIONS.items() if info.uses_std]
_POSITIVE = [int(kind) for kind, info in DISTRIBUTIONS.items() if info.positive]
#: How far (relative to the width) the mode of a triangular may fall outside its limits by rounding
_MODE_TOL = 1e-9


class _Cases:
    """N distributions read and checked (RF-1–RF-6): the kind, the four parameters, the limits, which
    are a fixed value, the parameters of their parents, and the probability of the parent below and
    above each limit. ``codes`` says which are valid; the invalid ones are computed as fixed values of
    NaN, so nothing below needs a mask."""

    def __init__(self, kind, params):
        (kind, params), n = _batch.to_batch((kind, ()), (params, (4,)))
        self.n = n
        self.codes = codes = _batch.Codes(n)
        known = np.isfinite(kind) & (kind == np.round(kind)) & (kind >= 1) & (kind <= len(Distribution))
        codes.flag(~known, Code.DISTRIBUTION_UNKNOWN)
        self.kind = k = np.where(known, kind, Distribution.NONE).astype(np.int64)
        mean, std, rel_min, rel_max = (np.array(params[:, i], dtype=float) for i in range(4))
        none = k == Distribution.NONE
        uses_std = np.isin(k, _USES_STD)
        finite = np.isfinite(mean) & (~uses_std | np.isfinite(std)) & (none | (np.isfinite(rel_min) & np.isfinite(rel_max)))
        codes.flag(~finite, Code.DISTRIBUTION_PARAMETER_NOT_FINITE)
        codes.flag(~none & ((rel_min < 0.0) | (rel_max < 0.0)), Code.RELATIVE_LIMIT_NEGATIVE)
        # spec 010, RF-2: «Ninguna», or any kind with both relative limits 0, is its mean
        self.fixed = fixed = none | ((rel_min == 0.0) & (rel_max == 0.0))
        lower = np.where(fixed, mean, mean - rel_min)
        upper = np.where(fixed, mean, mean + rel_max)
        random = ~fixed
        codes.flag(random & uses_std & ~(std > 0.0), Code.STANDARD_DEVIATION_INVALID)
        codes.flag(random & np.isin(k, _POSITIVE) & ~(mean > 0.0), Code.MEAN_NOT_POSITIVE)
        width = upper - lower
        with np.errstate(all="ignore"):
            # RF-3: the mean of a triangular is (a + b + c) / 3
            mode = 3.0 * mean - lower - upper
            tol = _MODE_TOL * width
            triangular = random & (k == Distribution.TRIANGULAR)
            codes.flag(triangular & ~((mode >= lower - tol) & (mode <= upper + tol)), Code.TRIANGULAR_MODE_OUTSIDE)
            # RF-3: the beta on [a, b] from its mean and deviation (Law and Kelton 1991)
            m = (mean - lower) / width
            v = (std / width) ** 2
            beta = random & (k == Distribution.BETA)
            codes.flag(beta & ~((m > 0.0) & (m < 1.0) & (v < m * (1.0 - m))), Code.BETA_MOMENTS_INVALID)
        self.random = random & codes.valid
        self.mean, self.std, self.lower, self.upper = mean, std, lower, upper
        self.mode = np.clip(mode, lower, upper)
        with np.errstate(all="ignore"):
            t = m * (1.0 - m) / v - 1.0
            self.alpha1, self.alpha2 = m * t, (1.0 - m) * t
        # the probability of the parent below and above each limit, and between them
        self.cdf_lower = self.parent("cdf", lower)
        self.sf_lower = self.parent("sf", lower)
        cdf_upper = self.parent("cdf", upper)
        sf_upper = self.parent("sf", upper)
        # spec 010, plan: in the upper tail the survival function keeps the mass that F(b) − F(a) loses
        self.upper_tail = self.cdf_lower > 0.5
        mass = np.where(self.upper_tail, self.sf_lower - sf_upper, cdf_upper - self.cdf_lower)
        codes.flag(self.random & ~(mass > 0.0), Code.TRUNCATION_EMPTY)
        self.random &= codes.valid
        self.mass = np.where(fixed, 1.0, mass)

    def parent(self, method: str, x, cases=None) -> np.ndarray:
        """``method`` (cdf, sf, pdf, ppf, isf) of the untruncated distribution of each case at ``x``
        ((N,) or (N, K), one row per case), only in the rows ``cases`` (all by default); NaN in the
        others and in the fixed and invalid cases."""

        x = np.asarray(x, dtype=float)
        out = np.full(x.shape, np.nan)
        column = (slice(None),) + (np.newaxis,) * (x.ndim - 1)
        for kind in Distribution:
            rows = self.random & (self.kind == kind) if cases is None else cases & (self.kind == kind)
            rows &= ~self.fixed & self.codes.valid
            if not rows.any():
                continue
            family, args = self._family(kind, rows, column)
            with np.errstate(all="ignore"):
                out[rows] = getattr(family, method)(x[rows], *args)
        return out

    def _family(self, kind: Distribution, rows: np.ndarray, column):
        """The SciPy distribution of the cases ``rows`` of ``kind`` and its parameters as columns (not
        frozen: freezing costs more than the call on a few values)."""

        def p(values):
            return values[rows][column]

        mean, std, lower, width = p(self.mean), p(self.std), p(self.lower), p(self.upper - self.lower)
        if kind == Distribution.NORMAL:
            return stats.norm, (mean, std)
        if kind == Distribution.UNIFORM:
            return stats.uniform, (lower, width)
        if kind == Distribution.TRIANGULAR:
            return stats.triang, ((p(self.mode) - lower) / width, lower, width)
        if kind == Distribution.BETA:
            return stats.beta, (p(self.alpha1), p(self.alpha2), lower, width)
        if kind == Distribution.EXPONENTIAL:
            # RF-3: from 0, its mean as its scale
            return stats.expon, (0.0, mean)
        if kind == Distribution.LOGNORMAL:
            # RF-4: from the mean and deviation of the variable itself
            sigma = np.sqrt(np.log1p((std / mean) ** 2))
            return stats.lognorm, (sigma, 0.0, mean * np.exp(-0.5 * sigma ** 2))
        # GAMMA, RF-3: shape (μ/s)², scale s²/μ
        return stats.gamma, ((mean / std) ** 2, 0.0, std ** 2 / mean)

    def limits(self) -> DistributionCheckResult:
        codes = self.codes
        return DistributionCheckResult(codes.nan(self.lower), codes.nan(self.upper), codes.nan(self.mass),
                                       codes.valid, codes.code)


def check_distribution(kind, params) -> DistributionCheckResult:
    """The limits of N distributions and whether they define one (spec 010, RF-2, RF-6, RF-7).

    ``kind`` (N,), a :class:`Distribution`; ``params`` (N, 4), mean, standard deviation, relative
    minimum and relative maximum, in the units of the datum. The minimum is the mean minus the relative
    minimum and the maximum the mean plus the relative maximum (RF-2); ``mass`` is the probability of
    the untruncated distribution between them. «Ninguna», or any kind with both relative limits 0, is
    the mean (mass 1). The parameters a kind does not use are ignored (RF-1). Parents (RF-3, RF-4):
    normal N(μ, s); uniform on [a, b]; triangular on [a, b] with mode 3μ − a − b; beta on [a, b] with
    α₁ = m(m(1 − m)/v − 1), α₂ = (1 − m)(m(1 − m)/v − 1), m = (μ − a)/(b − a), v = s²/(b − a)² (Law and
    Kelton 1991); exponential from 0 with mean μ; lognormal with σ_ln² = ln(1 + (s/μ)²) and
    μ_ln = ln μ − σ_ln²/2; gamma with shape (μ/s)² and scale s²/μ.

    Codes in this order (RF-6): ``DISTRIBUTION_UNKNOWN``, ``DISTRIBUTION_PARAMETER_NOT_FINITE``,
    ``RELATIVE_LIMIT_NEGATIVE``, ``STANDARD_DEVIATION_INVALID``, ``MEAN_NOT_POSITIVE``,
    ``TRIANGULAR_MODE_OUTSIDE``, ``BETA_MOMENTS_INVALID``, ``TRUNCATION_EMPTY``.

    Units: the mean, the deviation, the relative limits, ``minimum`` and ``maximum`` in the internal unit of
    the datum (kPa, kN, m, degrees, or without unit); ``mass`` without unit."""

    return _Cases(kind, params).limits()


def three_sigma(kind, params) -> ParametersResult:
    """The parameters with both relative limits three standard deviations (spec 010, RF-5).

    The exponential, whose deviation is its mean, takes three means; uniform, triangular and «Ninguna»
    have no deviation and do not change. The result is checked as :func:`check_distribution` does,
    with its codes.

    Units: the parameters in the internal unit of the datum (kPa, kN, m, degrees, or without unit)."""

    (kind, params), n = _batch.to_batch((kind, ()), (params, (4,)))
    out = np.array(params, dtype=float)
    k = np.where(np.isfinite(kind), kind, 0.0)
    spread = np.where(np.isin(k, _USES_STD), out[:, 1], np.where(k == Distribution.EXPONENTIAL, out[:, 0], np.nan))
    sigma = np.isfinite(spread)
    with np.errstate(invalid="ignore"):
        out[sigma, 2] = out[sigma, 3] = 3.0 * spread[sigma]
    # a deviation that is not positive gives limits that are: say why with the deviation's own code
    bad_std = np.isin(k, _USES_STD) & ~(out[:, 1] > 0.0)
    cases = _Cases(kind, np.where(bad_std[:, None], [[1.0, -1.0, 1.0, 1.0]], out))
    codes = cases.codes
    return ParametersResult(codes.nan(out), codes.valid, codes.code)


def _with_points(kind, params, points):
    """``kind``, ``params`` and K points (or probabilities, or values) per case as batches of a common
    N; a list (K,) alone serves every case."""

    points = np.asarray(points, dtype=float)
    k = points.shape[-1] if points.ndim else 1
    (kind, params, points), n = _batch.to_batch((kind, ()), (params, (4,)), (np.atleast_1d(points), (k,)))
    return _Cases(kind, params), np.array(points, dtype=float)


def distribution_density(kind, params, x) -> DensityResult:
    """The density and the distribution function of N truncated distributions at K points (spec 010,
    RF-7), for the editor of spec 016c.

    ``kind`` (N,) and ``params`` (N, 4) as in :func:`check_distribution`; ``x`` (K,) or (N, K), in the
    units of the datum. Truncated to [a, b] (RF-2): f(x)/m inside and 0 outside, and
    F_t(x) = (F(x) − F(a))/m, or (S(a) − S(x))/m when F(a) > 1/2 (the survival function keeps the
    precision in the upper tail), with m the mass of :func:`check_distribution`. A fixed value has the
    step 0/1 at its mean and no density (NaN). A point that is NaN gives NaN. The codes of
    :func:`check_distribution`.

    Units: the parameters and ``x`` in the internal unit of the datum (kPa, kN, m, degrees, or without unit);
    ``pdf`` in its inverse; ``cdf`` without unit."""

    cases, x = _with_points(kind, params, x)
    return DensityResult(*_density(cases, x), cases.codes.valid, cases.codes.code)


def _density(cases: _Cases, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(pdf, cdf) of ``cases`` at ``x`` (N, K); NaN rows for the invalid cases."""

    column = (slice(None), np.newaxis)
    lower, upper, mass = cases.lower[column], cases.upper[column], cases.mass[column]
    with np.errstate(all="ignore"):
        inside = (x >= lower) & (x <= upper)
        pdf = np.where(inside, cases.parent("pdf", x) / mass, 0.0)
    pdf = np.where(cases.fixed[column], np.nan, pdf)
    pdf[np.isnan(x)] = np.nan
    pdf[~cases.codes.valid] = np.nan
    return pdf, _cdf(cases, x)


def _cdf(cases: _Cases, x: np.ndarray) -> np.ndarray:
    """The truncated distribution function of ``cases`` at ``x`` (N, K); NaN rows for the invalid
    cases. Each row computes only the function of the parent it needs: the survival one in the upper
    tail, the distribution one elsewhere (some, as the survival function of the beta, are slow)."""

    column = (slice(None), np.newaxis)
    lower, upper, mass = cases.lower[column], cases.upper[column], cases.mass[column]
    tail = cases.upper_tail
    with np.errstate(all="ignore"):
        above = cases.sf_lower[column] - cases.parent("sf", x, cases.random & tail)
        below = cases.parent("cdf", x, cases.random & ~tail) - cases.cdf_lower[column]
        cdf = np.clip(np.where(tail[column], above, below) / mass, 0.0, 1.0)
    cdf = np.where(x < lower, 0.0, np.where(x >= upper, 1.0, cdf))
    cdf = np.where(cases.fixed[column], (x >= cases.mean[column]).astype(float), cdf)
    cdf[np.isnan(x)] = np.nan
    cdf[~cases.codes.valid] = np.nan
    return cdf


def distribution_quantile(kind, params, u) -> QuantileResult:
    """The values of N truncated distributions at K probabilities (spec 010, RF-2, RF-10): the inverse
    of the distribution function of :func:`distribution_density`, the engine of the sampling.

    x = F⁻¹(F(a) + u·m), or S⁻¹(S(a) − u·m) in the upper tail, kept inside [a, b]; u = 0 gives a and
    u = 1 gives b. A fixed value gives its mean. ``u`` (K,) or (N, K) in [0, 1]; one that is NaN or
    outside is ``PROBABILITY_INVALID`` for its case, after the codes of :func:`check_distribution`.

    Units: the parameters and the values in the internal unit of the datum (kPa, kN, m, degrees, or without
    unit); ``u`` without unit."""

    cases, u = _with_points(kind, params, u)
    bad = ~np.all((u >= 0.0) & (u <= 1.0), axis=1)
    cases.codes.flag(bad, Code.PROBABILITY_INVALID)
    return QuantileResult(_quantile(cases, u), cases.codes.valid, cases.codes.code)


def _quantile(cases: _Cases, u: np.ndarray) -> np.ndarray:
    """The values of ``cases`` at the probabilities ``u`` (N, K); NaN rows for the invalid cases."""

    column = (slice(None), np.newaxis)
    lower, upper, mass = cases.lower[column], cases.upper[column], cases.mass[column]
    tail = cases.upper_tail[column]
    with np.errstate(all="ignore"):
        from_below = cases.parent("ppf", cases.cdf_lower[column] + u * mass, cases.random & ~cases.upper_tail)
        from_above = cases.parent("isf", cases.sf_lower[column] - u * mass, cases.random & cases.upper_tail)
    value = np.clip(np.where(tail, from_above, from_below), lower, upper)
    value = np.where(u <= 0.0, lower, np.where(u >= 1.0, upper, value))
    value = np.where(cases.fixed[column], cases.mean[column], value)
    value[~cases.codes.valid] = np.nan
    return value


def ks_statistic(kind, params, values) -> KsResult:
    """The Kolmogorov-Smirnov statistic of K values against each of N distributions (spec 010, RF-21).

    D = max over the n sorted values of max(F_t(xᵢ) − (i − 1)/n, i/n − F_t(xᵢ)), with F_t the
    distribution function of :func:`distribution_density` (Massey 1951; Law and Kelton 1991). Values
    that are NaN do not count (``count`` says how many did); none left is ``NOT_ENOUGH_VALUES``, after
    the codes of :func:`check_distribution`. ``values`` (K,) or (N, K), in the units of the datum.

    Units: the parameters and ``values`` in the internal unit of the datum (kPa, kN, m, degrees, or without
    unit); the statistic and the count without unit."""

    cases, values = _with_points(kind, params, values)
    count = np.sum(~np.isnan(values), axis=1)
    cases.codes.flag(count == 0, Code.NOT_ENOUGH_VALUES)
    statistic = _ks(cases, np.sort(values, axis=1), count)
    return KsResult(cases.codes.nan(statistic), np.where(cases.codes.valid, count, 0), cases.codes.valid,
                    cases.codes.code)


def _ks(cases: _Cases, ordered: np.ndarray, count: np.ndarray) -> np.ndarray:
    """D of each row of ``ordered`` (NaN last) with ``count`` values against ``cases``."""

    cdf = _cdf(cases, ordered)
    n = np.maximum(count, 1)[:, np.newaxis].astype(float)
    i = np.arange(1, ordered.shape[1] + 1, dtype=float)[np.newaxis, :]
    gap = np.maximum(cdf - (i - 1.0) / n, i / n - cdf)
    gap = np.where(i <= count[:, np.newaxis], gap, -np.inf)
    return np.max(gap, axis=1, initial=-np.inf)
