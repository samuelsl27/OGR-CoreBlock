# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Distributions, sampling and probabilistic results (spec 010), and the statistics of a set of joints
(spec 011).

Any datum of a block can carry a distribution (normal, uniform, triangular, beta, exponential,
lognormal, gamma; Fisher for orientations) given by its mean, standard deviation and relative
minimum and maximum. The core samples N values of each random variable (Monte Carlo or Latin
Hypercube, with a fixed or variable seed and an optional rank correlation), the programs compute the N
blocks with specs 004–009 at once, and the core summarises the N results: probability of failure and
of sliding, mean, deviation, limits, reliability index, histogram, percentiles and the best fit by
Kolmogorov-Smirnov. Values keep the units of the datum; orientations follow spec 002.

Every calculation works in batches and returns a named tuple of arrays with ``valid`` and ``code``
(:class:`~ogr_coreblock.orientation.Code`) per case (RF-22).
"""

from __future__ import annotations

from .distributions import (
    DISTRIBUTION_SLOTS,
    DISTRIBUTIONS,
    Distribution,
    DistributionInfo,
    check_distribution,
    distribution_density,
    distribution_quantile,
    ks_statistic,
    three_sigma,
)
from .fisher import fisher_deviation, fisher_k, fisher_orientations, normalize_plane
from .sampling import (
    DEFAULT_CORRELATION,
    DEFAULT_SEED,
    Correlation,
    FisherVariable,
    PlaneVariable,
    RandomVariable,
    Sampling,
    SamplingError,
    SamplingMethod,
)
from .sets import DEFAULT_CONE_LEVELS, DEFAULT_MIN_BIAS, TraverseKind, set_statistics, terzaghi_weights
from .summary import DEFAULT_BINS, best_fit, fs_statistics, histogram, percentiles, reliability_index, value_statistics
from .results import (
    BestFitResult,
    DensityResult,
    DispersionResult,
    DistributionCheckResult,
    FisherSampleResult,
    FsStatisticsResult,
    HistogramResult,
    KsResult,
    ParametersResult,
    PercentileResult,
    QuantileResult,
    ReliabilityResult,
    SampleResult,
    SetStatisticsResult,
    ValueStatisticsResult,
    WeightResult,
)

__all__ = [
    "DEFAULT_BINS",
    "DEFAULT_CONE_LEVELS",
    "DEFAULT_MIN_BIAS",
    "DEFAULT_CORRELATION",
    "DEFAULT_SEED",
    "DISTRIBUTIONS",
    "DISTRIBUTION_SLOTS",
    "BestFitResult",
    "DensityResult",
    "DispersionResult",
    "Distribution",
    "DistributionCheckResult",
    "DistributionInfo",
    "FisherSampleResult",
    "FsStatisticsResult",
    "HistogramResult",
    "KsResult",
    "ParametersResult",
    "PercentileResult",
    "QuantileResult",
    "ReliabilityResult",
    "SampleResult",
    "SetStatisticsResult",
    "TraverseKind",
    "ValueStatisticsResult",
    "WeightResult",
    "Correlation",
    "FisherVariable",
    "PlaneVariable",
    "RandomVariable",
    "Sampling",
    "SamplingError",
    "SamplingMethod",
    "best_fit",
    "check_distribution",
    "distribution_density",
    "distribution_quantile",
    "fisher_deviation",
    "fisher_k",
    "fisher_orientations",
    "fs_statistics",
    "histogram",
    "ks_statistic",
    "normalize_plane",
    "percentiles",
    "reliability_index",
    "set_statistics",
    "terzaghi_weights",
    "three_sigma",
    "value_statistics",
]
