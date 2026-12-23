# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008: every calculation of ``ogr_coreblock.support`` in batches, and the performance (RF-20,
«Rendimiento»)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock.orientation import Code
from ogr_coreblock.public import PUBLIC
from test_support_bolts import slope_wedge

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_ten_thousand_blocks_with_twenty_bolts_in_less_than_half_a_second",
)


def _calculations():
    """(name, function, example) of every public calculation of spec 008."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.support."):
            module, _, attribute = entry.name.rpartition(".")
            yield entry.name.rpartition(".")[2], getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert sorted(name for name, _, _ in _calculations()) == [
        "bolt_capacity", "bolt_crossing", "bolt_diagram", "bolt_forces", "force_diagram", "intersection_mark",
        "pressure_force", "shotcrete_force"]


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(90)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg)), dtype=np.asarray(arg).dtype) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


#: the argument of each calculation spoilt in the third case, and how
SPOIL = {"bolt_capacity": (4, -1.0), "force_diagram": (2, -1.0), "bolt_crossing": (0, np.inf),
         "bolt_forces": (4, -1.0), "shotcrete_force": (1, -1.0), "pressure_force": (2, -1.0),
         "bolt_diagram": (2, np.nan), "intersection_mark": (2, -1.0)}


def _invalid_row_is_empty(name, field, row):
    if field in ("valid", "code"):
        return
    if field == "face":
        assert (row == -1).all(), (name, field, row)
    elif row.dtype.kind == "f":
        assert np.isnan(row).all(), (name, field, row)
    else:
        assert not row.any(), (name, field, row)  # NONE, no reason


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    """A bad datum in the third case gives it a code, NaN, NONE and −1, and the other cases are what
    they are alone (RF-20)."""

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
            _invalid_row_is_empty(name, field, np.asarray(column)[2])
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


def test_a_property_per_bolt_spreads_to_every_block_and_the_options_per_block_and_bolt():
    """RF-20: the same bolts on N blocks (their property (M, …)) are the same as each block alone; the
    options per block and bolt (N, M) too."""

    from ogr_coreblock.support import BoltType, bolt_forces

    rng = np.random.default_rng(92)
    n, m = 6, 4
    kind = np.array([BoltType.MECHANICAL, BoltType.GROUTED, BoltType.CABLE, BoltType.SIMPLE])
    params = np.array([[100.0, 100.0, 100.0, 0.0, np.inf, 10.0], [240.0, 100.0, 0.0, 340.0, 3.0, 20.0],
                       [200.0, 100.0, 0.0, 340.0, np.inf, 20.0], [50.0, 0.0, 0.0, 0.0, np.inf, 0.0]])
    length = np.full(m, 6.0)
    anchored = rng.uniform(0.0, 4.0, (n, m))
    inside = rng.uniform(0.0, 2.0, (n, m))
    directions = rng.normal(size=(n, m, 3))
    normals = rng.normal(size=(n, m, 3))
    movement = rng.normal(size=(n, 3))
    efficiency = rng.integers(0, 4, (n, m))
    shear = rng.random((n, m)) < 0.5
    active = rng.random((n, m)) < 0.5
    batch = bolt_forces(kind, params, inside, anchored, length, directions, normals, movement,
                        efficiency=efficiency, shear=shear, active=active)
    assert batch.valid.all()
    for i in range(n):
        alone = bolt_forces(kind, params, inside[i], anchored[i], length, directions[i], normals[i], movement[i],
                            efficiency=efficiency[i], shear=shear[i], active=active[i])
        for field, a, b in zip(batch._fields, batch, alone):
            assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (field, i)


def _best_of(times, call):
    best = np.inf
    for _ in range(times):
        start = time.perf_counter()
        call()
        best = min(best, time.perf_counter() - start)
    return best


def test_ten_thousand_blocks_with_twenty_bolts_in_less_than_half_a_second():
    """«Rendimiento»: 10⁴ samples of the wedge of the verification manual (its joints shaken by up to
    a degree) with 20 bolts on its slope face, how they cross it and their forces (the best of three,
    so that a busy processor does not decide it)."""

    from ogr_coreblock.mechanics import sliding_direction
    from ogr_coreblock.support import BoltType, bolt_crossing, bolt_forces

    rng = np.random.default_rng(93)
    n, m = 10000, 20
    normals, ds, kinds = slope_wedge()
    shaken = normals + rng.normal(scale=0.01, size=(n, 4, 3)) * np.array([1.0, 1.0, 0.0, 0.0])[:, None]
    heads = np.stack([rng.uniform(-6.0, 2.0, m), np.zeros(m), rng.uniform(4.0, 9.0, m)], axis=1)
    north = np.tile([0.0, 1.0, 0.0], (m, 1))
    weight = np.full(n, 8000.0)
    movement = sliding_direction(shaken[:, :2], weight).direction
    kind = np.full(m, int(BoltType.GROUTED))
    params = np.tile([240.0, 100.0, 0.0, 340.0, np.inf, 20.0], (m, 1))

    def both():
        crossing = bolt_crossing(shaken, ds, kinds, heads, north, np.full(m, 12.0))
        return bolt_forces(kind, params, crossing.inside, crossing.anchored, np.full(m, 12.0), north,
                           crossing.normal, movement)

    result = both()
    assert result.valid.all() and (result.magnitude > 0.0).mean() > 0.5
    elapsed = _best_of(3, both)
    assert elapsed < 0.5, f"{elapsed:.3f} s"
