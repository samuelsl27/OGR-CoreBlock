# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002: the error codes and the batches every calculation works in (RF-7, RF-20)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.orientation import Code, intersection_line, plane_normal
from ogr_coreblock.public import PUBLIC

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_a_million_normals_and_a_million_intersections_take_less_than_half_a_second_each",
)

# ------------------------------------------------------------ T1: the codes (RF-7)

#: The value of every code. They are public interface: a program stores and compares them, so a
#: code is only ever appended, never renumbered (plan 002, «Decisiones»).
CODE_VALUES = {
    "OK": 0,
    "DIP_NOT_FINITE": 1,
    "DIP_OUT_OF_RANGE": 2,
    "DIP_DIRECTION_NOT_FINITE": 3,
    "STRIKE_NOT_FINITE": 4,
    "TREND_NOT_FINITE": 5,
    "PLUNGE_NOT_FINITE": 6,
    "PLUNGE_OUT_OF_RANGE": 7,
    "AZIMUTH_NOT_FINITE": 8,
    "DECLINATION_NOT_FINITE": 9,
    "VECTOR_NOT_FINITE": 10,
    "VECTOR_ZERO": 11,
    "POINT_NOT_FINITE": 12,
    "DISTANCE_NOT_FINITE": 13,
    "TENSOR_NOT_FINITE": 14,
    "AXES_NOT_FINITE": 15,
    "PARALLEL": 16,
    "NO_UNIQUE_POINT": 17,
    "POINT_ON_PLANE": 18,
    "APPARENT_DIP_UNDEFINED": 19,
    # spec 003
    "SEMI_ANGLE_NOT_FINITE": 20,
    "SEMI_ANGLE_OUT_OF_RANGE": 21,
    "FRICTION_ANGLE_NOT_FINITE": 22,
    "FRICTION_ANGLE_OUT_OF_RANGE": 23,
    "BEYOND_PROJECTION": 24,
    # spec 004
    "EMPTY_BLOCK": 25,
    "FLAT_BLOCK": 26,
    "UNBOUNDED_BLOCK": 27,
    "EMPTY_JOINT_PYRAMID": 28,
    "INFINITE_BLOCK": 29,
    "BLOCK_CODE_OUT_OF_RANGE": 30,
    "LENGTH_NOT_FINITE": 31,
    # spec 005
    "STRENGTH_MODEL_UNKNOWN": 32,
    "COHESION_INVALID": 33,
    "TENSILE_STRENGTH_INVALID": 34,
    "JRC_INVALID": 35,
    "JCS_INVALID": 36,
    "RESIDUAL_FRICTION_ANGLE_INVALID": 37,
    "POWER_A_INVALID": 38,
    "POWER_B_INVALID": 39,
    "POWER_D_INVALID": 40,
    "WAVINESS_INVALID": 41,
    "NORMAL_STRESS_NOT_FINITE": 42,
    "NORMAL_FORCE_NOT_FINITE": 43,
    "AREA_INVALID": 44,
    "MAX_ANGLE_INVALID": 45,
    "STRESS_RANGE_INVALID": 46,
    "WEIGHT_INVALID": 47,
    "FORCE_NOT_FINITE": 48,
    "SEISMIC_COEFFICIENT_INVALID": 49,
    "EXPOSED_FACE_NOT_FINITE": 50,
    "DESIGN_FS_INVALID": 51,
    "PRESSURE_UNREACHABLE": 52,
    "PRESSURE_NOT_REQUESTED": 53,
    "FAILURE_MODE_UNKNOWN": 54,
    # spec 007
    "POLYGON_NOT_FINITE": 55,
    "POLYGON_NOT_PLANAR": 56,
    "POLYGON_NOT_CONVEX": 57,
    "PRESSURE_NOT_FINITE": 58,
    "HU_INVALID": 59,
    "UNIT_WEIGHT_INVALID": 60,
    "WATER_ELEVATION_NOT_FINITE": 61,
    "POINTS_COLLINEAR": 62,
    "PRESSURE_NOT_LINEAR": 63,
    "OUTWARD_IN_PLANE": 64,
    # spec 008
    "BOLT_TYPE_UNKNOWN": 65,
    "BOLT_PARAMETER_INVALID": 66,
    "BOLT_TABLE_INVALID": 67,
    "BOLT_LENGTH_INVALID": 68,
    "EFFICIENCY_METHOD_UNKNOWN": 69,
    "BOLT_MISSES_BLOCK": 70,
    "BOLT_NOT_FROM_FREE_FACE": 71,
    "BOLT_ENDS_INSIDE": 72,
    "BOLT_NOT_THROUGH_JOINT": 73,
    "SHOTCRETE_INVALID": 74,
    "SUPPORT_PRESSURE_INVALID": 75,
    "FACE_KIND_UNKNOWN": 76,
    "EDGE_LENGTH_INVALID": 77,
    # spec 009
    "FACTOR_INVALID": 78,
    "LOAD_ACTION_UNKNOWN": 79,
    "LOAD_EFFECT_UNKNOWN": 80,
    "STRENGTH_FACTOR_INVALID": 81,
    # spec 010
    "DISTRIBUTION_UNKNOWN": 82,
    "DISTRIBUTION_PARAMETER_NOT_FINITE": 83,
    "RELATIVE_LIMIT_NEGATIVE": 84,
    "STANDARD_DEVIATION_INVALID": 85,
    "MEAN_NOT_POSITIVE": 86,
    "TRIANGULAR_MODE_OUTSIDE": 87,
    "BETA_MOMENTS_INVALID": 88,
    "TRUNCATION_EMPTY": 89,
    "PROBABILITY_INVALID": 90,
    "FISHER_DISPERSION_INVALID": 91,
    "PERCENTILE_INVALID": 92,
    "HISTOGRAM_RANGE_INVALID": 93,
    "NOT_ENOUGH_VALUES": 94,
    # spec 011
    "ORIENTATION_NOT_NUMERIC": 95,
    "QUANTITY_INVALID": 96,
    "TRAVERSE_UNKNOWN": 97,
    "TRAVERSE_NOT_IMPORTED": 98,
    "DATA_FORMAT_UNKNOWN": 99,
    "ORIENTATION_NORMALIZED": 100,
    "SET_ID_INVALID": 101,
    "TRAVERSE_KIND_UNKNOWN": 102,
    "BIAS_ANGLE_INVALID": 103,
    "TERZAGHI_WEIGHT_INVALID": 104,
    "SCALE_CENTRE_OUTSIDE": 105,
    "SCALE_FACTOR_INVALID": 106,
    "SCALE_LIMIT_INVALID": 107,
    "FIT_UNDEFINED": 108,
    "SET_NAME_AMBIGUOUS": 109,
}


def test_the_code_values_are_fixed():
    assert {code.name: int(code) for code in Code} == CODE_VALUES


# ------------------------------------------------------------ T1: batches (RF-20)


def test_a_scalar_is_a_batch_of_one():
    (dip,), n = _batch.to_batch((30.0, 0))
    assert n == 1 and dip.shape == (1,) and dip.dtype == float
    (vector,), n = _batch.to_batch(([1, 2, 3], 1))
    assert n == 1 and vector.shape == (1, 3)


def test_a_scalar_spreads_over_a_batch():
    (azimuth, declination), n = _batch.to_batch(([10.0, 20.0, 30.0], 0), (5.0, 0))
    assert n == 3
    assert np.array_equal(declination, [5.0, 5.0, 5.0])
    (axes, vectors), n = _batch.to_batch((np.eye(3), 2), (np.ones((4, 3)), 1))
    assert n == 4 and axes.shape == (4, 3, 3) and vectors.shape == (4, 3)


def test_an_empty_batch_stays_empty():
    (dip, dip_direction), n = _batch.to_batch((np.empty(0), 0), (np.empty(0), 0))
    assert n == 0 and dip.shape == (0,) and dip_direction.shape == (0,)
    (vectors,), n = _batch.to_batch((np.empty((0, 3)), 1))
    assert n == 0 and vectors.shape == (0, 3)


def test_points_of_the_disc_have_two_components():
    # spec 003: a point of the stereonet is (x, y)
    (point,), n = _batch.to_batch(([0.5, 0.25], (2,)))
    assert n == 1 and point.shape == (1, 2)
    (points, empty), n = _batch.to_batch((np.zeros((4, 2)), (2,)), (np.zeros(4), ()))
    assert n == 4 and points.shape == (4, 2) and empty.shape == (4,)
    (points,), n = _batch.to_batch((np.empty((0, 2)), (2,)))
    assert n == 0 and points.shape == (0, 2)
    try:
        _batch.to_batch(([1.0, 2.0, 3.0], (2,)))
    except ValueError:
        return
    raise AssertionError("a point of three components should raise ValueError")


def test_incompatible_shapes_are_a_programming_error():
    for items in (
        (([1.0, 2.0], 0), ([1.0, 2.0, 3.0], 0)),   # two batch sizes
        (([1.0, 2.0], 1),),                         # a vector of two components
        ((np.ones((2, 2, 3)), 1),),                 # a batch with two dimensions
    ):
        try:
            _batch.to_batch(*items)
        except ValueError:
            continue
        raise AssertionError(f"{items} should raise ValueError")


def test_the_code_of_the_first_invalid_datum_wins():
    codes = _batch.Codes(4)
    codes.flag(np.array([True, False, False, True]), Code.DIP_NOT_FINITE)
    codes.flag(np.array([True, True, False, False]), Code.DIP_OUT_OF_RANGE)
    assert codes.code.tolist() == [1, 2, 0, 1]
    assert codes.valid.tolist() == [False, False, True, False]


def test_a_not_finite_datum_is_flagged_by_row():
    codes = _batch.Codes(3)
    vectors = np.array([[1.0, 0.0, 0.0], [np.nan, 0.0, 0.0], [0.0, np.inf, 1.0]])
    codes.not_finite(vectors, Code.VECTOR_NOT_FINITE)
    assert codes.code.tolist() == [0, Code.VECTOR_NOT_FINITE, Code.VECTOR_NOT_FINITE]


def test_the_invalid_cases_come_out_as_nan():
    codes = _batch.Codes(3)
    codes.flag(np.array([False, True, False]), Code.VECTOR_ZERO)
    values = codes.nan(np.arange(9.0).reshape(3, 3))
    assert np.isnan(values[1]).all() and not np.isnan(values[[0, 2]]).any()
    flags = codes.false(np.array([True, True, True]))
    assert flags.tolist() == [True, False, True]


# ------------------------------------------------------------ T13: every calculation of the spec (RF-20)


def _calculations():
    """(name, function, example) of every public calculation of spec 002."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.orientation."):
            module, _, attribute = entry.name.rpartition(".")
            yield entry.name, getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert len(list(_calculations())) == 43  # spec 002: 33; spec 003: 10


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(18)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg))) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    rng = np.random.default_rng(19)
    for name, function, example in _calculations():
        cases = [example(rng) for _ in range(5)]
        args = [np.stack([np.asarray(case[i], dtype=float) for case in cases]) for i in range(len(cases[0]))]
        args[0][2] = np.nan  # the first datum of the middle case
        batch = function(*args)
        assert not batch.valid[2] and batch.code[2] != Code.OK, name
        for field, value in zip(batch._fields, batch):
            if field in ("valid", "code"):
                continue
            row = np.asarray(value)[2]
            assert (np.isnan(row).all() if row.dtype.kind == "f" else not np.any(row)), (name, field, row)
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.allclose(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


def _best_of_three(function, *args) -> float:
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        function(*args)
        best = min(best, time.perf_counter() - start)
    return best


def test_a_million_normals_and_a_million_intersections_take_less_than_half_a_second_each():
    # spec 002, «Rendimiento»: the best of three, so that a busy processor does not fail the test
    rng = np.random.default_rng(20)
    n = 1_000_000
    dip, dip_direction = rng.uniform(0, 90, n), rng.uniform(0, 360, n)
    assert (seconds := _best_of_three(plane_normal, dip, dip_direction)) < 0.5, seconds
    n1 = plane_normal(dip, dip_direction).vector
    n2 = plane_normal(rng.uniform(0, 90, n), rng.uniform(0, 360, n)).vector
    assert (seconds := _best_of_three(intersection_line, n1, n2)) < 0.5, seconds
