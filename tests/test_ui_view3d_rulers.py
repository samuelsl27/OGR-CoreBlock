# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, change of 2026-12-11: the numbers of the rulers of the orthogonal panels (RF-32). Numbers
only: no Qt and no OpenGL here. The coordinate of an edge is checked against ``project`` (itself checked
against VTK in ``test_ui_view3d_scene.py``) and against closed forms."""

from __future__ import annotations

import math

import numpy as np

BOX = np.array([[x, y, z] for x in (-20.0, 35.0) for y in (10.0, 42.0) for z in (-3.0, 14.0)])
W, H = 640, 480


def _width(text: str) -> float:
    return 7.0 * len(text)  # a font of 7 px a character


def test_in_plan_looking_north_the_rulers_are_east_and_north():
    from ogr_coreblock.ui.view3d.camera import project, standard
    from ogr_coreblock.ui.view3d.rulers import edge_coordinates

    camera = standard("plan", 0.0, BOX, W, H)
    (h0, dh), (v0, dv) = edge_coordinates(camera, W, H, np.zeros(3), 1.0)
    for point in ((12.5, 20.0, 0.0), (-7.0, 33.0, 5.0)):
        (x, y), = project(camera, [point], W, H)[0]
        assert math.isclose(h0 + dh * x, point[0], abs_tol=1e-9)  # East along the bottom
        assert math.isclose(v0 + dv * y, point[1], abs_tol=1e-9)  # North along the left
    assert dh > 0.0 and dv < 0.0  # to the right and upwards, the numbers grow


def test_with_another_azimuth_an_origin_and_feet_the_rulers_turn_move_and_scale():
    from ogr_coreblock.ui.view3d.camera import project, standard
    from ogr_coreblock.ui.view3d.rulers import edge_coordinates

    trend, origin, feet = 30.0, np.array([100.0, -50.0, 7.0]), 3.28084
    t = math.radians(trend)
    right = np.array([math.cos(t), -math.sin(t), 0.0])  # the plan with the azimuth 30 up the screen
    ahead = np.array([math.sin(t), math.cos(t), 0.0])
    camera = standard("plan", trend, BOX, W, H)
    (h0, dh), (v0, dv) = edge_coordinates(camera, W, H, origin, feet)
    point = np.array([3.0, 25.0, 1.0])
    (x, y), = project(camera, [point], W, H)[0]
    assert math.isclose(h0 + dh * x, feet * np.dot(point - origin, right), rel_tol=1e-12, abs_tol=1e-9)
    assert math.isclose(v0 + dv * y, feet * np.dot(point - origin, ahead), rel_tol=1e-12, abs_tol=1e-9)
    # in the front view the vertical ruler is the height above the origin
    front = standard("front", trend, BOX, W, H)
    _, (v0, dv) = edge_coordinates(front, W, H, origin, feet)
    (x, y), = project(front, [point], W, H)[0]
    assert math.isclose(v0 + dv * y, feet * (point[2] - origin[2]), rel_tol=1e-12, abs_tol=1e-9)


def test_the_step_is_one_two_or_five_wide_enough_for_sixty_pixels_and_its_numbers():
    from ogr_coreblock.ui.view3d.rulers import axis_ticks

    # 0.1 m a pixel: 60 px is 6 m, so 10 m
    ticks = axis_ticks(0.0, 0.1, 640.0, _width)
    assert [v for _p, v, _t in ticks][:3] == [0.0, 10.0, 20.0]
    assert [t for _p, _v, t in ticks][:3] == ["0", "10", "20"]
    assert np.allclose([p for p, _v, _t in ticks][:3], [0.0, 100.0, 200.0])
    # 0.2 m a pixel: 12 m would do for 60 px, but UTM numbers of 7 figures (49 px + 8) need 57 px... still 20
    ticks = axis_ticks(4312500.0, 0.2, 640.0, _width)
    assert ticks[1][1] - ticks[0][1] == 20.0
    # with numbers of 14 px a character the 20 m step overlaps them (98 + 8 > 100 px): 50 m
    ticks = axis_ticks(4312500.0, 0.2, 640.0, lambda text: 14.0 * len(text))
    assert ticks[1][1] - ticks[0][1] == 50.0
    for width in (_width, lambda text: 14.0 * len(text)):
        for per_pixel in (0.003, 0.07, 1.3, 260.0):
            ticks = axis_ticks(-3.7, per_pixel, 500.0, width)
            gaps = np.diff([p for p, _v, _t in ticks])
            widest = max(width(t) for _p, _v, t in ticks)
            assert (gaps >= 60.0 - 1e-9).all() and (gaps >= widest + 8.0 - 1e-9).all()
            step = ticks[1][1] - ticks[0][1]
            mantissa = step / 10.0 ** math.floor(math.log10(step) + 1e-9)
            assert any(math.isclose(mantissa, m, rel_tol=1e-9) for m in (1.0, 2.0, 5.0)), step


def test_the_numbers_have_the_decimals_of_the_step_and_go_down_the_vertical_ruler():
    from ogr_coreblock.ui.view3d.rulers import axis_ticks

    ticks = axis_ticks(12.0, 0.01, 400.0, _width)  # 0.6 m for 60 px... with the text, 1
    texts = [t for _p, _v, t in ticks]
    assert texts[0] == "12" and texts[1] == "13"
    half = axis_ticks(12.2, 0.005, 400.0, _width)  # 0.3 for 60 px: 0.5
    assert [t for _p, _v, t in half][:2] == ["12.5", "13.0"]
    small = axis_ticks(0.0, 0.0002, 400.0, _width)  # 0.012 for 60 px: 0.02
    assert [t for _p, _v, t in small][:3] == ["0.00", "0.02", "0.04"]
    # going down the vertical ruler the numbers fall: the first is the largest within the edge
    down = axis_ticks(100.0, -0.1, 480.0, _width)
    assert [v for _p, v, _t in down][:2] == [100.0, 90.0] and down[1][0] > down[0][0]
    assert all(0.0 <= p <= 480.0 for p, _v, _t in down)
    # no "-0"
    assert "-0" not in [t for _p, _v, t in axis_ticks(-0.04, 0.1, 400.0, _width)]
