# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 015, RF-49 and RF-50: what is left of the faces and the lines of the scene when they are cut to what
a camera sees (``view3d/clip.py``). Against closed values, by their geometry: the area a face covers in the
picture and the ends of a line, with numbers only. At the end, the pictures of the scene that cuts (T59),
against those of the one that does not: skipped where VTK cannot paint off screen (RF-16 of spec 001)."""

from __future__ import annotations

import math

import numpy as np
from _view3d import cutting, require_opengl, require_whole_without_cut

WIDTH, HEIGHT = 640.0, 480.0
#: near enough to the eye to cut nothing but what goes on behind it
NEAR = 0.01


def _camera(parallel, distance=10.0, focal=(0.0, 0.0, 0.0)):
    """Looking north, up up: x to the right of the picture and z up it; the picture is 8 m high at the origin."""

    from ogr_coreblock.ui.view3d.camera import Camera

    angle = math.degrees(2.0 * math.atan(4.0 / 10.0))
    return Camera(np.array(focal, float), np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0]), distance, parallel, 4.0,
                  angle)


def _faces(*polygons, triangles=None):
    """The faces of ``polygons`` (lists of corners), each cut in the triangles of its fan if none are given."""

    from ogr_coreblock.ui.view3d.clip import Faces

    points = np.vstack([np.asarray(p, float) for p in polygons])
    offsets = np.concatenate([[0], np.cumsum([len(p) for p in polygons])])
    if triangles is None:
        triangles = [(a, a + k, a + k + 1, f) for f, (a, b) in enumerate(zip(offsets[:-1], offsets[1:]))
                     for k in range(1, b - a - 1)]
    triangles = np.array(triangles)
    return Faces(points, offsets, np.arange(len(points)), triangles[:, :3], triangles[:, 3])


def _cut(faces, camera, near=NEAR, outwards=0.0, values=None):
    from ogr_coreblock.ui.view3d.clip import view_planes

    return faces.cut(view_planes(camera, WIDTH, HEIGHT, near, outwards), values)


def _areas(piece, camera, count):
    """The pixels² each of the ``count`` faces covers, by the shoelace formula on the corners of its pieces."""

    from ogr_coreblock.ui.view3d.camera import project

    out = np.zeros(count)
    for a, b, face in zip(piece.offsets[:-1], piece.offsets[1:], piece.source):
        xy, _ = project(camera, piece.points[piece.corners[a:b]], WIDTH, HEIGHT)
        x, y = xy.T
        out[face] += abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2.0
    return out


def _wall(x0, x1, z0, z1, y=0.0):
    """A rectangle seen squarely."""

    return [[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]]


#: pixels per metre at the origin
SCALE = HEIGHT / 8.0


def test_the_planes_hold_what_the_picture_shows():
    from ogr_coreblock.ui.view3d.camera import project, standard
    from ogr_coreblock.ui.view3d.clip import view_planes

    rng = np.random.default_rng(1)
    points = rng.uniform(-9.0, 9.0, (4000, 3))
    box = np.array([[x, y, z] for x in (-2.0, 3.0) for y in (1.0, 2.0) for z in (0.0, 4.0)])
    for view in ("perspective", "front", "side", "plan"):
        for outwards in (0.0, 30.0, -30.0):
            camera = standard(view, 35.0, box, WIDTH, HEIGHT)
            normals, distances = view_planes(camera, WIDTH, HEIGHT, 2.0, outwards)
            assert normals.shape == (5, 3) and np.allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-12)
            inside = (points @ normals.T >= distances).all(axis=1)
            xy, depth = project(camera, points, WIDTH, HEIGHT)
            seen = ((depth >= 2.0 * 1.001) & (xy >= -outwards).all(axis=1)
                    & (xy <= [WIDTH + outwards, HEIGHT + outwards]).all(axis=1))
            assert 50 < seen.sum() < 3950 and (inside == seen).all(), (view, outwards)


def test_a_face_that_hides_the_whole_view_covers_it_with_no_corner_in_it():
    for parallel in (True, False):
        camera = _camera(parallel)
        piece = _cut(_faces(_wall(-50.0, 70.0, -40.0, 60.0)), camera)
        assert math.isclose(_areas(piece, camera, 1)[0], WIDTH * HEIGHT, rel_tol=1e-9), parallel
        # and its corners are those of the view, in metres: 8 m high at the origin
        corners = piece.points[np.unique(piece.corners)]
        assert np.allclose(np.abs(corners).max(axis=0), [4.0 * WIDTH / HEIGHT, 0.0, 4.0], atol=1e-9)


def test_a_face_cut_by_a_side_or_by_a_corner_keeps_its_exact_part():
    half = WIDTH / HEIGHT * 4.0  # half the width of the view at the origin, m
    cases = (("left", _wall(-half - 3.0, -half + 2.0, -1.0, 1.0), 2.0 * 2.0),
             ("right", _wall(half - 2.0, half + 9.0, -1.0, 1.0), 2.0 * 2.0),
             ("below", _wall(-1.0, 1.0, -7.0, -3.0), 2.0 * 1.0),
             ("above", _wall(-1.0, 1.0, 3.5, 30.0), 2.0 * 0.5),
             ("corner", _wall(half - 1.0, half + 1.0, 3.0, 5.0), 1.0),
             # a rhombus with its centre in the corner of the view: a quarter of it
             ("rhombus", [[half - 2.0, 0, 4.0], [half, 0, 2.0], [half + 2.0, 0, 4.0], [half, 0, 6.0]], 2.0),
             # the corner of the view cut off by the long side of a triangle: only that side is in it
             ("side alone", [[half - 1.0, 0, 5.0], [half + 1.0, 0, 3.0], [half + 9.0, 0, 13.0]], 0.0))
    for parallel in (True, False):
        camera = _camera(parallel)
        for name, polygon, area in cases:
            piece = _cut(_faces(polygon), camera)
            assert abs(_areas(piece, camera, 1)[0] - area * SCALE**2) < 1e-9 * WIDTH * HEIGHT, (name, parallel)


def test_a_face_that_goes_on_behind_the_eye_keeps_what_is_in_front():
    """A level ground 2 m under the eye, from 100 m behind it to 40 m in front: it fills the picture from
    the bottom to the row of its far side, at H/2 + k·2/40 pixels, k = (H/2)/tan(angle/2)."""

    camera = _camera(False)
    ground = [[-90.0, -110.0, -2.0], [90.0, -110.0, -2.0], [90.0, 30.0, -2.0], [-90.0, 30.0, -2.0]]
    piece = _cut(_faces(ground), camera)
    k = HEIGHT / 2.0 / (4.0 / 10.0)
    assert math.isclose(_areas(piece, camera, 1)[0], WIDTH * (HEIGHT / 2.0 - k * 2.0 / 40.0), rel_tol=1e-9)
    depth = (piece.points[np.unique(piece.corners)] - camera.position) @ camera.direction
    assert math.isclose(depth.min(), 2.0 / 0.4, rel_tol=1e-9) and math.isclose(depth.max(), 40.0, rel_tol=1e-9)
    # straight through the near plane: what is nearer goes away
    wall = [[1.0, -20.0, -1.0], [1.0, 0.0, -1.0], [1.0, 0.0, 1.0], [1.0, -20.0, 1.0]]
    for parallel in (True, False):
        piece = _cut(_faces(wall), _camera(parallel), near=6.0)
        assert math.isclose(piece.points[np.unique(piece.corners)][:, 1].min(), -10.0 + 6.0 * 1.001, rel_tol=1e-9)


def test_the_eye_inside_the_ground_sees_only_what_is_ahead():
    from ogr_coreblock.ui.view3d.camera import project

    box = [[[x * 3.0, y * 5.0 - 10.0, z * 3.0] for x, y, z in face] for face in (
        ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), ((-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)),
        ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)),
        ((-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)))]
    camera = _camera(False)  # the eye in the centre of the box
    piece = _cut(_faces(*box), camera)
    areas = _areas(piece, camera, 6)
    assert areas[0] == 0.0 and (areas[1:] >= 0.0).all()  # the wall behind the eye
    assert math.isclose(areas.sum(), WIDTH * HEIGHT, rel_tol=1e-9)  # the others fill the picture, once
    front, _ = project(camera, box[1], WIDTH, HEIGHT)
    front = np.clip(front, 0.0, [WIDTH, HEIGHT])
    assert math.isclose(areas[1], np.prod(front.max(axis=0) - front.min(axis=0)), rel_tol=1e-9)


def test_faces_all_in_the_view_are_left_alone_and_those_out_of_it_go_away():
    half = WIDTH / HEIGHT * 4.0
    for parallel in (True, False):
        camera = _camera(parallel)
        # up to its very edge: nothing to cut, and the caller paints what it had
        assert _cut(_faces(_wall(-half, half, -4.0, 4.0), _wall(-1.0, 1.0, -1.0, 1.0)), camera, outwards=1e-9) is None
        inside, across, right, behind = (_wall(-1.0, 1.0, -1.0, 1.0), _wall(half - 1.0, half + 1.0, -1.0, 1.0),
                                         _wall(half + 1.0, half + 2.0, -1.0, 1.0), _wall(-1.0, 1.0, -1.0, 1.0, -30.0))
        piece = _cut(_faces(inside, across, right, behind), camera)
        assert set(piece.source.tolist()) == {0, 1}
        # the one inside, with its own corners in their order
        first = piece.corners[piece.offsets[0]:piece.offsets[1]]
        assert piece.source[0] == 0 and np.array_equal(piece.points[first], np.array(inside))
        # across a corner of the view without touching it: out, though in none of its sides alone
        diagonal = [[half - 1.0, 0, 6.0], [half + 2.0, 0, 3.0], [half + 9.0, 0, 13.0]]
        piece = _cut(_faces(diagonal), camera)
        assert _areas(piece, camera, 1)[0] == 0.0 and len(piece.source) == 0 == len(piece.corners)


def test_random_triangles_against_the_intersection_of_half_planes():
    """The area of each in the picture against the convex hull (Qhull) of the vertices of its intersection
    with the rectangle of the view, worked out in the plane of the picture."""

    from scipy.optimize import linprog
    from scipy.spatial import ConvexHull, HalfspaceIntersection

    from ogr_coreblock.ui.view3d.camera import project

    rng = np.random.default_rng(7)
    triangles = np.concatenate([rng.uniform(-9.0, 9.0, (120, 3, 1)), rng.uniform(-3.0, 9.0, (120, 3, 1)),
                                rng.uniform(-9.0, 9.0, (120, 3, 1))], axis=2)
    sides = np.array([[-1.0, 0, 0], [1.0, 0, -WIDTH], [0, -1.0, 0], [0, 1.0, -HEIGHT]])
    for parallel in (True, False):
        camera = _camera(parallel)
        areas, cut = _areas(_cut(_faces(*triangles), camera), camera, len(triangles)), 0
        for triangle, area in zip(triangles, areas):
            xy, _ = project(camera, triangle, WIDTH, HEIGHT)
            hull = ConvexHull(xy)
            planes = np.vstack([hull.equations, sides])
            # the centre of the largest circle inside both, by linear programming
            best = linprog([0, 0, -1.0], A_ub=np.column_stack([planes[:, :2], np.ones(len(planes))]), b_ub=-planes[:, 2],
                           bounds=[(None, None), (None, None), (0, None)])
            expected = 0.0
            if best.status == 0 and best.x[2] > 1e-6:
                expected = ConvexHull(HalfspaceIntersection(planes, best.x[:2]).intersections).volume
                cut += expected < hull.volume * 0.999
            assert abs(area - expected) < 1e-9 * WIDTH * HEIGHT, (parallel, area, expected)
        assert cut > 30, cut


def test_a_face_with_a_notch_is_cut_by_its_own_triangles():
    half = WIDTH / HEIGHT * 4.0
    # an L: a foot of 6 m by 1 m that crosses the right side of the view, and a leg of 1 m by 2 m on its left end
    corner = np.array([half - 3.0, 0.0, -1.0])
    ell = corner + np.array([[0, 0, 0], [6.0, 0, 0], [6.0, 0, 1.0], [1.0, 0, 1.0], [1.0, 0, 3.0], [0, 0, 3.0]])
    faces = _faces(ell, triangles=[(0, 1, 2, 0), (0, 2, 3, 0), (0, 3, 4, 0), (0, 4, 5, 0)])
    for parallel in (True, False):
        camera = _camera(parallel)
        piece = _cut(faces, camera)
        # 3 m of the foot, 1 m high, and the 2 m of the leg above it
        assert math.isclose(_areas(piece, camera, 1)[0], (3.0 + 2.0) * SCALE**2, rel_tol=1e-9)


def test_the_values_of_a_field_are_those_of_the_face_at_the_cut():
    """A field that is linear in space keeps its formula at every new corner; two columns are two fields."""

    rng = np.random.default_rng(3)
    slope = np.array([0.7, -1.3, 2.1])
    polygons = [*rng.uniform(-9.0, 9.0, (30, 3, 3)), _wall(-1.0, 1.0, -1.0, 1.0)]
    points = np.vstack(polygons)
    one, two = points @ slope + 5.0, points @ slope[::-1]
    for parallel in (True, False):
        camera = _camera(parallel)
        piece = _cut(_faces(*polygons), camera, values=one)
        assert piece.values.shape == (len(piece.points),) and len(piece.points) > len(points)
        assert np.allclose(piece.values, piece.points @ slope + 5.0, rtol=0, atol=1e-9)
        both = _cut(_faces(*polygons), camera, values=np.column_stack([one, two]))
        assert np.allclose(both.values[:, 1], both.points @ slope[::-1], rtol=0, atol=1e-9)
        assert _cut(_faces(*polygons), camera).values is None


def test_the_margin_moves_the_cut():
    """Rule 7. The faces are cut a quarter of a pixel inside the view (plan: what macOS paints without fail)."""

    from ogr_coreblock.ui.view3d.clip import FACES_OUTWARDS

    assert FACES_OUTWARDS == -0.25
    for parallel in (True, False):
        camera = _camera(parallel)
        for outwards in (FACES_OUTWARDS, 3.0):
            piece = _cut(_faces(_wall(-50.0, 70.0, -40.0, 60.0)), camera, outwards=outwards)
            assert math.isclose(_areas(piece, camera, 1)[0], (WIDTH + 2 * outwards) * (HEIGHT + 2 * outwards),
                                rel_tol=1e-9)


def test_no_faces_and_faces_that_touch_the_side_of_the_view():
    from ogr_coreblock.ui.view3d.clip import Faces

    camera = _camera(True)
    none = Faces(np.zeros((0, 3)), [0], np.zeros(0, int), np.zeros((0, 3), int), np.zeros(0, int))
    assert _cut(none, camera) is None
    # by its side, from outside: it covers nothing
    half = WIDTH / HEIGHT * 4.0
    piece = _cut(_faces(_wall(half, half + 2.0, -1.0, 1.0)), camera)
    assert _areas(piece, camera, 1)[0] < 1e-9 * WIDTH * HEIGHT


# ---------------------------------------------------------------- the lines (extension of 2026-12-29, T64)
def _lines(segments, camera, near=NEAR, outwards=0.0):
    """The ``segments`` (pairs of ends) cut: (ends (K, 2, 3), source), or None."""

    from ogr_coreblock.ui.view3d.clip import cut_lines, view_planes

    points = np.asarray(segments, float).reshape(-1, 3)
    cut = cut_lines(points, np.arange(len(points)).reshape(-1, 2), view_planes(camera, WIDTH, HEIGHT, near, outwards))
    return None if cut is None else (cut[0].reshape(-1, 2, 3), cut[1])


def test_a_line_keeps_the_ends_of_its_part_in_the_view():
    half = WIDTH / HEIGHT * 4.0
    cases = (("from side to side", [[-50, 0, 1], [70, 0, 1]], [[-half, 0, 1], [half, 0, 1]]),
             ("from top to bottom, sloping", [[20, 0, 20], [-20, 0, -20]], [[4, 0, 4], [-4, 0, -4]]),
             ("its first end in the view", [[1, 0, -2], [1, 0, 50]], [[1, 0, -2], [1, 0, 4]]),
             ("its last end in the view", [[-60, 0, 3], [2, 0, 3]], [[-half, 0, 3], [2, 0, 3]]),
             ("across a corner", [[half - 3, 0, 5], [half + 1, 0, 1]], [[half - 2, 0, 4], [half, 0, 2]]))
    for parallel in (True, False):
        for name, segment, expected in cases:
            ends, source = _lines([segment], _camera(parallel))
            assert source.tolist() == [0] and np.allclose(ends[0], expected, rtol=0, atol=1e-9), (name, parallel)


def test_a_line_that_goes_on_behind_the_eye_keeps_what_is_in_front():
    # 2 m under the eye, from 100 m behind it to 40 m ahead: it comes into the picture by its bottom, 5 m ahead
    below = [[0, -110, -2], [0, 30, -2]]
    ends, _ = _lines([below], _camera(False))
    assert np.allclose(ends[0], [[0, -5, -2], [0, 30, -2]], rtol=0, atol=1e-9)
    ends, _ = _lines([below[::-1]], _camera(False))
    assert np.allclose(ends[0], [[0, 30, -2], [0, -5, -2]], rtol=0, atol=1e-9)
    # in parallel, and through the eye itself, from the near plane on
    for parallel, segment in ((True, below), (True, [[0, -50, 0], [0, 30, 0]]), (False, [[0, -50, 0], [0, 30, 0]])):
        ends, _ = _lines([segment], _camera(parallel), near=6.0)
        start = [0, -10.0 + 6.0 * 1.001, segment[0][2]]
        assert np.allclose(ends[0], [start, segment[1]], rtol=0, atol=1e-9), parallel


def test_a_line_out_of_the_view_goes_away_and_one_all_in_it_keeps_its_very_ends():
    half = WIDTH / HEIGHT * 4.0
    out = ([[half + 1, 0, -1], [half + 2, 0, 1]], [[-1, 0, 5], [1, 0, 9]], [[0, -30, 0], [1, -20, 1]],
           # past a corner of the view, in none of its sides alone
           [[half - 1, 0, 6], [half + 2, 0, 3]],
           # and one that only touches the side from outside, by its end
           [[half + 3, 0, 0], [half + 1e-9, 0, 0]])
    inside = [[0.1, 0.7, 0.3], [-1.1, 2.3, 1.7]]
    for parallel in (True, False):
        camera = _camera(parallel)
        assert _lines([inside, inside[::-1]], camera) is None  # nothing to cut: the caller paints what it had
        for segment in out:
            ends, source = _lines([segment], camera)
            assert len(ends) == 0 == len(source), (segment, parallel)
        ends, source = _lines([*out, inside], camera)
        assert source.tolist() == [len(out)] and np.array_equal(ends[0], inside)  # to the last bit


def test_a_line_along_the_side_of_the_view_is_kept_by_the_margin_of_the_widest():
    """Half its width is in the picture: the lines are cut half the widest of the scene plus a pixel outside
    the view (plan), and there go all the ends of the lines that leave it."""

    from ogr_coreblock.ui.view3d.clip import lines_outwards

    assert lines_outwards(1.5) == 1.75 and lines_outwards(10.0) == 6.0
    half, outwards = WIDTH / HEIGHT * 4.0, lines_outwards(3.0)
    assert outwards == 2.5
    beyond = outwards / SCALE
    for parallel in (True, False):
        ends, source = _lines([[[half, 0, -1], [half, 0, 9]], [[-90, 0, 4], [90, 0, 4]]], _camera(parallel),
                              outwards=outwards)
        assert source.tolist() == [0, 1]
        assert np.allclose(ends[0], [[half, 0, -1], [half, 0, 4 + beyond]], rtol=0, atol=1e-9)
        assert np.allclose(ends[1], [[-half - beyond, 0, 4], [half + beyond, 0, 4]], rtol=0, atol=1e-9)


def test_random_lines_end_where_they_did_or_at_the_side_of_the_view():
    """The view is convex: a part of a line, inside it, whose ends are those of the line or on its boundary
    is all of the line that is in it. The boundary is told by the projection of the picture, not the planes."""

    from ogr_coreblock.ui.view3d.camera import project

    rng = np.random.default_rng(11)
    segments = rng.uniform(-14.0, 14.0, (3000, 2, 3))
    size, along = np.array([WIDTH, HEIGHT]), np.linspace(0.0, 1.0, 401)[:, None]
    for parallel in (True, False):
        camera = _camera(parallel)
        ends, source = _lines(segments, camera)
        assert (np.diff(source) > 0).all() and 300 < len(source) < 2900  # in their order, and each once
        cut = 0
        for part, segment in zip(ends, segments[source]):
            xy, depth = project(camera, part, WIDTH, HEIGHT)
            assert (xy > -1e-7).all() and (xy < size + 1e-7).all() and (depth > NEAR).all()
            for k in (0, 1):
                if not np.array_equal(part[k], segment[k]):
                    side = min(np.abs(xy[k]).min(), np.abs(xy[k] - size).min(), abs(depth[k] - NEAR * 1.001))
                    assert side < 1e-7, (parallel, side)
                    cut += 1
            # on the line, and running the same way
            step = segment[1] - segment[0]
            share = (part - segment[0]) @ step / (step @ step)
            assert np.allclose(segment[0] + share[:, None] * step, part, rtol=0, atol=1e-9) and share[0] < share[1]
        assert cut > 300
        for segment in np.delete(segments, source, axis=0):  # nothing of the others is in the picture
            xy, depth = project(camera, segment[0] + along * (segment[1] - segment[0]), WIDTH, HEIGHT)
            assert not ((depth > NEAR * 1.001) & (xy > 0.0).all(axis=1) & (xy < size).all(axis=1)).any()


def test_each_line_keeps_its_colour_and_no_lines_are_none():
    from ogr_coreblock.ui.view3d.clip import cut_lines, view_planes

    camera = _camera(True)
    points = np.array([[0, 0, 0], [1, 0, 1], [0, 0, 90], [90, 0, 90], [90, 0, 0]], float)
    lines = np.array([[2, 3], [0, 1], [3, 4], [2, 0], [0, 4]])  # they share their points, as the edges of a block do
    colours = np.array([[9, 9, 9], [1, 2, 3], [9, 9, 9], [4, 5, 6], [7, 8, 9]], np.uint8)
    planes = view_planes(camera, WIDTH, HEIGHT, NEAR)
    ends, source = cut_lines(points, lines, planes)
    half = WIDTH / HEIGHT * 4.0
    assert colours[source].tolist() == [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert np.allclose(ends, [[0, 0, 0], [1, 0, 1], [0, 0, 4], [0, 0, 0], [0, 0, 0], [half, 0, 0]], rtol=0, atol=1e-9)
    assert cut_lines(points, np.zeros((0, 2), int), planes) is None
    assert cut_lines(np.zeros((0, 3)), np.zeros((0, 2), int), planes) is None
    # a point out of the view that no line uses changes nothing
    assert cut_lines(points, [[0, 1]], planes) is None


def test_the_edges_of_some_faces_once_each():
    from ogr_coreblock.ui.view3d.clip import face_edges

    # a square and a triangle that share the side 1-2, and a face alone
    corners = np.array([0, 1, 2, 3, 2, 1, 4, 7, 6, 5])
    edges = face_edges(np.array([0, 4, 7, 10]), corners)
    expected = [(0, 1), (1, 2), (2, 3), (0, 3), (1, 4), (2, 4), (6, 7), (5, 6), (5, 7)]
    assert [tuple(sorted(e)) for e in edges.tolist()] == expected
    assert face_edges(np.array([0]), np.zeros(0, int)).shape == (0, 2)


# ---------------------------------------------------------------- the pictures (T59)
W, H = 900, 600
VIEWS = ("perspective", "front", "side", "plan")
#: a slope of three faces that goes out of every view by its sides and, in perspective, on behind the eye
SLOPE = ([[-30, -2, -1], [40, -2, -1], [40, 0, 1], [-30, 0, 1], [40, 40, 1], [-30, 40, 1], [-30, -40, -1],
          [40, -40, -1]], ((0, 1, 2, 3), (3, 2, 4, 5), (6, 7, 1, 0)))


def _state(slope=True, **kwargs):
    from ogr_coreblock.ui.view3d import Block3D, Surface3D, View3DData
    from test_ui_view3d_scene import CUBE, CUBE_FACES

    surfaces = (Surface3D("rock", "Rock", *SLOPE, "#0000ff"),) if slope else ()
    return View3DData(blocks=(Block3D("b", "1", CUBE, CUBE_FACES, colour="#ff0000", direction=(0, -1, 0)),),
                      surfaces=surfaces, **kwargs)


def _view(name, zoom=1.0, width=W, height=H):
    """The view of the block; nearer, moved so that the block leaves it by a corner."""

    from ogr_coreblock.ui.view3d.camera import standard
    from test_ui_view3d_scene import CUBE

    camera = standard(name, 0.0, CUBE, width, height)
    if camera.parallel:
        camera.scale /= zoom
        camera.focal = camera.focal + (zoom - 1.0) / 1.5 * (0.42 * camera.right + 0.38 * camera.up)
    else:
        camera.distance /= zoom
    return camera


def _scene(data, options=None, selection=None, segment_selection=None):
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.mesh import BlockMesh
    from ogr_coreblock.ui.view3d.scene import Look, Scene

    scene, mesh, options = Scene(), BlockMesh.build(data.blocks), options or View3DOptions()
    scene.set_state(data, mesh, options, mesh.offsets(options.separation), selection, Look(selection="#00a000"),
                    segment_selection=segment_selection)
    return scene


def _pictures(cameras, *args, transparent=False, **kwargs):
    """What each camera sees without the cut and with it: [(before, after), …]."""

    from ogr_coreblock.ui.view3d.scene import Viewport

    both = []
    for cuts in (False, True):
        with cutting(cuts):
            scene = _scene(*args, **kwargs)
            try:
                both.append([scene.render(W, H, [Viewport(c, (0, 0, W, H))], transparent).copy() for c in cameras])
            finally:
                scene.close()
    return list(zip(*both))


def _changed(before, after, levels=1) -> float:
    """The share of the pixels that are not the same. One level of 255 is not counted (``levels``): VTK rounds the light
    of a face from the triangles it paints, and it is another triangle; without any cut, moving the camera a
    hundredth of a millimetre does it too."""

    return float((np.abs(before.astype(int) - after.astype(int)) > levels).any(axis=2).mean())


def _near(mask):
    """The pixels of ``mask`` and those round them."""

    wide = np.pad(mask, 1)
    return np.any([wide[1 + i:wide.shape[0] - 1 + i, 1 + j:wide.shape[1] - 1 + j]
                   for i in (-1, 0, 1) for j in (-1, 0, 1)], axis=0)


def test_only_the_window_of_macos_cuts_and_the_others_are_handed_the_same_as_ever():
    from ogr_coreblock.ui.view3d.scene import Viewport, cuts_to_view

    class Window:
        def __init__(self, name):
            self.name = name

        def IsA(self, name):
            return int(name == self.name)

    assert cuts_to_view(Window("vtkCocoaRenderWindow")) is True
    assert not any(cuts_to_view(Window(name)) for name in ("vtkWin32OpenGLRenderWindow", "vtkXOpenGLRenderWindow",
                                                            "vtkEGLRenderWindow", "vtkOSOpenGLRenderWindow"))
    require_opengl()
    with cutting(False):
        scene = _scene(_state())
        try:
            scene.render(W, H, [Viewport(_view("perspective"), (0, 0, W, H))])
            held = scene.renderer(0).GetActors()
            assert [held.GetItemAsObject(k) for k in range(held.GetNumberOfItems())] == [a for a, _ in scene._actors]
            assert not scene._wholes and not scene._parts  # nothing made ready
        finally:
            scene.close()


def test_the_faces_that_leave_the_view_give_the_picture_of_before():
    require_whole_without_cut()
    for name, (before, after) in zip(VIEWS, _pictures([_view(name) for name in VIEWS], _state())):
        assert _changed(before, after) < 1e-4, (name, _changed(before, after))
        if name != "side":  # seen from its side the slope has no area
            assert (after[..., 2].astype(int) > after[..., 0].astype(int) + 20).mean() > 0.2, name  # and it is there


def _hit(camera, polygons):
    """Which pixels of a grid see one of some convex ``polygons`` (lists of corners), by their lines of sight and
    without VTK; and the pixels, (row, column)."""

    from ogr_coreblock.ui.view3d.camera import ray

    pixels = np.array([(y, x) for y in range(4, H, 9) for x in range(4, W, 9)])
    lines = [ray(camera, x + 0.5, y + 0.5, W, H) for y, x in pixels]
    start, way = np.array([a for a, _ in lines]), np.array([b for _, b in lines])
    seen = np.zeros(len(pixels), dtype=bool)
    for polygon in polygons:
        corners = np.asarray(polygon, float)
        normal = np.cross(corners[1] - corners[0], corners[2] - corners[0])
        across = way @ normal
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (corners[0] - start) @ normal / across
        point = start + np.where(np.isfinite(t), t, 0.0)[:, None] * way
        sides = [np.cross(b - a, point - a) @ normal for a, b in zip(corners, np.roll(corners, -1, axis=0))]
        seen |= (np.abs(across) > 1e-9) & (t > 0.0) & (np.min(sides, axis=0) >= 0.0)
    return seen, pixels


def test_nothing_that_leaves_the_view_is_missing_in_the_system_of_the_test():
    """RF-49 as the program paints here, on a Mac too: a pixel is painted where its line of sight meets the slope or
    the block, and only there. Without the cut, a Mac loses the slope in every picture in perspective."""

    require_opengl()
    from ogr_coreblock.ui.view3d.scene import Viewport
    from test_ui_view3d_scene import CUBE, CUBE_FACES

    faces = [[SLOPE[0][i] for i in face] for face in SLOPE[1]] + [[CUBE[i] for i in face] for face in CUBE_FACES]
    scene = _scene(_state())
    try:
        for name in VIEWS:
            for zoom in (1.0, 2.5):
                camera = _view(name, zoom)
                expected, pixels = _hit(camera, faces)
                rows, columns = pixels.T
                for _ in range(2):  # the first picture of a window and the next
                    picture = scene.render(W, H, [Viewport(camera, (0, 0, W, H))])[..., :3].astype(int)
                    painted = (np.abs(picture - 255) > 8).any(axis=2)[rows, columns]
                    # a line that passes by a pixel paints it too: hardly one in a hundred of them
                    assert (painted != expected).mean() < 0.02, (name, zoom, (painted != expected).mean())
                    assert (expected & ~painted).mean() < 0.002, (name, zoom, (expected & ~painted).mean())
    finally:
        scene.close()


def test_what_is_handed_to_vtk_is_inside_the_view_and_its_depth_is_that_of_the_whole_scene():
    require_opengl()
    from ogr_coreblock.ui.view3d.camera import project
    from ogr_coreblock.ui.view3d.scene import Viewport
    from vtkmodules.util.numpy_support import vtk_to_numpy

    for name in VIEWS:
        camera, ranges, far = _view(name, 2.5), [], []
        for cuts in (False, True):
            with cutting(cuts):
                scene = _scene(_state(), selection="b")
                try:
                    scene.render(W, H, [Viewport(camera, (0, 0, W, H))])
                    renderer, most = scene.renderer(0), 0.0
                    ranges.append(renderer.GetActiveCamera().GetClippingRange())
                    held = renderer.GetActors()
                    for k in range(held.GetNumberOfItems()):
                        mesh = held.GetItemAsObject(k).GetMapper().GetInput()
                        points = vtk_to_numpy(mesh.GetPoints().GetData())
                        for cells in (mesh.GetPolys(), mesh.GetLines()):
                            if cells.GetNumberOfCells():
                                used = points[vtk_to_numpy(cells.GetConnectivityArray())]
                                xy, depth = project(camera, used, W, H)
                                most = max(most, float(np.max([-xy, xy - [W, H]])), 1e9 * float(depth.min() <= 0))
                    far.append(most)
                finally:
                    scene.close()
        assert ranges[0] == ranges[1], (name, ranges)
        # the widest line is that of the chosen block, 4 px: its lines end 3 px outside; the faces, inside
        assert far[0] > 100.0 and far[1] < 3.0 + 1e-3, (name, far)


def test_the_lines_that_leave_the_view_stay_where_they_were():
    require_whole_without_cut()
    from ogr_coreblock.ui.view3d import Segments3D, View3DOptions

    starts = [[-9, 0.7, 0.95], [0.5, 0.5, -9], [0.9, -9, 0.9], [-5, -3, -4], [0.9, 0.9, 0.9]]
    ends = [[9, 1.1, 0.75], [0.5, 0.5, 9], [0.8, 9, 0.7], [7, 4.6, 5.8], [9, 9, 3]]
    bolts = Segments3D("bolts", "Bolts", starts, ends, ("#00a000",) * 5, width=4.0)
    cameras = [_view(name, zoom) for name in VIEWS for zoom in (1.0, 2.5)]
    cases = (("segments", dict(data=_state(slope=False, segments=(bolts,)), segment_selection=("bolts", 0))),
             ("chosen block", dict(data=_state(), selection="b")),
             ("wide edges", dict(data=_state(), options=View3DOptions(edge_width=10.0), selection="b")))
    for name, case in cases:
        seen = 0
        for k, (before, after) in enumerate(_pictures(cameras, **case)):
            assert _changed(before, after) < 5e-4, (name, k, _changed(before, after))
            was, now = ((p[..., 1].astype(int) > 100) & (p[..., 0] < 90) & (p[..., 2] < 90) for p in (before, after))
            seen += was.sum()
            assert not (now & ~_near(was)).any() and not (was & ~_near(now)).any(), (name, k)
        assert seen > 1000, name


def test_each_panel_of_a_picture_has_its_own_part():
    require_whole_without_cut()
    from ogr_coreblock.ui.view3d.scene import Viewport

    w, h = W // 2, H // 2
    viewports = [Viewport(_view(name, zoom, w, h), (w * (k % 2), h * (k // 2), w, h))
                 for k, (name, zoom) in enumerate(zip(VIEWS, (1.0, 2.5, 1.0, 1.6)))]
    both = []
    for cuts in (False, True):
        with cutting(cuts):
            scene = _scene(_state(), selection="b")
            try:
                scene.render(W, H, viewports[:1])  # one panel first, then four, then one again
                four = scene.render(W, H, viewports).copy()
                both.append((four, scene.render(W, H, viewports[:1]).copy()))
            finally:
                scene.close()
    for before, after in zip(*both):
        assert _changed(before, after) < 5e-4, _changed(before, after)


def test_only_the_view_that_moves_is_cut_again():
    """RF-50, its times: turning one of the four views does not cut the other three, and the picture is that of a scene
    that cuts them all."""

    require_opengl()
    from ogr_coreblock.ui.view3d.scene import Viewport, _Whole

    w, h, cut, whole_cut = W // 2, H // 2, [], _Whole.cut

    def panels(closer):
        return [Viewport(_view(name, closer if name == "front" else 2.5, w, h), (w * (k % 2), h * (k // 2), w, h))
                for k, name in enumerate(VIEWS)]

    _Whole.cut = lambda self, *planes: cut.append(self) or whole_cut(self, *planes)
    try:
        with cutting():
            scene, fresh = _scene(_state()), _scene(_state())
            try:
                counts = []
                for closer in (2.5, 2.5, 1.6):
                    cut.clear()
                    picture = scene.render(W, H, panels(closer)).copy()
                    counts.append(len(cut))
                each = counts[0] // 4
                assert each > 0 and counts == [4 * each, 0, each], counts
                assert np.array_equal(picture, fresh.render(W, H, panels(1.6)))
                scene.set_state(scene.data, scene.mesh, scene.options, scene._offsets, "b", scene._look)
                cut.clear()
                scene.render(W, H, panels(1.6))
                assert len(cut) >= 4 * each  # another scene is cut in every view, with the cameras still
            finally:
                scene.close()
                fresh.close()
    finally:
        _Whole.cut = whole_cut


def test_a_view_that_holds_the_whole_scene_gives_the_very_picture_of_before_also_after_cutting():
    require_whole_without_cut()
    far = _view("perspective")
    far.distance *= 60.0
    pairs = _pictures([far, _view("perspective", 2.5), far], _state(), selection="b")
    assert np.array_equal(*pairs[0]) and np.array_equal(*pairs[2])


def test_moving_a_segment_where_the_scene_cuts_builds_only_the_segments():
    require_opengl()
    from ogr_coreblock.ui.view3d import Segments3D
    from ogr_coreblock.ui.view3d.scene import Viewport

    bolts = Segments3D("bolts", "Bolts", [[-90.0, -1.0, 0.5]], [[90.0, -1.0, 0.5]], ("#00a000",), width=4.0)
    panel, rows = [Viewport(_view("front"), (0, 0, W, H))], []
    with cutting():
        scene = _scene(_state(slope=False, segments=(bolts,)))
        try:
            for z in (0.5, 0.9, 0.5):
                scene.set_segments({"bolts": (np.array([[-90.0, -1.0, z]]), np.array([[90.0, -1.0, z]]))}, None)
                picture = scene.render(W, H, panel).astype(int)
                green = (picture[..., 1] > picture[..., 0] + 60) & (picture[..., 1] > picture[..., 2] + 60)
                assert green.any(axis=0).all()  # from side to side
                rows.append(np.nonzero(green)[0].mean())
                assert scene.renderer(0).GetActors().GetNumberOfItems() == len(scene._parts[scene.renderer(0)]) == 3
            assert scene.builds == 1 and rows[1] < rows[0] - 20 and rows[2] == rows[0]
        finally:
            scene.close()


# ---------------------------------------------------------------- everything else the scene paints (T60)
CAMERAS = [(name, zoom) for name in VIEWS for zoom in (1.0, 2.5)]


def _field(target, values, at="vertex", smooth=False):
    from ogr_ui.contours import ContourMode, ContourSettings

    from ogr_coreblock.ui.view3d import ScalarField3D

    settings = ContourSettings(mode=ContourMode.SMOOTH if smooth else ContourMode.FILLED, palette="Viridis",
                               vmin=min(values), vmax=max(values), intervals=6)
    return ScalarField3D(target + at, "U", target, np.array(values, float), at=at, settings=settings)


#: values that are not linear on the faces of the block nor on those of the slope, both with 8 vertices: what is
#: seen in a face depends on the triangles it is painted with
VALUES = (0, 1, 3, 6, 2, 5, 4, 6)
#: the most that a step of the smooth palette, of 256, changes a colour: a pixel between two of them takes one or
#: the other by rounding
STEP = 3


def _same(limits, cameras=CAMERAS, but=None, levels=1, **case):
    """Each picture of ``case`` with the cut is that without it, but for a share of its pixels: ``limits``, that
    of the views the block is all in and that of the others. ``but``: the pixels of a camera that are left
    out. Returns the pictures."""

    require_whole_without_cut()
    pairs = _pictures([_view(*c) for c in cameras], **case)
    for (name, zoom), (before, after) in zip(cameras, pairs):
        if but is not None:
            before, after = before.copy(), after.copy()
            before[but(_view(name, zoom))] = after[but(_view(name, zoom))] = 0
        changed = _changed(before, after, levels)
        assert changed < limits[zoom > 1.0], (name, zoom, changed)
    return pairs


def test_the_triangles_of_a_face_are_those_vtk_paints_it_with():
    """A fan from its first corner, and one that covers the face if it has a notch."""

    from ogr_coreblock.ui.view3d.clip import paint_triangles

    square, hexagon = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [[math.cos(a), math.sin(a), 2.0] for a in
                                                                     np.radians([10, 60, 130, 200, 250, 300])]
    ell = [[0, 0, 1], [6, 0, 1], [6, 1, 1], [1, 1, 1], [1, 3, 1], [0, 3, 1]]
    # with a corner twice and another in the middle of a side; and one with no area
    odd, flat = [[0, 0, 0], [2, 0, 0], [2, 0, 0], [2, 2, 0], [1, 2, 0], [0, 2, 0]], [[0, 0, 0], [1, 1, 1], [2, 2, 2],
                                                                                  [3, 3, 3], [4, 4, 4]]
    for start in range(6):  # wherever the notch falls, and seen from either side
        shapes = [square, hexagon, ell[start:] + ell[:start], ell[start::-1] + ell[:start:-1], odd, flat]
        points = np.vstack(shapes)
        offsets = np.concatenate([[0], np.cumsum([len(s) for s in shapes])])
        triangles, face = paint_triangles(points, offsets, np.arange(len(points)))
        assert triangles[face == 0].tolist() == [[0, 1, 2], [0, 2, 3]]
        assert triangles[face == 1].tolist() == [[4, 4 + k, 5 + k] for k in range(1, 5)]
        a, b, c = (points[triangles[:, k]] for k in range(3))
        areas = np.cross(b - a, c - a) / 2.0
        for f, area in ((0, 1.0), (2, 8.0), (3, -8.0), (4, 4.0)):
            own = areas[face == f][:, 2]
            assert math.isclose(own.sum(), area, rel_tol=1e-12), (start, f)
            assert (own * area >= 0.0).all(), (start, f)  # none turned over: they do not cover each other
        assert (triangles >= offsets[face][:, None]).all() and (triangles < offsets[face + 1][:, None]).all()
    empty = paint_triangles(np.zeros((0, 3)), [0], np.zeros(0, int))
    assert empty[0].shape == (0, 3) and empty[1].shape == (0,)


def test_a_field_on_faces_of_any_shape_gives_the_picture_of_before():
    """This one fails if a later VTK paints the faces with other triangles."""

    from ogr_coreblock.ui.view3d import Surface3D, View3DData, View3DOptions

    rng = np.random.default_rng(5)
    ring = [[14 * math.cos(a), 14 * math.sin(a)] for a in np.radians([15, 75, 140, 190, 230, 310])]
    ell = [[-12, -9], [14, -9], [14, 0.3], [0.4, 0.3], [0.4, 12], [-12, 12]]
    for shape in (ring[:4], ring[:5], ring, ell, ell[3:] + ell[:3], ell[::-1], ell[:4] + [[0.4, 6]] + ell[4:]):
        for plane in ("front", "plan"):
            vertices = [[x, 3.0, z] if plane == "front" else [x, z, -1.0] for x, z in shape]
            face = Surface3D("face", "Face", vertices, (tuple(range(len(shape))),), "#0000ff")
            data = View3DData(blocks=_state().blocks, surfaces=(face,),
                              fields=(_field("face", rng.uniform(0, 6, len(shape)), smooth=True),))
            _same((1e-4, 5e-4), [("perspective", 1.0), (plane, 1.0), (plane, 2.5)], levels=STEP, data=data,
                  options=View3DOptions(opacity=1.0))


def test_the_fields_keep_their_colours():
    from ogr_coreblock.ui.view3d import View3DOptions

    for smooth in (False, True):
        case = dict(data=_state(fields=(_field("b", VALUES, smooth=smooth), _field("rock", VALUES, smooth=smooth))),
                    levels=STEP if smooth else 1)
        _same((1e-4, 5e-4), **case)
        _same((1e-4, 5e-4), options=View3DOptions(opacity=1.0, flat_fields=True), **case)
    _same((1e-4, 5e-4), data=_state(fields=(_field("b", range(6), "face"), _field("rock", range(3), "face"))))


def _sheets():
    """Three translucent sheets, two before the block and one behind it, that leave every view."""

    from ogr_coreblock.ui.view3d import Surface3D

    return tuple(Surface3D(f"s{k}", "Sheet", [[-30, y, -20], [40, y + 3, -20], [40, y + 3, 30], [-30, y, 30]],
                           ((0, 1, 2, 3),), colour, opacity=opacity)
                 for k, (y, colour, opacity) in enumerate(((-1.0, "#0000ff", 0.3), (-0.5, "#00ff00", 0.6),
                                                           (2.0, "#ffff00", 0.4))))


def test_translucent_surfaces_one_over_another_and_a_picture_with_no_background():
    from ogr_coreblock.ui.view3d import View3DData

    data = View3DData(blocks=_state().blocks, surfaces=_sheets())
    _same((1e-4, 5e-4), data=data)
    for before, after in _same((1e-4, 5e-4), data=data, transparent=True):
        assert before.shape[2] == 4  # and its alpha is among what is compared
    _same((1e-4, 5e-4), data=_state(), transparent=True)


def test_the_blocks_apart_with_one_and_a_segment_chosen():
    from ogr_coreblock.ui.view3d import Block3D, Segments3D, View3DData, View3DOptions
    from test_ui_view3d_scene import CUBE, CUBE_FACES

    blocks = _state().blocks + tuple(Block3D(key, key, CUBE + shift, CUBE_FACES, colour=colour) for key, shift, colour
                                     in (("c", [1, 0, 0], "#ffcc00"), ("d", [0, 0, 1], "#00ccff")))
    bolt = Segments3D("bolts", "Bolts", [[-9, 0.7, 0.95], [0.5, 0.5, 0.5]], [[9, 1.1, 0.75], [0.5, -9, 9]],
                      ("#ff8000",) * 2, width=3.0, block="c")
    for separation in (0.6, -0.5):
        for chosen in (dict(selection="c"), dict(segment_selection=("bolts", 1))):
            _same((5e-4, 5e-4), data=View3DData(blocks=blocks, surfaces=_state().surfaces, segments=(bolt,)),
                  options=View3DOptions(separation=separation), **chosen)


def test_the_arrows_that_leave_the_view():
    """Long and thin: with the limit of the lines, as a side almost level moves a row of pixels by rounding."""

    from ogr_coreblock.ui.view3d import Arrows3D

    arrows = Arrows3D("a", "Forces", [[-9, -1, 0.5], [0.5, 0.5, 1], [0.5, -9, 0.5]],
                      [[18, 1, 0.4], [2, 1, 9], [0, 18, 0.2]], "#00a000")
    seen = 0
    for before, after in _same((5e-4, 5e-4), data=_state(arrows=(arrows,))):
        was, now = ((p[..., 1].astype(int) > p[..., 0] + 40) & (p[..., 1] > p[..., 2].astype(int) + 40)
                    for p in (before, after))
        seen += was.sum()
        assert not (now & ~_near(was)).any() and not (was & ~_near(now)).any()
    assert seen > 1000


#: the edge of the block the slope shares with it: its upper one, to the south
SHARED = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 1.0]])


def _round_the_shared_edge(width):
    """The pixels of a camera where that edge is painted, ``width`` px wide."""

    from ogr_coreblock.ui.view3d.camera import project

    rows, columns = np.mgrid[:H, :W] + 0.5

    def pixels(camera):
        (x, y), (x1, y1) = project(camera, SHARED, W, H)[0]
        dx, dy = x1 - x, y1 - y
        share = np.clip(((columns - x) * dx + (rows - y) * dy) / max(dx * dx + dy * dy, 1e-9), 0.0, 1.0)
        return np.hypot(columns - x - share * dx, rows - y - share * dy) <= width / 2.0 + 2.0

    return pixels


def _painted_as_lines():
    """(name, case, width of the edges) of the pictures whose context is only lines."""

    from ogr_coreblock.ui.view3d import View3DOptions

    wires = [(f"wireframe {width}", dict(data=_state(), options=View3DOptions(wireframe=True, edge_width=width)),
              width) for width in (1.5, 3.0, 10.0)]
    flat = [(name, dict(data=_state(fields=(field,)), options=View3DOptions(flat_fields=True)), 1.5)
            for name, field in (("flat, on the faces", _field("b", range(6), "face")),
                                ("flat, on the vertices", _field("b", VALUES)))]
    return wires + flat


def test_the_wireframe_and_the_flat_fields_show_their_lines_and_not_those_of_the_cut():
    """All but the edge that the block and the slope share, below."""

    for name, case, width in _painted_as_lines():
        shared, seen = _round_the_shared_edge(width), 0
        for camera, (before, after) in zip(CAMERAS, _same((5e-4, 5e-4), but=shared, **case)):
            was, now = ((p[..., 2].astype(int) > p[..., 0] + 100) & (p[..., 2] > p[..., 1].astype(int) + 100)
                        for p in (before, after))
            seen += was.sum()
            assert not (now & ~_near(was) & ~shared(_view(*camera))).any(), (name, camera)  # none new, of the slope
            assert not (was & ~_near(now) & ~shared(_view(*camera))).any(), (name, camera)  # and none lost
        assert seen > 1000, name


def test_the_edge_a_block_shares_with_the_slope_is_all_of_the_colour_of_the_block():
    """RF-50, adjustment of 2026-12-29: whatever the camera and wherever the cut falls."""

    require_opengl()
    from ogr_coreblock.ui.view3d.camera import project
    from ogr_coreblock.ui.view3d.scene import Viewport

    looks = [_view(name, zoom) for name in ("perspective", "front", "plan") for zoom in (0.7, 1.0, 1.6, 2.5)]
    with cutting():
        for name, case, _ in _painted_as_lines():
            scene, read, beside = _scene(**case), 0, 0
            try:
                for camera in looks:
                    picture = scene.render(W, H, [Viewport(camera, (0, 0, W, H))]).astype(int)
                    xy, _ = project(camera, SHARED[0] + np.linspace(0.05, 0.95, 60)[:, None] * (SHARED[1] - SHARED[0]),
                                    W, H)
                    inside = ((xy > 3.0) & (xy < [W - 3.0, H - 3.0])).all(axis=1)
                    for x, y in xy[inside].astype(int):
                        # its ink is there; the blue of the slope is not, but for a pixel beside it now and then,
                        # as the steps of two lines cut apart may differ in one
                        round_it = picture[y - 1:y + 2, x - 1:x + 2, :3].reshape(-1, 3)
                        assert round_it.max(axis=1).min() < 90, (name, x, y, round_it.tolist())
                        beside += (round_it[:, 2] > round_it[:, :2].max(axis=1) + 100).any()
                        read += 1
            finally:
                scene.close()
            assert read > 300 and beside <= 0.01 * read, (name, beside, read)
