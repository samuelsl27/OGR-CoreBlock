# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 015, RF-49 and RF-50: what is left of the faces and the lines of the scene when they are cut to what
a camera sees (``view3d/clip.py``). Against closed values, by their geometry: the area a face covers in the
picture and the ends of a line.
Numbers only: no OpenGL here."""

from __future__ import annotations

import math

import numpy as np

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
