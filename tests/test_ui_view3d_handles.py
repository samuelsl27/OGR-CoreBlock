# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, change of 2026-12-11: what the cursor finds and where a handle goes, with numbers only —
the segment under the cursor (RF-24), the constraints of a handle (RF-27) and its snapping (RF-28). No
Qt and no OpenGL here; the projection is ``camera.project``, checked against VTK in
``test_ui_view3d_scene.py``."""

from __future__ import annotations

import math

import numpy as np

W, H = 400, 300
CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def _plan(points, view="plan"):
    from ogr_coreblock.ui.view3d.camera import standard

    return standard(view, 0.0, np.asarray(points, float), W, H)


def _pixel(camera, point):
    from ogr_coreblock.ui.view3d.camera import project

    return project(camera, [point], W, H)[0][0]


def _cube_mesh(shift=(0, 0, 0), size=1.0):
    from ogr_coreblock.ui.view3d import Block3D
    from ogr_coreblock.ui.view3d.mesh import BlockMesh

    return BlockMesh.build((Block3D("b", "B", CUBE * size + np.array(shift, float), CUBE_FACES),))


# ------------------------------------------------------------ RF-24: the segment under the cursor


def test_the_nearest_points_of_a_line_and_a_segment_as_lumelsky():
    from ogr_coreblock.ui.view3d.handles import nearest_on_segments

    origin, direction = np.zeros(3), np.array([0.0, 0.0, 1.0])
    starts = np.array([[1.0, -1.0, 2.0], [1.0, 0.0, 0.0], [1.0, 1.0, -4.0], [2.0, 2.0, 2.0]])
    ends = np.array([[1.0, 1.0, 2.0], [1.0, 0.0, 3.0], [2.0, 3.0, -4.0], [2.0, 2.0, 2.0]])
    s, t = nearest_on_segments(origin, direction, starts, ends)
    # crossing: the middle of the segment, 2 along the line
    assert math.isclose(s[0], 0.5, abs_tol=1e-12) and math.isclose(t[0], 2.0, abs_tol=1e-12)
    # parallel to the line: its start, and the foot of the start on the line
    assert math.isclose(s[1], 0.0, abs_tol=1e-12) and math.isclose(t[1], 0.0, abs_tol=1e-12)
    # the nearest is an end: clamped to the start
    assert math.isclose(s[2], 0.0, abs_tol=1e-12) and math.isclose(t[2], -4.0, abs_tol=1e-12)
    # a segment of no length is its point
    assert math.isclose(s[3], 0.0, abs_tol=1e-12) and math.isclose(t[3], 2.0, abs_tol=1e-12)


def _two_bolts():
    starts = np.array([[0.2, 0.5, 3.0], [0.8, 0.5, 3.0]])
    ends = np.array([[0.2, 0.5, 5.0], [0.8, 0.5, 5.0]])
    return starts, ends


def test_a_segment_is_under_the_cursor_within_five_pixels_and_the_nearest_wins():
    from ogr_coreblock.ui.view3d.handles import segment_under

    starts, ends = _two_bolts()
    for view in ("front", "perspective"):
        camera = _plan(np.vstack([starts, ends, CUBE]), view)
        a = _pixel(camera, (starts[0] + ends[0]) / 2.0)
        b = _pixel(camera, (starts[1] + ends[1]) / 2.0)
        found = segment_under(camera, W, H, a[0] + 4.0, a[1], starts, ends)
        assert found is not None and found[0] == 0 and found[1] <= 4.0 + 1e-9
        if view == "front":  # the bolt is upright on the screen: the cursor is 4 px off it
            assert math.isclose(found[1], 4.0, abs_tol=1e-9)
        assert segment_under(camera, W, H, a[0] + 6.0, a[1], starts, ends) is None or (b[0] - a[0]) < 12.0
        # between the two, the nearer
        x = a[0] + (b[0] - a[0]) * 0.45
        if abs(b[0] - a[0]) * 0.45 <= 5.0:
            assert segment_under(camera, W, H, x, a[1], starts, ends)[0] == 0
    camera = _plan(np.vstack([starts, ends]), "front")
    a = _pixel(camera, (starts[0] + ends[0]) / 2.0)
    assert segment_under(camera, W, H, a[0] + 6.0, a[1], starts, ends) is None


def test_a_segment_behind_an_opaque_block_does_not_count_and_one_in_front_does():
    from ogr_coreblock.ui.view3d.handles import segment_under

    mesh = _cube_mesh((-1.0, -1.0, 0.0), 2.0)  # x, y in [-1, 1], z in [0, 2]
    blocker = (mesh.points, mesh.triangles, mesh.triangle_block, np.ones(1, bool))
    below = (np.array([[-0.5, 0.0, 1.0]]), np.array([[0.5, 0.0, 1.0]]))  # inside the block: hidden from anywhere
    above = (np.array([[-0.5, 0.0, 3.0]]), np.array([[0.5, 0.0, 3.0]]))  # over it
    for view in ("plan", "perspective"):
        camera = _plan(np.vstack([mesh.points, below[0], above[1]]), view)
        for (s, e), seen in ((below, False), (above, True)):
            x, y = _pixel(camera, (s[0] + e[0]) / 2.0)
            found = segment_under(camera, W, H, x, y + 2.0, s, e, blocker=blocker)
            assert (found is not None) == seen, (view, seen)
            assert segment_under(camera, W, H, x, y + 2.0, s, e) is not None  # no blocker: seen
    hidden = (mesh.points, mesh.triangles, mesh.triangle_block, np.zeros(1, bool))  # a hidden block hides nothing
    camera = _plan(np.vstack([mesh.points, below[0]]), "plan")
    x, y = _pixel(camera, (below[0][0] + below[1][0]) / 2.0)
    assert segment_under(camera, W, H, x, y, *below, blocker=hidden) is not None


# ------------------------------------------------------------ RF-27: where a handle moves


def _tube(a=1.0, length=10.0):
    """A tube of square section, walls x = ±a and z = ±a, from y = 0 to y = length: four quads."""

    vertices = np.array([[-a, 0, -a], [a, 0, -a], [a, 0, a], [-a, 0, a],
                         [-a, length, -a], [a, length, -a], [a, length, a], [-a, length, a]], float)
    faces = ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    return vertices, faces


def _wall_crossings(origin, direction, a=1.0, length=10.0):
    """Closed form: where a line meets the four walls of the tube, inside them, by its parameter."""

    out = []
    for axis in (0, 2):
        for side in (-a, a):
            if abs(direction[axis]) < 1e-15:
                continue
            t = (side - origin[axis]) / direction[axis]
            p = origin + t * direction
            other = 2 - axis
            if abs(p[other]) <= a + 1e-12 and -1e-12 <= p[1] <= length + 1e-12:
                out.append((t, p, axis, side))
    return sorted(out, key=lambda c: c[0])


def test_on_a_plane_and_free_the_handle_goes_where_the_line_of_sight_meets_its_plane():
    from ogr_coreblock.ui.view3d.camera import ray
    from ogr_coreblock.ui.view3d.handles import on_plane, on_screen_plane

    point, normal = np.array([0.0, 0.0, 1.0]), np.array([0.3, -0.2, 1.0]) / np.linalg.norm([0.3, -0.2, 1.0])
    for view in ("plan", "front", "perspective"):
        camera = _plan(CUBE * 4.0, view)
        for x, y in ((120.0, 80.0), (300.0, 210.0)):
            o, d = ray(camera, x, y, W, H)
            got = on_plane(camera, W, H, x, y, point, normal)
            if abs(d @ normal) < 1e-12:
                assert got is None
                continue
            t = ((point - o) @ normal) / (d @ normal)
            if not camera.parallel and t <= 0.0:
                assert got is None
                continue
            assert np.allclose(got, o + t * d, rtol=1e-9, atol=1e-9) and abs((got - point) @ normal) < 1e-9
            # free: on the plane of the screen through where the drag started
            start = np.array([1.0, 2.0, 0.5])
            free = on_screen_plane(camera, W, H, x, y, start)
            assert abs((free - start) @ camera.direction) < 1e-9
            assert np.allclose(free, o + ((start - o) @ camera.direction) / (d @ camera.direction) * d, atol=1e-9)
    # a plane the line of sight runs along, and one behind the eye: the handle does not move
    camera = _plan(CUBE * 4.0, "front")
    assert on_plane(camera, W, H, 100.0, 100.0, point, np.array([0.0, 0.0, 1.0])) is None
    eye = _plan(CUBE * 4.0, "perspective")
    behind = eye.position - 5.0 * eye.direction
    assert on_plane(eye, W, H, 200.0, 150.0, behind, eye.direction) is None


def test_on_a_tube_the_handle_keeps_to_the_wall_it_was_taken_on():
    from ogr_coreblock.ui.view3d.camera import ray
    from ogr_coreblock.ui.view3d.handles import on_surface

    vertices, faces = _tube()
    camera = _plan(vertices, "perspective")
    x0, y0 = W / 2.0, H / 2.0
    crossings = _wall_crossings(*ray(camera, x0, y0, W, H))
    assert len(crossings) == 2  # through the near wall and the far one
    for near_or_far in (0, 1):
        previous = crossings[near_or_far][1]
        for x, y in ((x0 + 2.0, y0 - 1.0), (x0 + 6.0, y0 - 3.0), (x0 - 9.0, y0 + 4.0)):
            got = on_surface(camera, W, H, x, y, vertices, faces, previous)
            new = _wall_crossings(*ray(camera, x, y, W, H))
            assert len(new) == 2
            # the near one stays the near one and the far one the far one, at the closed form
            assert np.allclose(got, new[near_or_far][1], rtol=1e-9, atol=1e-9), (near_or_far, got)
            previous = got


def test_on_a_tube_seen_along_its_axis_the_head_goes_round_the_section_at_the_same_chainage():
    from ogr_coreblock.ui.view3d.handles import on_surface

    vertices, faces = _tube()
    camera = _plan(vertices, "front")  # looking north, along the tube
    previous = np.array([1.0, 4.0, 0.3])
    # round the section: the right side, its upper corner, the top, the left side, the bottom
    path = [(1.0, 0.6), (1.0, 1.0), (0.4, 1.0), (-0.5, 1.0), (-1.0, 0.2), (-1.0, -1.0), (0.7, -1.0)]
    for px, pz in path:
        x, y = _pixel(camera, (px, 4.0, pz))
        got = on_surface(camera, W, H, x + 0.3, y - 0.2, vertices, faces, previous)  # a little off the line
        assert got is not None
        assert math.isclose(got[1], 4.0, abs_tol=1e-9), got  # the chainage is kept
        assert math.isclose(max(abs(got[0]), abs(got[2])), 1.0, abs_tol=1e-9)  # on the section
        gx, gy = _pixel(camera, got)
        assert math.hypot(gx - x, gy - y) < 0.5 + 0.37  # where the cursor points on the outline
        previous = got


def test_beside_the_outline_of_a_tube_in_perspective_the_handle_goes_to_the_edge_seen_nearest():
    from ogr_coreblock.ui.view3d.camera import project
    from ogr_coreblock.ui.view3d.handles import on_surface

    vertices, faces = _tube()
    camera = _plan(vertices, "perspective")
    edges = [(i, j) for f in faces for i, j in zip(f, f[1:] + f[:1])]
    xy, _ = project(camera, vertices, W, H)

    def nearest_on_outline(x, y):
        best = np.inf
        for i, j in edges:
            v, p = xy[j] - xy[i], np.array([x, y]) - xy[i]
            k = min(1.0, max(0.0, (p @ v) / (v @ v)))
            best = min(best, float(np.linalg.norm(p - k * v)))
        return best

    left = int(np.argmin(xy[:, 0]))
    for gap in (3.0, 7.0):
        x, y = xy[left][0] - gap, xy[left][1]
        got = on_surface(camera, W, H, x, y, vertices, faces, vertices[left])
        assert got is not None
        gx, gy = project(camera, [got], W, H)[0][0]
        assert math.isclose(math.hypot(gx - x, gy - y), nearest_on_outline(x, y), abs_tol=1e-6)
        assert sum(math.isclose(abs(c), 1.0, abs_tol=1e-9) for c in (got[0], got[2])) == 2  # on an edge of it
    x, y = xy[left][0] - 11.0, xy[left][1]
    assert on_surface(camera, W, H, x, y, vertices, faces, vertices[left]) is None


# ------------------------------------------------------------ RF-28: snapping


def _scene(**handle):
    """A block in place, a block separated by its direction, a rock surface, the bolts a handle moves
    and other rods; the view's mesh and options."""

    from ogr_coreblock.ui.view3d import Block3D, Handle3D, Segments3D, Surface3D, View3DData, View3DOptions
    from ogr_coreblock.ui.view3d.mesh import BlockMesh

    rock = Surface3D("rock", "Rock", [[-5, -5, -2], [5, -5, -2], [5, 5, -2], [-5, 5, -2]], ((0, 1, 2, 3),), "#cccccc")
    bolts = Segments3D("bolts", "Bolts", [[3.0, 3.0, 0.0]], [[3.0, 3.0, 1.0]], "red")
    rods = Segments3D("rods", "Rods", [[-3.0, 3.0, 0.0]], [[-3.0, 3.0, 1.0]], "blue")
    blocks = (Block3D("b", "B", CUBE, CUBE_FACES),
              Block3D("s", "S", CUBE + [2.0, -3.0, 0.0], CUBE_FACES, direction=(0, 0, 1)))
    handle = Handle3D("h", [("bolts", 0, "end")], **handle)
    data = View3DData(blocks=blocks, surfaces=(rock,), segments=(bolts, rods), handles=(handle,))
    return data, BlockMesh.build(blocks), View3DOptions(), handle


def _candidates(data, mesh, options, handle, separation=0.2, hidden=()):
    from ogr_coreblock.ui.view3d.handles import snap_candidates

    offsets = mesh.offsets(separation)
    visible = np.array([k not in hidden for k in mesh.keys])
    return snap_candidates(data, mesh, options, offsets, visible, handle)


def test_a_handle_snaps_only_to_the_classes_it_asks_for_and_to_what_is_drawn_in_place():
    from dataclasses import replace

    data, mesh, options, handle = _scene(snap=("blocks", "surfaces", "segments"))
    found = {tuple(p) for p in _candidates(data, mesh, options, handle)}
    assert (1.0, 1.0, 1.0) in found  # the block in place
    assert (2.0, -3.0, 0.0) not in found and (2.0, -3.0, 0.0 + 0.2 * mesh.diagonal()) not in found  # separated
    assert (5.0, 5.0, -2.0) in found  # the rock
    assert (-3.0, 3.0, 1.0) in found  # the rods
    assert (3.0, 3.0, 0.0) not in found and (3.0, 3.0, 1.0) not in found  # never the segment it moves
    # with no separation the second block is in place and counts
    assert (2.0, -3.0, 0.0) in {tuple(p) for p in _candidates(data, mesh, options, handle, separation=0.0)}
    for snap, present, absent in ((("blocks",), (1.0, 1.0, 1.0), (5.0, 5.0, -2.0)),
                                  (("surfaces",), (5.0, 5.0, -2.0), (-3.0, 3.0, 1.0)),
                                  (("segments",), (-3.0, 3.0, 1.0), (1.0, 1.0, 1.0))):
        _d, _m, _o, h = _scene(snap=snap)
        found = {tuple(p) for p in _candidates(data, mesh, options, h)}
        assert present in found and absent not in found, snap
    assert len(_candidates(*_scene()[:3], _scene()[3])) == 0  # asks for nothing
    # what is not drawn is not a target: a hidden block, hidden segments, a hidden or invisible context
    assert (1.0, 1.0, 1.0) not in {tuple(p) for p in _candidates(data, mesh, options, handle, hidden=("b",))}
    assert (-3.0, 3.0, 1.0) not in {tuple(p) for p in _candidates(data, mesh, replace(options, show_segments=False),
                                                                    handle)}
    for hidden_context in (replace(options, show_context=False), replace(options, opacity=0.0)):
        assert (5.0, 5.0, -2.0) not in {tuple(p) for p in _candidates(data, mesh, hidden_context, handle)}


def test_a_handle_goes_to_the_vertex_seen_nearest_and_of_two_in_the_same_pixel_to_the_nearer():
    from ogr_coreblock.ui.view3d.handles import snap_to_vertex

    vertices, _faces = _tube()
    camera = _plan(vertices, "front")  # the rings at y = 0 and y = 10 fall in the same pixels
    x, y = _pixel(camera, (1.0, 0.0, 1.0))
    for previous, expected in (((1.0, 8.0, 0.5), (1.0, 10.0, 1.0)), ((0.9, 3.0, 0.5), (1.0, 0.0, 1.0))):
        got = snap_to_vertex(camera, W, H, x + 6.0, y + 4.0, vertices, np.array(previous))
        assert np.allclose(got, expected), (previous, got)
    assert snap_to_vertex(camera, W, H, x + 9.0, y + 6.0, vertices, np.zeros(3)) is None  # 10.8 px away


def test_where_a_handle_goes_snapped_or_on_its_constraint():
    from ogr_coreblock.ui.view3d.handles import handle_target

    data, mesh, options, handle = _scene(constraint="plane", plane_point=(0, 0, 0.5), plane_normal=(0, 0, 1),
                                         snap=("blocks",))
    camera = _plan(np.vstack([mesh.points, [[5, 5, -2], [-5, -5, -2]]]), "plan")
    candidates = _candidates(data, mesh, options, handle)
    x, y = _pixel(camera, (1.0, 1.0, 1.0))
    # (1, 1, 0) and (1, 1, 1) fall in the same pixel of the plan: the nearer to where the handle was
    point, snapped = handle_target(camera, W, H, x + 5.0, y, handle, data, candidates, np.zeros(3),
                                   np.array([0.0, 0.0, 1.0]))
    assert snapped and np.allclose(point, (1.0, 1.0, 1.0))  # snapped, even off its plane
    point, snapped = handle_target(camera, W, H, x + 40.0, y, handle, data, candidates, np.zeros(3), np.zeros(3))
    assert not snapped and math.isclose(point[2], 0.5, abs_tol=1e-9)  # on its plane
    free = _scene()[3]
    point, snapped = handle_target(camera, W, H, x + 40.0, y, free, data, np.zeros((0, 3)), np.array([0, 0, 3.0]),
                                   np.zeros(3))
    assert not snapped and math.isclose(point[2], 3.0, abs_tol=1e-9)  # free: the plane of the screen
    on_rock = _scene(constraint="surface", surface="rock")[3]
    point, _ = handle_target(camera, W, H, x + 40.0, y, on_rock, data, np.zeros((0, 3)), np.zeros(3), np.zeros(3))
    assert math.isclose(point[2], -2.0, abs_tol=1e-9)
    # off the rock, seen more than 10 px from it: it does not move
    assert handle_target(camera, W, H, 3.0, 3.0, on_rock, data, np.zeros((0, 3)), np.zeros(3), np.zeros(3)) is None
