# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007: the water force on plane polygons (RF-1, RF-4, RF-6 to RF-9, RF-11, RF-13, RF-14,
RF-16 to RF-18), against closed forms of hydrostatics and of polynomial integration."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code

GAMMA_W = 9.81


# ------------------------------------------------------------ T3: the exact engine (private)


def _gauss(f, a, b, order=8):
    """∫ₐᵇ f by Gauss-Legendre: exact for the polynomials of the closed forms below."""

    x, w = np.polynomial.legendre.leggauss(order)
    t = 0.5 * (b - a) * x + 0.5 * (b + a)
    return 0.5 * (b - a) * np.sum(w * f(t))


def _column(u, x, power_x=0, power_y=0, indicator=False):
    """∫ x^px y^py max(0, u) dy (or the length where u > 0) along the column of the triangle (0, 0),
    (1, 0), (0, 1) at each x, from 0 to 1 − x, cut where the linear u changes sign, so that every
    piece is a polynomial (Gauss-Legendre is exact on it)."""

    values = []
    for xi in np.atleast_1d(x):
        top = 1.0 - xi
        a, b = u(xi, 0.0), u(xi, top)
        pieces = [(0.0, top)]
        if a * b < 0.0:
            cut = top * a / (a - b)
            pieces = [(0.0, cut), (cut, top)]
        total = 0.0
        for lo, hi in pieces:
            if indicator:
                total += (hi - lo) * (u(xi, 0.5 * (lo + hi)) > 0.0)
            else:
                total += _gauss(lambda y: xi ** power_x * y ** power_y * np.maximum(u(xi, y), 0.0), lo, hi)
        values.append(total)
    return np.array(values)


def _right_triangle_case(u):
    """∫ max(0, u) dA, its moment (∫ x max(0, u) dA, ∫ y max(0, u) dA, 0) and the area where
    u > 0 on the triangle (0, 0), (1, 0), (0, 1), by columns: independent of the engine."""

    integral = _piecewise(lambda x: _column(u, x), u)
    moment = np.array([_piecewise(lambda x: _column(u, x, 1, 0), u), _piecewise(lambda x: _column(u, x, 0, 1), u), 0.0])
    wetted = _piecewise(lambda x: _column(u, x, indicator=True), u)
    return integral, moment, wetted


def _piecewise(f, u):
    """∫₀¹ f(x) dx split where the zero line of u crosses the edges of the triangle, so that every
    piece is a polynomial."""

    points = {0.0, 1.0}
    for x0, y0, x1, y1 in ((0.0, 0.0, 1.0, 0.0), (1.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.0, 0.0)):
        a, b = u(x0, y0), u(x1, y1)
        if a * b < 0.0:
            t = a / (a - b)
            points.add(x0 + t * (x1 - x0))
    points = sorted(points)
    return sum(_gauss(f, lo, hi) for lo, hi in zip(points[:-1], points[1:]) if hi > lo)


def _engine(corners, values):
    from ogr_coreblock.water import _integrate

    integral, moment, wetted = _integrate.clipped(np.asarray(corners, dtype=float)[None],
                                                  np.asarray(values, dtype=float)[None])
    return integral[0], moment[0], wetted[0]


TRIANGLE = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])


def test_the_four_cases_of_a_triangle_cut_by_the_line_of_zero_pressure():
    """None, one, two or three vertices with u > 0, and vertices and edges exactly on u = 0, against
    the integral of max(0, u) by columns (Gauss-Legendre on each polynomial piece, 1e-12)."""

    cases = {
        "all positive": lambda x, y: 2.0 + x - y,
        "one positive": lambda x, y: x - 0.5,
        "two positive": lambda x, y: 0.5 - x,
        "none positive": lambda x, y: -1.0 - x,
        "zero at two vertices": lambda x, y: x,
        "one positive, one zero, one negative": lambda x, y: y - x,
        "zero at one vertex, two negative": lambda x, y: -x - y,
        "edge on the line": lambda x, y: -y,
        "skew": lambda x, y: 0.3 - 0.7 * x + 0.45 * y,
    }
    for name, u in cases.items():
        values = np.array([u(*corner[:2]) for corner in TRIANGLE])
        integral, moment, wetted = _engine(TRIANGLE, values)
        expected, expected_moment, wet = _right_triangle_case(u)
        assert abs(integral - expected) <= 1e-12, (name, integral, expected)
        assert np.allclose(moment, expected_moment, rtol=0.0, atol=1e-12), (name, moment, expected_moment)
        assert abs(wetted - wet) <= 1e-12, (name, wetted, wet)


def test_the_engine_does_not_depend_on_where_the_triangle_is():
    """Moved and turned in space, the integral is the same and the moment moves with it."""

    rng = np.random.default_rng(72)
    values = np.array([1.5, -2.0, 0.7])
    integral, moment, wetted = _engine(TRIANGLE, values)
    for _ in range(20):
        turn = np.linalg.qr(rng.normal(size=(3, 3)))[0]
        shift = rng.uniform(-1e3, 1e3, 3)
        moved = TRIANGLE @ turn.T + shift
        i2, m2, w2 = _engine(moved - moved[0], values)
        assert abs(i2 - integral) <= 1e-12 and abs(w2 - wetted) <= 1e-12
        assert np.allclose(m2 + i2 * moved[0], turn @ moment + integral * shift, rtol=1e-12, atol=1e-9)


def test_the_positive_and_the_negative_parts_add_up_to_the_whole_integral():
    """In 10⁴ random triangles: ∫ max(0, u) − ∫ max(0, −u) = ∫ u = A · Σuᵢ / 3, and the same for
    the moments; the wetted areas of u and −u add up to the area (RF-8, RF-11)."""

    from ogr_coreblock.water import _integrate

    rng = np.random.default_rng(73)
    corners = rng.normal(scale=5.0, size=(10000, 3, 3))
    values = rng.normal(scale=10.0, size=(10000, 3))
    plus = _integrate.clipped(corners, values)
    minus = _integrate.clipped(corners, -values)
    area = 0.5 * np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    whole = area * values.sum(axis=1) / 3.0
    whole_moment = area[:, None] / 12.0 * (np.einsum("nk,nkd->nd", values, corners)
                                           + values.sum(axis=1)[:, None] * corners.sum(axis=1))
    assert np.allclose(plus[0] - minus[0], whole, rtol=1e-12, atol=1e-9)
    assert np.allclose(plus[1] - minus[1], whole_moment, rtol=1e-12, atol=1e-8)
    assert np.allclose(plus[2] + minus[2], area, rtol=1e-12, atol=1e-9)
    assert (plus[0] >= 0.0).all() and (minus[0] >= 0.0).all()


# ------------------------------------------------------------ T4: polygons with the pressure at their vertices


def _force(polygons, nominal=None, level=None, **options):
    """``water_force`` of one case: ``polygons`` (F, K, 3), with the pressure ``nominal`` (F, K) or
    that of a ``level`` (γw = 9.81, Hu = 1) at their vertices."""

    from ogr_coreblock.water import water_force, water_table_pressure

    polygons = np.asarray(polygons, dtype=float)
    if level is not None:
        f, k = polygons.shape[:2]
        nominal = water_table_pressure(polygons.reshape(-1, 3), level).nominal.reshape(f, k)
    return water_force(polygons, nominal, **options)


def _rectangle(width, length, dip, top=0.0):
    """A rectangle of ``width`` along x and ``length`` down a plane of ``dip`` towards North, its top
    edge at z = ``top``, its vertices anticlockwise seen from above-South (its outward normal points
    down and South: the rock of a block above it is on the other side)."""

    down = np.array([0.0, np.cos(np.radians(dip)), -np.sin(np.radians(dip))])
    a = np.array([0.0, 0.0, top])
    return np.array([a, a + length * down, a + length * down + [width, 0.0, 0.0], a + [width, 0.0, 0.0]])


def test_a_vertical_rectangle_under_water_from_its_top_edge():
    """Hydrostatics: U = γw b h² / 2, with the centre of pressure at 2h/3 below the top (1e-12)."""

    b, h = 3.0, 7.0
    result = _force([_rectangle(b, h, 90.0)], level=0.0)
    assert result.valid[0] and result.code[0] == Code.OK
    assert abs(result.magnitude[0, 0] - GAMMA_W * b * h * h / 2.0) <= 1e-12 * GAMMA_W * b * h * h
    assert np.allclose(result.centre[0, 0], [b / 2.0, 0.0, -2.0 * h / 3.0], rtol=0.0, atol=1e-12)
    # the right-hand normal of these vertices is outward, towards −y: the water pushes towards +y
    assert np.allclose(result.force[0, 0], [0.0, result.magnitude[0, 0], 0.0], rtol=1e-14, atol=1e-12)
    assert np.allclose(result.total[0], result.force[0, 0], rtol=0.0, atol=0.0)
    assert abs(result.area[0, 0] - b * h) <= 1e-12 and abs(result.wetted_area[0, 0] - b * h) <= 1e-12
    assert abs(result.mean_pressure[0, 0] - GAMMA_W * h / 2.0) <= 1e-12
    assert abs(result.max_pressure[0, 0] - GAMMA_W * h) <= 1e-12
    assert not result.clipped[0, 0] and result.error[0, 0] == 0.0


def test_an_inclined_rectangle_and_a_level_that_cuts_it():
    """A plane of dip ψ, length L down the dip: U = γw b L² sin ψ / 2 under water from its top edge;
    with the level halfway down, a quarter of that, the upper half dry and clipped (RF-11)."""

    b, length, dip = 2.0, 10.0, 35.0
    sine = np.sin(np.radians(dip))
    full = _force([_rectangle(b, length, dip)], level=0.0)
    assert abs(full.magnitude[0, 0] - GAMMA_W * b * length ** 2 * sine / 2.0) <= 1e-12 * full.magnitude[0, 0]
    half = _force([_rectangle(b, length, dip)], level=-length * sine / 2.0)
    assert abs(half.magnitude[0, 0] - full.magnitude[0, 0] / 4.0) <= 1e-12 * full.magnitude[0, 0]
    assert abs(half.wetted_area[0, 0] - b * length / 2.0) <= 1e-12 and half.clipped[0, 0]
    # the centre of pressure, 2/3 down the wetted half
    down = np.array([0.0, np.cos(np.radians(dip)), -sine])
    expected = np.array([b / 2.0, 0.0, 0.0]) + (length / 2.0 + 2.0 / 3.0 * length / 2.0) * down
    assert np.allclose(half.centre[0, 0], expected, rtol=0.0, atol=1e-12)


def test_a_level_above_the_whole_face_and_a_face_above_the_level():
    """Under water: U = γw (z_w − z_c) A with z_c the centroid; above it, nothing and no centre."""

    triangle = np.array([[0.0, 0.0, 0.0], [4.0, 1.0, -3.0], [-1.0, 3.0, -1.0]])
    area = 0.5 * np.linalg.norm(np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0]))
    under = _force([triangle], level=5.0)
    expected = GAMMA_W * (5.0 - triangle[:, 2].mean()) * area
    assert abs(under.magnitude[0, 0] - expected) <= 1e-12 * expected and not under.clipped[0, 0]
    above = _force([triangle], level=-3.0)  # through the lowest vertex
    assert above.magnitude[0, 0] == 0.0 and np.isnan(above.centre[0, 0]).all()
    assert above.wetted_area[0, 0] == 0.0 and above.max_pressure[0, 0] == 0.0 and above.clipped[0, 0]
    assert np.allclose(above.force[0, 0], 0.0, rtol=0.0, atol=0.0)


def test_a_constant_pressure_is_the_pressure_times_the_area_at_the_centroid():
    """RF-1: u₀ A at the centroid of the polygon, the same at every vertex (a scalar spreads)."""

    pentagon = np.array([[np.cos(a), np.sin(a), 0.0] for a in np.linspace(0.0, 2.0 * np.pi, 6)[:-1]]) * 3.0
    pentagon += [10.0, -4.0, 2.0]
    result = _force([pentagon], 25.0)
    area = 0.5 * 5 * 9.0 * np.sin(2.0 * np.pi / 5)
    assert abs(result.magnitude[0, 0] - 25.0 * area) <= 1e-12 * 25.0 * area
    assert np.allclose(result.centre[0, 0], [10.0, -4.0, 2.0], rtol=0.0, atol=1e-12)
    # anticlockwise seen from above: the outward normal is up, the force down
    assert np.allclose(result.force[0, 0], [0.0, 0.0, -25.0 * area], rtol=1e-12, atol=1e-9)


def _cube(side, centre):
    """The six faces of a cube, each anticlockwise seen from outside, and their outward normals."""

    faces, normals = [], []
    for axis in range(3):
        for sign in (-1.0, 1.0):
            normal = np.zeros(3)
            normal[axis] = sign
            u, v = np.eye(3)[(axis + 1) % 3], np.eye(3)[(axis + 2) % 3]
            if sign < 0:
                u, v = v, u
            middle = np.asarray(centre) + normal * side / 2.0
            faces.append([middle + side / 2.0 * (a * u + b * v) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            normals.append(normal)
    return np.array(faces), np.array(normals)


def test_a_block_under_water_is_pushed_up_by_the_weight_of_the_water_it_displaces():
    """Archimedes: the sum of the forces of a level over every face of a block is γw V upwards, and
    the vertex order of the faces is their outward normal (RF-6, RF-18)."""

    faces, normals = _cube(2.0, [1.0, -3.0, -10.0])
    by_order = _force(faces, level=4.0)
    given = _force(faces, level=4.0, outward=normals * 5.0)
    expected = [0.0, 0.0, GAMMA_W * 8.0]
    assert np.allclose(by_order.total[0], expected, rtol=0.0, atol=1e-10)
    assert np.allclose(given.total[0], expected, rtol=0.0, atol=1e-10)
    assert np.allclose(by_order.force, given.force, rtol=0.0, atol=1e-12)


def test_the_outward_normal_turns_the_force_round():
    """Rule 7 for ``outward``: the force is against it, whatever its length; only its side counts."""

    rectangle = _rectangle(3.0, 7.0, 90.0)
    a = _force([rectangle], level=0.0, outward=[[0.0, -2.0, 0.0]])
    b = _force([rectangle], level=0.0, outward=[[0.3, 5.0, -0.1]])
    assert a.force[0, 0, 1] > 0.0 and np.allclose(b.force, -a.force, rtol=0.0, atol=0.0)


def test_a_dry_face_has_no_force_and_its_pressure_is_not_looked_at():
    """RF-13 and rule 7 for ``wet``: a dry face gives nothing, even with a NaN pressure."""

    faces = np.array([_rectangle(3.0, 7.0, 90.0), _rectangle(3.0, 7.0, 60.0)])
    nominal = np.array([[1.0, 2.0, 3.0, 4.0], [np.nan] * 4])
    result = _force(faces, nominal, wet=[True, False])
    assert result.valid[0]
    assert result.magnitude[0, 1] == 0.0 and np.isnan(result.centre[0, 1]).all()
    assert abs(result.area[0, 1] - 21.0) <= 1e-12 and result.wetted_area[0, 1] == 0.0
    assert np.allclose(result.total[0], result.force[0, 0], rtol=0.0, atol=0.0)
    assert result.magnitude[0, 0] > 0.0
    assert _force(faces, np.ones((2, 4)), wet=[True, True]).magnitude[0, 1] > 0.0


def test_a_tension_crack_filled_to_a_height_has_the_force_of_hoek_and_bray():
    """RF-14: a vertical crack 1 m wide with water to zw above its base: V = γw zw² / 2 (Hoek and
    Bray 1981, as Hoek 2007 writes it, eq. 11), at zw/3 above the base."""

    depth, zw = 14.0, 9.0
    crack = _rectangle(1.0, depth, 90.0, top=50.0)
    result = _force([crack], level=50.0 - depth + zw)
    assert abs(result.magnitude[0, 0] - GAMMA_W * zw * zw / 2.0) <= 1e-12 * GAMMA_W * zw * zw
    assert abs(result.centre[0, 0, 2] - (50.0 - depth + zw / 3.0)) <= 1e-12


def test_empty_polygons_give_nothing_and_are_not_errors():
    """RF-17: a face that does not exist in a part (all padding), two vertices, or no area."""

    rectangle = _rectangle(3.0, 7.0, 90.0)
    faces = np.full((4, 4, 3), np.nan)
    faces[0] = rectangle
    faces[2, :2] = rectangle[:2]
    faces[3, :3] = [[0.0, 0.0, -1.0], [1.0, 0.0, -1.0], [2.0, 0.0, -1.0]]  # on a line
    nominal = np.where(np.isnan(faces[..., 0]), np.nan, 5.0)
    result = _force(faces, nominal)
    assert result.valid[0], Code(result.code[0])
    assert result.magnitude[0, 0] > 0.0 and (result.magnitude[0, 1:] == 0.0).all()
    assert (result.area[0, 1:] == 0.0).all() and np.isnan(result.centre[0, 1:]).all()


def test_each_bad_polygon_or_pressure_has_its_code():
    """RF-17: not finite (an infinite coordinate, a partly NaN vertex, padding before a vertex), not
    plane, not convex (a dent, a star), a NaN pressure at a real vertex; and an outward normal in the
    plane of its polygon, NaN or nil. Each bad case does not touch the good one."""

    square = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0], [np.nan] * 3])
    star = np.array([[np.cos(a), np.sin(a), 0.0] for a in np.radians(90.0 + 144.0 * np.arange(5))])
    partly = square.copy()
    partly[1, 2] = np.nan
    dent = square.copy()
    dent[2] = [0.3, 0.3, 0.0]
    cases = {
        Code.OK: (square, np.ones(5)),
        Code.POLYGON_NOT_FINITE: (np.where([[0], [0], [1], [0], [0]], np.inf, square), np.ones(5)),
        "partly nan": (partly, np.ones(5)),
        "padding before": (square[[0, 1, 4, 2, 3]], np.ones(5)),
        Code.POLYGON_NOT_PLANAR: (square + [[0, 0, 0], [0, 0, 0], [0, 0, 0.01], [0, 0, 0], [0, 0, 0]], np.ones(5)),
        Code.POLYGON_NOT_CONVEX: (dent, np.ones(5)),
        "star": (star, np.ones(5)),
        Code.PRESSURE_NOT_FINITE: (square, np.array([1.0, np.nan, 1.0, 1.0, np.nan])),
    }
    expected = [Code.OK, Code.POLYGON_NOT_FINITE, Code.POLYGON_NOT_FINITE, Code.POLYGON_NOT_FINITE,
                Code.POLYGON_NOT_PLANAR, Code.POLYGON_NOT_CONVEX, Code.POLYGON_NOT_CONVEX, Code.PRESSURE_NOT_FINITE]
    from ogr_coreblock.water import water_force

    polygons = np.stack([c[0] for c in cases.values()])[:, None]
    nominal = np.stack([c[1] for c in cases.values()])[:, None]
    result = water_force(polygons, nominal)
    assert [Code(c) for c in result.code] == expected, [Code(c).name for c in result.code]
    assert np.isnan(result.magnitude[1:]).all() and np.isnan(result.total[1:]).all()
    assert not result.clipped[1:].any()
    alone = water_force(square[None], np.ones((1, 5)))
    assert np.array_equal(result.magnitude[0], alone.magnitude[0])
    outward = np.array([[[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]], [[np.nan, 0.0, 1.0]], [[0.0, 0.0, 0.0]]])
    bad = water_force(np.tile(square, (4, 1, 1, 1)), np.ones((4, 1, 5)), outward=outward)
    assert [Code(c) for c in bad.code] == [Code.OK, Code.OUTWARD_IN_PLANE, Code.VECTOR_NOT_FINITE, Code.VECTOR_ZERO]


def test_shapes_that_do_not_fit_are_the_callers_mistake():
    from ogr_coreblock.water import water_force

    for polygons, pressure in ((np.zeros((4, 3)), np.zeros(4)), (np.zeros((2, 4, 2)), np.zeros((2, 4))),
                               (np.zeros((2, 4, 3)), np.zeros((3, 4)))):
        try:
            water_force(polygons, pressure)
        except ValueError:
            continue
        raise AssertionError(f"{np.shape(polygons)} with {np.shape(pressure)} was taken")


# ------------------------------------------------------------ T5: the polygons of the faces of a block (RF-16)


def _l_block():
    """The block in the shape of an L of the tests of spec 004 (three convex parts, two partitions),
    3 m³: A = [0, 1] × [0, 1], B = [0, 1] × [1, 2], C = [1, 2] × [0, 1], 0 <= z <= 1."""

    from ogr_coreblock.geometry import BlockLayout, FaceKind, block

    f, p = FaceKind.FREE, FaceKind.PARTITION
    normals = np.array([[-1.0, 0, 0], [1, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 1, 0], [0, 0, -1],
                        [0, 0, 1], [0, 1, 0], [1, 0, 0]])
    ds = np.array([0.0, 2.0, 1.0, 0.0, 2.0, 1.0, 0.0, 1.0, 1.0, 1.0])
    layout = BlockLayout([f] * 8 + [p, p], parts=[[1, 0, 0, 1, 0, 0, 1, 1, 1, 1],
                                                  [1, 0, 1, 0, 1, 0, 1, 1, -1, 0],
                                                  [0, 1, 0, 1, 0, 1, 1, 1, 0, -1]])
    return block(normals, ds, layout=layout)


def _newell(polygon):
    real = polygon[~np.isnan(polygon).all(axis=1)]
    return 0.5 * np.cross(real, np.roll(real, -1, axis=0)).sum(axis=0)


def test_the_polygons_of_the_faces_of_a_block_of_convex_parts():
    """Each polygon is the face of a half-space in a part, in the order of spec 004: their areas add
    up to ``face_area`` and their right-hand normals are ``face_normal``; the partitions and the
    half-spaces a part does not use give polygons all padding."""

    from ogr_coreblock.water import face_polygons

    block = _l_block()
    result = face_polygons(block.vertices, block.faces)
    m, parts = block.faces.shape[2], block.faces.shape[1]
    assert result.valid[0] and result.polygons.shape[:2] == (1, m * parts)
    assert list(result.half_space[0]) == [i for i in range(m) for _ in range(parts)]
    assert list(result.part[0]) == [k for _ in range(m) for k in range(parts)]
    areas = np.zeros(m)
    for f, polygon in enumerate(result.polygons[0]):
        i = result.half_space[0, f]
        vector = _newell(polygon) if not np.isnan(polygon).all() else np.zeros(3)
        areas[i] += np.linalg.norm(vector)
        if np.linalg.norm(vector) > 0.0:
            assert np.allclose(vector / np.linalg.norm(vector), block.face_normal[0, i], atol=1e-12), f
    assert np.allclose(areas, block.face_area[0], rtol=0.0, atol=1e-12)
    assert np.isnan(result.polygons[0, 8 * parts:]).all()  # the two partitions


def test_a_block_of_convex_parts_under_water_is_pushed_up_by_its_volume_of_water():
    """Archimedes again, from the polygons of the faces as they come (RF-16 with RF-18)."""

    from ogr_coreblock.water import face_polygons, water_force, water_table_pressure

    block = _l_block()
    polygons = face_polygons(block.vertices, block.faces).polygons
    n, f, w, _ = polygons.shape
    nominal = water_table_pressure(polygons.reshape(n, f * w, 3), 10.0).nominal.reshape(n, f, w)
    result = water_force(polygons, nominal)
    assert result.valid[0]
    assert np.allclose(result.total[0], [0.0, 0.0, GAMMA_W * block.volume[0]], rtol=0.0, atol=1e-10)


def test_a_bad_block_gives_bad_polygons_and_indices_out_of_range_are_the_callers_mistake():
    from ogr_coreblock.geometry import block
    from ogr_coreblock.water import face_polygons

    cube = block(np.vstack([np.eye(3), -np.eye(3)]), np.full(6, 0.5))
    vertices = np.concatenate([cube.vertices, cube.vertices])
    vertices[1, 0, 2, 1] = np.nan
    result = face_polygons(vertices, np.concatenate([cube.faces, cube.faces]))
    assert list(result.code) == [Code.OK, Code.POINT_NOT_FINITE]
    assert np.isnan(result.polygons[1]).all() and (result.half_space[1] == -1).all()
    faces = cube.faces.copy()
    faces[0, 0, 0, 0] = cube.vertices.shape[2]
    try:
        face_polygons(cube.vertices, faces)
    except ValueError:
        return
    raise AssertionError("an index out of range was taken")


# ------------------------------------------------------------ T6: a pressure given as a function (RF-4, RF-9)


def _square(half, z=0.0):
    """A horizontal square [−half, half]² at the height z, anticlockwise seen from above."""

    return np.array([[-half, -half, z], [half, -half, z], [half, half, z], [-half, half, z]])


def test_a_plane_water_surface_as_a_function_is_the_same_as_its_values_at_the_vertices():
    """RF-9 against RF-8: the subdivision interpolates the function linearly on each piece, so a
    plane surface is exact from the first level (1e-10), cut where it meets the face or not."""

    from ogr_coreblock.water import water_force, water_surface_pressure

    faces = np.array([_rectangle(4.0, 9.0, 50.0, top=2.0), _square(3.0, z=-1.0)])

    def surface(points):
        return 1.0 + 0.3 * points[..., 0] - 0.2 * points[..., 1]

    def pressure(points):
        flat = points.reshape(points.shape[0], -1, 3)
        return water_surface_pressure(flat, surface(flat), hu=0.9).nominal.reshape(points.shape[:-1])

    at_vertices = water_force(faces, pressure(faces[None])[0])
    by_function = water_force(faces, pressure)
    assert by_function.valid[0] and at_vertices.clipped[0].any()
    assert np.allclose(by_function.magnitude, at_vertices.magnitude, rtol=1e-10, atol=1e-10)
    assert np.allclose(by_function.centre, at_vertices.centre, rtol=1e-10, atol=1e-9)
    assert np.allclose(by_function.wetted_area, at_vertices.wetted_area, rtol=1e-10, atol=1e-10)
    assert (by_function.error[0] <= 1e-12).all()


def _paraboloid(points, top=6.0, curvature=0.15):
    """The pressure under the water surface z_w = top − c (x² + y²), with γw = 9.81."""

    return GAMMA_W * (top - curvature * (points[..., 0] ** 2 + points[..., 1] ** 2) - points[..., 2])


def test_a_curved_water_surface_converges_and_its_error_is_told():
    """A square [−L, L]² at z = 0 wholly under z_w = t − c (x² + y²):
    U = γw (4 t L² − 8 c L⁴ / 3), centre at its middle. The error the result gives bounds the real
    one, and asking for more precision brings it closer (rule 7 for ``rel_tol``)."""

    from ogr_coreblock.water import water_force

    half, top, curvature = 3.0, 6.0, 0.15
    exact = GAMMA_W * (4.0 * top * half ** 2 - 8.0 * curvature * half ** 4 / 3.0)
    errors = []
    for rel_tol in (1e-2, 1e-3, 1e-4):
        result = water_force(_square(half)[None], _paraboloid, rel_tol=rel_tol)
        real = abs(result.magnitude[0, 0] - exact) / exact
        assert result.valid[0] and real <= result.error[0, 0] <= rel_tol, (rel_tol, real, result.error[0, 0])
        assert np.allclose(result.centre[0, 0], [0.0, 0.0, 0.0], rtol=0.0, atol=1e-9)
        assert result.max_pressure[0, 0] <= GAMMA_W * top + 1e-12
        errors.append(real)
    assert errors[0] > errors[1] > errors[2]
    # a precision beyond the finest level is not reached, and the result says so
    finest = water_force(_square(half)[None], _paraboloid, rel_tol=1e-9)
    real = abs(finest.magnitude[0, 0] - exact) / exact
    assert finest.valid[0] and real <= finest.error[0, 0] and finest.error[0, 0] > 1e-9


def test_a_largest_edge_makes_the_subdivision_see_what_lies_between_its_points():
    """Rule 7 for ``max_edge``: a narrow cap of pressure h (1 − r²/R²) between the points of the first
    levels is not seen (two levels of nothing are a converged nothing), and is with pieces smaller
    than it: its volume is π R² h / 2 (0.5 %; the finest level does not reach R/4 everywhere)."""

    from ogr_coreblock.water import water_force

    height, radius, where = 100.0, 0.2, np.array([0.37, -0.81])

    def cap(points):
        gap = points[..., :2] - where
        return height * np.maximum(0.0, 1.0 - np.einsum("...d,...d->...", gap, gap) / radius ** 2)

    blind = water_force(_square(3.0)[None], cap)
    seen = water_force(_square(3.0)[None], cap, max_edge=radius / 4.0, rel_tol=1e-3)
    volume = np.pi * radius ** 2 * height / 2.0
    assert blind.valid[0] and blind.magnitude[0, 0] == 0.0
    assert abs(seen.magnitude[0, 0] - volume) <= 0.005 * volume, (seen.magnitude[0, 0], volume)


def test_the_function_gets_the_points_of_the_case_first_and_nothing_of_the_dry_faces():
    """RF-4 and RF-13: the points come as (N, F, Q, 3); those of a dry face, of the padding and of
    the faces already done are NaN."""

    from ogr_coreblock.water import water_force

    faces = np.array([_square(2.0, z=-1.0), _square(1.0, z=-2.0)])
    seen = []

    def pressure(points):
        seen.append(points.copy())
        return _paraboloid(points)

    result = water_force(np.stack([faces, faces]), pressure, wet=[[True, False], [True, True]])
    assert result.valid.all() and result.magnitude[0, 1] == 0.0 and result.magnitude[1, 1] > 0.0
    for points in seen:
        assert points.ndim == 4 and points.shape[:2] == (2, 2) and points.shape[-1] == 3
        assert np.isnan(points[0, 1]).all()
    assert any(np.isfinite(points[1, 1]).any() for points in seen)


def test_a_function_that_gives_nan_or_the_wrong_shape():
    from ogr_coreblock.water import water_force

    faces = np.stack([_square(2.0)[None], _square(2.0)[None]])

    def holes(points):
        values = _paraboloid(points)
        values[1] = np.where(np.isfinite(points[1, ..., 0]), np.nan, values[1])  # the second case
        return values

    result = water_force(faces, holes)
    assert list(result.code) == [Code.OK, Code.PRESSURE_NOT_FINITE]
    assert np.isnan(result.magnitude[1]).all() and result.magnitude[0, 0] > 0.0
    for bad in (lambda points: _paraboloid(points)[..., 0], lambda points: 5.0):
        try:
            water_force(faces, bad)
        except ValueError:
            continue
        raise AssertionError("a function of the wrong shape was taken")


def test_bad_options_of_the_subdivision_are_the_callers_mistake():
    from ogr_coreblock.water import water_force

    for options in (dict(rel_tol=0.0), dict(rel_tol=1.0), dict(rel_tol=np.nan), dict(max_edge=0.0),
                    dict(max_edge=-1.0), dict(max_edge=np.inf)):
        try:
            water_force(_square(1.0)[None], _paraboloid, **options)
        except ValueError:
            continue
        raise AssertionError(f"{options} was taken")
