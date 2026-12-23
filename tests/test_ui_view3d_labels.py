# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, change of 2026-12-23: the labels by a point of the program (RF-42). Where a label must be is
checked against the camera's projection of the point, tested against VTK's in test_ui_view3d_scene.py."""

from __future__ import annotations

import itertools

import numpy as np
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor
from test_ui_view3d_canvas import CUBE, CUBE_FACES, _canvas, _no_vtk

#: a wedge as a pyramid on the square z = 0 with its apex on top
APEX = np.array([1.0, 1.0, 2.0])
PYRAMID = np.array([[0, 0, 0], [2, 0, 0], [2, 2, 0], [0, 2, 0], APEX], float)
PYRAMID_FACES = ((0, 3, 2, 1), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))


def _wedge(key="w1", name="1", shift=(0.0, 0.0, 0.0), point=True, **kwargs):
    from ogr_coreblock.ui.view3d import Block3D

    shift = np.asarray(shift, dtype=float)
    return Block3D(key, name, PYRAMID + shift, PYRAMID_FACES, label_point=APEX + shift if point else None, **kwargs)


def _view(*blocks, size=(600, 400), **options):
    from ogr_coreblock.ui.view3d import View3DData, View3DOptions

    return _canvas(data=View3DData(blocks=blocks), options=View3DOptions(**{"view": "front", **options}), size=size)


def _pixel(canvas, point, panel="single"):
    from ogr_coreblock.ui.view3d.camera import project

    rect = next(r for key, _view, r in canvas.panels() if key == panel)
    return project(canvas.camera(panel), np.asarray(point)[None], rect.width(), rect.height())[0][0]


def _distance(canvas, label, point, panel="single"):
    middle = label.box.center()
    return float(np.hypot(*(np.array([middle.x(), middle.y()]) - _pixel(canvas, point, panel))))


def test_the_point_of_a_label_is_three_finite_coordinates():
    assert _wedge(point=False).label_point is None
    assert _wedge().label_point.tolist() == APEX.tolist() and not _wedge().label_point.flags.writeable
    from ogr_coreblock.ui.view3d import Block3D

    for bad in ((1.0, 2.0), (1.0, 2.0, np.nan), "abc"):
        try:
            Block3D("b", "1", CUBE, CUBE_FACES, label_point=bad)
        except ValueError:
            continue
        raise AssertionError(f"the point {bad!r} was accepted")


def test_each_label_is_by_its_point_in_the_four_views_and_covers_no_other():
    from ogr_coreblock.ui.view3d.mesh import LABEL_REACH

    shifts = [(3.0 * i, 3.0 * j, 0.0) for i in range(3) for j in range(2)]
    with _no_vtk():
        canvas = _view(*(_wedge(f"w{k}", str(k), s) for k, s in enumerate(shifts)), size=(1000, 700), layout="quad")
        for panel in ("plan", "perspective", "front", "side"):
            labels = canvas.point_labels(panel)
            assert {label.text for label in labels} == {str(k) for k in range(6)}, panel  # none left out
            for label in labels:
                k = int(label.text)
                assert label.key == f"w{k}"
                assert _distance(canvas, label, APEX + shifts[k], panel) < LABEL_REACH, (panel, k)
            for one, two in itertools.combinations(labels, 2):
                assert not one.box.intersects(two.box), (panel, one, two)


def test_the_label_is_on_the_side_away_from_the_block_and_goes_with_it():
    with _no_vtk():
        canvas = _view(_wedge(direction=(1, 0, 0)))
        (label,) = canvas.point_labels()
        assert label.box.bottom() <= _pixel(canvas, APEX)[1]  # over the apex, looking North
        camera = canvas.camera()
        canvas.set_options(__import__("dataclasses").replace(canvas.options(), separation=0.2))
        assert canvas.camera() == camera
        (moved,) = canvas.point_labels()
        at = APEX + canvas.offsets()[0]
        assert abs(canvas.offsets()[0][0] - 0.2 * np.sqrt(12.0)) < 1e-9  # 20 % of the diagonal, towards the East
        assert moved.box.left() > label.box.left() and _distance(canvas, moved, at) < 20.0
        # what is not shown, or out of the panel, has no label
        canvas.set_options(__import__("dataclasses").replace(canvas.options(), hidden=("w1",)))
        assert canvas.point_labels() == []


def test_ten_labels_at_one_point_are_all_placed_and_the_cube_is_left_free():
    from ogr_coreblock.ui.view3d.mesh import LABEL_REACH, place_by_points

    def boxes(count, at=(200.0, 150.0), away=(0.0, -1.0), furniture=()):
        placed = place_by_points([(at, away)] * count, [(14.0, 14.0)] * count, (0.0, 0.0, 400.0, 300.0), furniture)
        return [QRectF(*box) for box in placed]

    area = QRectF(0.0, 0.0, 400.0, 300.0)
    (first,) = boxes(1)
    assert first == QRectF(193.0, 133.0, 14.0, 14.0)  # by hand: 3 px over the point
    several = boxes(3)
    assert not any(a.intersects(b) for a, b in itertools.combinations(several, 2))
    ten = boxes(10)
    assert len(ten) == 10 and all(area.contains(b) for b in ten)
    assert all(np.hypot(b.center().x() - 200.0, b.center().y() - 150.0) < LABEL_REACH for b in ten)
    cube = QRectF(190.0, 100.0, 40.0, 48.0)  # just over the point
    (box,) = boxes(1, furniture=[cube.getRect()])
    assert not box.intersects(cube)
    (box,) = boxes(1, at=(200.0, 299.0), away=(0.0, 1.0))  # at the edge: inside the panel
    assert area.contains(box)


def test_a_label_leaves_the_legend_of_the_segments_free():
    from ogr_coreblock.ui.view3d import View3DData, View3DOptions, overlay
    from ogr_coreblock.ui.view3d.camera import pan

    with _no_vtk():
        canvas = _canvas(data=View3DData(blocks=(_wedge(),), segment_legend=(("Pullout", "red"),) * 4),
                         options=View3DOptions(view="front"))
        panel = QRectF(0.0, 0.0, 600.0, 400.0)
        rows = [box for _n, _c, box in overlay.legend_boxes(overlay._smaller(canvas.font()), panel,
                                                            canvas.data().segment_legend)]
        # the camera moved so that the apex is right under the last row, where its label would cover it
        target = np.array([rows[-1].center().x(), rows[-1].bottom() + 2.0])
        dx, dy = target - _pixel(canvas, APEX)
        canvas._cameras["single"] = pan(canvas.camera(), dx, dy, 600.0, 400.0)
        assert np.allclose(_pixel(canvas, APEX), target, atol=0.5)
        (label,) = canvas.point_labels()
        assert not any(label.box.intersects(row) for row in rows)


def test_a_point_behind_another_block_says_so_but_not_behind_a_piece_of_its_own():
    from dataclasses import replace

    from ogr_coreblock.ui.view3d import Block3D

    big = Block3D("wall", "", CUBE * 6.0 + [-2.0, -9.0, -2.0], CUBE_FACES)  # South of the wedge, before the eye
    with _no_vtk():
        for view in ("front", "perspective"):
            assert [x.behind for x in _view(_wedge(), view=view).point_labels()] == [False], view
        canvas = _view(_wedge(), big)
        assert [x.behind for x in canvas.point_labels()] == [True]
        canvas.set_options(replace(canvas.options(), hidden=("wall",)))
        assert [x.behind for x in canvas.point_labels()] == [False]
        # the same cube as a piece of the wedge: the same point, and no name of its own
        piece = Block3D("piece", "", big.vertices, CUBE_FACES, label_point=APEX)
        assert [(x.text, x.behind) for x in _view(_wedge(), piece).point_labels()] == [("1", False)]


def test_a_point_hidden_in_perspective_agrees_with_the_line_of_sight():
    """The other way of knowing it: the ray from the eye through the pixel of the point (RF-10)."""

    from ogr_coreblock.ui.view3d.camera import ray
    from ogr_coreblock.ui.view3d.mesh import hit

    rng = np.random.default_rng(2026)
    shifts = rng.uniform(0.0, 9.0, (25, 3))
    with _no_vtk():
        canvas = _view(*(_wedge(f"w{k}", str(k), s) for k, s in enumerate(shifts)), view="perspective",
                       size=(900, 700))
        labels, mesh, camera = canvas.point_labels(), canvas.mesh, canvas.camera()
        assert len(labels) == 25 and 5 <= sum(x.behind for x in labels) <= 20  # of both kinds
        for label in labels:
            k = int(label.text)
            point = APEX + shifts[k]
            origin, direction = ray(camera, *_pixel(canvas, point), 900, 700)
            others = np.arange(25) != k
            found = hit(origin, direction, mesh.points, mesh.triangles, mesh.triangle_block, visible=others)
            assert label.behind == (found is not None and found[1] < np.linalg.norm(point - origin) - 1e-6), k


def test_blocks_without_a_point_keep_their_place_and_give_way_to_those_with_one():
    from PySide6.QtGui import QImage, QPainter

    from ogr_coreblock.ui.view3d import overlay

    def drawn(*blocks):
        canvas = _view(*blocks)
        image = QImage(600, 400, QImage.Format_ARGB32)
        painter = QPainter(image)
        try:
            return overlay.draw_labels(painter, canvas.panels()[0][2], canvas.camera(), canvas.mesh, canvas.offsets(),
                                       canvas.visible(), tuple(b.name for b in blocks), canvas.colours())
        finally:
            painter.end()

    with _no_vtk():
        far = (4.0, 0.0, 0.0)
        assert [text for text, _ in drawn(_wedge(), _wedge("w2", "2", far, point=False))] == ["1", "2"]
        # the same block twice, one with a point: only that label
        assert [text for text, _ in drawn(_wedge("w2", "2", point=False), _wedge())] == ["1"]
        assert _view(_wedge(point=False)).point_labels() == []


def test_the_label_is_painted_where_it_is_placed_with_a_halo_of_the_background():
    with _no_vtk():  # what Qt paints over the picture, on a plain background
        canvas = _view(_wedge())
        (label,) = canvas.point_labels()
        image = canvas.render_image(600, 400)
        ink, background = QColor(canvas.colours()["ink"]), QColor(canvas.colours()["background"])
        box = label.box.toRect()
        found = [image.pixelColor(x, y).lightness() for x in range(box.left(), box.right() + 1)
                 for y in range(box.top(), box.bottom() + 1)]
        nearest = min(found, key=lambda v: abs(v - ink.lightness()))
        assert abs(nearest - ink.lightness()) < abs(nearest - background.lightness())


def test_a_view_of_two_hundred_labels_is_placed_in_less_than_a_tenth_of_a_second():
    from time import perf_counter

    rng = np.random.default_rng(23)
    with _no_vtk():
        canvas = _view(*(_wedge(f"w{k}", str(k), s) for k, s in enumerate(rng.uniform(0.0, 40.0, (200, 3)))))
        canvas.point_labels()
        times = []
        for _ in range(5):
            start = perf_counter()
            assert len(canvas.point_labels()) == 200
            times.append(perf_counter() - start)
        assert min(times) < 0.1, times


TIMED = ("test_a_view_of_two_hundred_labels_is_placed_in_less_than_a_tenth_of_a_second",)
