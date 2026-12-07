# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007: the water pressure of the models with a name, at any points (RF-2, RF-3, RF-5, RF-10,
RF-12, RF-14). The hydrostatic pressure u = Hu · γw · (z_w − z) is its own closed form."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code

POINTS = np.array([[0.0, 0.0, -5.0], [3.0, 1.0, 2.0], [1.0, -2.0, 10.0], [7.0, 7.0, 4.0]])


# ------------------------------------------------------------ T2: a level and a surface


def test_a_level_gives_the_hydrostatic_pressure_below_it_and_none_above():
    from ogr_coreblock.water import WATER_UNIT_WEIGHT, water_table_pressure

    result = water_table_pressure(POINTS, 4.0)
    nominal = WATER_UNIT_WEIGHT * (4.0 - POINTS[:, 2])
    assert result.valid[0] and result.code[0] == Code.OK
    assert np.allclose(result.nominal[0], nominal, rtol=1e-14, atol=0.0)
    assert np.allclose(result.pressure[0], np.maximum(nominal, 0.0), rtol=1e-14, atol=0.0)
    assert result.pressure[0, 2] == 0.0 and result.nominal[0, 2] < 0.0  # above the level: no suction
    assert result.pressure[0, 3] == 0.0  # on the level


def test_hu_the_unit_weight_and_the_level_move_the_pressure():
    """Rule 7: every argument moves the number, and Hu scales the pressure as it scales the height
    of water (Hu · γw · h = γw · (Hu · h), spec 007, «Decisiones»)."""

    from ogr_coreblock.water import water_table_pressure

    base = water_table_pressure(POINTS, 4.0).nominal[0]
    assert np.allclose(water_table_pressure(POINTS, 4.0, hu=0.5).nominal[0], 0.5 * base, rtol=1e-14)
    assert np.allclose(water_table_pressure(POINTS, 4.0, unit_weight=10.0).nominal[0],
                       10.0 * (4.0 - POINTS[:, 2]), rtol=1e-14)
    assert np.allclose(water_table_pressure(POINTS, 6.0).nominal[0] - base, 2.0 * 9.81, rtol=1e-12)
    assert (water_table_pressure(POINTS, 4.0, hu=0.0).pressure[0] == 0.0).all()


def test_a_water_surface_takes_its_elevation_at_each_point():
    from ogr_coreblock.water import water_surface_pressure, water_table_pressure

    surface = np.array([1.0, 3.0, 12.0, 2.0])
    result = water_surface_pressure(POINTS, surface, hu=0.8, unit_weight=10.0)
    assert np.allclose(result.nominal[0], 0.8 * 10.0 * (surface - POINTS[:, 2]), rtol=1e-14)
    assert (result.pressure[0] >= 0.0).all() and result.pressure[0, 3] == 0.0
    # a flat surface is a level
    flat = water_surface_pressure(POINTS, np.full(4, 4.0), hu=0.7)
    assert np.allclose(flat.nominal, water_table_pressure(POINTS, 4.0, hu=0.7).nominal, rtol=1e-15)
    assert not np.allclose(water_surface_pressure(POINTS, surface + 1.0).nominal,
                           water_surface_pressure(POINTS, surface).nominal)  # rule 7


def test_a_tension_crack_filled_to_a_height_is_a_level_above_its_base():
    """RF-14: water to a height hw in a crack whose base is at z_b is the level z_b + hw."""

    from ogr_coreblock.water import water_table_pressure

    base, height = 20.0, 3.0
    crack = np.array([[0.0, 0.0, base], [0.0, 0.0, base + height], [0.0, 0.0, base + 5.0]])
    result = water_table_pressure(crack, base + height)
    assert np.allclose(result.pressure[0], [9.81 * height, 0.0, 0.0], rtol=1e-14, atol=0.0)


def test_each_bad_datum_of_a_level_or_a_surface_has_its_code():
    from ogr_coreblock.water import water_surface_pressure, water_table_pressure

    points = np.tile(POINTS, (6, 1, 1))
    points[1, 2, 0] = np.inf
    elevation = np.full(6, 4.0)
    elevation[2] = np.nan
    hu = np.ones(6)
    hu[3] = 1.5
    hu[4] = -0.1
    unit = np.full(6, 9.81)
    unit[5] = 0.0
    result = water_table_pressure(points, elevation, hu, unit)
    assert list(result.code) == [Code.OK, Code.POINT_NOT_FINITE, Code.WATER_ELEVATION_NOT_FINITE,
                                 Code.HU_INVALID, Code.HU_INVALID, Code.UNIT_WEIGHT_INVALID]
    assert list(result.valid) == [True, False, False, False, False, False]
    assert np.isnan(result.pressure[1:]).all() and np.isnan(result.nominal[1:]).all()
    assert np.allclose(result.pressure[0], water_table_pressure(POINTS, 4.0).pressure[0], rtol=0.0, atol=0.0)
    surface = np.full((2, 4), 4.0)
    surface[1, 3] = np.nan
    assert list(water_surface_pressure(np.tile(POINTS, (2, 1, 1)), surface).code) == [Code.OK, Code.WATER_ELEVATION_NOT_FINITE]


def test_the_first_bad_datum_in_the_order_of_the_arguments_wins():
    from ogr_coreblock.water import water_table_pressure

    points = POINTS.copy()
    points[0, 0] = np.nan
    assert water_table_pressure(points, np.nan, 2.0, -1.0).code[0] == Code.POINT_NOT_FINITE
    assert water_table_pressure(POINTS, np.nan, 2.0, -1.0).code[0] == Code.WATER_ELEVATION_NOT_FINITE
    assert water_table_pressure(POINTS, 1.0, 2.0, -1.0).code[0] == Code.HU_INVALID


# ------------------------------------------------------------ T2: a linear pressure through points


def _plane_points(rng, k):
    """K points on a random plane, its origin and two axes of the plane."""

    axes = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    origin = rng.uniform(-50.0, 50.0, 3)
    local = rng.uniform(-10.0, 10.0, (k, 2))
    return origin + local @ axes[:, :2].T, origin, axes


def test_a_linear_pressure_through_three_or_four_points_is_that_plane_of_pressure():
    from ogr_coreblock.water import linear_pressure

    rng = np.random.default_rng(70)
    for k in (3, 4, 6):
        at, origin, axes = _plane_points(rng, k)
        gradient = rng.normal(size=3)
        gradient -= (gradient @ axes[:, 2]) * axes[:, 2]  # in the plane
        field = lambda x: 40.0 + (x - origin) @ gradient  # noqa: E731
        inside = origin + rng.uniform(-10.0, 10.0, (7, 2)) @ axes[:, :2].T
        result = linear_pressure(inside, at, field(at))
        assert result.valid[0], k
        assert np.allclose(result.nominal[0], field(inside), rtol=1e-12, atol=1e-10), k
        assert np.allclose(result.pressure[0], np.maximum(field(inside), 0.0), rtol=1e-12, atol=1e-10), k
        # a point off the plane takes the pressure of its projection
        off = inside + 3.0 * axes[:, 2]
        assert np.allclose(linear_pressure(off, at, field(at)).nominal[0], field(inside), rtol=1e-12, atol=1e-10)


def test_the_distribution_of_hoek_and_bray_is_linear_through_the_corners_of_the_joint():
    """RF-5: on a plane joint of a slice 1 m wide, the pressure γw zw at the base of the crack and 0
    at the toe (Hoek and Bray 1981) given at its four corners is linear: half of it at mid-length."""

    from ogr_coreblock.water import linear_pressure

    dip = np.radians(35.0)
    down = np.array([0.0, np.cos(dip), -np.sin(dip)])  # down the dip, towards North
    length, top = 80.0, np.array([0.0, 0.0, 46.0])
    corners = np.array([top, top + [1.0, 0.0, 0.0], top + length * down + [1.0, 0.0, 0.0], top + length * down])
    values = np.array([0.01 * 12.6, 0.01 * 12.6, 0.0, 0.0])
    result = linear_pressure([top + 0.5 * length * down + [0.3, 0.0, 0.0]], corners, values)
    assert result.valid[0] and abs(result.pressure[0, 0] - 0.01 * 12.6 / 2.0) < 1e-14


def test_bad_points_or_values_of_a_linear_pressure_have_their_codes():
    from ogr_coreblock.water import linear_pressure

    rng = np.random.default_rng(71)
    at, origin, axes = _plane_points(rng, 4)
    good = 10.0 + (at - origin) @ axes[:, 0]
    curved = good.copy()
    curved[3] += 0.5  # not on the plane of the other three
    line = origin + np.outer(np.arange(4.0), axes[:, 0])
    bad_at = at.copy()
    bad_at[1, 2] = np.nan
    bad_values = good.copy()
    bad_values[2] = np.inf
    points = np.tile(at[:2], (6, 1, 1))
    points[1, 0, 1] = np.nan
    result = linear_pressure(points, np.stack([at, at, bad_at, at, line, at]),
                             np.stack([good, good, good, bad_values, good, curved]))
    assert list(result.code) == [Code.OK, Code.POINT_NOT_FINITE, Code.POINT_NOT_FINITE,
                                 Code.PRESSURE_NOT_FINITE, Code.POINTS_COLLINEAR, Code.PRESSURE_NOT_LINEAR]
    assert np.isnan(result.pressure[1:]).all()
    assert linear_pressure(at[:2], np.stack([origin] * 3), np.zeros(3)).code[0] == Code.POINTS_COLLINEAR


def test_fewer_than_three_points_are_the_callers_mistake():
    from ogr_coreblock.water import linear_pressure

    try:
        linear_pressure(POINTS, POINTS[:2], [1.0, 2.0])
    except ValueError:
        return
    raise AssertionError("two points were taken for a plane")


def test_points_all_nan_are_padding_and_get_nan_without_a_code():
    """The vertices of polygons padded with NaN can be given as they are (RF-10 with RF-8)."""

    from ogr_coreblock.water import linear_pressure, water_surface_pressure, water_table_pressure

    points = np.vstack([POINTS, np.full((2, 3), np.nan)])
    level = water_table_pressure(points, 4.0)
    surface = water_surface_pressure(points, [4.0, 4.0, 4.0, 4.0, np.nan, np.nan])
    plane = linear_pressure(points, POINTS[:3], [1.0, 2.0, 3.0])
    for result in (level, surface, plane):
        assert result.valid[0] and np.isnan(result.pressure[0, 4:]).all() and np.isnan(result.nominal[0, 4:]).all()
        assert np.isfinite(result.pressure[0, :4]).all()
    assert np.array_equal(level.nominal[0, :4], surface.nominal[0, :4])


def test_the_contours_of_a_face_are_the_pressure_at_its_points():
    """Criterion of spec 007 (contours of a test face against RF-10): on a 41 × 41 grid of points of
    a face 60° steep cut by a water table, the pressure is γw times the depth below the table and
    nil above; its largest value, and the share of the grid under water, are those of the force on
    the face (to the size of a cell)."""

    from ogr_coreblock.water import water_force, water_table_pressure

    dip, width, length, level = 60.0, 6.0, 12.0, -4.0
    down = np.array([0.0, np.cos(np.radians(dip)), -np.sin(np.radians(dip))])
    face = np.array([[0.0, 0.0, 0.0], length * down, length * down + [width, 0.0, 0.0], [width, 0.0, 0.0]])
    a, b = np.meshgrid(np.linspace(0.0, 1.0, 41), np.linspace(0.0, 1.0, 41))
    grid = (a.ravel()[:, None] * width * np.array([1.0, 0.0, 0.0]) + b.ravel()[:, None] * length * down)
    contours = water_table_pressure(grid, level)
    depth = level - grid[:, 2]
    assert np.allclose(contours.pressure[0], 9.81 * np.maximum(depth, 0.0), rtol=1e-14, atol=1e-12)
    force = water_force(face[None], water_table_pressure(face, level).nominal)
    assert abs(contours.pressure[0].max() - force.max_pressure[0, 0]) <= 1e-12
    share = (contours.pressure[0] > 0.0).mean()
    assert abs(share - force.wetted_area[0, 0] / force.area[0, 0]) <= 1.0 / 40.0
