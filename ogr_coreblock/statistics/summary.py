# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The summaries of the results of N blocks (spec 010, RF-15–RF-20).

Every function takes M sets of n results, ``values`` (n,) for one set or (M, n), and the ``valid``
flag of each (all valid if not given). A NaN value counts as invalid; an infinite one (a block that is
stable whatever the forces, spec 006) is counted apart and does not enter the mean, the deviation,
the limits, the histogram, the percentiles or the fit (spec 010, «Contexto»; guide B11). Values keep
the units of the results (FS dimensionless; kPa, kN, m).
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ..orientation.codes import Code
from .distributions import DISTRIBUTIONS, Distribution, _Cases, _ks
from .results import (
    BestFitResult,
    FsStatisticsResult,
    HistogramResult,
    PercentileResult,
    ReliabilityResult,
    ValueStatisticsResult,
)


def _sets(values, valid, *more):
    """``values`` and ``valid`` as (M, n) arrays (valid as booleans that are False where the value is
    NaN), the other items as batches of M, and M."""

    values = np.asarray(values, dtype=float)
    width = values.shape[-1] if values.ndim else 1
    values = np.atleast_1d(values)
    flags = np.ones(values.shape, dtype=bool) if valid is None else np.asarray(valid, dtype=bool)
    arrays, m = _batch.to_batch((values, (width,)), (flags.astype(float), (width,)), *more)
    values, flags = np.array(arrays[0], dtype=float), arrays[1] != 0.0
    return values, flags & ~np.isnan(values), [np.array(a) for a in arrays[2:]], m


def _statistics(values: np.ndarray, valid: np.ndarray) -> tuple[np.ndarray, ...]:
    """count, valid, finite, infinite and invalid counts, mean, deviation (n − 1), minimum, maximum."""

    m, n = values.shape
    finite = valid & np.isfinite(values)
    infinite = valid & np.isinf(values)
    k = finite.sum(axis=1)
    x = np.where(finite, values, 0.0)
    with np.errstate(all="ignore"):
        mean = np.where(k > 0, x.sum(axis=1) / k, np.nan)
        spread = np.where(finite, values - mean[:, np.newaxis], 0.0)
        std = np.where(k > 1, np.sqrt((spread ** 2).sum(axis=1) / (k - 1)), np.nan)
    minimum = np.where(k > 0, np.min(np.where(finite, values, np.inf), axis=1, initial=np.inf), np.nan)
    maximum = np.where(k > 0, np.max(np.where(finite, values, -np.inf), axis=1, initial=-np.inf), np.nan)
    return (np.full(m, n), valid.sum(axis=1), k, infinite.sum(axis=1), n - valid.sum(axis=1), mean, std,
            minimum, maximum)


def value_statistics(values, valid=None) -> ValueStatisticsResult:
    """The statistics of M sets of n results (spec 010, RF-16, RF-20): how many there are, how many are
    valid, finite and infinite among the valid ones and invalid (or NaN), and the mean, the standard
    deviation with n − 1 (Hoek 2007, ch. 8), the minimum and the maximum of the valid finite ones (NaN
    when there are none; the deviation, when fewer than two). Any array of results: factor of safety,
    required pressure, weight, depth of a wedge.

    Units: mean, deviation, minimum and maximum in the internal unit of the values (a factor of safety without
    unit, a weight in kN, a pressure in kPa); counts without unit."""

    values, valid, _, m = _sets(values, valid)
    codes = _batch.Codes(m)
    return ValueStatisticsResult(*_statistics(values, valid), codes.valid, codes.code)


def _reliability(mean: np.ndarray, std: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    with np.errstate(all="ignore"):
        deviation = np.where(std > 0.0, std, np.nan)
        normal = (mean - 1.0) / deviation
        v2 = (deviation / np.where(mean > 0.0, mean, np.nan)) ** 2
        lognormal = np.log(mean / np.sqrt(1.0 + v2)) / np.sqrt(np.log1p(v2))
    return normal, lognormal


def reliability_index(mean, std) -> ReliabilityResult:
    """The reliability index of N factors of safety of mean μ and deviation σ (spec 010, RF-17).

    With the normal hypothesis β = (μ − 1)/σ, the number of deviations between the mean and the
    critical factor of safety 1; with the lognormal one β_LN = ln(μ/√(1 + V²))/√(ln(1 + V²)), V = σ/μ
    (the reliability index of the helps of the reference programs; Hoek 2007, ch. 8). NaN where it is
    not defined: a deviation that is not positive, and for the lognormal a mean that is not positive.

    Units: mean, deviation and indices without unit (factors of safety)."""

    (mean, std), n = _batch.to_batch((mean, 0), (std, 0))
    codes = _batch.Codes(n)
    return ReliabilityResult(*_reliability(np.asarray(mean, dtype=float), np.asarray(std, dtype=float)),
                             codes.valid, codes.code)


def fs_statistics(fs, valid=None, design_fs=1.0) -> FsStatisticsResult:
    """The statistics of M sets of n factors of safety (spec 010, RF-15–RF-17, RF-20).

    Those of :func:`value_statistics`, and: the blocks that fail, valid with FS < ``design_fs`` (an
    infinite FS never fails); the probability of failure, failed over generated (n), and of sliding,
    failed over valid (the helps of the reference programs: «Probability of Failure»); the fractions
    of infinitely stable and of invalid blocks over the generated ones; and both reliability indices of
    :func:`reliability_index` with the mean and deviation of the valid finite ones. A division by no
    blocks is NaN. ``design_fs`` (M,) or one for all; one that is not a finite positive number is
    ``DESIGN_FS_INVALID`` (spec 006's code).

    Units: factors of safety, ``design_fs``, counts, probabilities, fractions and reliability indices without
    unit."""

    values, valid, (design,), m = _sets(fs, valid, (design_fs, ()))
    codes = _batch.Codes(m)
    codes.flag(~(np.isfinite(design) & (design > 0.0)), Code.DESIGN_FS_INVALID)
    count, valid_count, finite, infinite, invalid, mean, std, minimum, maximum = _statistics(values, valid)
    failed = (valid & (values < design[:, np.newaxis])).sum(axis=1)
    with np.errstate(all="ignore"):
        generated = np.where(count > 0, count, np.nan)
        failure = failed / generated
        sliding = failed / np.where(valid_count > 0, valid_count, np.nan)
        infinite_fraction, invalid_fraction = infinite / generated, invalid / generated
    normal, lognormal = _reliability(mean, std)
    reals = [codes.nan(a) for a in (mean, std, minimum, maximum, failure, sliding, infinite_fraction,
                                    invalid_fraction, normal, lognormal)]
    return FsStatisticsResult(count, valid_count, finite, infinite, invalid, *reals[:4], failed, *reals[4:],
                              codes.valid, codes.code)


#: The number of intervals of a histogram by default (the reference programs, RF-18)
DEFAULT_BINS = 30


def histogram(values, valid=None, bins: int = DEFAULT_BINS, lower=np.nan, upper=np.nan) -> HistogramResult:
    """The histogram of M sets of results (spec 010, RF-18).

    ``bins`` intervals (30 by default) between ``lower`` and ``upper`` (per set or one for all; NaN,
    the default, takes the minimum or the maximum of the valid finite values), the last one closed, as
    ``numpy.histogram``. A range of the values that NumPy cannot cut into ``bins`` finite intervals
    (values all equal, or equal but in the last digits) opens half a unit on each side. ``counts``, the
    absolute frequency; ``relative``, over the number of valid finite values (those outside a range given
    are not counted but still divide); ``cumulative``, the relative frequency up to the upper edge of each
    interval. A limit given that is infinite, limits that do not grow, a range with a limit given that
    cannot be cut, or a range of the values that cannot be cut even opened (one that overflows) is
    ``HISTOGRAM_RANGE_INVALID``; no valid finite value and no range is ``NOT_ENOUGH_VALUES``. ``bins``
    that is not a positive integer raises ``ValueError``.

    Units: ``lower``, ``upper`` and ``edges`` in the internal unit of the values (a factor of safety without
    unit, a weight in kN, a pressure in kPa); counts and frequencies without unit."""

    if isinstance(bins, bool) or not isinstance(bins, (int, np.integer)) or bins < 1:
        raise ValueError(f"the number of intervals must be a positive integer, got {bins!r}")
    values, valid, (low, high), m = _sets(values, valid, (lower, ()), (upper, ()))
    codes = _batch.Codes(m)
    finite = valid & np.isfinite(values)
    k = finite.sum(axis=1)
    given_low, given_high = ~np.isnan(low), ~np.isnan(high)
    with np.errstate(invalid="ignore"):
        data_low = np.min(np.where(finite, values, np.inf), axis=1, initial=np.inf)
        data_high = np.max(np.where(finite, values, -np.inf), axis=1, initial=-np.inf)
    start = np.where(given_low, low, data_low)
    end = np.where(given_high, high, data_high)
    bad = (given_low & ~np.isfinite(low)) | (given_high & ~np.isfinite(high))
    bad |= (given_low | given_high) & ~(start < end)
    codes.flag(bad, Code.HISTOGRAM_RANGE_INVALID)
    codes.flag(~(given_low | given_high) & (k == 0), Code.NOT_ENOUGH_VALUES)
    edges = np.full((m, bins + 1), np.nan)
    counts = np.zeros((m, bins), dtype=np.int64)
    uncut = np.zeros(m, dtype=bool)
    # spec 010, change of 2026-12-12: NumPy decides whether it can cut the range (its own test, with no
    # tolerance of ours); a range of the values it cannot cut opens half a unit on each side, as NumPy
    # does with values all equal. The ranges are finite and growing here, so its only ValueError is that
    # one. Its overflow warnings are silenced: a range that overflows is a code, not a warning.
    with np.errstate(over="ignore", invalid="ignore"):
        for i in np.flatnonzero(codes.valid):
            data = values[i][finite[i]]
            ranges = [(start[i], end[i])]
            if not (given_low[i] or given_high[i]):
                ranges.append((start[i] - 0.5, end[i] + 0.5))
            for limits in ranges:
                try:
                    counts[i], edges[i] = np.histogram(data, bins=bins, range=limits)
                    break
                except ValueError:
                    continue
            else:
                uncut[i] = True
    codes.flag(uncut, Code.HISTOGRAM_RANGE_INVALID)
    with np.errstate(all="ignore"):
        total = np.where(k > 0, k, np.nan)[:, np.newaxis]
        relative = counts / total
        cumulative = np.cumsum(counts, axis=1) / total
    relative[~codes.valid] = np.nan
    cumulative[~codes.valid] = np.nan
    return HistogramResult(edges, np.where(codes.valid[:, np.newaxis], counts, 0), relative, cumulative,
                           codes.valid, codes.code)


def percentiles(values, valid=None, q=(50.0,)) -> PercentileResult:
    """K percentiles in [0, 100] of M sets of results (spec 010, RF-18), of their valid finite values,
    by linear interpolation between the sorted values (Hyndman and Fan 1996, definition 7; NumPy's).
    ``q`` (K,) or (M, K). A percentile that is NaN or outside [0, 100] is ``PERCENTILE_INVALID``; no
    valid finite value, ``NOT_ENOUGH_VALUES``.

    Units: the percentiles in the internal unit of the values (a factor of safety without unit, a weight in
    kN, a pressure in kPa); ``q`` in percent, without unit."""

    q = np.asarray(q, dtype=float)
    width = q.shape[-1] if q.ndim else 1
    values, valid, (q,), m = _sets(values, valid, (np.atleast_1d(q), (width,)))
    codes = _batch.Codes(m)
    codes.flag(~np.all((q >= 0.0) & (q <= 100.0), axis=1), Code.PERCENTILE_INVALID)
    finite = valid & np.isfinite(values)
    codes.flag(finite.sum(axis=1) == 0, Code.NOT_ENOUGH_VALUES)
    out = np.full((m, width), np.nan)
    for i in np.flatnonzero(codes.valid):
        out[i] = np.percentile(values[i][finite[i]], q[i])
    return PercentileResult(out, codes.valid, codes.code)


#: The candidates of the best fit, in their order (RF-19): every kind of RF-1 but «Ninguna»
_CANDIDATES = np.arange(Distribution.NORMAL, Distribution.GAMMA + 1)
_POSITIVE_CANDIDATES = np.array([DISTRIBUTIONS[Distribution(k)].positive for k in _CANDIDATES])


def best_fit(values, valid=None) -> BestFitResult:
    """The distribution of RF-1 that best fits each of M sets of results (spec 010, RF-19).

    Each candidate (normal, uniform, triangular, beta, exponential, lognormal, gamma) takes the mean,
    the standard deviation (n − 1), the minimum and the maximum of the valid finite values («the best
    fit distribution is a beta distribution with the same mean, standard deviation, minimum and
    maximum», Hoek 2007, ch. 8), and its Kolmogorov-Smirnov statistic D (Massey 1951; Law and Kelton
    1991, the test of the helps of the reference programs) is that of :func:`ks_statistic`. A candidate
    those values do not define (RF-6), or one that is only positive when there is a negative value, has
    no statistic (NaN). The best is the smallest D (the first in that order if they tie). Values all
    equal are «Ninguna» with their value; no valid finite value is ``NOT_ENOUGH_VALUES``; values for
    which no candidate can be defined (a range that overflows, so an infinite deviation) are
    ``FIT_UNDEFINED``, with NaN.

    Units: the parameters in the internal unit of the values (a factor of safety without unit, a weight in kN,
    a pressure in kPa); the statistic without unit."""

    values, valid, _, m = _sets(values, valid)
    codes = _batch.Codes(m)
    finite = valid & np.isfinite(values)
    count = finite.sum(axis=1)
    codes.flag(count == 0, Code.NOT_ENOUGH_VALUES)
    kind = np.zeros(m, dtype=np.int64)
    params = np.full((m, 4), np.nan)
    statistic = np.full((m, len(_CANDIDATES)), np.nan)
    undefined = np.zeros(m, dtype=bool)
    # spec 010, change of 2026-12-13: values whose range overflows give an infinite deviation and no
    # candidate can be defined; that is a code, not NumPy's warnings and its exception of an all-NaN argmin
    with np.errstate(over="ignore", invalid="ignore"):
        _, _, _, _, _, mean, std, minimum, maximum = _statistics(values, valid)
        for i in np.flatnonzero(codes.valid):
            if not maximum[i] > minimum[i]:
                kind[i] = Distribution.NONE
                params[i] = [mean[i], 0.0, 0.0, 0.0]
                continue
            params[i] = [mean[i], std[i], mean[i] - minimum[i], maximum[i] - mean[i]]
            cases = _Cases(_CANDIDATES, np.broadcast_to(params[i], (len(_CANDIDATES), 4)))
            ordered = np.broadcast_to(np.sort(values[i][finite[i]]), (len(_CANDIDATES), count[i]))
            d = _ks(cases, ordered, np.full(len(_CANDIDATES), count[i]))
            usable = cases.codes.valid & ~(_POSITIVE_CANDIDATES & (minimum[i] < 0.0))
            statistic[i] = np.where(usable, d, np.nan)
            if np.isnan(statistic[i]).all():
                undefined[i] = True
                continue
            kind[i] = _CANDIDATES[int(np.nanargmin(statistic[i]))]
    codes.flag(undefined, Code.FIT_UNDEFINED)
    params[~codes.valid] = np.nan
    statistic[~codes.valid] = np.nan
    return BestFitResult(kind, params, statistic, codes.valid, codes.code)
