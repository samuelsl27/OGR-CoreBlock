# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013: the measures and the scaling of blocks against external sources (RF-1, RF-4, RF-5,
«Validación numérica»).

- The default planar block of the slope reference program (its session notes and capture 122:
  maximum persistence of the failure plane 27.67 m, volume 555.5 m³, weight 14443.1 kN).
- The theory manual of the tunnel reference program, §9: the roof wedge of maximum size of a 5 m
  square tunnel, 5.208 m³ and 5.103 m² per joint.
- The wedge-size tutorial of the reference program for wedges in slopes (version 4): «all linear
  wedge dimensions are scaled by the same factor» and, with several values, «the smallest ratio of
  scaled dimension / original dimension»; and the helps of scaling of the three programs: the value
  that gives the smallest block governs.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.geometry import BlockLayout, FaceKind
from ogr_coreblock.orientation import plane_normal

J, F, C = FaceKind.JOINT, FaceKind.FREE, FaceKind.CLIP


def default_planar_block():
    """The default planar model of the slope reference program: slope face 65/185 of 15 m, upper face
    horizontal, failure plane 30/185 that leaves the upper face 7.5 m behind the crest, 25 m long
    between two vertical release planes. The crest at (0, 0, 15). Half-spaces: failure plane, slope
    face, upper face, two release planes."""

    out = np.array([np.sin(np.radians(185.0)), np.cos(np.radians(185.0)), 0.0])  # horizontal, out of the slope
    strike = np.array([np.sin(np.radians(95.0)), np.cos(np.radians(95.0)), 0.0])
    crest = np.array([0.0, 0.0, 15.0])
    failure = -plane_normal(30.0, 185.0).vector[0]  # the block lies above it
    slope = plane_normal(65.0, 185.0).vector[0]
    normals = np.array([failure, slope, [0.0, 0.0, 1.0], strike, -strike])
    points = np.array([crest - 7.5 * out, crest, crest, crest + 12.5 * strike, crest - 12.5 * strike])
    return normals, np.einsum("kd,kd->k", normals, points), BlockLayout((J, F, F, C, C))


def roof_wedge_of_section_9():
    """The roof wedge of maximum size of §9: a 5 m square tunnel along the North (roof z = 2.5,
    walls x = ±2.5), joints 45/180, 45/060, 45/300 with code 111 (below the three), its exposed face
    the equilateral triangle of side 5 m that fills the roof."""

    side = 5.0
    corners = np.array([[-2.5, 0.0], [2.5, 0.0], [0.0, side * np.sqrt(3.0) / 2.0]])
    normals, ds = [], []
    for dip_direction, (a, b) in zip((180.0, 60.0, 300.0), ((0, 1), (1, 2), (2, 0))):
        n = plane_normal(45.0, dip_direction).vector[0]
        normals.append(n)
        ds.append(n @ np.array([*corners[a], 2.5]))
    normals.append([0.0, 0.0, -1.0])
    ds.append(-2.5)
    return np.array(normals), np.array(ds), BlockLayout((J, J, J, F))


def test_the_default_planar_block_of_the_slope_program():
    from ogr_coreblock.geometry import block_measures

    normals, ds, layout = default_planar_block()
    m = block_measures(normals, ds, 26.0, layout=layout)
    assert m.valid[0], m.code
    assert abs(m.persistence[0, 0] - 27.67) <= 0.005, m.persistence[0, 0]
    assert abs(m.volume[0] - 555.5) <= 0.05, m.volume[0]
    assert abs(m.weight[0] - 14443.1) <= 0.05, m.weight[0]


def test_the_roof_wedge_of_section_9_of_the_tunnel_manual():
    from ogr_coreblock.geometry import block, block_measures

    normals, ds, layout = roof_wedge_of_section_9()
    m = block_measures(normals, ds, layout=layout)
    assert m.valid[0], m.code
    assert abs(m.volume[0] - 5.208) <= 0.0005, m.volume[0]
    areas = block(normals, ds, layout).face_area[0]
    assert np.all(np.abs(areas[:3] - 5.103) <= 0.0005), areas
    assert np.isclose(m.exposed_area[0], 25.0 * np.sqrt(3.0) / 4.0, rtol=1e-12)
