# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006: every calculation of ``ogr_coreblock.mechanics`` in batches, and the performance
(RF-21, RF-22, «Rendimiento»)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock.mechanics import FailureMode, FsDefinition, block_equilibrium
from ogr_coreblock.orientation import Code
from ogr_coreblock.public import PUBLIC

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_ten_thousand_blocks_in_less_than_a_tenth_of_a_second",
    "test_ten_thousand_blocks_with_their_support_pressure_in_less_than_a_second",
)


def _calculations():
    """(name, function, example) of every public calculation of spec 006."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.mechanics."):
            module, _, attribute = entry.name.rpartition(".")
            yield entry.name, getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert len(list(_calculations())) == 3


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(60)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg))) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


def _invalid_row_is_empty(name, field, row):
    if field in ("valid", "code"):
        return
    if field == "faces":
        assert (row == -1).all(), (name, field, row)
    elif field == "pressure_code":
        assert row != 0, (name, field, row)
    elif row.dtype.kind == "f":
        assert np.isnan(row).all(), (name, field, row)
    else:
        assert not row.any(), (name, field, row)  # NONE, False


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    rng = np.random.default_rng(61)
    for name, function, example in _calculations():
        cases = [example(rng) for _ in range(5)]
        args = [np.stack([np.asarray(case[i], dtype=float) for case in cases]) for i in range(len(cases[0]))]
        args[0][2] = np.nan if args[0].ndim > 1 else 0.0  # the normals, or the mode of the filter
        batch = function(*args)
        assert not batch.valid[2] and batch.code[2] != Code.OK, name
        for field, value in zip(batch._fields, batch):
            _invalid_row_is_empty(name, field, np.asarray(value)[2])
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


def test_a_batch_with_every_option_is_the_same_as_each_block_alone():
    """The options by name (seismic, its direction, the exposed face, the design FS, the maximum
    angle) in a batch give, block by block, what each block gives alone (RF-21)."""

    rng = np.random.default_rng(62)
    n = 40
    normals = rng.normal(size=(n, 3, 3))
    areas = rng.uniform(1.0, 30.0, (n, 3))
    model = rng.integers(1, 4, (n, 3))
    params = np.where(model[..., None] == 2, [10.0, 5000.0, 30.0, 0.0],
                      np.where(model[..., None] == 1, [5.0, 35.0, 2.0, 0.0], [0.0, 0.7, 1.0, 1.0]))
    options = dict(seismic=rng.uniform(0.0, 0.3, n), seismic_direction=np.where(rng.random((n, 1)) < 0.5, np.nan,
                                                                               rng.normal(size=(n, 3))),
                   exposed=rng.normal(scale=10.0, size=(n, 3)), design_fs=rng.uniform(0.8, 2.0, n),
                   max_angle=np.full((n, 3), 70.0))
    positional = (normals, areas, model, params, 0.0, rng.uniform(10.0, 500.0, n), rng.normal(scale=50.0, size=(n, 3)),
                  rng.normal(scale=50.0, size=(n, 3)))
    batch = block_equilibrium(*positional, **options)
    assert batch.valid.all()
    for i in range(n):
        alone = block_equilibrium(*(a[i] if np.ndim(a) else a for a in positional),
                                  **{k: v[i] for k, v in options.items()})
        for field, a, b in zip(batch._fields, batch, alone):
            assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (field, i)


def _blocks(n, rng):
    """N blocks of three faces: random outward normals, Mohr-Coulomb faces, weights, water."""

    return (rng.normal(size=(n, 3, 3)), rng.uniform(1.0, 50.0, (n, 3)), 1,
            np.tile([5.0, 35.0, 0.0, 0.0], (n, 3, 1)), 0.0, rng.uniform(10.0, 2000.0, n),
            rng.normal(scale=200.0, size=(n, 3)))


def _best_of(times, call):
    best = np.inf
    for _ in range(times):
        start = time.perf_counter()
        call()
        best = min(best, time.perf_counter() - start)
    return best


def test_ten_thousand_blocks_in_less_than_a_tenth_of_a_second():
    """«Rendimiento»: 10⁴ blocks of three faces in less than 0.1 s without the support pressure
    (the best of three, so that a busy processor does not decide it)."""

    args = _blocks(10000, np.random.default_rng(63))
    elapsed = _best_of(3, lambda: block_equilibrium(*args))
    assert elapsed < 0.1, f"{elapsed:.3f} s"


def test_ten_thousand_blocks_with_their_support_pressure_in_less_than_a_second():
    """«Rendimiento»: the same with the support pressure for a design FS of 1.5."""

    rng = np.random.default_rng(64)
    args = _blocks(10000, rng)
    exposed = rng.normal(scale=20.0, size=(10000, 3))
    result = block_equilibrium(*args, exposed=exposed, design_fs=1.5)
    assert (result.pressure_code[result.fs < 1.5] != Code.PRESSURE_NOT_REQUESTED).all()
    elapsed = _best_of(2, lambda: block_equilibrium(*args, exposed=exposed, design_fs=1.5))
    assert elapsed < 1.0, f"{elapsed:.3f} s"


def test_stable_blocks_are_infinite_and_told_apart_in_a_batch():
    """RF-22: in a batch the stable blocks have an infinite FS, never a large number, and
    ``numpy.isfinite`` separates them for the statistics of spec 010."""

    result = block_equilibrium(*_blocks(5000, np.random.default_rng(65)))
    stable = result.mode == FailureMode.STABLE
    assert stable.any() and (~stable).any()
    assert np.isposinf(result.fs[stable]).all() and np.isfinite(result.fs[~stable]).all()
    assert (result.governing[stable] == FsDefinition.NONE).all()
