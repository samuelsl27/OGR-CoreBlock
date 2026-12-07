# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008: shotcrete and support pressure on the faces of a block (RF-16–RF-18, RF-22).

The shotcrete as the help of the reference programs implements it: the block punches through the
shotcrete along the edges of the face with the joints, so its capacity is that perimeter times the
thickness and the shear strength, normal to the face and towards the rock, a passive force; its
weight, the unit weight times the thickness and the area, an active one.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code
from test_support_bolts import slope_wedge


def _wedge():
    from ogr_coreblock.geometry import block

    normals, ds, kinds = slope_wedge()
    return block(normals, ds), kinds


def _closed_wedge():
    """The verification wedge in closed form: the traces of joint 1 (0.5792 x + 0.7071 z = 0) and joint
    2 (−0.6645 x + 0.3420 z = 0) on the vertical slope face y = 0, up to the crest z = 10."""

    x1 = -np.cos(np.radians(45.0)) / (np.sin(np.radians(45.0)) * np.sin(np.radians(125.0))) * 10.0
    x2 = -np.cos(np.radians(70.0)) / (np.sin(np.radians(70.0)) * np.sin(np.radians(225.0))) * 10.0
    traces = np.hypot(x1, 10.0) + np.hypot(x2, 10.0)
    area = 0.5 * 10.0 * (x2 - x1)
    return traces, area


# ------------------------------------------------------------ T6: shotcrete (RF-16, RF-17)


def test_the_example_of_the_help_traces_of_10_and_12_m():
    """Help of the reference programs for slope wedges: traces of joints 1 and 2 on the slope face of
    10 and 12 m, 0.1 m of shotcrete of 100 t/m²: (10 + 12) · 0.1 · 100 = 220 t, normal to the slope face
    and into the slope. The edge with the upper face (the crest) is not sheared."""

    from ogr_coreblock.geometry import FaceKind
    from ogr_coreblock.support import shotcrete_force

    J, F = FaceKind.JOINT, FaceKind.FREE
    normals = np.array([[0.5, 0.5, -0.7], [-0.5, 0.5, -0.7], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])
    edges = np.zeros((4, 4))
    edges[3, 0] = edges[0, 3] = 10.0
    edges[3, 1] = edges[1, 3] = 12.0
    edges[3, 2] = edges[2, 3] = 7.0
    result = shotcrete_force(normals, [5.0, 5.0, 3.0, 40.0], edges, [J, J, F, F], [False, False, False, True],
                             0.1, 100.0, 2.4)
    assert result.valid[0]
    assert list(result.perimeter[0]) == [0.0, 0.0, 0.0, 22.0]
    assert abs(result.capacity[0, 3] - 220.0) < 1e-12
    assert np.allclose(result.force[0], [0.0, 220.0, 0.0], atol=1e-12)
    assert np.allclose(result.weight[0], [0.0, 0.0, -2.4 * 0.1 * 40.0], atol=1e-12) and result.area[0] == 40.0


def test_the_shotcrete_on_the_slope_face_of_a_block_of_spec_004():
    """The wedge of the verification manual of the slope wedge program (§2): the perimeter is the sum of
    the traces of the joints on the slope face (closed form), the force normal to the face into the
    slope and the weight γg · t · A."""

    from ogr_coreblock.support import shotcrete_force

    wedge, kinds = _wedge()
    traces, area = _closed_wedge()
    on_face = [False, False, False, True]
    result = shotcrete_force(wedge.face_normal, wedge.face_area, wedge.edge_length, kinds, on_face)
    assert result.valid[0]
    assert abs(result.perimeter[0, 3] - traces) < 1e-9 and abs(result.area[0] - area) < 1e-9
    assert np.allclose(result.force[0], [0.0, 1000.0 * 0.1 * traces, 0.0], atol=1e-7)
    assert np.allclose(result.weight[0], [0.0, 0.0, -26.0 * 0.1 * area], atol=1e-9)


def test_faces_with_shotcrete_add_up_and_the_edge_between_them_is_not_sheared():
    """Two faces with shotcrete (the slope face and the upper face): each with its edges with the
    joints, added as vectors; the crest, between them, does not count."""

    from ogr_coreblock.support import shotcrete_force

    wedge, kinds = _wedge()
    edges = wedge.edge_length[0]
    both = shotcrete_force(wedge.face_normal, wedge.face_area, wedge.edge_length, kinds, [False, False, True, True])
    assert abs(both.perimeter[0, 2] - (edges[2, 0] + edges[2, 1])) < 1e-12 and edges[2, 3] > 0.0
    up = 100.0 * (edges[2, 0] + edges[2, 1])
    assert np.allclose(both.force[0], [0.0, 100.0 * both.perimeter[0, 3], -up], atol=1e-7)
    assert abs(both.area[0] - wedge.face_area[0, 2] - wedge.face_area[0, 3]) < 1e-9


def test_the_mask_and_each_property_of_the_shotcrete_move_the_numbers():
    """Rule 7, one value per face: thickness, strength and unit weight."""

    from ogr_coreblock.support import shotcrete_force

    wedge, kinds = _wedge()
    args = (wedge.face_normal, wedge.face_area, wedge.edge_length, kinds)
    base = shotcrete_force(*args, [False, False, False, True])
    none = shotcrete_force(*args, [False] * 4)
    assert (none.force[0] == 0.0).all() and (none.weight[0] == 0.0).all() and none.area[0] == 0.0
    thick = shotcrete_force(*args, [False, False, False, True], thickness=[0.1, 0.1, 0.1, 0.2])
    strong = shotcrete_force(*args, [False, False, False, True], strength=2000.0)
    heavy = shotcrete_force(*args, [False, False, False, True], unit_weight=30.0)
    assert np.allclose(thick.force, 2.0 * base.force) and np.allclose(thick.weight, 2.0 * base.weight)
    assert np.allclose(strong.force, 2.0 * base.force) and np.allclose(strong.weight, base.weight)
    assert np.allclose(heavy.weight, base.weight * 30.0 / 26.0) and np.allclose(heavy.force, base.force)


def test_each_bad_datum_of_the_shotcrete_has_its_code():
    """RF-22; a face without shotcrete is not looked at (its normal may be NaN, as spec 004 gives it
    for a half-space without a face)."""

    from ogr_coreblock.support import shotcrete_force

    wedge, kinds = _wedge()
    normals, areas, edges = wedge.face_normal[0], wedge.face_area[0], wedge.edge_length[0]
    on = [False, False, False, True]

    def code(n=normals, a=areas, e=edges, k=kinds, mask=on, **props):
        return shotcrete_force(n, a, e, k, mask, **props).code[0]

    loose = normals.copy()
    loose[2] = np.nan
    assert code() == 0 and code(n=loose) == 0
    bad = normals.copy()
    bad[3] = np.nan
    assert code(n=bad) == Code.VECTOR_NOT_FINITE
    assert code(a=[1.0, 1.0, 1.0, -1.0]) == Code.AREA_INVALID
    bad_edges = edges.copy()
    bad_edges[0, 1] = np.nan
    assert code(e=bad_edges) == Code.EDGE_LENGTH_INVALID
    assert code(k=[0, 0, 1, 7]) == Code.FACE_KIND_UNKNOWN
    assert code(thickness=-0.1) == Code.SHOTCRETE_INVALID
    assert code(strength=np.nan) == Code.SHOTCRETE_INVALID
    assert code(unit_weight=np.inf) == Code.SHOTCRETE_INVALID
    assert code(thickness=[np.nan, 0.1, 0.1, 0.1]) == 0


# ------------------------------------------------------------ T6: pressure (RF-18)


def test_a_pressure_on_a_flat_face_is_p_times_its_area_normal_to_it():
    from ogr_coreblock.support import pressure_force

    wedge, _ = _wedge()
    _, area = _closed_wedge()
    result = pressure_force(wedge.face_normal, wedge.face_area, [0.0, 0.0, 0.0, 50.0])
    assert result.valid[0]
    assert np.allclose(result.force[0, 3], [0.0, 50.0 * area, 0.0], atol=1e-9)
    assert (result.force[0, :3] == 0.0).all()
    assert np.allclose(result.passive[0], result.force[0, 3]) and (result.active[0] == 0.0).all()


def test_a_pressure_with_a_direction_and_the_active_and_passive_sums():
    """The help of the reference programs for slopes: a pressure may have its own trend and plunge;
    p · A along it. Rule 7 for ``direction`` and ``active``."""

    from ogr_coreblock.orientation import line_vector
    from ogr_coreblock.support import pressure_force

    wedge, _ = _wedge()
    area_up, area_face = wedge.face_area[0, 2], wedge.face_area[0, 3]
    down_north = line_vector(0.0, 30.0).vector[0]
    direction = np.full((4, 3), np.nan)
    direction[3] = 2.0 * down_north
    result = pressure_force(wedge.face_normal, wedge.face_area, [0.0, 0.0, 20.0, 50.0], direction,
                            active=[False, False, True, False])
    assert np.allclose(result.force[0, 3], 50.0 * area_face * down_north, atol=1e-9)
    assert np.allclose(result.force[0, 2], [0.0, 0.0, -20.0 * area_up], atol=1e-9)
    assert np.allclose(result.active[0], result.force[0, 2]) and np.allclose(result.passive[0], result.force[0, 3])


def test_each_bad_datum_of_a_pressure_has_its_code():
    from ogr_coreblock.support import pressure_force

    wedge, _ = _wedge()
    normals, areas = wedge.face_normal[0], wedge.face_area[0]
    loose = normals.copy()
    loose[0] = np.nan
    assert pressure_force(loose, areas, [0.0, 0.0, 0.0, 50.0]).code[0] == 0
    assert pressure_force(loose, areas, [5.0, 0.0, 0.0, 50.0]).code[0] == Code.VECTOR_NOT_FINITE
    assert pressure_force(normals, areas, [0.0, 0.0, 0.0, -5.0]).code[0] == Code.SUPPORT_PRESSURE_INVALID
    assert pressure_force(normals, areas, [0.0, 0.0, 0.0, np.nan]).code[0] == Code.SUPPORT_PRESSURE_INVALID
    direction = np.full((4, 3), np.nan)
    direction[3] = 0.0
    assert pressure_force(normals, areas, [0.0, 0.0, 0.0, 5.0], direction).code[0] == Code.VECTOR_ZERO
    direction[3] = [np.nan, 1.0, 0.0]
    assert pressure_force(normals, areas, [0.0, 0.0, 0.0, 5.0], direction).code[0] == Code.VECTOR_NOT_FINITE
    assert pressure_force(normals, [np.nan, 1.0, 1.0, 1.0], [0.0, 0.0, 0.0, 5.0]).code[0] == Code.AREA_INVALID
