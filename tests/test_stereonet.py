# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003: the stereographic projection, geometry only (RF-1 to RF-18).

The external reference cases are in ``test_stereonet_validation.py``; here are the closed-form
cases, the edges, the identities, the options (rule 7) and the performance.
"""

from __future__ import annotations

import time

import numpy as np

from ogr_coreblock.orientation import (
    Code,
    angle_between_lines,
    azimuth_line,
    border_point,
    friction_cone,
    great_circle,
    great_circle_arc,
    intersection_line,
    line_vector,
    net,
    plane_normal,
    pole_from_plane,
    project,
    small_circle,
    small_circle_arc,
    unproject,
)

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_the_projection_is_fast_enough",
)

S2 = np.sqrt(2.0)


def _raises_value_error(function, *args, **kwargs) -> bool:
    try:
        function(*args, **kwargs)
    except ValueError:
        return True
    return False


def _line(trend, plunge):
    return line_vector(trend, plunge).vector


def _finite(curve: np.ndarray) -> np.ndarray:
    """The points of one curve (M, 2) without the NaN separators."""

    return curve[~np.isnan(curve).any(axis=1)]


# ------------------------------------------------------------ T2: projection of a point (RF-1 to RF-5)


def test_the_radius_of_the_two_projections():
    # RF-2: vertical at the centre, horizontal on the border, 45° in between
    vectors = _line([0.0, 0.0, 0.0], [90.0, 0.0, 45.0])
    angle = project(vectors).point
    area = project(vectors, method="equal_area").point
    assert np.allclose(np.hypot(*angle.T), [0.0, 1.0, np.tan(np.radians(22.5))], rtol=0, atol=1e-12)
    assert np.allclose(np.hypot(*area.T), [0.0, 1.0, S2 * np.sin(np.radians(22.5))], rtol=0, atol=1e-12)


def test_north_is_up_and_east_is_right():
    # RF-1: x = r sin(trend), y = r cos(trend)
    points = project(_line([0.0, 90.0, 180.0, 270.0, 30.0], [0.0, 0.0, 0.0, 0.0, 40.0])).point
    r = np.tan(np.radians(25.0))
    expected = [[0, 1], [1, 0], [0, -1], [-1, 0], [r * 0.5, r * np.sqrt(3) / 2]]
    assert np.allclose(points, expected, rtol=0, atol=1e-12)


def test_the_upper_hemisphere_is_the_lower_turned_180_degrees():
    # RF-3: seen from above, North up, East right
    rng = np.random.default_rng(30)
    vectors = _line(rng.uniform(0, 360, 500), rng.uniform(0, 90, 500))
    for method in ("equal_angle", "equal_area"):
        lower = project(vectors, method=method).point
        upper = project(vectors, method=method, hemisphere="upper").point
        assert np.allclose(upper, -lower, rtol=0, atol=1e-12), method


def test_a_line_pointing_up_goes_to_its_opposite_or_is_marked():
    # RF-5: without sense, the opposite; keeping the sense, the same point and a mark
    up, down = _line(200.0, -30.0), _line(20.0, 30.0)
    assert np.allclose(project(up).point, project(down).point, rtol=0, atol=1e-12)
    assert not project(up).other_hemisphere[0]
    kept = project(np.vstack([up, down]), keep_sense=True)
    assert kept.other_hemisphere.tolist() == [True, False]
    assert np.allclose(kept.point[0], kept.point[1], rtol=0, atol=1e-12)
    upper = project(down, hemisphere="upper", keep_sense=True)
    assert upper.other_hemisphere.tolist() == [True]


def test_poles_and_intersections_project_with_their_codes():
    # RF-4: a case without intersection reaches the projection as NaN and keeps a code
    normals = plane_normal([60.0, 60.0], [30.0, 30.0]).vector
    lines = intersection_line(normals, plane_normal([60.0, 60.0], [270.0, 30.0]).vector)
    result = project(lines.vector)
    assert result.valid.tolist() == [True, False] and result.code[1] == Code.VECTOR_NOT_FINITE
    pole = pole_from_plane(50.0, 130.0)
    assert np.allclose(project(_line(pole.trend, pole.plunge)).point, project(-plane_normal(50.0, 130.0).vector).point)


def test_the_options_of_the_projection_move_the_point_and_unknown_ones_are_errors():
    # rule 7 and RF-18
    v = _line(10.0, 40.0)
    assert not np.allclose(project(v).point, project(v, method="equal_area").point)
    assert not np.allclose(project(v).point, project(v, hemisphere="upper").point)
    assert _raises_value_error(project, v, method="wulff")
    assert _raises_value_error(project, v, hemisphere="both")


# ------------------------------------------------------------ T3: inverse projection (RF-6, RF-7)


def test_the_inverse_of_the_centre_and_of_the_border():
    result = unproject([[0.0, 0.0], [0.0, 1.0], [-1.0, 0.0]])
    assert result.vertical.tolist() == [True, False, False] and result.trend[0] == 0.0
    assert np.allclose(result.plunge, [90.0, 0.0, 0.0], rtol=0, atol=1e-12)
    assert np.allclose(result.trend[1:], [0.0, 270.0], rtol=0, atol=1e-12)
    assert not result.outside.any()


def test_inverse_after_projection_is_the_identity():
    rng = np.random.default_rng(31)
    vectors = _line(rng.uniform(0, 360, 2000), rng.uniform(0, 90, 2000))
    for method in ("equal_angle", "equal_area"):
        lower = unproject(project(vectors, method=method).point, method=method)
        assert angle_between_lines(lower.vector, vectors, directed=True).angle.max() <= 1e-10, method
        upper = unproject(project(vectors, method=method, hemisphere="upper").point, method=method,
                          hemisphere="upper")
        # in the upper net the point is the line that points up: the opposite of the vector
        assert angle_between_lines(upper.vector, -vectors, directed=True).angle.max() <= 1e-10, method


def test_outside_the_disc_is_the_other_hemisphere():
    # RF-7: the complete projection; the widget turns it with to_lower_hemisphere
    for method, r in (("equal_angle", 3.0), ("equal_area", 1.2)):
        result = unproject([[0.0, r]], method=method)
        assert result.outside.tolist() == [True] and result.plunge[0] < 0 and result.trend[0] == 0.0
    beyond = unproject([[0.0, 1.5], [0.0, S2]], method="equal_area")
    assert beyond.code.tolist() == [Code.BEYOND_PROJECTION, Code.OK]
    assert np.allclose(beyond.plunge[1], -90.0, rtol=0, atol=1e-6)


def test_the_inverse_rejects_a_point_that_is_not_finite():
    result = unproject([[np.nan, 0.0], [0.5, np.inf]])
    assert result.code.tolist() == [Code.POINT_NOT_FINITE] * 2 and not result.outside.any()


# ------------------------------------------------------------ T4: great circles (RF-8, RF-17)


def test_a_great_circle_is_made_of_lines_of_its_plane():
    rng = np.random.default_rng(32)
    normals = plane_normal(rng.uniform(1, 89, 50), rng.uniform(0, 360, 50)).vector
    for method in ("equal_angle", "equal_area"):
        curves = great_circle(normals, method=method).curve
        assert curves.shape == (50, 361 + 6, 2)
        for normal, curve in zip(normals, curves):
            lines = unproject(_finite(curve), method=method).vector
            off = np.abs(90.0 - angle_between_lines(lines, normal).angle)
            assert off.max() <= 1e-10 and np.hypot(*_finite(curve).T).max() <= 1.0 + 1e-12


def test_the_pole_is_90_degrees_from_its_great_circle():
    normal = plane_normal(35.0, 250.0).vector
    pole = unproject(project(normal).point).vector
    lines = unproject(_finite(great_circle(normal).curve[0])).vector
    assert np.allclose(angle_between_lines(lines, pole).angle, 90.0, rtol=0, atol=1e-10)


def test_vertical_and_horizontal_planes():
    vertical = _finite(great_circle(plane_normal(90.0, 90.0).vector).curve[0])
    assert np.allclose(vertical[:, 0], 0.0, rtol=0, atol=1e-12)  # strike N-S: the N-S diameter
    horizontal = _finite(great_circle(plane_normal(0.0, 0.0).vector).curve[0])
    assert np.allclose(np.hypot(*horizontal.T), 1.0, rtol=0, atol=1e-12)
    angles = np.degrees(np.arctan2(horizontal[:, 0], horizontal[:, 1])) % 360
    assert angles.min() <= 1e-9 and angles.max() >= 359.0 - 1e-9  # the whole border, every 1°


def test_the_step_moves_the_curve_and_a_bad_step_is_an_error():
    n = plane_normal(40.0, 10.0).vector
    assert great_circle(n, step=10.0).curve.shape == (1, 37 + 6, 2)
    assert great_circle(n, step=7.0).curve.shape == (1, 53 + 6, 2)  # ceil(360 / 7) + 1
    for step in (0.0, -1.0, np.nan):
        assert _raises_value_error(great_circle, n, step=step), step
    assert great_circle([0.0, 0.0, 0.0]).code.tolist() == [Code.VECTOR_ZERO]


# ------------------------------------------------------------ T5: exact circles in equal angle (RF-9)


def _off_circle(points, centre, radius):
    return np.abs(np.hypot(*(points - centre).T) - radius) / max(1.0, radius)


def test_the_polyline_lies_on_its_exact_circle():
    rng = np.random.default_rng(33)
    normals = plane_normal(rng.uniform(1, 89, 40), rng.uniform(0, 360, 40)).vector
    axes = _line(rng.uniform(0, 360, 40), rng.uniform(-90, 90, 40))
    theta = rng.uniform(1, 179, 40)
    for hemisphere in ("lower", "upper"):
        curves = great_circle(normals, hemisphere=hemisphere).curve
        arcs = great_circle_arc(normals, hemisphere=hemisphere)
        for curve, centre, radius, straight in zip(curves, arcs.centre, arcs.radius, arcs.straight):
            assert not straight and _off_circle(_finite(curve), centre, radius).max() <= 1e-9
        # a cone: the lines of the hemisphere drawn are on the circle of its axis; those of the other
        # hemisphere, drawn by their opposites, on the circle of the opposite axis (RF-9, RF-10)
        curves = small_circle(axes, theta, hemisphere=hemisphere).curve
        arcs = small_circle_arc(axes, theta, hemisphere=hemisphere)
        opposite = small_circle_arc(-axes, theta, hemisphere=hemisphere)
        checked = 0
        for curve, own, other in zip(curves, zip(*arcs[:3]), zip(*opposite[:3])):
            if own[2] or other[2]:
                continue
            points = _finite(curve)
            off = np.minimum(_off_circle(points, *own[:2]), _off_circle(points, *other[:2]))
            assert off.max() <= 1e-9
            checked += 1
        assert checked >= 35


def test_straight_projections_are_marked():
    vertical = great_circle_arc(plane_normal(90.0, 40.0).vector)
    assert vertical.straight.tolist() == [True] and np.isnan(vertical.centre).all() and vertical.valid.all()
    horizontal = great_circle_arc(plane_normal(0.0, 0.0).vector)
    assert np.allclose(horizontal.centre, [[0.0, 0.0]], atol=1e-12) and np.isclose(horizontal.radius[0], 1.0)
    through_zenith = small_circle_arc(_line(0.0, 30.0), 120.0)  # 30 + 120 - 180: the zenith is on it
    assert through_zenith.straight.tolist() == [True]


# ------------------------------------------------------------ T6: cones (RF-10, RF-17)


def test_special_semi_angles():
    a = _line(120.0, 50.0)
    point = _finite(small_circle(a, 0.0).curve[0])
    assert np.allclose(point, project(a).point, rtol=0, atol=1e-12)
    normal = plane_normal(40.0, 120.0 + 180.0).vector  # the plane whose normal is the axis
    as_cone = small_circle(normal, 90.0).curve
    assert np.allclose(as_cone, great_circle(normal).curve, equal_nan=True, rtol=0, atol=1e-12)
    same = _finite(small_circle(a, 30.0).curve[0])
    opposite = _finite(small_circle(a, 150.0).curve[0])
    distance = np.hypot(*(same[:, None, :] - opposite[None, :, :]).transpose(2, 0, 1)).min(axis=1)
    assert distance.max() <= 1e-9  # the same points (sampled from opposite ends of the turn)


def test_a_cone_across_the_horizon_is_split_at_the_border():
    curve = small_circle(_line(90.0, 0.0), 30.0).curve[0]  # a horizontal axis: half in each hemisphere
    gaps = np.where(np.isnan(curve).any(axis=1))[0]
    finite = _finite(curve)
    assert len(finite) > 300 and len(gaps) >= 2
    pieces = np.split(np.arange(len(curve)), gaps)
    ends = [curve[p[-1]] for p in pieces if len(p) and not np.isnan(curve[p[-1]]).any()]
    assert any(np.isclose(np.hypot(*end), 1.0, atol=1e-9) for end in ends)
    assert finite[:, 0].min() < -0.5 and finite[:, 0].max() > 0.5  # both sides, East and West


def test_a_semi_angle_out_of_range_is_rejected():
    result = small_circle(_line([0.0, 0.0, 0.0], [45.0, 45.0, 45.0]), [-1.0, 181.0, np.nan])
    assert result.code.tolist() == [Code.SEMI_ANGLE_OUT_OF_RANGE] * 2 + [Code.SEMI_ANGLE_NOT_FINITE]


def test_equal_area_keeps_areas():
    # RF-2 (spec 003, «Validación numérica»): uniform directions fall in a ring as its relative area
    rng = np.random.default_rng(34)
    v = rng.normal(size=(100_000, 3))
    v[:, 2] = -np.abs(v[:, 2])
    r = np.hypot(*project(v, method="equal_area").point.T)
    inside = np.mean((r >= 0.3) & (r < 0.6))
    expected = 0.6 ** 2 - 0.3 ** 2
    sigma = np.sqrt(expected * (1 - expected) / len(v))
    assert abs(inside - expected) <= 3 * sigma, (inside, expected)


# ------------------------------------------------------------ T7: friction cones (RF-11)


def test_the_friction_cones():
    for phi in (20.0, 35.0):
        poles = _finite(friction_cone(phi).curve[0])
        planes = _finite(friction_cone(phi, kind="planes").curve[0])
        assert np.allclose(np.hypot(*poles.T), np.tan(np.radians(phi / 2)), rtol=0, atol=1e-12)
        assert np.allclose(np.hypot(*planes.T), np.tan(np.radians((90 - phi) / 2)), rtol=0, atol=1e-12)
    # the pole of a plane dipping less than φ falls inside the cone of poles
    pole = np.hypot(*project(-plane_normal(30.0, 200.0).vector).point[0])
    assert pole < np.tan(np.radians(35.0 / 2)) and pole > np.tan(np.radians(25.0 / 2))
    assert _raises_value_error(friction_cone, 30.0, kind="bolts")
    bad = friction_cone([-1.0, 95.0, np.nan])
    assert bad.code.tolist() == [Code.FRICTION_ANGLE_OUT_OF_RANGE] * 2 + [Code.FRICTION_ANGLE_NOT_FINITE]


# ------------------------------------------------------------ T8: nets (RF-12, RF-13)


def test_the_polar_net():
    grid = net(_line(0.0, 90.0), interval=10.0)
    assert grid.meridians.shape[:2] == (1, 18) and grid.parallels.shape[:2] == (1, 8)
    for meridian in grid.meridians[0]:  # radial: every point on a line through the centre
        points = _finite(meridian)
        direction = points[np.argmax(np.hypot(*points.T))]
        assert np.abs(points[:, 0] * direction[1] - points[:, 1] * direction[0]).max() <= 1e-12
    radii = [np.hypot(*_finite(p).T) for p in grid.parallels[0]]
    assert all(np.ptp(r) <= 1e-12 for r in radii)  # concentric
    assert np.allclose([r[0] for r in radii], np.tan(np.radians(np.arange(10, 90, 10) / 2)), atol=1e-12)


def test_the_equatorial_net():
    grid = net(_line(0.0, 0.0), interval=10.0)
    for meridian in grid.meridians[0]:  # every meridian passes through N and S
        points = _finite(meridian)
        assert np.hypot(*(points - [0, 1]).T).min() <= 1e-9 and np.hypot(*(points - [0, -1]).T).min() <= 1e-9


def test_the_interval_moves_the_net_and_a_bad_one_is_an_error():
    axis = _line(0.0, 0.0)
    assert net(axis, interval=30.0).meridians.shape[1] == 6 and net(axis, interval=30.0).parallels.shape[1] == 2
    for interval in (0.0, -5.0, 91.0, np.nan):
        assert _raises_value_error(net, axis, interval=interval), interval
    assert net([0.0, 0.0, 0.0]).code.tolist() == [Code.VECTOR_ZERO]


# ------------------------------------------------------------ T9: border and radial lines (RF-14, RF-16)


def test_the_border_points():
    points = border_point([0.0, 90.0, 180.0, 270.0]).point
    assert points.tolist() == [[0.0, 1.0], [1.0, 0.0], [0.0, -1.0], [-1.0, 0.0]]
    assert border_point([np.nan]).code.tolist() == [Code.AZIMUTH_NOT_FINITE]


def test_the_radial_line_of_an_azimuth():
    lower = azimuth_line(90.0)
    assert lower.start.tolist() == [[0.0, 0.0]] and lower.end.tolist() == [[1.0, 0.0]]
    upper = azimuth_line(90.0, hemisphere="upper")
    assert upper.end.tolist() == [[-1.0, 0.0]]
    diameter = azimuth_line(90.0, diameter=True)  # rule 7
    assert diameter.start.tolist() == [[-1.0, 0.0]] and diameter.end.tolist() == [[1.0, 0.0]]
    assert azimuth_line([np.nan]).code.tolist() == [Code.AZIMUTH_NOT_FINITE]


# ------------------------------------------------------------ T10: performance (spec 003, «Rendimiento»)


def _best_of_three(function, *args, **kwargs) -> float:
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        function(*args, **kwargs)
        best = min(best, time.perf_counter() - start)
    return best


def test_the_projection_is_fast_enough():
    rng = np.random.default_rng(35)
    poles = rng.normal(size=(100_000, 3))
    assert (seconds := _best_of_three(project, poles)) < 0.05, seconds
    normals = rng.normal(size=(1000, 3))
    assert (seconds := _best_of_three(great_circle, normals, step=1.0)) < 0.1, seconds
    assert (seconds := _best_of_three(net, [0.0, 0.0, -1.0], interval=10.0, step=1.0)) < 0.02, seconds
