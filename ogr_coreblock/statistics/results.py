# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of specs 010 and 011 return (spec 010, RF-7, RF-8, RF-14–RF-22; spec 011,
RF-8–RF-10).

Every result of a calculation is a named tuple of arrays whose first dimension is the number of
cases (N distributions or orientations, or M sets of results), with ``valid`` (bool) and ``code``
(int, a :class:`~ogr_coreblock.orientation.Code`) per case. An invalid case has NaN in its real
values. Values keep the units of the datum the distribution is of (kN, kPa, m, degrees);
probabilities, fractions and Kolmogorov-Smirnov statistics are dimensionless.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class DistributionCheckResult(NamedTuple):
    """The limits of a distribution (RF-2, RF-6, RF-7): ``minimum`` and ``maximum`` (N,), mean minus
    and plus the relative limits (the mean for a fixed value), and ``mass``, the probability of the
    untruncated distribution between them (1 for uniform, triangular, beta and a fixed value)."""

    minimum: np.ndarray
    maximum: np.ndarray
    mass: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class ParametersResult(NamedTuple):
    """The four parameters of a distribution (RF-5): ``params`` (N, 4) in the order of
    ``DISTRIBUTION_SLOTS``."""

    params: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class DensityResult(NamedTuple):
    """The truncated distribution at K points (RF-7): ``pdf`` (N, K), its density (NaN for a fixed
    value, which has none), and ``cdf`` (N, K), its distribution function."""

    pdf: np.ndarray
    cdf: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class QuantileResult(NamedTuple):
    """The values of the truncated distribution at K probabilities (RF-2, RF-10): ``value`` (N, K)."""

    value: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class KsResult(NamedTuple):
    """The Kolmogorov-Smirnov statistic D of some values against a distribution (RF-21):
    ``statistic`` (N,) and ``count`` (N,), how many values (not NaN) it was computed with."""

    statistic: np.ndarray
    count: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class DispersionResult(NamedTuple):
    """A Fisher K or an angular deviation in degrees (RF-8): ``value`` (N,)."""

    value: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class FisherSampleResult(NamedTuple):
    """K planes drawn from a Fisher distribution (RF-8, RF-9): ``dip`` and ``dip_direction`` (N, K)
    in degrees with the convention of spec 002, and ``angle`` (N, K), the angle in degrees between the
    normal of each plane and the mean normal."""

    dip: np.ndarray
    dip_direction: np.ndarray
    angle: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class SampleResult(NamedTuple):
    """The samples of a sampling plan (RF-14): ``names`` (C,), the name of each column; ``values``
    (n, C); the ``seed`` and the ``method`` (:class:`SamplingMethod`) they were drawn with; and
    ``valid`` and ``code`` per column (a column of a variable that does not define a distribution is
    NaN). ``column(name)`` gives one column."""

    names: tuple
    values: np.ndarray
    seed: int
    method: int
    valid: np.ndarray
    code: np.ndarray

    def column(self, name: str) -> np.ndarray:
        """The n samples of the column ``name``; ``KeyError`` if there is none."""

        try:
            index = self.names.index(name)
        except ValueError:
            raise KeyError(name) from None
        return self.values[:, index]


class ValueStatisticsResult(NamedTuple):
    """The statistics of M sets of n results (RF-16, RF-20), (M,) each: ``count`` (n, the results
    generated), ``valid_count``, ``finite_count`` and ``infinite_count`` among the valid ones,
    ``invalid_count`` (invalid or NaN), and the ``mean``, ``std`` (with n − 1), ``minimum`` and
    ``maximum`` of the valid finite ones (NaN when there are none; the deviation, when fewer than
    two)."""

    count: np.ndarray
    valid_count: np.ndarray
    finite_count: np.ndarray
    infinite_count: np.ndarray
    invalid_count: np.ndarray
    mean: np.ndarray
    std: np.ndarray
    minimum: np.ndarray
    maximum: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class FsStatisticsResult(NamedTuple):
    """The statistics of M sets of factors of safety (RF-15–RF-17): those of
    :class:`ValueStatisticsResult`, ``failed_count`` (valid with FS below the design one), the
    ``probability_of_failure`` (failed / generated) and ``probability_of_sliding`` (failed / valid),
    the ``infinite_fraction`` and ``invalid_fraction`` of the generated ones, and the reliability index
    with the normal and the lognormal hypothesis. NaN where the division has no blocks."""

    count: np.ndarray
    valid_count: np.ndarray
    finite_count: np.ndarray
    infinite_count: np.ndarray
    invalid_count: np.ndarray
    mean: np.ndarray
    std: np.ndarray
    minimum: np.ndarray
    maximum: np.ndarray
    failed_count: np.ndarray
    probability_of_failure: np.ndarray
    probability_of_sliding: np.ndarray
    infinite_fraction: np.ndarray
    invalid_fraction: np.ndarray
    reliability_normal: np.ndarray
    reliability_lognormal: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class ReliabilityResult(NamedTuple):
    """The reliability index (RF-17): ``normal`` and ``lognormal`` (N,), NaN where it is not defined
    (no deviation; a mean that is not positive, for the lognormal)."""

    normal: np.ndarray
    lognormal: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class HistogramResult(NamedTuple):
    """The histogram of M sets (RF-18): ``edges`` (M, B + 1); ``counts`` (M, B); ``relative`` (M, B),
    the counts over the number of valid finite values; ``cumulative`` (M, B), the relative frequency
    accumulated to the upper edge of each interval."""

    edges: np.ndarray
    counts: np.ndarray
    relative: np.ndarray
    cumulative: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class PercentileResult(NamedTuple):
    """K percentiles of M sets (RF-18): ``value`` (M, K)."""

    value: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class BestFitResult(NamedTuple):
    """The best fit of M sets (RF-19): ``kind`` (M,), a :class:`Distribution` (0 in an invalid set);
    ``params`` (M, 4), its
    mean, deviation and relative limits (those of the sample); ``statistic`` (M, 7), the
    Kolmogorov-Smirnov D of each candidate in the order NORMAL–GAMMA (NaN for the one that cannot be
    defined)."""

    kind: np.ndarray
    params: np.ndarray
    statistic: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class SetStatisticsResult(NamedTuple):
    """The statistics of M sets of joints (spec 011, RF-8, RF-9), (M,) each unless said: the mean
    plane (``dip``, ``dip_direction``) and its pole (``trend``, ``plunge``, downwards) in degrees;
    ``count``, N, the sum of the quantities; ``weight_sum``, the sum of quantity times weight;
    ``mean_resultant``, R̄ (with the weights); ``resultant``, R = N·R̄; ``k``, Fisher's K (NaN with
    N ≤ 1, infinite when all the poles are equal); ``deviation``, 81°/√K; and ``variability`` and
    ``confidence`` (M, L), the semi-angles in degrees of the cones at each of the L levels."""

    dip: np.ndarray
    dip_direction: np.ndarray
    trend: np.ndarray
    plunge: np.ndarray
    count: np.ndarray
    weight_sum: np.ndarray
    mean_resultant: np.ndarray
    resultant: np.ndarray
    k: np.ndarray
    deviation: np.ndarray
    variability: np.ndarray
    confidence: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class WeightResult(NamedTuple):
    """The Terzaghi weight of N poles (spec 011, RF-10): ``weight`` (N,), ≥ 1, dimensionless."""

    weight: np.ndarray
    valid: np.ndarray
    code: np.ndarray
