# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002: operations on planes and lines (RF-11 to RF-17, RF-21).

The external reference cases are in ``test_orientation_validation.py``; here are the closed-form
cases, the edges and the identities.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import (
    DEFAULT_TOL_DEG,
    ON_PLANE_TOL_M,
    Code,
    angle_between_lines,
    angle_between_planes,
    angle_line_plane,
    apparent_dip,
    intersection_line,
    normal_towards,
    plane_equation,
    plane_normal,
    project_on_plane,
    three_plane_point,
)

# ------------------------------------------------------------ T6: plane through a point, normal towards a point, projection


def test_the_equation_of_a_plane_through_a_point():
    # RF-11: n · x = d with n the canonical normal of RF-4, whatever the normal given
    result = plane_equation([[0.0, 0.0, -2.0], [1.0, 0.0, 0.0]], [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    assert np.allclose(result.normal, [[0, 0, 1], [1, 0, 0]]) and np.allclose(result.d, [3.0, 4.0])
    rng = np.random.default_rng(7)
    normals = plane_normal(rng.uniform(0, 90, 500), rng.uniform(0, 360, 500)).vector
    points = rng.uniform(-100, 100, (500, 3))
    equation = plane_equation(normals, points)
    assert np.allclose(np.einsum("ij,ij->i", equation.normal, points), equation.d, rtol=0, atol=1e-9)
    assert np.allclose(equation.normal, normals, rtol=0, atol=1e-15)


def test_the_equation_rejects_a_null_normal_or_a_point_that_is_not_finite():
    result = plane_equation([[0.0, 0.0, 0.0], [0.0, 0.0, 1.0]], [[0.0, 0.0, 0.0], [np.nan, 0.0, 0.0]])
    assert result.code.tolist() == [Code.VECTOR_ZERO, Code.POINT_NOT_FINITE]
    assert np.isnan(result.d).all() and np.isnan(result.normal).all()


def test_the_normal_turned_towards_a_point():
    # RF-21: the normal of RF-4 or its opposite, the one with n · P > d
    normal = [[0.0, 0.0, 1.0], [0.0, 0.0, 1.0], [0.0, 0.0, 2.0], [0.0, 0.0, -1.0]]
    d = [0.0, 0.0, 0.0, -3.0]  # the last one is the plane z = 3 given with its normal down
    point = [[0.0, 0.0, 5.0], [1.0, 1.0, -2.0], [7.0, 7.0, 0.1], [0.0, 0.0, 10.0]]
    result = normal_towards(normal, d, point)
    assert np.allclose(result.vector, [[0, 0, 1], [0, 0, -1], [0, 0, 1], [0, 0, 1]])
    assert result.valid.all()


def test_a_point_on_the_plane_leaves_the_normal_undetermined():
    # RF-21: |n · P − d| <= 1e-9 m
    assert ON_PLANE_TOL_M == 1e-9
    result = normal_towards([0.0, 0.0, 1.0], 0.0, [[0.0, 0.0, 0.5e-9], [0.0, 0.0, -0.5e-9], [0.0, 0.0, 2e-9]])
    assert result.code.tolist() == [Code.POINT_ON_PLANE, Code.POINT_ON_PLANE, Code.OK]
    assert np.isnan(result.vector[:2]).all() and result.vector[2].tolist() == [0.0, 0.0, 1.0]


def test_the_tangential_and_normal_components_of_a_vector():
    # RF-17
    result = project_on_plane([[3.0, 4.0, 5.0], [0.0, 0.0, 0.0]], [[0.0, 0.0, 2.0], [1.0, 0.0, 0.0]])
    assert np.allclose(result.tangential, [[3, 4, 0], [0, 0, 0]]) and np.allclose(result.normal, [[0, 0, 5], [0, 0, 0]])
    rng = np.random.default_rng(8)
    vectors, normals = rng.normal(size=(500, 3)), rng.normal(size=(500, 3))
    parts = project_on_plane(vectors, normals)
    assert np.allclose(parts.tangential + parts.normal, vectors, rtol=0, atol=1e-14)
    assert np.allclose(np.einsum("ij,ij->i", parts.tangential, normals), 0.0, rtol=0, atol=1e-13)


def test_the_projection_rejects_bad_data_with_its_code():
    result = project_on_plane([[np.nan, 0.0, 0.0], [1.0, 0.0, 0.0]], [[0.0, 0.0, 1.0], [0.0, 0.0, 0.0]])
    assert result.code.tolist() == [Code.VECTOR_NOT_FINITE, Code.VECTOR_ZERO]


# ------------------------------------------------------------ T7: apparent dip (RF-12)


def test_the_apparent_dip_in_closed_form():
    # tan ψ = tan δ cos(α − β): the true dip along α, 0 along the strike, −δ against the dip
    rng = np.random.default_rng(9)
    dip, dip_direction = rng.uniform(0, 89, 300), rng.uniform(0, 360, 300)
    for offset, expected in ((0.0, dip), (90.0, 0.0 * dip), (-90.0, 0.0 * dip), (180.0, -dip)):
        result = apparent_dip(dip, dip_direction, dip_direction + offset)
        assert np.allclose(result.angle, expected, rtol=0, atol=1e-12), offset
    middle = apparent_dip(30.0, 0.0, 60.0).angle[0]
    assert np.isclose(np.tan(np.radians(middle)), np.tan(np.radians(30.0)) * 0.5, rtol=1e-14)


def test_a_vertical_plane_along_its_strike_has_no_apparent_dip():
    result = apparent_dip([90.0, 90.0, 90.0, 90.0, 90.0], [30.0, 30.0, 30.0, 30.0, 37.3],
                          [30.0, 210.0, 120.0, 300.0, 127.3])
    assert np.allclose(result.angle[:2], [90.0, -90.0], rtol=0, atol=1e-12)
    assert result.code.tolist() == [Code.OK, Code.OK] + [Code.APPARENT_DIP_UNDEFINED] * 3
    assert np.isnan(result.angle[2:]).all()


def test_one_direction_serves_a_batch_of_planes():
    result = apparent_dip([10.0, 20.0, 30.0], [0.0, 0.0, 0.0], 0.0)
    assert np.allclose(result.angle, [10.0, 20.0, 30.0], rtol=0, atol=1e-12)


def test_the_apparent_dip_rejects_bad_data_with_its_code():
    result = apparent_dip([95.0, 30.0, 30.0], [0.0, np.nan, 0.0], [0.0, 0.0, np.inf])
    assert result.code.tolist() == [Code.DIP_OUT_OF_RANGE, Code.DIP_DIRECTION_NOT_FINITE, Code.AZIMUTH_NOT_FINITE]


# ------------------------------------------------------------ T8: line of intersection (RF-13, RF-14)


def _raises_value_error(function, *args, **kwargs) -> bool:
    try:
        function(*args, **kwargs)
    except ValueError:
        return True
    return False


def test_the_line_of_intersection_is_perpendicular_to_both_normals_and_points_down():
    rng = np.random.default_rng(10)
    n1 = plane_normal(rng.uniform(5, 85, 1000), rng.uniform(0, 360, 1000)).vector
    n2 = plane_normal(rng.uniform(5, 85, 1000), rng.uniform(0, 360, 1000)).vector
    result = intersection_line(n1, n2)
    ok = result.valid
    assert ok.mean() > 0.99
    assert np.allclose(np.einsum("ij,ij->i", result.vector[ok], n1[ok]), 0.0, rtol=0, atol=1e-14)
    assert np.allclose(np.einsum("ij,ij->i", result.vector[ok], n2[ok]), 0.0, rtol=0, atol=1e-14)
    assert np.allclose(np.linalg.norm(result.vector[ok], axis=1), 1.0, rtol=0, atol=1e-15)
    assert (result.vector[ok, 2] <= 1e-12).all() and (result.plunge[ok] >= -1e-9).all()
    swapped = intersection_line(n2, n1)  # the order does not change a line that points down
    assert np.allclose(swapped.vector[ok], result.vector[ok], rtol=0, atol=1e-13)


def test_planes_of_equal_strike_meet_in_a_horizontal_line_with_trend_below_180():
    # RF-13: a horizontal intersection has its trend in [0°, 180°), in both orders
    for (a, b), trend in ((((30.0, 90.0), (60.0, 270.0)), 0.0), (((30.0, 135.0), (60.0, 315.0)), 45.0),
                          (((20.0, 10.0), (50.0, 10.0)), 100.0)):
        n1, n2 = plane_normal(*a).vector, plane_normal(*b).vector
        for first, second in ((n1, n2), (n2, n1)):
            result = intersection_line(first, second)
            assert np.allclose([result.trend[0], result.plunge[0]], [trend, 0.0], rtol=0, atol=1e-9), (a, b)


def test_the_angular_tolerance_moves_the_result():
    # RF-14 and rule 7: two planes 0.5° apart meet with the default tolerance, not with tol = 1°
    assert DEFAULT_TOL_DEG == 1e-4
    n1, n2 = plane_normal(30.0, 0.0).vector, plane_normal(30.5, 0.0).vector
    assert intersection_line(n1, n2).valid.all()
    tight = intersection_line(n1, n2, tol=1.0)
    assert tight.code.tolist() == [Code.PARALLEL] and np.isnan(tight.trend).all()


def test_an_invalid_tolerance_is_a_programming_error():
    n = plane_normal(30.0, 0.0).vector
    for tol in (-1.0, np.nan, 90.0):
        assert _raises_value_error(intersection_line, n, n, tol=tol), tol


def test_parallel_planes_do_not_stop_the_batch():
    n1 = plane_normal([60.0, 40.0, 60.0], [30.0, 100.0, 150.0]).vector
    n2 = plane_normal([60.0, 40.0, 60.0], [270.0, 100.0, 270.0]).vector  # the middle pair: one plane
    batch = intersection_line(n1, n2)
    assert batch.code.tolist() == [Code.OK, Code.PARALLEL, Code.OK]
    for i in (0, 2):
        alone = intersection_line(n1[i], n2[i])
        assert np.allclose(batch.vector[i], alone.vector[0]) and batch.trend[i] == alone.trend[0]
    exact = intersection_line([0.0, 0.0, 1.0], [0.0, 0.0, -2.0], tol=0.0)
    assert exact.code.tolist() == [Code.PARALLEL]


def test_the_intersection_of_two_vertical_planes_is_vertical():
    result = intersection_line(plane_normal(90.0, 0.0).vector, plane_normal(90.0, 90.0).vector)
    assert result.vector[0].tolist() == [0.0, 0.0, -1.0] and result.plunge[0] == 90.0


# ------------------------------------------------------------ T9: point common to three planes (RF-15)


def test_the_point_of_three_planes_in_closed_form():
    result = three_plane_point([[[1.0, 0, 0], [0, 2.0, 0], [0, 0, -1.0]]], [[1.0, 4.0, -3.0]])
    assert np.allclose(result.point, [[1.0, 2.0, 3.0]], rtol=0, atol=1e-15) and result.valid.all()


def test_the_point_of_three_planes_satisfies_the_three_equations():
    rng = np.random.default_rng(11)
    n = 2000
    normals = np.stack([plane_normal(rng.uniform(0, 90, n), rng.uniform(0, 360, n)).vector for _ in range(3)], axis=1)
    normals *= rng.uniform(0.5, 3.0, (n, 3, 1))  # any length
    point = rng.uniform(-200, 200, (n, 3))
    ds = np.einsum("nij,nj->ni", normals, point)
    result = three_plane_point(normals, ds)
    ok = result.valid
    assert ok.mean() > 0.99
    residual = np.einsum("nij,nj->ni", normals[ok], result.point[ok]) - ds[ok]
    assert np.abs(residual / np.linalg.norm(normals[ok], axis=2)).max() <= 1e-9


def test_three_planes_without_a_single_point():
    # two parallel planes; three planes through one line (a prism)
    s = np.sqrt(0.5)
    normals = [[[0, 0, 1.0], [0, 0, 2.0], [1.0, 0, 0]], [[1.0, 0, 0], [0, 1.0, 0], [s, s, 0]]]
    result = three_plane_point(normals, [[0.0, 1.0, 0.0], [0.0, 0.0, 0.0]])
    assert result.code.tolist() == [Code.NO_UNIQUE_POINT] * 2 and np.isnan(result.point).all()


def test_the_angular_tolerance_moves_the_point_of_three_planes():
    # rule 7: the third plane 0.5° away from the line of the other two
    c, s = np.cos(np.radians(0.5)), np.sin(np.radians(0.5))
    normals = [[[1.0, 0, 0], [0, 1.0, 0], [c * np.sqrt(0.5), c * np.sqrt(0.5), s]]]
    assert three_plane_point(normals, [[1.0, 1.0, 1.0]]).valid.all()
    assert three_plane_point(normals, [[1.0, 1.0, 1.0]], tol=1.0).code.tolist() == [Code.NO_UNIQUE_POINT]


def test_a_singular_case_does_not_change_the_others():
    normals = np.array([[[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]], [[1.0, 0, 0], [2.0, 0, 0], [0, 0, 1.0]],
                        [[0, 0, 1.0], [0, 1.0, 1.0], [1.0, 1.0, 1.0]]])
    ds = np.array([[1.0, 2.0, 3.0], [0.0, 0.0, 0.0], [5.0, 6.0, 7.0]])
    batch = three_plane_point(normals, ds)
    assert batch.code.tolist() == [Code.OK, Code.NO_UNIQUE_POINT, Code.OK]
    for i in (0, 2):
        assert np.array_equal(batch.point[i], three_plane_point(normals[i], ds[i]).point[0])


def test_the_point_of_three_planes_rejects_bad_data_with_its_code():
    good = [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]
    normals = [[[0, 0, 0.0], [0, 1.0, 0], [0, 0, 1.0]], [[np.nan, 0, 0], [0, 1.0, 0], [0, 0, 1.0]], good]
    result = three_plane_point(normals, [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, np.nan, 0.0]])
    assert result.code.tolist() == [Code.VECTOR_ZERO, Code.VECTOR_NOT_FINITE, Code.DISTANCE_NOT_FINITE]


# ------------------------------------------------------------ T10: angles (RF-16)


def test_the_angles_stay_in_their_ranges():
    rng = np.random.default_rng(12)
    a, b = rng.normal(size=(2000, 3)), rng.normal(size=(2000, 3))
    planes = angle_between_planes(a, b).angle
    lines = angle_between_lines(a, b).angle
    vectors = angle_between_lines(a, b, directed=True).angle
    line_plane = angle_line_plane(a, b).angle
    assert planes.min() >= 0 and planes.max() <= 90 and lines.min() >= 0 and lines.max() <= 90
    assert vectors.min() >= 0 and vectors.max() <= 180 and vectors.max() > 90
    assert line_plane.min() >= 0 and line_plane.max() <= 90
    assert np.allclose(planes, lines, rtol=0, atol=1e-12)  # planes: the angle between their normals
    assert np.allclose(line_plane, 90.0 - lines, rtol=0, atol=1e-9)


def test_the_sense_of_the_lines_moves_the_angle():
    # rule 7: with sense, [0°, 180°]; without, [0°, 90°]
    c, s = np.cos(np.radians(120.0)), np.sin(np.radians(120.0))
    a, b = [[1.0, 0, 0], [1.0, 0, 0]], [[-2.0, 0, 0], [c, s, 0]]
    assert np.allclose(angle_between_lines(a, b, directed=True).angle, [180.0, 120.0], rtol=0, atol=1e-12)
    assert np.allclose(angle_between_lines(a, b).angle, [0.0, 60.0], rtol=0, atol=1e-12)


def test_the_angle_between_two_planes():
    result = angle_between_planes(plane_normal([30.0, 30.0, 90.0], [0.0, 180.0, 0.0]).vector,
                                  plane_normal([30.0, 30.0, 90.0], [0.0, 0.0, 90.0]).vector)
    assert np.allclose(result.angle, [0.0, 60.0, 90.0], rtol=0, atol=1e-12)


def test_the_angle_between_a_line_and_a_plane():
    normal = [0.0, 0.0, 1.0]
    result = angle_line_plane([[1.0, 1.0, 0.0], [0.0, 0.0, -3.0], [1.0, 0.0, -1.0]], normal)
    assert np.allclose(result.angle, [0.0, 90.0, 45.0], rtol=0, atol=1e-12)


def test_angles_keep_their_precision_near_zero():
    # atan2 and not arccos: arccos(cos 1e-9°) is 0
    epsilon = np.radians(1e-9)
    found = angle_between_lines([1.0, 0, 0], [np.cos(epsilon), np.sin(epsilon), 0.0], directed=True).angle[0]
    assert abs(found - 1e-9) <= 1e-6 * 1e-9, found


def test_the_angles_reject_bad_data_with_its_code():
    for function in (angle_between_planes, angle_between_lines, angle_line_plane):
        result = function([[0.0, 0, 0], [np.nan, 0, 0]], [[1.0, 0, 0], [1.0, 0, 0]])
        assert result.code.tolist() == [Code.VECTOR_ZERO, Code.VECTOR_NOT_FINITE], function
