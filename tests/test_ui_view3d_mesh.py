# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015: the blocks of the 3D view as one mesh — separation and drag (RF-8, RF-9), what the mouse
picks (RF-10, RF-11) and where the labels go (RF-2). No Qt and no OpenGL here."""

from __future__ import annotations

import math

import numpy as np

CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def _block(key, shift=(0, 0, 0), **kwargs):
    from ogr_coreblock.ui.view3d import Block3D

    return Block3D(key, key.upper(), CUBE + np.array(shift, float), CUBE_FACES, **kwargs)


def test_one_mesh_for_all_the_blocks_with_their_colours():
    from ogr_coreblock.ui.colours import block_colour
    from ogr_coreblock.ui.view3d import Block3D
    from ogr_coreblock.ui.view3d.mesh import BlockMesh, rgb

    empty = Block3D("e", "E", np.zeros((0, 3)), ())
    faces = tuple(f"#0000{k:02x}" for k in range(6))
    mesh = BlockMesh.build((_block("a", colour="#ff0000"), empty, _block("b", (3, 0, 0)),
                            _block("c", (6, 0, 0), face_colours=faces)))
    assert mesh.keys == ("a", "b", "c") and mesh.points.shape == (24, 3)
    assert len(mesh.faces) == 18 and len(mesh.triangles) == 36 and len(mesh.edges) == 36
    assert (mesh.face_rgb[:6] == [255, 0, 0]).all()
    assert (mesh.face_rgb[6:12] == rgb(block_colour(2))).all()  # the third block of the view
    assert [tuple(c) for c in mesh.face_rgb[12:]] == [tuple(rgb(c)) for c in faces]
    assert math.isclose(mesh.diagonal(), math.sqrt(7 * 7 + 1 + 1))


def test_separating_moves_each_block_along_its_direction_and_leaves_the_others():
    from ogr_coreblock.ui.view3d.mesh import BlockMesh

    mesh = BlockMesh.build((_block("a", direction=(0, 0, -3)), _block("b", (3, 0, 0))))
    length = mesh.diagonal()
    offsets = mesh.offsets(0.5)
    assert np.allclose(offsets[0], [0, 0, -0.5 * length]) and np.allclose(offsets[1], 0.0)
    assert np.allclose(mesh.offsets(-0.25)[0], [0, 0, 0.25 * length])  # inwards
    with_drag = mesh.offsets(0.0, drags=[2.0, 5.0])
    assert np.allclose(with_drag[0], [0, 0, -2.0]) and np.allclose(with_drag[1], 0.0)
    moved = mesh.moved(offsets)
    assert np.allclose(moved[:8], CUBE + offsets[0]) and np.allclose(moved[8:], mesh.points[8:])
    assert np.allclose(mesh.centres(offsets)[0], [0.5, 0.5, 0.5 - 0.5 * length])


def test_a_line_of_sight_meets_the_front_block_and_skips_the_hidden_ones():
    from ogr_coreblock.ui.view3d.mesh import BlockMesh, hit

    mesh = BlockMesh.build((_block("a"), _block("b", (0, 3, 0))))
    origin, direction = np.array([0.5, -10.0, 0.5]), np.array([0.0, 1.0, 0.0])
    owner, distance = hit(origin, direction, mesh.points, mesh.triangles, mesh.triangle_block)
    assert owner == 0 and math.isclose(distance, 10.0)
    owner, distance = hit(origin, direction, mesh.points, mesh.triangles, mesh.triangle_block, visible=[False, True])
    assert owner == 1 and math.isclose(distance, 13.0)
    assert hit(origin, -direction, mesh.points, mesh.triangles, mesh.triangle_block) is None  # behind the eye
    assert hit(np.array([5.0, -10.0, 0.5]), direction, mesh.points, mesh.triangles, mesh.triangle_block) is None
    # on an edge of two triangles, still a hit
    assert hit(np.array([0.5, -10.0, 0.5 + 1e-12]), direction, mesh.points, mesh.triangles,
               mesh.triangle_block)[0] == 0


def test_dragging_follows_the_cursor_along_the_direction_and_end_on_the_vertical():
    from ogr_coreblock.ui.view3d.camera import project, standard
    from ogr_coreblock.ui.view3d.mesh import drag_amount

    camera = standard("front", 0.0, CUBE, 400, 400)  # looking north: east right, up up
    anchor = np.array([0.5, 0.0, 0.5])
    east = np.array([1.0, 0.0, 0.0])
    per_metre = project(camera, np.stack([anchor, anchor + east]), 400, 400)[0]
    px = per_metre[1, 0] - per_metre[0, 0]
    assert math.isclose(drag_amount(camera, 400, 400, anchor, east, 2 * px, 0), 2.0)
    assert math.isclose(drag_amount(camera, 400, 400, anchor, east, 0, 50), 0.0, abs_tol=1e-12)
    # the direction north is seen end on: dragging down drags out
    north = np.array([0.0, 1.0, 0.0])
    assert math.isclose(drag_amount(camera, 400, 400, anchor, north, 0, 3 * px), 3.0)


def test_the_label_goes_outside_the_vertex_farthest_from_the_centre_and_none_overlaps():
    from ogr_coreblock.ui.view3d.camera import project, standard
    from ogr_coreblock.ui.view3d.mesh import BlockMesh, label_anchors, label_box, place_labels

    spike = np.vstack([CUBE, [[0.5, 0.5, 4.0]]])  # a tall top vertex
    from ogr_coreblock.ui.view3d import Block3D

    block = Block3D("s", "S", spike, ((0, 3, 2, 1), (0, 1, 8), (1, 2, 8), (2, 3, 8), (3, 0, 8)))
    mesh = BlockMesh.build((block,))
    camera = standard("front", 0.0, spike, 400, 400)
    (b, anchor, outward), = label_anchors(camera, 400, 400, mesh, mesh.offsets(0.0), [True])
    top = project(camera, spike[8:9], 400, 400)[0][0]
    assert b == 0 and np.allclose(anchor, top) and outward[1] < -0.99  # up on the screen
    box = label_box(anchor, outward, (20.0, 10.0))
    assert box[1] + box[3] <= anchor[1] and box[0] <= anchor[0] <= box[0] + box[2] + 6.0
    assert label_anchors(camera, 400, 400, mesh, mesh.offsets(0.0), [False]) == []
    # thirty labels on the same spot: only the first; apart: all
    assert place_labels([(10.0, 10.0, 20.0, 10.0)] * 30) == [0]
    boxes = [(30.0 * k, 0.0, 20.0, 10.0) for k in range(30)]
    assert place_labels(boxes) == list(range(30))
    kept = place_labels([(float(x), float(y), 25.0, 12.0) for x, y in np.random.default_rng(15).uniform(0, 300, (400, 2))])
    chosen = [(float(x), float(y)) for x, y in np.random.default_rng(15).uniform(0, 300, (400, 2))]
    for i in kept:
        for j in kept:
            if i < j:
                (x1, y1), (x2, y2) = chosen[i], chosen[j]
                assert not (abs(x1 - x2) < 25.0 and abs(y1 - y2) < 12.0)
