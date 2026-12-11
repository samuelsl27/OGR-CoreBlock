# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015: what VTK paints off screen (RF-1 to RF-3, RF-10, RF-13, RF-14) and the camera's
projection against VTK's (NFR «Exactitud»). Skipped where VTK cannot paint off screen (RF-16 of spec
001); no Qt here."""

from __future__ import annotations

import numpy as np
from _view3d import require_opengl, require_translucency, translucency_drawn

CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
W, H = 240, 160


def _data(**kwargs):
    from ogr_coreblock.ui.view3d import Block3D, Surface3D, View3DData

    block = Block3D("b", "1", CUBE, CUBE_FACES, colour="#ff0000", direction=(0, -1, 0))
    # a sheet just south of the block, between it and a camera looking north
    sheet = Surface3D("rock", "Rock", [[-3, -0.5, -3], [4, -0.5, -3], [4, -0.5, 4], [-3, -0.5, 4]],
                      ((0, 1, 2, 3),), "#0000ff")
    return View3DData(blocks=(block,), surfaces=(sheet,), **kwargs)


def _paint(data=None, options=None, selection=None, look=None, view="front", transparent=False, separation_drag=None,
           width=W, height=H):
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.camera import standard
    from ogr_coreblock.ui.view3d.mesh import BlockMesh
    from ogr_coreblock.ui.view3d.scene import Look, Scene, Viewport

    data = data or _data()
    options = options or View3DOptions()
    mesh = BlockMesh.build(data.blocks)
    camera = standard(view, 0.0, CUBE, width, height)
    scene = Scene()
    try:
        scene.set_state(data, mesh, options, mesh.offsets(options.separation, separation_drag), selection,
                        look or Look())
        return scene.render(width, height, [Viewport(camera, (0, 0, width, height))], transparent)
    finally:
        scene.close()


def _centre(image):
    return image[H // 2, W // 2, :3].astype(int)


def test_the_camera_projects_and_casts_rays_as_vtk_does():
    require_opengl()
    from ogr_coreblock.ui.view3d.camera import project, ray, standard
    from ogr_coreblock.ui.view3d.mesh import BlockMesh
    from ogr_coreblock.ui.view3d.scene import Look, Scene, Viewport

    data = _data()
    mesh = BlockMesh.build(data.blocks)
    points = np.vstack([CUBE * 3 - 1, [[0.2, 0.7, 2.5]]])
    scene = Scene()
    try:
        scene.set_state(data, mesh, __import__("ogr_coreblock.ui.view3d", fromlist=["View3DOptions"]).View3DOptions(),
                        mesh.offsets(0.0), None, Look())
        size = (400, 300)
        rects = [(0, 0, 200, 150), (200, 0, 200, 150), (0, 150, 200, 150), (200, 150, 200, 150)]
        cameras = [standard(v, 35.0, points, 200, 150) for v in ("plan", "perspective", "front", "side")]
        scene.render(*size, [Viewport(c, r) for c, r in zip(cameras, rects)])
        for k, (camera, (x0, y0, w, h)) in enumerate(zip(cameras, rects)):
            renderer = scene.renderer(k)
            xy, _ = project(camera, points, w, h)
            for (x, y), point in zip(xy, points):
                renderer.SetWorldPoint(*point, 1.0)
                renderer.WorldToDisplay()
                dx, dy, _ = renderer.GetDisplayPoint()
                # VTK's display: from the bottom left of the window
                assert abs((x0 + x) - dx) < 0.5 and abs((size[1] - (y0 + y)) - dy) < 0.5, (k, x, y, dx, dy)
            # the ray of a pixel goes through the point VTK puts under it
            origin, direction = ray(camera, 37.0, 81.0, w, h)
            renderer.SetDisplayPoint(x0 + 37.0, size[1] - (y0 + 81.0), 0.5)
            renderer.DisplayToWorld()
            wx, wy, wz, ww = renderer.GetWorldPoint()
            seen = np.array([wx, wy, wz]) / ww - origin
            assert np.linalg.norm(seen - np.dot(seen, direction) * direction) < 1e-6 * max(1.0, np.linalg.norm(seen))
    finally:
        scene.close()


def test_the_background_is_that_of_the_theme_and_a_block_shows_its_colour():
    require_opengl()
    from ogr_ui.themes import theme_color

    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.mesh import rgb
    from ogr_coreblock.ui.view3d.scene import Look

    for theme in ("light", "dark"):
        look = Look(theme_color("canvas_bg", theme), theme_color("ink", theme))
        image = _paint(options=View3DOptions(show_context=False), look=look)
        assert (image[1, 1, :3] == rgb(look.background)).all(), theme
    # the face looked at squarely, under the head light: its own colour
    centre = _centre(_paint(options=View3DOptions(show_context=False)))
    assert centre[0] > 240 and centre[1] < 15 and centre[2] < 15, centre


def test_a_block_behind_the_translucent_context_mixes_with_it_and_the_opacity_moves_it():
    require_translucency()  # not with Apple's software renderer (spec 015, change of 2026-12-07)
    from ogr_coreblock.ui.view3d import View3DOptions

    mixed = _centre(_paint(options=View3DOptions(opacity=0.5)))
    from ogr_coreblock.ui.view3d import scene

    # red behind blue, half and half (the renderer and the translucency used, to read a failure)
    assert 70 < mixed[0] < 190 and 70 < mixed[2] < 190, (mixed, scene.renderer_name(), scene._OIT)
    more = _centre(_paint(options=View3DOptions(opacity=0.8)))
    assert more[2] > mixed[2] and more[0] < mixed[0]
    clear = _centre(_paint(options=View3DOptions(opacity=0.0)))
    assert clear[0] > 240 and clear[2] < 15


def test_each_layer_changes_the_picture():
    require_opengl()
    from ogr_ui.contours import ContourMode, ContourSettings

    from ogr_coreblock.ui.view3d import Arrows3D, ScalarField3D, Segments3D, View3DOptions

    base = _data()
    data = _data(segments=(Segments3D("bolts", "Bolts", [[-1, -0.6, 0.2]], [[2, -0.6, 0.8]], "#00ff00", width=5),),
                 arrows=(Arrows3D("w", "W", [[0.5, -0.6, 1.5]], [[0, 0, -1.2]], "#ff00ff", block="b"),),
                 fields=(ScalarField3D("u", "U", "b", np.arange(8.0), at="vertex",
                                       settings=ContourSettings(mode=ContourMode.FILLED, palette="Viridis", vmin=0,
                                                                vmax=7, intervals=4)),))
    plain = View3DOptions(show_segments=False, show_arrows=False, show_fields=False)
    reference = _paint(data, plain)
    assert (_paint(base, plain) == reference).all()  # the layers off: as if there were none
    for option in ("show_segments", "show_arrows", "show_fields"):
        image = _paint(data, View3DOptions(**{**plain.__dict__, option: True}))
        assert (image != reference).any(), option
    # the context is translucent: not drawn by Apple's software renderer (spec 015, change of 2026-12-07)
    for option in ("show_context", "show_edges") if translucency_drawn() else ("show_edges",):
        image = _paint(data, View3DOptions(**{**plain.__dict__, option: False}))
        assert (image != reference).any(), option
    # a field on the faces paints them with the colour of their band
    faces = _data(fields=(ScalarField3D("f", "F", "b", [0.0, 1.0, 9.0, 3.0, 4.0, 5.0],
                                       settings=ContourSettings(palette="Viridis", vmin=0, vmax=9, intervals=9)),))
    on = _paint(faces, View3DOptions(show_context=False))
    off = _paint(faces, View3DOptions(show_context=False, show_fields=False))
    assert (on != off).any()
    # the face looked at by the front view (y = 0, the third face) takes the top band, yellow in Viridis
    assert on[H // 2, W // 2, 0] > 200 and on[H // 2, W // 2, 1] > 200 and on[H // 2, W // 2, 2] < 90
    hidden = _paint(data, View3DOptions(**{**plain.__dict__, "hidden": ("b",), "show_context": False}))
    assert (hidden[:, :, :3] == hidden[1, 1, :3]).all()  # the only block hidden: nothing but background


def test_separating_and_selecting_move_the_pixels():
    require_opengl()
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.scene import Look

    options = View3DOptions(show_context=False)
    still = _paint(options=options, view="plan")
    moved = _paint(options=View3DOptions(show_context=False, separation=0.3), view="plan")
    assert (still != moved).any()
    dragged = _paint(options=options, view="plan", separation_drag=[0.5])
    assert (dragged != still).any()
    look = Look(selection="#00ff00")
    chosen = _paint(options=options, selection="b", look=look)
    green = (chosen[:, :, 1] > 200) & (chosen[:, :, 0] < 60) & (chosen[:, :, 2] < 60)
    assert green.sum() > 50  # its edges, thick, in the selection colour


def test_a_transparent_picture_has_no_background():
    require_opengl()
    from ogr_coreblock.ui.view3d import View3DOptions

    image = _paint(options=View3DOptions(show_context=False), transparent=True)
    assert image[1, 1, 3] == 0 and _centre(image).tolist() and image[H // 2, W // 2, 3] == 255
    assert _paint(options=View3DOptions(show_context=False))[1, 1, 3] == 255


# ------------------------------------------------------------ change of 2026-12-11: RF-23, RF-29


def _segments_scene(y):
    """The red block and a black horizontal segment at ``y``: in front of the block (south, nearer the
    camera of the front view) or behind it."""

    from ogr_coreblock.ui.view3d import Segments3D, View3DOptions

    segment = Segments3D("bolts", "Bolts", [[-0.5, y, 0.5]], [[1.5, y, 0.5]], "#000000", width=3.0, pickable=True)
    return _data(segments=(segment,)), View3DOptions(show_context=False)


def _paint_scene(scene, data, options, look, segment_points=None, segment_selection=None, update_only=False):
    from ogr_coreblock.ui.view3d.camera import standard
    from ogr_coreblock.ui.view3d.mesh import BlockMesh
    from ogr_coreblock.ui.view3d.scene import Viewport

    mesh = BlockMesh.build(data.blocks)
    if update_only:
        scene.set_segments(segment_points, segment_selection)
    else:
        scene.set_state(data, mesh, options, mesh.offsets(0.0), None, look, segment_points, segment_selection)
    camera = standard("front", 0.0, CUBE, W, H)
    return scene.render(W, H, [Viewport(camera, (0, 0, W, H))])


def _green(image):
    return (image[:, :, 1] > 200) & (image[:, :, 0] < 60) & (image[:, :, 2] < 60)


def test_the_chosen_segment_is_drawn_in_the_colour_of_the_selection_and_a_block_in_front_hides_it():
    require_opengl()
    from ogr_coreblock.ui.view3d.scene import Look, Scene

    look = Look(selection="#00ff00")
    scene = Scene()
    try:
        data, options = _segments_scene(-1.0)
        plain = _paint_scene(scene, data, options, look)
        chosen = _paint_scene(scene, data, options, look, segment_selection=("bolts", 0))
        assert not _green(plain).any() and _green(chosen).sum() > 30
        # over the block, the chosen segment in front is green
        assert _green(chosen)[H // 2 - 3:H // 2 + 4, W // 2].any()
        data, options = _segments_scene(2.0)  # behind the block
        hidden = _paint_scene(scene, data, options, look, segment_selection=("bolts", 0))
        assert not _green(hidden)[H // 2 - 3:H // 2 + 4, W // 2].any()  # the block hides it
        assert _green(hidden).sum() > 0  # where it sticks out of the block, it is seen
    finally:
        scene.close()


def test_moving_a_handle_builds_only_the_segments_again():
    require_opengl()
    from ogr_coreblock.ui.view3d.scene import Look, Scene

    scene = Scene()
    try:
        data, options = _segments_scene(-1.0)
        before = _paint_scene(scene, data, options, Look())
        builds = scene.builds
        moved = {"bolts": (np.array([[-0.5, -1.0, 0.9]]), np.array([[1.5, -1.0, 0.9]]))}
        after = _paint_scene(scene, data, options, Look(), segment_points=moved, update_only=True)
        assert scene.builds == builds  # the blocks, the context, the fields: not built again
        assert (before != after).any()
        middle = slice(H // 2 - 2, H // 2 + 3)
        assert (before[middle, W // 2, :3] < 40).all(axis=1).any()  # the segment across the middle
        assert not (after[middle, W // 2, :3] < 40).all(axis=1).any()  # moved up: the red block there
    finally:
        scene.close()
