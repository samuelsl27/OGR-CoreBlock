# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002: local axes defined by a line (RF-18, RF-19).

The external reference case (the theory manual of the tunnel reference program) is in
``test_orientation_validation.py``; here are the closed-form cases and the identities.
"""

from __future__ import annotations

import numpy as np

import ogr_coreblock.orientation.frames as frames
from ogr_coreblock.orientation import (
    Code,
    lines_from_local,
    lines_to_local,
    local_axes,
    planes_from_local,
    planes_to_local,
    points_to_global,
    points_to_local,
    tensors_to_global,
    tensors_to_local,
    vectors_to_global,
    vectors_to_local,
)

EAST, NORTH, UP = np.eye(3)

# ------------------------------------------------------------ T11: the matrix, vectors and points (RF-18)


def test_the_local_axes_in_closed_form():
    # rows X, Y, Z in the global axes (I-003, RF-2: X right, Y up or towards the trend, Z to the viewer)
    axes = local_axes([0.0, 0.0, 90.0], [0.0, 90.0, 0.0]).axes
    assert axes[0].tolist() == [EAST.tolist(), UP.tolist(), (-NORTH).tolist()]     # 000/00: East, up, South
    assert axes[1].tolist() == [EAST.tolist(), NORTH.tolist(), UP.tolist()]        # 000/90: a shaft, plan view
    assert axes[2].tolist() == [(-NORTH).tolist(), UP.tolist(), (-EAST).tolist()]  # 090/00: South, up, West


def test_the_local_axes_are_a_right_handed_rotation_with_x_horizontal():
    rng = np.random.default_rng(13)
    trend = np.concatenate([rng.uniform(0, 360, 2000), [0.0, 359.0, 123.0]])
    plunge = np.concatenate([rng.uniform(-90, 90, 2000), [90.0, -90.0, 90.0]])
    axes = local_axes(trend, plunge).axes
    assert np.allclose(np.einsum("nij,nkj->nik", axes, axes), np.eye(3), rtol=0, atol=1e-14)
    assert np.allclose(np.linalg.det(axes), 1.0, rtol=0, atol=1e-14)
    assert np.abs(axes[:, 0, 2]).max() == 0.0  # X is horizontal
    # Z runs along the line, against its trend: Z = −(line vector)
    c, s = np.cos(np.radians(plunge)), np.sin(np.radians(plunge))
    line = np.stack([c * np.sin(np.radians(trend)), c * np.cos(np.radians(trend)), -s], axis=1)
    assert np.allclose(axes[:, 2], -line, rtol=0, atol=1e-14)


def test_a_shaft_keeps_its_trend():
    # RF-18: built from (t, p) as given, the trend of a vertical axis still orients Y
    axes = local_axes([0.0, 90.0], [90.0, 90.0]).axes
    assert np.allclose(axes[0, 1], NORTH, rtol=0, atol=1e-15) and np.allclose(axes[1, 1], EAST, rtol=0, atol=1e-15)


def test_vectors_to_local_and_back():
    rng = np.random.default_rng(14)
    axes = local_axes(rng.uniform(0, 360, 1000), rng.uniform(0, 90, 1000)).axes
    vectors = rng.normal(size=(1000, 3)) * 50.0
    local = vectors_to_local(axes, vectors)
    assert np.allclose(np.linalg.norm(local.vector, axis=1), np.linalg.norm(vectors, axis=1), rtol=1e-14)
    assert np.allclose(vectors_to_global(axes, local.vector).vector, vectors, rtol=0, atol=1e-12)
    east = vectors_to_local(local_axes(0.0, 0.0).axes, [[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]]).vector
    assert np.allclose(east, [[1, 0, 0], [0, 1, 0], [0, 0, -1]], rtol=0, atol=1e-15)


def test_points_to_local_and_back_with_an_origin():
    rng = np.random.default_rng(15)
    axes = local_axes(rng.uniform(0, 360, 1000), rng.uniform(0, 90, 1000)).axes
    origin = rng.uniform(-1e5, 1e5, (1000, 3))
    points = origin + rng.uniform(-100, 100, (1000, 3))
    local = points_to_local(axes, origin, points)
    assert np.allclose(points_to_global(axes, origin, local.point).point, points, rtol=0, atol=1e-9)
    here = points_to_local(local_axes(0.0, 0.0).axes, [100.0, 200.0, 50.0], [[101.0, 199.0, 53.0]]).point
    assert np.allclose(here, [[1.0, 3.0, 1.0]], rtol=0, atol=1e-12)  # East 1, up 3, South 1


def test_local_axes_reject_bad_data_with_its_code():
    result = local_axes([0.0, np.nan, 0.0], [95.0, 0.0, np.inf])
    assert result.code.tolist() == [Code.PLUNGE_OUT_OF_RANGE, Code.TREND_NOT_FINITE, Code.PLUNGE_NOT_FINITE]
    assert np.isnan(result.axes).all()
    good = local_axes(0.0, 0.0).axes[0]
    vectors = vectors_to_local([np.full((3, 3), np.nan), good], [[1.0, 0, 0], [np.nan, 0, 0]])
    assert vectors.code.tolist() == [Code.AXES_NOT_FINITE, Code.VECTOR_NOT_FINITE]
    points = points_to_local(good, [[0.0, 0, np.nan], [0.0, 0, 0]], [[1.0, 0, 0], [np.inf, 0, 0]])
    assert points.code.tolist() == [Code.POINT_NOT_FINITE, Code.POINT_NOT_FINITE]


# ------------------------------------------------------------ T12: tensors, orientations and the documentation (RF-18, RF-19)


def _symmetric(rng, n):
    a = rng.normal(size=(n, 3, 3)) * 10.0
    return a + np.swapaxes(a, 1, 2)


def test_a_tensor_keeps_its_trace_and_its_eigenvalues():
    rng = np.random.default_rng(16)
    axes = local_axes(rng.uniform(0, 360, 500), rng.uniform(0, 90, 500)).axes
    tensors = _symmetric(rng, 500)
    local = tensors_to_local(axes, tensors).tensor
    assert np.allclose(np.trace(local, axis1=1, axis2=2), np.trace(tensors, axis1=1, axis2=2), rtol=0, atol=1e-11)
    assert np.allclose(np.linalg.eigvalsh(local), np.linalg.eigvalsh(tensors), rtol=0, atol=1e-11)
    assert np.allclose(tensors_to_global(axes, local).tensor, tensors, rtol=0, atol=1e-12)


def test_a_tensor_with_the_axis_000_00_is_permuted_as_the_axes():
    # global (East, North, up) -> local (East, up, South): a, b, c, d, e, f below
    a, b, c, d, e, f = 1.0, 2.0, 3.0, 0.4, 0.5, 0.6
    sigma = [[a, d, e], [d, b, f], [e, f, c]]
    expected = [[a, e, -d], [e, c, -f], [-d, -f, b]]
    local = tensors_to_local(local_axes(0.0, 0.0).axes, sigma).tensor[0]
    assert np.allclose(local, expected, rtol=0, atol=1e-15)


def test_planes_and_lines_to_local_and_back():
    rng = np.random.default_rng(17)
    axes = local_axes(rng.uniform(0, 360, 1000), rng.uniform(0, 90, 1000)).axes
    dip, dip_direction = rng.uniform(1, 89, 1000), rng.uniform(0, 360, 1000)
    plane = planes_from_local(axes, planes_to_local(axes, dip, dip_direction).vector)
    assert np.allclose(plane.dip, dip, rtol=0, atol=1e-12)
    assert np.allclose((plane.dip_direction - dip_direction + 180) % 360 - 180, 0.0, rtol=0, atol=1e-12)
    trend, plunge = rng.uniform(0, 360, 1000), rng.uniform(-89, 89, 1000)
    line = lines_from_local(axes, lines_to_local(axes, trend, plunge).vector)
    assert np.allclose(line.plunge, plunge, rtol=0, atol=1e-12)
    assert np.allclose((line.trend - trend + 180) % 360 - 180, 0.0, rtol=0, atol=1e-12)


def test_the_trend_of_a_shaft_changes_the_local_orientations():
    # RF-18: with plunge 90° the trend still orients the section
    axes = local_axes([0.0, 90.0], [90.0, 90.0]).axes
    normals = planes_to_local(axes, [60.0, 60.0], [0.0, 0.0]).vector
    assert not np.allclose(normals[0], normals[1])
    assert np.allclose(normals[0], [0.0, np.sin(np.radians(60.0)), 0.5], rtol=0, atol=1e-15)


def test_orientations_to_local_reject_bad_data_with_its_code():
    good = local_axes(0.0, 0.0).axes[0]
    assert planes_to_local(good, [95.0], [0.0]).code.tolist() == [Code.DIP_OUT_OF_RANGE]
    assert lines_to_local([np.full((3, 3), np.nan)], [0.0], [0.0]).code.tolist() == [Code.AXES_NOT_FINITE]
    assert planes_from_local(good, [[0.0, 0.0, 0.0]]).code.tolist() == [Code.VECTOR_ZERO]
    assert tensors_to_local(good, [np.full((3, 3), np.inf)]).code.tolist() == [Code.TENSOR_NOT_FINITE]


def test_the_frames_module_documents_each_programs_axes():
    # RF-19: the convention of each program, written where the rotation is
    doc = frames.__doc__
    for words in ("OGR InfraBlock", "I-003", "OGR SupraBlock", "S-002", "X = (cos t, −sin t, 0)",
                  "Y = (sin p · sin t, sin p · cos t, cos p)", "Z = (−cos p · sin t, −cos p · cos t, sin p)",
                  "right-handed", "origin"):
        assert words in doc, words
