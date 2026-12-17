# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009: every calculation of ``ogr_coreblock.design`` in batches, and the performance (RF-16,
RF-19, «Rendimiento»)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock.orientation import Code
from ogr_coreblock.public import PUBLIC

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_a_million_joints_and_a_million_weights_in_less_than_half_a_second",
)


def _calculations():
    """(name, function, example) of every public calculation of spec 009."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.design."):
            module, _, attribute = entry.name.rpartition(".")
            yield attribute, getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert sorted(name for name, _, _ in _calculations()) == [
        "design_bolts", "design_joint", "design_load", "design_seismic", "design_shotcrete", "design_water",
        "design_weight"]


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(90)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg)), dtype=np.asarray(arg).dtype) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


#: the argument of each calculation spoilt in the third case, and how: its first datum, or a factor
SPOIL = {"design_joint": (0, 9.0), "design_weight": (0, -1.0), "design_load": (1, 0.0),
         "design_water": (0, np.nan), "design_seismic": (1, np.nan), "design_bolts": (0, 9.0),
         "design_shotcrete": (1, 0.0)}


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    """A bad datum (or factor) in the third case gives it a code and NaN, and the other cases are what
    they are alone (RF-19)."""

    rng = np.random.default_rng(91)
    for name, function, example in _calculations():
        cases = [example(rng) for _ in range(5)]
        args = [np.stack([np.asarray(case[i]) for case in cases]) for i in range(len(cases[0]))]
        index, value = SPOIL[name]
        args[index] = args[index].astype(float)
        if args[index].ndim == 1:
            args[index][2] = value
        else:
            args[index][2].reshape(-1)[0] = value
        batch = function(*args)
        assert not batch.valid[2] and batch.code[2] != Code.OK, name
        for field, column in zip(batch._fields, batch):
            if field not in ("valid", "code"):
                assert np.isnan(np.asarray(column)[2]).all(), (name, field)
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


def test_one_standard_for_all_the_cases_or_one_per_case():
    """RF-16: a standard (15,) spreads to the N cases; a standard per case (N, 15) gives each case
    what it gives alone with its own; a DesignStandard is its factors."""

    from ogr_coreblock.design import STANDARDS, design_joint, design_weight

    standards = [STANDARDS[key] for key in STANDARDS]
    weights = np.linspace(100.0, 500.0, len(standards))
    per_case = design_weight(weights, np.stack([s.values for s in standards]))
    for i, standard in enumerate(standards):
        assert per_case.value[i] == design_weight(weights[i], standard).value[0]
    common = design_weight(weights, STANDARDS["eurocode_7_da2"])
    assert np.array_equal(common.value, design_weight(weights, STANDARDS["eurocode_7_da2"].values).value)
    joints = design_joint(1, [10.0, 35.0, 0.0, 0.0], 0.0, np.stack([s.values for s in standards]))
    assert joints.params.shape == (len(standards), 4) and len(set(joints.params[:, 1])) == 2  # M1 and M2


def _mixed(rng, n):
    model = rng.integers(1, 4, n)
    params = np.stack([rng.uniform(0.0, 50.0, n), rng.uniform(0.0, 60.0, n), rng.uniform(0.0, 50.0, n),
                       rng.uniform(0.0, 20.0, n)], axis=1)
    params[model == 2, 1] = rng.uniform(1e3, 1e5, (model == 2).sum())
    return model, params, rng.uniform(0.0, 20.0, n)


def test_a_million_joints_and_a_million_weights_in_less_than_half_a_second():
    """«Rendimiento»: 10⁶ joints of the three models and 10⁶ weights with DA1-C2 (the best of three,
    so that a busy processor does not decide it)."""

    from ogr_coreblock.design import STANDARDS, design_joint, design_weight

    rng = np.random.default_rng(93)
    model, params, waviness = _mixed(rng, 1_000_000)
    weight = rng.uniform(0.0, 1e4, 1_000_000)
    factors = STANDARDS["eurocode_7_da1_c2"].values
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        joints = design_joint(model, params, waviness, factors)
        weights = design_weight(weight, factors)
        best = min(best, time.perf_counter() - start)
    assert joints.valid.all() and weights.valid.all()
    assert best < 0.5, best
