# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Specs 010 and 011: every calculation of ``ogr_coreblock.statistics`` in batches, and the performance (RF-22,
«Rendimiento»)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock.orientation import Code
from ogr_coreblock.public import PUBLIC

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_ten_thousand_samples_of_twenty_variables_with_a_correlation_in_less_than_a_fifth_of_a_second",
    "test_the_summary_of_a_hundred_thousand_results_in_less_than_a_tenth_of_a_second",
    "test_the_best_fit_of_a_hundred_thousand_results_in_less_than_half_a_second",
)


def _calculations():
    """(name, function, example) of every public calculation of spec 010."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.statistics."):
            module, _, attribute = entry.name.rpartition(".")
            yield attribute, getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert sorted(name for name, _, _ in _calculations()) == [
        "best_fit", "check_distribution", "distribution_density", "distribution_quantile", "fisher_deviation",
        "fisher_k", "fisher_orientations", "fs_statistics", "histogram", "ks_statistic", "normalize_plane",
        "percentiles", "reliability_index", "set_statistics", "terzaghi_weights", "three_sigma",
        "value_statistics"]


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(100)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg)), dtype=np.asarray(arg).dtype) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


#: the argument of each calculation spoilt in the third case, and how (the whole datum of the case);
#: those that have no bad datum (the statistics and the reliability index say NaN, not a code) are out
SPOIL = {"check_distribution": (0, 9.0), "three_sigma": (1, -1.0), "distribution_density": (0, 0.0),
         "distribution_quantile": (2, 2.0), "ks_statistic": (2, np.nan), "fisher_k": (0, 0.0),
         "fisher_deviation": (0, -1.0), "fisher_orientations": (2, 0.0), "normalize_plane": (0, np.nan),
         "fs_statistics": (2, 0.0), "histogram": (0, np.nan), "percentiles": (2, 200.0), "best_fit": (0, np.nan),
         "set_statistics": (2, -1.0), "terzaghi_weights": (4, 0.0)}


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    """A bad datum in the third case gives it a code and NaN in its reals, and the other cases are what
    they are alone (RF-22)."""

    rng = np.random.default_rng(101)
    for name, function, example in _calculations():
        if name not in SPOIL:
            continue
        cases = [example(rng) for _ in range(5)]
        args = [np.stack([np.asarray(case[i]) for case in cases]) for i in range(len(cases[0]))]
        index, value = SPOIL[name]
        args[index] = args[index].astype(float)
        args[index][2] = value
        batch = function(*args)
        assert not batch.valid[2] and batch.code[2] != Code.OK, (name, batch.code)
        for field, column in zip(batch._fields, batch):
            column = np.asarray(column)
            if field not in ("valid", "code") and column.dtype.kind == "f":
                assert np.isnan(column[2]).all(), (name, field)
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


# ------------------------------------------------------------ «Rendimiento»


def _best_of_three(work):
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        result = work()
        best = min(best, time.perf_counter() - start)
    return best, result


def test_ten_thousand_samples_of_twenty_variables_with_a_correlation_in_less_than_a_fifth_of_a_second():
    """10⁴ Latin Hypercube samples of 20 variables of every kind, two of them correlated (the best of
    three, so that a busy processor does not decide it)."""

    from ogr_coreblock.statistics import Correlation, FisherVariable, RandomVariable, Sampling

    kinds = [(2, (35.0, 5.0, 15.0, 15.0)), (3, (10.0, 0.0, 4.0, 2.0)), (4, (2.0, 0.0, 1.5, 2.0)),
             (5, (0.3, 0.15, 0.3, 0.7)), (6, (0.08, 0.0, 0.08, 0.08)), (7, (10.0, 4.0, 10.0, 30.0)),
             (8, (1.0, 0.5, 1.0, 5.0))]
    variables = [RandomVariable(f"v{i}", *kinds[i % len(kinds)]) for i in range(18)]
    variables += [FisherVariable("J1", 60.0, 120.0, 20.0)]
    variables += [RandomVariable("c", 7, (10.0, 4.0, 10.0, 30.0))]
    plan = Sampling(variables, correlations=[Correlation("c", "v0")])
    best, result = _best_of_three(lambda: plan.draw(10_000))
    assert result.valid.all() and result.values.shape == (10_000, 21)
    assert best < 0.2, best


def test_the_summary_of_a_hundred_thousand_results_in_less_than_a_tenth_of_a_second():
    """The statistics and probabilities, the histogram and three percentiles of 10⁵ factors of safety."""

    from ogr_coreblock.statistics import fs_statistics, histogram, percentiles

    rng = np.random.default_rng(102)
    fs = rng.lognormal(0.2, 0.3, 100_000)
    fs[rng.random(100_000) < 0.05] = np.inf
    valid = rng.random(100_000) > 0.05

    def work():
        return fs_statistics(fs, valid), histogram(fs, valid), percentiles(fs, valid, [5.0, 50.0, 95.0])

    best, (statistics, hist, pct) = _best_of_three(work)
    assert statistics.valid.all() and hist.valid.all() and pct.valid.all()
    assert best < 0.1, best


def test_the_best_fit_of_a_hundred_thousand_results_in_less_than_half_a_second():
    from ogr_coreblock.statistics import best_fit

    rng = np.random.default_rng(103)
    fs = rng.lognormal(0.2, 0.3, 100_000)
    best, result = _best_of_three(lambda: best_fit(fs))
    assert result.kind[0] == 7, result.statistic
    assert best < 0.5, best
