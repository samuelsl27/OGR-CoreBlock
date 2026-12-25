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

    # the near side of the scene follows the cursor, sideways and up and down (change of 2026-12-25 (2))
    for view in ("front", "perspective"):
        camera = standard(view, 0.0, BOX, 640, 480)
        near = camera.focal - camera.direction * 1.0
        before = project(camera, near[None], 640, 480)[0][0]
        for dx, dy in ((20, 0), (-20, 0), (0, 20), (0, -20)):
            moved = project(orbit(camera, dx, dy), near[None], 640, 480)[0][0] - before
            along, across = (moved[0], moved[1]) if dx else (moved[1], moved[0])
            assert along * (dx or dy) > 0.0 and abs(across) < abs(along), (view, dx, dy, moved)
    camera = standard("front", 0.0, BOX, 640, 480)
    # dragging down: the eye rises and looks down; dragging up, the other way
    assert orbit(camera, 0, 30).direction[2] < 0.0 < orbit(camera, 0, -30).direction[2]

    def dragged(dy):
        out = camera
        for _ in range(100):
            out = orbit(out, 0, dy)
            assert out.up[2] >= -1e-12
            assert np.isclose(np.linalg.norm(out.direction), 1.0) and abs(np.dot(out.direction, out.up)) < 1e-12
        return out

    # down and down: it stops at the plan, looking straight down, with the screen still upright
    high = dragged(50)
    assert high.direction[2] < -1.0 + 1e-9
    # up and up: it stops looking straight up from below
    low = dragged(-50)
    assert low.direction[2] > 1.0 - 1e-9
    # from the plan, turning sideways turns about the vertical
    turned = orbit(high, 40, 0)
    assert turned.direction[2] < -1.0 + 1e-9 and not np.allclose(turned.up, high.up)
    # and back from each stop
    assert orbit(high, 0, -50).direction[2] > high.direction[2]
    assert orbit(low, 0, 50).direction[2] < low.direction[2]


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


# ------------------------------------------------------------ change of 2026-12-11: RF-33, RF-35, RF-36


def test_a_camera_counts_as_its_view_only_while_it_looks_like_it():
    from ogr_coreblock.ui.view3d.camera import CUBE_FACES, matches_view, on_cube, orbit, pan, standard, zoom

    for front in (0.0, 30.0, 200.0):
        for view in ("plan", "front", "side"):
            camera = standard(view, front, BOX, 640, 480)
            assert matches_view(camera, front), (view, front)
            assert matches_view(pan(zoom(camera, 1.7), 12.0, -5.0, 640, 480), front)  # pan and zoom keep it
            turned = orbit(camera, 3.0, 0.0)
            assert not matches_view(turned, front)
            # a camera that says it is this view and looks 1e-3 rad away is turned
            tilted = camera.copy()
            axis = np.cross(tilted.direction, [0.3, 0.2, 0.9])
            axis /= np.linalg.norm(axis)
            tilted.direction = tilted.direction * math.cos(1e-3) + np.cross(axis, tilted.direction) * math.sin(1e-3)
            assert not matches_view(tilted, front)
            conic = camera.copy()
            conic.parallel = False
            assert not matches_view(conic, front)
        assert not matches_view(standard("perspective", front, BOX, 640, 480), front)
        for face in CUBE_FACES:
            assert matches_view(on_cube(standard("perspective", front, BOX, 640, 480), face, BOX, 640, 480), front)
    # the plan looks down whatever is up: a plan with north up is still a plan
    plan = standard("plan", 30.0, BOX, 640, 480)
    plan.up = np.array([0.0, 1.0, 0.0])
    assert matches_view(plan, 30.0)
    # a front of another azimuth is not this front
    assert not matches_view(standard("front", 0.0, BOX, 640, 480), 30.0)


def test_a_camera_of_the_program_is_checked_and_put_square():
    from ogr_coreblock.ui.view3d.camera import Camera, checked_camera

    camera = checked_camera(Camera(np.array([1.0, 2.0, 3.0]), np.array([0.0, 0.0, -2.0]),
                                   np.array([0.0, 1.0, 0.5]), distance=20.0, parallel=True, scale=5.0, view="plan"))
    assert np.allclose(camera.direction, [0, 0, -1]) and np.allclose(camera.up, [0, 1, 0])
    assert (camera.distance, camera.parallel, camera.scale, camera.view) == (20.0, True, 5.0, "plan")
    good = dict(focal=np.zeros(3), direction=np.array([0.0, 1.0, 0.0]), up=np.array([0.0, 0.0, 1.0]))
    for change, word in ((dict(focal=np.array([0.0, np.nan, 0.0])), "focal"),
                         (dict(direction=np.zeros(3)), "direction"),
                         (dict(direction=np.array([np.inf, 0.0, 0.0])), "direction"),
                         (dict(up=np.array([0.0, 2.0, 0.0])), "up"),
                         (dict(up=np.zeros(3)), "up"),
                         (dict(distance=0.0), "distance"),
                         (dict(scale=np.nan), "scale"),
                         (dict(angle=180.0), "angle")):
        values = dict(good, **change)
        try:
            checked_camera(Camera(**values))
        except ValueError as exc:
            assert word in str(exc), (word, str(exc))
        else:
            raise AssertionError(f"no ValueError for {word}")


def test_a_camera_kept_through_a_new_size_keeps_what_fits_in_the_short_side():
    # change of 2026-12-16 (RF-40): the focal point stays; in parallel, the half of the short side in metres;
    # in perspective, the sphere fitted in the smaller of the two view angles still fits it with the same margin
    from ogr_coreblock.ui.view3d.camera import _bounds, fit, kept, standard

    sizes = ((1400, 900), (700, 1000), (300, 900), (800, 400), (1000, 1000))
    for view in ("front", "perspective"):
        for w0, h0 in sizes:
            camera = standard(view, 30.0, BOX, w0, h0)
            camera.focal = camera.focal + [0.3, -0.2, 0.1]  # panned: not where a fit puts it
            for w1, h1 in sizes:
                out = kept(camera, w0, h0, w1, h1)
                assert np.allclose(out.focal, camera.focal) and np.allclose(out.direction, camera.direction)
                assert out.view == camera.view and out.parallel == camera.parallel
                if camera.parallel:
                    short = lambda c, w, h: c.scale * min(1.0, w / h)  # noqa: E731
                    assert math.isclose(short(out, w1, h1), short(camera, w0, h0), rel_tol=1e-12)
                    assert math.isclose(out.distance, camera.distance)
                else:
                    # the distance a fit gives at each size, for the same sphere, in the same ratio
                    _centre, radius = _bounds(BOX)
                    d0 = fit(camera, BOX, w0, h0).distance
                    d1 = fit(camera, BOX, w1, h1).distance
                    assert math.isclose(out.distance / camera.distance, d1 / d0, rel_tol=1e-12)
                    if w0 >= h0 and w1 >= h1:
                        assert math.isclose(out.distance, camera.distance)  # still landscape: nothing moves
    # the same size gives the same camera
    camera = standard("plan", 0.0, BOX, 640, 480)
    assert kept(camera, 640, 480, 640, 480).same(camera)
