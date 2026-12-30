# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 015, change of 2026-12-25: the wireframe and the width of the edges (RF-45 to RF-47). What VTK
paints is skipped where it cannot paint off screen; the rest runs everywhere."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from _view3d import SAME_LINES, SAME_SIZE, changed, require_opengl
from ogr_ui import i18n
from PySide6.QtCore import QPointF
from test_ui_view3d_canvas import _no_vtk, _pixel
from test_ui_view3d_scene import CUBE, CUBE_FACES, H, W, _data, _paint
from test_ui_view3d_widget import _data as _layers
from test_ui_view3d_widget import _record, _widget

SHEET = [[-3, -0.5, -3], [4, -0.5, -3], [4, -0.5, 4], [-3, -0.5, 4]]


def _options(**kwargs):
    from ogr_coreblock.ui.view3d import View3DOptions

    return View3DOptions(**kwargs)


def _with_wall():
    """A block and, as its surroundings, a wall just inside its outline seen from the front: all in the picture."""

    from ogr_coreblock.ui.view3d import Surface3D

    wall = Surface3D("wall", "Wall", [[0.1, -0.5, 0.1], [0.9, -0.5, 0.1], [0.9, -0.5, 0.9], [0.1, -0.5, 0.9]],
                     ((0, 1, 2), (0, 2, 3)), "#0000ff")
    return replace(_data(), surfaces=(wall,))


def _ink(image) -> int:
    """How many pixels are not the background."""

    return int((image[:, :, :3] != image[1, 1, :3]).any(axis=2).sum())


def test_the_wireframe_is_off_and_the_edges_as_before_by_default_and_older_options_are_read():
    from ogr_coreblock.ui.view3d import View3DOptions

    o = View3DOptions()
    assert o.wireframe is False and o.edge_width == 1.5 and o.fields_shown
    older = {k: v for k, v in View3DOptions(show_edges=False).to_dict().items() if k not in ("wireframe", "edge_width")}
    assert View3DOptions.from_dict(older) == View3DOptions(show_edges=False)
    chosen = View3DOptions(wireframe=True, edge_width=3)
    assert View3DOptions.from_dict(chosen.to_dict()) == chosen and chosen.to_dict()["edge_width"] == 3.0
    assert not chosen.fields_shown and not View3DOptions(show_fields=False).fields_shown
    for bad in (0.0, 0.9, 10.1, math.nan, -1.0):
        try:
            View3DOptions(edge_width=bad)
        except ValueError as exc:
            assert "edge_width" in str(exc)
        else:
            raise AssertionError(bad)


def test_the_outline_leaves_out_the_diagonals_of_the_flat_faces():
    """RF-45: a cube has 12 edges, given as quads or as triangles, sharing its vertices or not; a square
    sheet, its 4 sides; two triangles that make an angle keep the edge between them."""

    from ogr_coreblock.ui.view3d.mesh import outline

    def length(vertices, faces) -> tuple:
        vertices = np.asarray(vertices, float)
        edges = outline(vertices, faces)
        return len(edges), round(float(np.linalg.norm(vertices[edges[:, 0]] - vertices[edges[:, 1]], axis=1).sum()), 6)

    triangles = tuple(t for a, b, c, d in CUBE_FACES for t in ((a, b, c), (a, c, d)))
    assert length(CUBE, CUBE_FACES) == length(CUBE, triangles) == (12, 12.0)
    loose = CUBE[np.concatenate(triangles)]
    assert length(loose, tuple((3 * k, 3 * k + 1, 3 * k + 2) for k in range(12))) == (12, 12.0)
    # far from the origin and turned the other way round: the same
    assert length(CUBE + 1.0e6, tuple(t[::-1] if k % 2 else t for k, t in enumerate(triangles))) == (12, 12.0)
    assert length(SHEET, ((0, 1, 2), (0, 2, 3))) == (4, 28.0)
    assert len(outline([[0, 0, 0], [1, 0, 0], [1, 1, 0.1], [0, 1, 0]], ((0, 1, 2), (0, 2, 3)))) == 5
    assert outline(np.zeros((0, 3)), ()).shape == (0, 2)


def test_in_wireframe_there_are_no_faces_and_the_edges_behind_are_seen():
    require_opengl()
    front = {"show_context": False}
    solid, wire = _paint(options=_options(**front)), _paint(options=_options(wireframe=True, **front))
    background = wire[1, 1, :3]
    assert (solid[H // 2, W // 2, :3] != background).any()
    inside = wire[H // 2 - 20:H // 2 + 20, W // 2 - 20:W // 2 + 20, :3]
    assert (inside == background).all()  # looked at squarely, nothing but its outline
    assert _ink(wire) > 0
    # in perspective, the three edges that meet at the far corner are seen through the block: on each, at its place
    # farthest on the screen from the edges in front, there is ink where the solid block shows only its colour
    from ogr_coreblock.ui.view3d.camera import project, standard

    camera = standard("perspective", 0.0, CUBE, W, H)
    _xy, depth = project(camera, CUBE, W, H)
    far = int(np.argmax(depth))
    ends = [k for k in range(8) if np.isclose(np.abs(CUBE[k] - CUBE[far]).sum(), 1.0)]
    assert len(ends) == 3
    seen = [(a, c) for a in range(8) for c in range(a) if far not in (a, c) and np.abs(CUBE[a] - CUBE[c]).sum() == 1.0]
    t = np.linspace(0.0, 1.0, 101)[:, None]
    front_edges = np.vstack([project(camera, CUBE[a] + t * (CUBE[c] - CUBE[a]), W, H)[0] for a, c in seen])
    places = []
    for k in ends:
        along, _depth = project(camera, CUBE[k] + t * (CUBE[far] - CUBE[k]), W, H)
        gap = np.linalg.norm(along[:, None] - front_edges[None], axis=2).min(axis=1)
        assert gap.max() > 5.0, gap.max()
        places.append(along[int(np.argmax(gap))])
    solid = _paint(options=_options(**front), view="perspective")
    wire = _paint(options=_options(wireframe=True, **front), view="perspective")
    for x, y in places:
        box = (slice(int(y) - 2, int(y) + 3), slice(int(x) - 2, int(x) + 3))
        assert (wire[box][:, :, :3].astype(int).max(axis=2) < 128).any(), (x, y)
        assert (solid[box][:, :, 0] > 60).all(), (x, y)  # the red of the faces, however lit


def test_the_wireframe_draws_the_edges_whatever_show_edges_says():
    require_opengl()
    on, off = (_paint(options=_options(wireframe=True, show_edges=e), **SAME_SIZE) for e in (True, False))
    assert changed(on, off) < SAME_LINES and _ink(on) > 0, changed(on, off)
    assert changed(_paint(options=_options(show_edges=False)), _paint()) > 1e-3  # with faces, it still counts
    hidden = _paint(options=_options(wireframe=True, hidden=("b",), show_context=False))
    assert _ink(hidden) == 0


def test_each_width_paints_wider_edges_with_faces_and_without():
    require_opengl()
    for wireframe in (False, True):
        ink = [int((_paint(options=_options(wireframe=wireframe, edge_width=w, show_context=False))[:, :, 0] < 128).sum())
               for w in (1.0, 1.5, 3.0, 6.0, 10.0)]
        assert ink[0] <= ink[1] < ink[2] < ink[3] < ink[4], (wireframe, ink)
    # the surroundings too, in wireframe
    thin, thick = (_ink(_paint(_with_wall(), _options(wireframe=True, edge_width=w, hidden=("b",)))) for w in (1.0, 6.0))
    assert thick > thin > 0


def test_the_chosen_block_is_told_from_the_others_at_every_width():
    require_opengl()
    from ogr_coreblock.ui.view3d.scene import Look

    look = Look(selection="#00ff00")

    def green(**options):
        image = _paint(options=_options(show_context=False, **options), selection="b", look=look)
        return int(((image[:, :, 1] > 200) & (image[:, :, 0] < 90) & (image[:, :, 2] < 90)).sum())

    for wireframe in (False, True):
        usual, thick = green(wireframe=wireframe), green(wireframe=wireframe, edge_width=8.0)
        assert 0 < usual < thick, (wireframe, usual, thick)
        assert green(wireframe=wireframe, edge_width=1.0) == usual  # 4 px, as before, until the edges near it


def test_the_surroundings_are_lines_that_an_opacity_of_zero_hides():
    require_opengl()
    alone = {"wireframe": True, "hidden": ("b",)}
    wall = _with_wall()
    # its colour, opaque: inside lines of 4 px. Those of 1.5 px cover one pixel or two, as each OpenGL rounds them,
    # and the smoothing leaves none of its colour in a line of one (on macOS, 2026-12-29)
    wide = _paint(wall, _options(edge_width=4.0, **alone))
    assert (wide[:, :, :3] == (0, 0, 255)).all(axis=2).any()
    lines = _paint(wall, _options(**alone))
    assert _ink(lines) > 0
    # neither its face nor the diagonal of its two triangles, that goes through the middle
    assert (lines[H // 2 - 5:H // 2 + 5, W // 2 - 5:W // 2 + 5, :3] == lines[1, 1, :3]).all()
    # the opacity does not mix them
    mixed = changed(*(_paint(wall, _options(opacity=o, **alone), **SAME_SIZE) for o in (0.9, 0.3)))
    assert mixed < SAME_LINES, mixed
    assert _ink(_paint(wall, _options(opacity=0.0, **alone))) == 0
    assert _ink(_paint(wall, _options(show_context=False, **alone))) == 0


def test_no_values_are_painted_in_wireframe_and_the_block_keeps_its_edges():
    require_opengl()
    from ogr_coreblock.ui.view3d import ScalarField3D

    plain = _paint(options=_options(wireframe=True), **SAME_SIZE)
    for target, count in (("b", 6), ("b", 8), ("rock", 1), ("rock", 4)):
        at = "face" if count in (6, 1) else "vertex"
        data = _data(fields=(ScalarField3D("u", "U", target, np.arange(float(count)), at=at),))
        for flat in (False, True):
            other = changed(_paint(data, _options(wireframe=True, flat_fields=flat), **SAME_SIZE), plain)
            assert other < SAME_LINES, (target, at, flat, other)


def test_the_command_says_why_the_edges_and_the_contours_are_grey_and_gives_them_back():
    with _no_vtk():
        widget = _widget(options=_options(show_edges=False))
        got, actions = _record(widget), widget.actions()
        assert actions["show_edges"].isEnabled() and actions["show_fields"].isEnabled()
        assert not widget.legend.isHidden() and widget.controls.opacity.toolTip() == ""
        actions["wireframe"].trigger()
        assert widget.options().wireframe and actions["wireframe"].isChecked() and got["options"] == [widget.options()]
        assert widget.legend.isHidden()  # no colours, no legend of them
        assert not actions["show_edges"].isEnabled()
        assert actions["show_edges"].statusTip() == "The wireframe always shows the edges"
        assert not actions["show_fields"].isEnabled()
        assert actions["show_fields"].statusTip() == "The wireframe has no faces to show the contours on"
        assert "0 %" in widget.controls.opacity.toolTip()
        actions["wireframe"].trigger()
        assert widget.options() == _options(show_edges=False)  # what was chosen before is kept
        assert not widget.legend.isHidden() and widget.controls.opacity.toolTip() == ""
        assert actions["show_edges"].isEnabled() and actions["show_fields"].isEnabled()
        bare = _widget(_layers(layers=False), _options(wireframe=True)).actions()
        assert bare["show_fields"].statusTip() == "There are no contours in this view"
        from ogr_coreblock.ui.view3d import View3DData

        empty = _widget(View3DData()).actions()["wireframe"]
        assert not empty.isEnabled() and empty.statusTip()


def test_the_command_is_in_spanish():
    language = i18n.current_language()
    with _no_vtk():
        widget = _widget(options=_options(wireframe=True))
        try:
            i18n.set_language("es")
            assert widget.actions()["wireframe"].text() == "Alámbrico"
            assert widget.actions()["show_edges"].statusTip() == "El modo alámbrico siempre muestra las aristas"
            assert widget.controls.opacity.toolTip().startswith("En modo alámbrico")
        finally:
            i18n.set_language(language)


def test_in_wireframe_a_block_is_chosen_by_its_inside_and_hides_no_bolt_nor_label():
    from test_ui_view3d_canvas import _canvas

    from ogr_coreblock.ui.view3d import Block3D, Segments3D, View3DData

    front = Block3D("front", "1", CUBE, CUBE_FACES)
    back = Block3D("back", "2", CUBE * 0.2 + [0.4, 3.0, 0.4], CUBE_FACES, label_point=(0.5, 3.0, 0.5))
    bolt = Segments3D("bolts", "Bolts", [[0.2, 2.0, 0.5]], [[0.8, 2.0, 0.5]], "#00aa00", pickable=True)
    with _no_vtk():
        canvas = _canvas(data=View3DData(blocks=(front, back), segments=(bolt,)), options=_options(view="front"))
        x, y = _pixel(canvas, (0.5, 2.0, 0.5))
        assert canvas.segment_at(QPointF(x, y)) is None and [lab.behind for lab in canvas.point_labels()] == [True]
        canvas.set_options(replace(canvas.options(), wireframe=True))
        assert canvas.segment_at(QPointF(x, y)) == ("bolts", 0)
        assert [lab.behind for lab in canvas.point_labels()] == [False]
        x, y = _pixel(canvas, (0.15, 0.0, 0.8))  # inside the front face, far from every edge
        assert canvas.key_at(QPointF(x, y)) == "front"
