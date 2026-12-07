# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005: every calculation of ``ogr_coreblock.strength`` in batches, mixed models and the
performance (RF-17, RF-18, RF-19, «Rendimiento»)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock.orientation import Code
from ogr_coreblock.public import PUBLIC
from ogr_coreblock.strength import shear_strength

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_a_million_mixed_strengths_in_less_than_a_fifth_of_a_second",
)


def _calculations():
    """(name, function, example) of every public calculation of spec 005."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.strength."):
            module, _, attribute = entry.name.rpartition(".")
            yield entry.name, getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert len(list(_calculations())) == 4


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(60)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg))) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    rng = np.random.default_rng(61)
    for name, function, example in _calculations():
        cases = [example(rng) for _ in range(5)]
        args = [np.stack([np.asarray(case[i], dtype=float) for case in cases]) for i in range(len(cases[0]))]
        args[0][2] = np.nan  # the model of the middle case
        batch = function(*args)
        assert not batch.valid[2] and batch.code[2] == Code.STRENGTH_MODEL_UNKNOWN, name
        for field, value in zip(batch._fields, batch):
            if field in ("valid", "code"):
                continue
            row = np.asarray(value)[2]
            if row.dtype.kind == "f":
                assert np.isnan(row).all(), (name, field, row)
            else:
                assert not row.any(), (name, field, row)
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


def test_a_batch_of_mixed_models_is_the_same_as_one_batch_per_model():
    """Spec 005, RF-19: the faces of a block may have properties of different models."""

    rng = np.random.default_rng(62)
    model, params, waviness, sigma = _mixed(rng, 3000)
    mixed = shear_strength(model, params, waviness, sigma)
    assert mixed.valid.all()
    for kind in (1, 2, 3):
        mine = model == kind
        alone = shear_strength(model[mine], params[mine], waviness[mine], sigma[mine])
        for field, a, b in zip(mixed._fields, mixed, alone):
            assert np.array_equal(np.asarray(a)[mine], np.asarray(b)), (kind, field)


# ------------------------------------------------------------ performance (spec 005, «Rendimiento»)


def _mixed(rng, n):
    """n joints of the three models with parameters within range, a waviness and a normal stress
    from −50 kPa (tension) to 500 kPa."""

    model = rng.integers(1, 4, n).astype(float)
    params = np.column_stack([rng.uniform(0.0, 20.0, n), rng.uniform(1e3, 1e5, n),
                              rng.uniform(15.0, 40.0, n), rng.uniform(0.0, 20.0, n)])
    params[model == 1, 1] = rng.uniform(0.0, 60.0, (model == 1).sum())  # φ
    params[model == 3, 1] = rng.uniform(0.3, 1.5, (model == 3).sum())  # b
    return model, params, rng.uniform(0.0, 20.0, n), rng.uniform(-50.0, 500.0, n)


def _best_of_three(function, *args) -> float:
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        function(*args)
        best = min(best, time.perf_counter() - start)
    return best


def test_a_million_mixed_strengths_in_less_than_a_fifth_of_a_second():
    model, params, waviness, sigma = _mixed(np.random.default_rng(63), 1_000_000)
    assert (seconds := _best_of_three(shear_strength, model, params, waviness, sigma)) < 0.2, seconds
