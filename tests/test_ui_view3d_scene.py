# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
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


def test_dragging_turns_the_eye_the_way_vtk_does():
    # RF-7, change of 2026-12-25 (2): the sense of the turn against VTK's own mouse style
    require_opengl()
    import vtk

    from ogr_coreblock.ui.view3d.camera import orbit, standard

    ours = standard("front", 0.0, CUBE, 640, 480)
    for dx, dy in ((30, 0), (-30, 0), (0, 30), (0, -30)):
        window, renderer = vtk.vtkRenderWindow(), vtk.vtkRenderer()
        window.SetOffScreenRendering(1)
        window.SetSize(640, 480)
        window.AddRenderer(renderer)
        interactor = vtk.vtkGenericRenderWindowInteractor()
        interactor.SetRenderWindow(window)
        interactor.EnableRenderOff()
        style = vtk.vtkInteractorStyleTrackballCamera()
        interactor.SetInteractorStyle(style)
        style.SetDefaultRenderer(renderer)
        theirs = renderer.GetActiveCamera()
        theirs.SetFocalPoint(*ours.focal)
        theirs.SetPosition(*ours.position)
        theirs.SetViewUp(*ours.up)
        # VTK's pixels go up from the bottom
        interactor.SetEventInformation(320, 240)
        style.OnLeftButtonDown()
        interactor.SetEventInformation(320 + dx, 240 - dy)
        style.OnMouseMove()
        style.OnLeftButtonUp()
        axis = ours.right if dx else ours.up
        vtk_moved = np.dot(np.array(theirs.GetPosition()) - ours.position, axis)
        moved = np.dot(orbit(ours, dx, dy).position - ours.position, axis)
        assert abs(vtk_moved) > 1e-3 and moved * vtk_moved > 0.0, (dx, dy, moved, vtk_moved)
        window.Finalize()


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
    # the context is translucent, and Apple's software renderer draws it in some windows and not in others: two
    # pictures of the same scene differ there, so it is left out (spec 015, changes of 2026-12-07 and 2026-12-29)
    context = translucency_drawn()
    plain = View3DOptions(show_segments=False, show_arrows=False, show_fields=False, show_context=context)
    reference = _paint(data, plain)
    assert (_paint(base, plain) == reference).all()  # the layers off: as if there were none
    for option in ("show_segments", "show_arrows", "show_fields"):
        image = _paint(data, View3DOptions(**{**plain.__dict__, option: True}))
        assert (image != reference).any(), option
    for option in ("show_context", "show_edges") if context else ("show_edges",):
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


def _eroded(mask: np.ndarray, steps: int = 2) -> np.ndarray:
    """``mask`` without its rim: the pixels at ``steps`` or more from its border, away from the edges."""

    for _ in range(steps):
        mask = mask & np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1)
    return mask


def test_a_block_face_in_the_plane_of_the_context_is_drawn_in_front_of_it():
    """Change of 2026-12-20 (RF-41), the test OGR SupraBlock proposed: a cube as the block and, as the
    translucent context, a larger prism that shares with it its top face and a side face. Seen from eight
    sides in perspective, inside each shared face the picture is that of the same scene without those faces
    of the context (±8 levels in 99.5 % of the pixels); before the change, up to all of them differed. At 1 m
    and at 1000 m (the offset goes by the depth's resolution, not by the size), and with a field on the
    vertices of the context."""

    require_translucency()  # not with Apple's software renderer (spec 015, change of 2026-12-07)
    from ogr_ui.contours import ContourMode, ContourSettings

    from ogr_coreblock.ui.view3d import Block3D, ScalarField3D, Surface3D, View3DData, View3DOptions
    from ogr_coreblock.ui.view3d.camera import standard
    from ogr_coreblock.ui.view3d.mesh import BlockMesh
    from ogr_coreblock.ui.view3d.scene import Look, Scene, Viewport

    shared = (1, 3)  # the top (z = 1) and the side x = 1
    width, height = 320, 240
    settings = ContourSettings(mode=ContourMode.FILLED, palette="Viridis", vmin=0, vmax=7, intervals=4)
    marks = tuple("#00ff00" if i in shared else "#ff0000" for i in range(len(CUBE_FACES)))
    rest = tuple(face for i, face in enumerate(CUBE_FACES) if i not in shared)

    def paint(scene, data, trend, points, edges=True):
        mesh = BlockMesh.build(data.blocks)
        camera = standard("perspective", trend, points, width, height)
        scene.set_state(data, mesh, View3DOptions(show_edges=edges), mesh.offsets(0.0), None, Look())
        return scene.render(width, height, [Viewport(camera, (0, 0, width, height))], False)[:, :, :3].astype(int)

    scene = Scene()
    try:
        for size, field in ((1.0, False), (1000.0, False), (1.0, True)):
            cube = CUBE * size
            prism = (CUBE * 3.0 + np.array([-2.0, -1.0, -2.0])) * size
            block = Block3D("b", "1", cube, CUBE_FACES, colour="#c08040")
            fields = (ScalarField3D("u", "U", "rock", np.arange(8.0), at="vertex", settings=settings),) if field else ()
            for trend in range(0, 360, 45):
                marked = paint(scene, View3DData(blocks=(Block3D("b", "1", cube, CUBE_FACES, face_colours=marks),)),
                               trend, cube, edges=False)
                inside = _eroded((marked[..., 1] > 100) & (marked[..., 0] < 60))
                assert inside.sum() > 2000, (size, trend)  # a shared face is seen from every side
                both = paint(scene, View3DData(blocks=(block,), fields=fields,
                                               surfaces=(Surface3D("rock", "Rock", prism, CUBE_FACES, "#3060ff"),)),
                             trend, cube)
                alone = paint(scene, View3DData(blocks=(block,), fields=fields,
                                                surfaces=(Surface3D("rock", "Rock", prism, rest, "#3060ff"),)),
                              trend, cube)
                differ = (np.abs(both - alone).max(axis=2) > 8) & inside
                assert differ.sum() < 0.005 * inside.sum(), (size, field, trend, int(differ.sum()), int(inside.sum()))
    finally:
        scene.close()


# ------------------------------------------------------------ RF-15: a frozen program asks itself (change of 2026-12-20 (2))

_STATE = ("_AVAILABLE", "_RENDERER", "_REASON", "_OIT")


def _asked(frozen, command):
    """What :func:`scene._probe` concludes from ``command``, with the state of the process put back."""

    from ogr_coreblock.ui.view3d import scene

    saved = {name: getattr(scene, name) for name in _STATE}
    try:
        scene._probe(frozen=frozen, command=command)
        return {name: getattr(scene, name) for name in _STATE}
    finally:
        for name, value in saved.items():
            setattr(scene, name, value)


def _child(code):
    import sys

    return [sys.executable, "-c", code]


def test_a_frozen_program_asks_a_child_and_reads_its_report_not_this_process():
    """The child of a frozen program writes its answer to the report it is given (it has no standard output);
    one that says it cannot paint, or that ends without a word (the crash it was there to keep away), leaves the
    view without VTK and with a reason. The report and its folder go."""

    import os
    import subprocess
    import sys
    import tempfile

    from ogr_coreblock.ui.view3d import scene

    said = _asked(True, _child("import sys; open(sys.argv[1], 'w').write('VTK said things\\nok 0 Some card\\n')"))
    assert said == {"_AVAILABLE": True, "_RENDERER": "Some card", "_REASON": "", "_OIT": False}, said
    said = _asked(True, _child("import sys; open(sys.argv[1], 'w').write('VTK has no OpenGL 3.2 off screen here\\n');"
                               " raise SystemExit(1)"))
    assert said["_AVAILABLE"] is False and said["_REASON"] == "VTK has no OpenGL 3.2 off screen here", said
    said = _asked(True, _child("import os; os._exit(5)"))
    assert said["_AVAILABLE"] is False and said["_REASON"] == "(5, '0x5')", said
    said = _asked(True, ["no-such-program-here"])
    assert said["_AVAILABLE"] is False and said["_REASON"], said
    # the report is the last argument; it and its folder are gone afterwards
    with tempfile.TemporaryDirectory() as folder:
        where = os.path.join(folder, "where.txt")
        _asked(True, _child("import sys; open(sys.argv[1], 'w').write(sys.argv[2])") + [where])
        with open(where, encoding="utf-8") as kept:
            report = kept.read()
    assert report.endswith("probe.txt") and not os.path.exists(report) and not os.path.exists(os.path.dirname(report))
    # by default, the program itself with the option: never the in-process test of before
    seen = []
    run = subprocess.run
    subprocess.run = lambda args, **kwargs: seen.append(list(args)) or subprocess.CompletedProcess(args, 1, "", "")
    try:
        _asked(True, None)
    finally:
        subprocess.run = run
    assert seen and seen[0][:2] == [sys.executable, scene.PROBE_OPTION] and len(seen[0]) == 3, seen


def test_the_child_of_a_frozen_program_says_what_the_child_of_python_says_here():
    """``probe_main`` runs the same test as the child of Python (``PROBE``): here, both give the same answer,
    whether VTK paints or not. A test that stops with a reason or with an error gives it to the parent."""

    from ogr_coreblock.ui.view3d import PROBE_OPTION, probe_main  # noqa: F401  (the public names)

    main = ("import sys\nfrom ogr_coreblock.ui.view3d import scene\n{}\n"
            "raise SystemExit(scene.probe_main(sys.argv[1]))")
    frozen = _asked(True, _child(main.format("")))
    python = _asked(False, None)
    # the same answer; where VTK cannot paint, each child says why in its own words (on the Windows of the
    # integration both end inside VTK, and the reason is the line where each was: the parent lives on)
    same = ("_AVAILABLE", "_RENDERER", "_OIT")
    assert [frozen[k] for k in same] == [python[k] for k in same], (frozen, python)
    assert frozen["_AVAILABLE"] or (frozen["_REASON"] and python["_REASON"]), (frozen, python)
    said = _asked(True, _child(main.format("scene.PROBE = 'raise SystemExit(\"no OpenGL in this test\")'")))
    assert said["_AVAILABLE"] is False and said["_REASON"] == "no OpenGL in this test", said
    said = _asked(True, _child(main.format("scene.PROBE = '1 / 0'")))
    assert said["_AVAILABLE"] is False and "ZeroDivisionError" in said["_REASON"], said


def test_with_flat_fields_a_face_has_exactly_the_colour_of_its_value_in_the_legend():
    """RF-43: seen through the translucent sheet, a lit face has not the colour of the legend (as before);
    flat, it has it to the last level in every pixel away from its edges, on the faces and the vertices."""

    require_opengl()
    from dataclasses import replace

    from ogr_ui.contours import ContourMode, ContourSettings

    from ogr_coreblock.ui.view3d import ScalarField3D, View3DOptions

    settings = ContourSettings(mode=ContourMode.FILLED, palette="Viridis", vmin=0, vmax=6, intervals=6)
    expected = [int(settings.colour_for(2.5)[i:i + 2], 16) for i in (1, 3, 5)]
    for at, count in (("face", 6), ("vertex", 8)):
        data = _data(fields=(ScalarField3D("u", "U", "b", np.full(count, 2.5), at=at, settings=settings),))
        options = View3DOptions(flat_fields=True)
        patch = _paint(data, options)[H // 2 - 10:H // 2 + 10, W // 2 - 10:W // 2 + 10, :3].astype(int)
        assert np.abs(patch - expected).max() <= 1, (at, patch[10, 10], expected)
        # rule 7: the option moves the picture, by the light alone on a face seen aslant (without the sheet) and,
        # where it is always drawn, by the translucent sheet over a face seen squarely (2026-12-29)
        aslant = [_paint(data, replace(options, flat_fields=flat, show_context=False), view="perspective")
                  [H // 2, W // 2, :3].astype(int) for flat in (True, False)]
        assert np.abs(aslant[0] - expected).max() <= 1 and np.abs(aslant[1] - expected).max() > 5, (at, aslant)
        if translucency_drawn():
            lit = _paint(data, replace(options, flat_fields=False))[H // 2, W // 2, :3].astype(int)
            assert np.abs(lit - expected).max() > 5, (at, lit)


def test_flat_fields_leave_the_view_without_values_and_the_surfaces_with_them_as_they_are():
    require_opengl()
    from ogr_ui.contours import ContourMode, ContourSettings

    from ogr_coreblock.ui.colours import contrast_ratio, readable_colour
    from ogr_coreblock.ui.view3d import ScalarField3D, View3DOptions
    from ogr_coreblock.ui.view3d.mesh import BlockMesh
    from ogr_coreblock.ui.view3d.scene import Look, Scene

    def surfaces(data, **options):
        """(representation, opacity) of the actor of the sheet, the last one without arrows, and all the lights."""

        mesh, scene = BlockMesh.build(data.blocks), Scene()
        try:
            scene.set_state(data, mesh, View3DOptions(**options), mesh.offsets(0.0), None, Look())
            scene._build()
            looks = [actor.GetProperty() for actor, _translucent in scene._actors]
            return (looks[-1].GetRepresentationAsString(), looks[-1].GetOpacity(), any(p.GetLighting() for p in looks),
                    len(looks))
        finally:
            scene.close()

    settings = ContourSettings(mode=ContourMode.FILLED, palette="Viridis", vmin=0, vmax=6, intervals=6)
    on_block = _data(fields=(ScalarField3D("u", "U", "b", np.arange(6.0), settings=settings),))
    on_sheet = _data(fields=(ScalarField3D("u", "U", "rock", [2.0], settings=settings),))
    assert surfaces(on_block, flat_fields=True)[:3] == ("Wireframe", 1.0, False)
    assert surfaces(on_sheet, flat_fields=True)[:3] == ("Surface", 0.3, False)  # it carries values: not lines
    for data, options in ((_data(), {"flat_fields": True}), (on_block, {}), (on_block, {"flat_fields": True,
                                                                                       "show_fields": False})):
        assert surfaces(data, **options)[:3] == ("Surface", 0.3, True), options
    # an opacity of 0 still hides the surroundings
    assert surfaces(on_block, flat_fields=True, opacity=0.0)[3] == surfaces(on_block, flat_fields=True)[3] - 1
    # a line must be told from the background; a colour that already is stays
    assert readable_colour("#0000ff", "#fafafa") == "#0000ff"
    for colour, background in (("#e8e8d0", "#fafafa"), ("#1f4fd8", "#1e1e1e"), ("yellow", "#ffffff")):
        assert 3.0 <= contrast_ratio(readable_colour(colour, background), background) < 3.1, colour
