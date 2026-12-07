# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007: the types of ``ogr_coreblock.water``, every calculation in batches, and the
performance (RF-7, RF-15, «Rendimiento»)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock.orientation import Code
from ogr_coreblock.public import PUBLIC

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_ten_thousand_faces_under_a_water_table_in_less_than_a_tenth_of_a_second",
    "test_one_face_under_a_smooth_water_surface_in_less_than_five_milliseconds",
)


# ------------------------------------------------------------ T1: types and results


def test_the_results_have_the_fields_of_the_plan():
    from ogr_coreblock.water import PolygonsResult, PressureResult, WaterForceResult

    assert PressureResult._fields == ("pressure", "nominal", "valid", "code")
    assert WaterForceResult._fields == (
        "force", "magnitude", "centre", "area", "wetted_area", "mean_pressure", "max_pressure", "clipped",
        "error", "total", "valid", "code")
    assert PolygonsResult._fields == ("polygons", "half_space", "part", "valid", "code")


def test_the_unit_weight_of_water_is_that_of_both_programs():
    from ogr_coreblock.water import WATER_UNIT_WEIGHT

    assert WATER_UNIT_WEIGHT == 9.81


# ------------------------------------------------------------ batches


def _calculations():
    """(name, function, example) of every public calculation of spec 007."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.water."):
            module, _, attribute = entry.name.rpartition(".")
            yield entry.name, getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert len(list(_calculations())) == 5


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(80)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg)), dtype=np.asarray(arg).dtype) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


def _invalid_row_is_empty(name, field, row):
    if field in ("valid", "code"):
        return
    if field in ("half_space", "part"):
        assert (row == -1).all(), (name, field, row)
    elif row.dtype.kind == "f":
        assert np.isnan(row).all(), (name, field, row)
    else:
        assert not row.any(), (name, field, row)  # False


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    """An infinite coordinate in the first argument of the third case (points, polygons, vertices)
    gives it a code, NaN, False and −1, and the other cases are what they are alone (RF-15)."""

    rng = np.random.default_rng(81)
    for name, function, example in _calculations():
        cases = [example(rng) for _ in range(5)]
        args = [np.stack([np.asarray(case[i]) for case in cases]) for i in range(len(cases[0]))]
        args[0] = args[0].astype(float) if args[0].dtype.kind != "i" else args[0]
        args[0][2].reshape(-1)[0] = np.inf
        batch = function(*args)
        assert not batch.valid[2] and batch.code[2] != Code.OK, name
        for field, value in zip(batch._fields, batch):
            _invalid_row_is_empty(name, field, np.asarray(value)[2])
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.array_equal(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


def _quads(n, rng):
    """N convex quadrilaterals on random planes, one per case: (N, 1, 4, 3)."""

    angles = np.sort(rng.uniform(0.0, 2.0 * np.pi, (n, 4)), axis=1)
    flat = np.stack([np.cos(angles), np.sin(angles), np.zeros((n, 4))], axis=2) * rng.uniform(1.0, 10.0, (n, 1, 1))
    turns = np.linalg.qr(rng.normal(size=(n, 3, 3)))[0]
    return (np.einsum("nkd,ned->nke", flat, turns) + rng.uniform(-20.0, 20.0, (n, 1, 3)))[:, None]


def test_a_batch_with_a_function_and_every_option_is_the_same_as_each_case_alone():
    """A function that depends on the case (its own level of water, through the first axis of the
    points), with ``outward``, ``wet`` and ``max_edge``: case by case, the same as alone."""

    from ogr_coreblock.water import water_force

    rng = np.random.default_rng(82)
    n = 12
    polygons = np.concatenate([_quads(n, rng), _quads(n, rng)], axis=1)
    levels = rng.uniform(-10.0, 10.0, n)
    outward = rng.normal(size=(n, 2, 3))
    wet = rng.random((n, 2)) < 0.8

    def curved(level):
        return lambda p: 9.81 * (level - 0.01 * p[..., 0] ** 2 - p[..., 2])

    batch = water_force(polygons, lambda p: curved(levels[:, None, None])(p), outward=outward, wet=wet,
                        max_edge=4.0)
    assert batch.valid.all()
    for i in range(n):
        alone = water_force(polygons[i], curved(levels[i]), outward=outward[i], wet=wet[i], max_edge=4.0)
        for field, a, b in zip(batch._fields, batch, alone):
            assert np.allclose(np.asarray(a)[i], np.asarray(b)[0], rtol=1e-12, atol=1e-12, equal_nan=True), (field, i)


def _best_of(times, call):
    best = np.inf
    for _ in range(times):
        start = time.perf_counter()
        call()
        best = min(best, time.perf_counter() - start)
    return best


def test_ten_thousand_faces_under_a_water_table_in_less_than_a_tenth_of_a_second():
    """«Rendimiento»: 10⁴ faces with the pressure of a level at their vertices, the pressure and the
    force together (the best of three, so that a busy processor does not decide it)."""

    from ogr_coreblock.water import water_force, water_table_pressure

    rng = np.random.default_rng(83)
    polygons = _quads(10000, rng)
    levels = rng.uniform(-20.0, 20.0, 10000)

    def both():
        nominal = water_table_pressure(polygons.reshape(10000, 4, 3), levels).nominal
        return water_force(polygons, nominal[:, None])

    assert both().valid.all()
    elapsed = _best_of(3, both)
    assert elapsed < 0.1, f"{elapsed:.3f} s"


def test_one_face_under_a_smooth_water_surface_in_less_than_five_milliseconds():
    """«Rendimiento»: one face with a curved water surface as a function, default precision (it
    goes to the level 7, 2 · 4⁷ small triangles; the best of ten, as the parallel suite keeps the
    processor busy)."""

    from ogr_coreblock.water import water_force

    face = np.array([[[-3.0, -3.0, 0.0], [3.0, -3.0, 0.0], [3.0, 3.0, 0.5], [-3.0, 3.0, 0.5]]])

    def surface(points):
        return 9.81 * (6.0 - 0.15 * (points[..., 0] ** 2 + points[..., 1] ** 2) - points[..., 2])

    result = water_force(face, surface)
    assert result.valid[0] and result.error[0, 0] <= 1e-4
    elapsed = _best_of(10, lambda: water_force(face, surface))
    assert elapsed < 0.005, f"{elapsed * 1000:.2f} ms"
