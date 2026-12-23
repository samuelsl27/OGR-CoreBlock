# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, change of 2026-12-23: the force diagram of a bolt and the mark of its joint in space (RF-24 to
RF-26), against closed forms: the diagrams of RF-4 and RF-6 and plane geometry."""

from __future__ import annotations

import math

import numpy as np

from ogr_coreblock.orientation import Code
from ogr_coreblock.support import BoltFailure, BoltType, bolt_diagram, intersection_mark

AXES = np.eye(3)[[2, 0, 1]]  # the vertical first, then the East
HEAD, END = np.array([1.0, 2.0, 3.0]), np.array([6.0, 2.0, 3.0])  # 5 m towards the East


def _params(t=0.0, p=0.0, a=0.0, b=0.0):
    return np.array([t, p, a, b, np.inf, 0.0])


SWELLEX = _params(t=100.0, p=50.0, b=120.0)


def _heights(result, scale, k=0):
    starts, ends, _ = result.strokes(scale)
    return np.linalg.norm(ends[k, :-1] - result.base[k], axis=1)


def test_a_mechanically_anchored_bolt_is_a_horizontal_line_along_the_whole_bolt():
    result = bolt_diagram(BoltType.MECHANICAL, _params(100.0, 90.0, 80.0), HEAD, END, AXES)
    assert result.valid.all() and np.allclose(result.capacity, 80.0) and set(result.failure[0]) == {BoltFailure.PULLOUT}
    assert result.base.shape == (1, 41, 3) and np.allclose(result.base[0, 0], HEAD)
    assert np.linalg.norm(result.base[0, -1] - END) < 1e-5
    assert np.allclose(result.up, [[0.0, 0.0, 1.0]])
    starts, ends, failure = result.strokes(0.0125)  # 80 kN · 0.0125 m/kN = 1 m
    assert starts.shape == ends.shape == (1, 42, 3) and failure.shape == (1, 42)
    assert np.allclose(starts[0, 0], HEAD) and np.allclose(ends[0, 0], HEAD + [0.0, 0.0, 1.0])
    assert np.allclose(ends[0, 1:-1] - result.base[0, 1:], [0.0, 0.0, 1.0])
    assert np.allclose(ends[0, -1], result.base[0, -1]) and np.array_equal(ends[0, :-1], starts[0, 1:])  # one line


def test_a_swellex_strips_then_breaks_then_pulls_out():
    """min(P + B·x, T, B·(L − x)): it changes at x = (T − P)/B = 0.417 m and at L − T/B = 4.167 m."""

    result = bolt_diagram(BoltType.SWELLEX, SWELLEX, HEAD, END, AXES, samples=101)
    x = result.base[0, :, 0] - HEAD[0]
    assert np.allclose(result.capacity[0], np.minimum(np.minimum(50.0 + 120.0 * x, 100.0), 120.0 * (5.0 - x)), atol=1e-9)
    assert np.allclose(_heights(result, 0.01), 0.01 * result.capacity[0])
    modes = result.failure[0]
    changes = [(int(a), int(b), x[k + 1]) for k, (a, b) in enumerate(zip(modes, modes[1:])) if a != b]
    assert [c[:2] for c in changes] == [(BoltFailure.STRIPPING, BoltFailure.TENSILE),
                                        (BoltFailure.TENSILE, BoltFailure.PULLOUT)]
    assert abs(changes[0][2] - 50.0 / 120.0) <= 0.05 and abs(changes[1][2] - (5.0 - 100.0 / 120.0)) <= 0.05


def test_the_mode_a_bolt_acts_with_changes_its_diagram_only_in_shear_and_compression():
    acting = [BoltFailure.NONE, BoltFailure.SHEAR, BoltFailure.COMPRESSION, BoltFailure.PULLOUT]
    result = bolt_diagram(BoltType.SWELLEX, SWELLEX, HEAD, END, AXES, None, acting, [0.0, 40.0, 0.0, 70.0])
    assert result.valid.all()
    assert np.array_equal(result.capacity[1], np.full(41, 40.0)) and set(result.failure[1]) == {BoltFailure.SHEAR}
    assert np.array_equal(result.capacity[2], result.capacity[0]) and set(result.failure[2]) == {BoltFailure.COMPRESSION}
    assert np.array_equal(result.capacity[3], result.capacity[0]) and np.array_equal(result.failure[3], result.failure[0])


def test_the_diagram_is_square_to_the_bolt_in_its_plane_with_the_first_axis_that_gives_one():
    ends = np.array([[3.0, 0.0, 3.0], [0.0, 0.0, 4.0], [0.0, 2.0, 0.0]])
    up = bolt_diagram(BoltType.SIMPLE, _params(30.0), np.zeros(3), ends, AXES).up
    assert np.allclose(up[0], np.array([-1.0, 0.0, 1.0]) / math.sqrt(2.0))
    assert np.allclose(up[1], [1.0, 0.0, 0.0])  # along the vertical: the East
    assert np.allclose(up[2], [0.0, 0.0, 1.0])
    # the order of the axes and their length: only the first counts, and not how long it is
    turned = bolt_diagram(BoltType.SIMPLE, _params(30.0), np.zeros(3), ends, AXES[[1, 0, 2]] * 7.0).up
    assert np.allclose(turned[2], [1.0, 0.0, 0.0])


def test_the_number_of_points_and_the_scale_move_the_strokes():
    few = bolt_diagram(BoltType.SWELLEX, SWELLEX, HEAD, END, AXES, samples=5)
    assert few.capacity.shape == (1, 5) and few.strokes(1.0)[0].shape == (1, 6, 3)
    assert np.allclose(_heights(few, 0.02), 2.0 * _heights(few, 0.01))
    two = bolt_diagram(BoltType.SWELLEX, SWELLEX, HEAD, [END, END], AXES)
    assert np.allclose(_heights(two, [0.01, 0.03], 1), 3.0 * _heights(two, [0.01, 0.03], 0))
    try:
        bolt_diagram(BoltType.SWELLEX, SWELLEX, HEAD, END, AXES, samples=1)
    except ValueError:
        return
    raise AssertionError("a diagram of one point was drawn")


def test_what_cannot_be_drawn_says_why_and_leaves_the_rest():
    heads = np.tile(HEAD, (6, 1))
    ends = np.tile(END, (6, 1))
    ends[1] = HEAD
    ends[2, 0] = np.nan
    params = np.tile(SWELLEX, (6, 1))
    params[3, 0] = -1.0
    axes = np.tile(AXES, (6, 1, 1))
    axes[4] = [[1.0, 0.0, 0.0]] * 3  # all along the bolt
    result = bolt_diagram(BoltType.SWELLEX, params, heads, ends, axes, None, [0, 0, 0, 0, 0, BoltFailure.SHEAR],
                          [0.0, 0.0, 0.0, 0.0, 0.0, np.nan])
    assert result.valid.tolist() == [True] + [False] * 5
    assert result.code[1] == Code.VECTOR_ZERO and result.code[2] == Code.VECTOR_NOT_FINITE
    assert result.code[3] == bolt_diagram(BoltType.SWELLEX, params[3], HEAD, END, AXES).code[0] != Code.OK
    assert result.code[4] == Code.VECTOR_ZERO and result.code[5] != Code.OK
    assert np.isnan(result.strokes(1.0)[0][1:]).all() and np.isfinite(result.strokes(1.0)[0][0]).all()


def test_the_mark_is_a_cross_where_the_bolt_leaves_its_block():
    result = intersection_mark(HEAD, END, 1.5, AXES * 3.0)
    assert result.valid.all() and np.allclose(result.point, [[2.5, 2.0, 3.0]])
    assert np.allclose(result.ends[0] - result.starts[0], 0.04 * 5.0 * AXES)
    assert np.allclose(0.5 * (result.starts + result.ends), result.point[:, None])
    larger = intersection_mark(HEAD, END, 1.5, AXES, 0.1)
    assert np.allclose(larger.ends[0] - larger.starts[0], 0.5 * AXES)
    beyond = intersection_mark(HEAD, END, [5.0, 5.1, -0.1], AXES)
    assert beyond.valid.tolist() == [True, False, False] and beyond.code[1] == Code.BOLT_LENGTH_INVALID


def test_every_failure_mode_has_a_colour_of_its_own():
    from ogr_coreblock.colours import BOLT_FAILURE_COLOURS

    assert set(BOLT_FAILURE_COLOURS) == set(BoltFailure) and len(set(BOLT_FAILURE_COLOURS.values())) == len(BoltFailure)
    assert BOLT_FAILURE_COLOURS[BoltFailure.TENSILE] == "#e00000"
