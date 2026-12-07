# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015: the camera of the 3D view (RF-4 to RF-7) — the views from the program's azimuth, the
cube, fitting, turning, panning, zooming and the history — and its projection. Numbers only: no Qt
and no OpenGL here (the projection against VTK's is in ``test_ui_view3d_scene.py``)."""

from __future__ import annotations

import math

import numpy as np

BOX = np.array([[x, y, z] for x in (-2.0, 3.0) for y in (1.0, 2.0) for z in (0.0, 4.0)])


def _h(trend):
    t = math.radians(trend)
    return np.array([math.sin(t), math.cos(t), 0.0])


def test_the_views_look_where_the_program_says():
    from ogr_coreblock.ui.view3d.camera import view_direction

    for front in (0.0, 45.0, 200.0):
        d, up = view_direction("front", front)
        assert np.allclose(d, _h(front), atol=1e-12) and np.allclose(up, [0, 0, 1], atol=1e-12)
        d, up = view_direction("side", front)
        assert np.allclose(d, _h(front - 90.0), atol=1e-12) and np.allclose(up, [0, 0, 1], atol=1e-12)
        # from the right of the front view: the front azimuth is to the right of the screen
        assert np.allclose(np.cross(d, up), _h(front), atol=1e-12)
        d, up = view_direction("plan", front)
        assert np.allclose(d, [0, 0, -1], atol=1e-12) and np.allclose(up, _h(front), atol=1e-12)
        # the plan and the front have the same right on the screen (third-angle projection)
        assert np.allclose(np.cross(d, up), np.cross(*view_direction("front", front)), atol=1e-12)
        d, up = view_direction("perspective", front)
        plunge = math.degrees(math.asin(-d[2]))
        trend = math.degrees(math.atan2(d[0], d[1])) % 360.0
        assert math.isclose(plunge, 30.0, abs_tol=1e-9) and math.isclose(trend, (front + 30.0) % 360.0, abs_tol=1e-9)
        assert abs(np.dot(d, up)) < 1e-12 and up[2] > 0.0


def test_the_faces_of_the_cube_are_looked_at_from_outside():
    from ogr_coreblock.ui.view3d.camera import CUBE_FACES, cube_direction

    assert set(CUBE_FACES) == {"top", "bottom", "north", "south", "east", "west"}
    expected = {"top": (0, 0, -1), "bottom": (0, 0, 1), "north": (0, -1, 0), "south": (0, 1, 0),
                "east": (-1, 0, 0), "west": (1, 0, 0)}
    for face, direction in expected.items():
        d, up = cube_direction(face)
        assert np.allclose(d, direction) and abs(np.dot(d, up)) < 1e-12
    assert np.allclose(cube_direction("top")[1], [0, 1, 0])  # north up from above


def test_a_ray_goes_through_the_point_it_comes_from():
    from ogr_coreblock.ui.view3d.camera import fit, project, ray, standard

    for view in ("perspective", "plan", "front", "side"):
        camera = standard(view, 30.0, BOX, 640, 480)
        xy, depth = project(camera, BOX, 640, 480)
        assert (depth > 0.0).all()
        for (x, y), point in zip(xy, BOX):
            origin, direction = ray(camera, x, y, 640, 480)
            # the point is on the ray: its distance to the line is nil
            offset = point - origin
            assert np.linalg.norm(offset - np.dot(offset, direction) * direction) < 1e-9
        assert camera.parallel == (view != "perspective")
        assert fit(camera, BOX, 640, 480).parallel == camera.parallel


def test_fitting_keeps_the_direction_and_leaves_a_tenth_round_everything():
    from ogr_coreblock.ui.view3d.camera import fit, project, standard

    for view, (w, h) in (("front", (640, 480)), ("plan", (300, 900)), ("perspective", (800, 400)),
                         ("perspective", (300, 900))):
        camera = standard(view, 75.0, BOX, w, h)
        moved = camera.copy()
        moved.focal = moved.focal + 50.0
        again = fit(moved, BOX, w, h)
        assert np.allclose(again.direction, camera.direction) and np.allclose(again.up, camera.up)
        xy, _ = project(again, BOX, w, h)
        assert (xy[:, 0] >= 0).all() and (xy[:, 0] <= w).all() and (xy[:, 1] >= 0).all() and (xy[:, 1] <= h).all()
        if again.parallel:
            # the outermost vertex at a tenth of the half size from the border
            room_x = np.abs(xy[:, 0] - w / 2).max() / (w / 2)
            room_y = np.abs(xy[:, 1] - h / 2).max() / (h / 2)
            assert math.isclose(max(room_x, room_y), 0.9, abs_tol=1.0 / min(w, h))


def test_turning_keeps_up_up_and_never_turns_the_picture_over():
    from ogr_coreblock.ui.view3d.camera import orbit, project, standard

    camera = standard("front", 0.0, BOX, 640, 480)
    # dragging right: the near side of the scene follows the cursor
    near = camera.focal - camera.direction * 1.0 + np.array([0.0, 0.0, 0.0])
    before = project(camera, near[None], 640, 480)[0][0, 0]
    after = project(orbit(camera, 20, 0), near[None], 640, 480)[0][0, 0]
    assert after > before
    # dragging up: the camera rises and looks down
    assert orbit(camera, 0, -30).direction[2] < 0.0
    # up and up: it stops at the plan, looking straight down, with the screen still upright
    high = camera
    for _ in range(100):
        high = orbit(high, 0, -50)
        assert high.up[2] >= -1e-12
        assert np.isclose(np.linalg.norm(high.direction), 1.0) and abs(np.dot(high.direction, high.up)) < 1e-12
    assert high.direction[2] < -1.0 + 1e-9
    # from the plan, turning sideways turns about the vertical
    turned = orbit(high, 40, 0)
    assert turned.direction[2] < -1.0 + 1e-9 and not np.allclose(turned.up, high.up)
    # and down again
    assert orbit(high, 0, 50).direction[2] > high.direction[2]


def test_panning_keeps_the_point_under_the_cursor_and_the_wheel_zooms():
    from ogr_coreblock.ui.view3d.camera import pan, project, standard, zoom

    for view in ("front", "perspective"):
        camera = standard(view, 10.0, BOX, 640, 480)
        (x, y), = project(camera, camera.focal[None], 640, 480)[0]
        moved = pan(camera, 25, -40, 640, 480)
        (x2, y2), = project(moved, camera.focal[None], 640, 480)[0]
        assert math.isclose(x2 - x, 25, abs_tol=1e-6) and math.isclose(y2 - y, -40, abs_tol=1e-6)
        closer = zoom(camera, 2.0)
        corners = project(camera, BOX, 640, 480)[0]
        near = project(closer, BOX, 640, 480)[0]
        spread = np.ptp(corners[:, 0])
        assert np.ptp(near[:, 0]) > 1.5 * spread


def test_the_history_gives_back_the_cameras_in_order():
    from ogr_coreblock.ui.view3d.camera import History, standard

    history = History(limit=3)
    assert history.pop() is None and len(history) == 0
    cameras = [standard(v, 0.0, BOX, 100, 100) for v in ("front", "plan", "side", "perspective")]
    for camera in cameras:
        history.push(camera)
    assert len(history) == 3
    assert np.allclose(history.pop().direction, cameras[3].direction)
    assert np.allclose(history.pop().direction, cameras[2].direction)
    cameras[1].focal[:] = 99.0  # a copy was kept, not the camera
    assert not np.allclose(history.pop().focal, 99.0)
    assert history.pop() is None


def test_the_cube_axes_and_north_on_the_screen():
    from ogr_coreblock.ui.view3d.camera import cube_polygons, north_on_screen, screen_axes, standard

    plan = standard("plan", 90.0, BOX, 100, 100)  # east up on the screen
    axes = screen_axes(plan)
    assert np.allclose(axes["east"], [0.0, -1.0], atol=1e-12)  # up on the screen (y down)
    assert np.allclose(north_on_screen(plan), [-1.0, 0.0], atol=1e-12)  # north to the left
    faces = cube_polygons(plan)
    assert [f[0] for f in faces][-1] == "top"  # nearest last: drawn on top
    front = standard("front", 0.0, BOX, 100, 100)  # looking north
    visible = {f[0] for f in cube_polygons(front)}
    assert visible == {"south"}
    assert np.allclose(north_on_screen(front), [0.0, 0.0], atol=1e-12)
