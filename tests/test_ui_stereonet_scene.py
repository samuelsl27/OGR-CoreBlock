# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014: the geometry the stereonet draws, on the unit disc, without painting.

RF-2 to RF-4 and the requirement «Exactitud»: each element is where the functions of spec 003 put it
(themselves validated against Priest 1985 through the notes of Amadei, Brady and Brown 2004 and
Wyllie and Mah 2004), so on screen it is within a pixel of it. RF-10 and RF-11: the rules of the
edits and the text for the status bar. RF-2, RF-3 and the edge cases: the labels never overlap.
"""

from __future__ import annotations

import math

import numpy as np

from ogr_coreblock.orientation import (
    azimuth_line,
    great_circle,
    intersection_line,
    line_vector,
    net,
    plane_from_pole,
    plane_normal,
    project,
    small_circle,
    unproject,
)

TOL = 1e-12


def _data(**kw):
    from ogr_coreblock.ui.stereonet import (
        StereoCloud,
        StereoCone,
        StereoFamily,
        StereoIntersection,
        StereoLine,
        StereonetData,
        StereoPlane,
    )

    planes = (
        StereoPlane("j1", "J1", 45.0, 125.0, "#2ca02c", family="s1"),
        StereoPlane("j2", "J2", 70.0, 225.0, "#1f77b4", failed=True),
        StereoPlane("j3", "J3", 30.0, 185.0, "#d62728", editable=True),
    )
    return StereonetData(
        planes=kw.get("planes", planes),
        intersections=kw.get("intersections", (StereoIntersection("i12", ("j1", "j2"), failed=True),
                                                StereoIntersection("i13", ("j1", "j3")))),
        lines=kw.get("lines", (StereoLine("t", "Tunnel", 45.0, 0.0, "black", trace="radius"),
                               StereoLine("b", "Bolt", 200.0, -30.0, "black", trace="diameter"),
                               StereoLine("s", "Slide", 100.0, 20.0, "black"))),
        cones=kw.get("cones", (StereoCone("c", "Cone", 305.0, 45.0, 10.0, "grey"),
                               StereoCone.friction("f", "Friction", 30.0, "poles", "grey"))),
        clouds=kw.get("clouds", (StereoCloud("cloud", "Samples", [10.0, np.nan, 50.0, 95.0], [0.0, 1.0, 90.0, 3.0], "grey"),)),
        families=kw.get("families", (StereoFamily("s1", "Set 1", "#9467bd"),)),
        failures_computed=True,
    )


def _scene(data=None, **options):
    from ogr_coreblock.ui.stereonet import StereonetOptions
    from ogr_coreblock.ui.stereonet.scene import build_scene

    return build_scene(data or _data(), StereonetOptions(**options))


def _close(a, b, tol=TOL):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    assert a.shape == b.shape, (a.shape, b.shape)
    assert np.allclose(a, b, atol=tol, rtol=0.0, equal_nan=True), np.nanmax(np.abs(a - b))


# ------------------------------------------------------------ T3: the scene against spec 003


def test_every_element_is_where_spec_003_puts_it():
    for method in ("equal_angle", "equal_area"):
        for hemisphere in ("lower", "upper"):
            data = _data()
            scene = _scene(data, method=method, hemisphere=hemisphere)
            o = dict(method=method, hemisphere=hemisphere)
            dips = np.array([p.dip for p in data.planes])
            dds = np.array([p.dip_direction for p in data.planes])
            normals = plane_normal(dips, dds).vector
            _close(scene.plane_curves, great_circle(normals, **o).curve)
            _close(scene.poles, project(normals, **o).point)
            _close(scene.anchors, project(line_vector(dds, dips).vector, **o).point)
            n1 = normals[[0, 0]]
            n2 = normals[[1, 2]]
            _close(scene.intersection_points, project(intersection_line(n1, n2).vector, **o).point)
            trends, plunges = np.array([45.0, 200.0, 100.0]), np.array([0.0, -30.0, 20.0])
            _close(scene.line_points, project(line_vector(trends, plunges).vector, **o).point)
            axes = line_vector([305.0, 0.0], [45.0, 90.0]).vector
            _close(scene.cone_curves, small_circle(axes, [10.0, 30.0], **o).curve)
            radius = azimuth_line([45.0], hemisphere=hemisphere)
            _close(scene.line_traces[0], np.stack([radius.start[0], radius.end[0]]))
            # the bolt points up: its trace goes through the point it is drawn at, its lower form 020/30
            diameter = azimuth_line([20.0], hemisphere=hemisphere, diameter=True)
            _close(scene.line_traces[1], np.stack([diameter.start[0], diameter.end[0]]))
            assert np.isnan(scene.line_traces[2]).all()


def test_the_pole_of_45_125_in_equal_angle():
    """Notes of Amadei, eq. 12 (after Priest 1985): the pole of δ/α at R · tan(δ/2) towards α + 180°."""

    scene = _scene()
    r = math.tan(math.radians(22.5))
    _close(scene.poles[0], [r * math.sin(math.radians(305.0)), r * math.cos(math.radians(305.0))])


def test_the_dip_mark_points_to_the_centre():
    for hemisphere, sign in (("lower", -1.0), ("upper", 1.0)):
        scene = _scene(hemisphere=hemisphere)
        for k, dd in enumerate((125.0, 225.0, 185.0)):
            a = math.radians(dd)
            _close(scene.ticks[k], [sign * math.sin(a), sign * math.cos(a)])
            anchor = scene.anchors[k]
            # pointing to the centre: the opposite direction of the anchor
            assert np.dot(scene.ticks[k], anchor) < 0.0


def test_a_horizontal_and_a_vertical_plane():
    from ogr_coreblock.ui.stereonet import StereoPlane

    data = _data(planes=(StereoPlane("h", "H", 0.0, 30.0, "red"), StereoPlane("v", "V", 90.0, 30.0, "red")),
                 intersections=())
    scene = _scene(data)
    border = scene.plane_curves[0]
    radius = np.hypot(border[:, 0], border[:, 1])
    assert np.allclose(radius[~np.isnan(radius)], 1.0)  # the primitive
    _close(scene.poles[0], [0.0, 0.0])
    _close(scene.anchors[1], [0.0, 0.0])  # the dip line of a vertical plane is vertical
    v = scene.plane_curves[1]
    v = v[~np.isnan(v[:, 0])]
    assert np.allclose(v[:, 0] * math.cos(math.radians(120.0)) - v[:, 1] * math.sin(math.radians(120.0)), 0.0,
                       atol=1e-12)  # a diameter along the strike


def test_the_poles_of_a_set_are_filled_with_its_colour_and_failures_are_marked():
    scene = _scene()
    assert scene.pole_fills == ["#9467bd", "#1f77b4", "#d62728"]  # family, or the plane's own
    assert list(scene.plane_failed) == [False, True, False]
    assert list(scene.intersection_failed) == [True, False]


def test_a_cloud_leaves_out_its_bad_samples():
    scene = _scene()
    points = scene.cloud_points[0]
    _close(points, project(plane_normal([10.0, 50.0], [0.0, 90.0]).vector).point)


def test_the_parallel_planes_have_no_intersection():
    from ogr_coreblock.ui.stereonet import StereoIntersection, StereoPlane

    planes = (StereoPlane("a", "A", 40.0, 10.0, "red"), StereoPlane("b", "B", 40.0, 10.0, "blue"))
    scene = _scene(_data(planes=planes, lines=(), intersections=(StereoIntersection("ab", ("a", "b")),)))
    assert np.isnan(scene.intersection_points).all()


def test_the_grids_are_the_nets_of_spec_003():
    for grid, axis in (("polar", (0.0, 90.0)), ("equatorial", (0.0, 0.0)), ("custom", (45.0, 30.0))):
        scene = _scene(grid=grid, grid_trend=45.0, grid_plunge=30.0, method="equal_area")
        expected = net(line_vector(*axis).vector, 10.0, method="equal_area")
        _close(scene.grid, np.concatenate([expected.meridians[0], expected.parallels[0]]))
    assert _scene().grid is None


def test_each_option_of_the_scene_moves_it():
    """Rule 7: each option that changes the geometry changes it."""

    base = _scene()
    assert not np.allclose(_scene(method="equal_area").poles, base.poles)
    assert not np.allclose(_scene(hemisphere="upper").poles, base.poles)
    assert _scene(grid="polar").grid is not None
    assert not np.allclose(_scene(grid="custom", grid_plunge=40.0).grid, _scene(grid="custom").grid, equal_nan=True)
    assert not np.allclose(_scene(grid="custom", grid_trend=40.0).grid, _scene(grid="custom").grid, equal_nan=True)


def test_an_unchanged_part_is_kept_when_a_plane_moves():
    from ogr_coreblock.ui.stereonet import StereonetOptions
    from ogr_coreblock.ui.stereonet.scene import build_scene

    data = _data()
    options = StereonetOptions(grid="polar")
    first = build_scene(data, options)
    moved = data.with_plane("j3", 50.0, 10.0)
    second = build_scene(moved, options, previous=first)
    assert second.cloud_points is first.cloud_points and second.grid is first.grid
    assert second.cone_curves is first.cone_curves
    assert not np.allclose(second.poles[2], first.poles[2])
    assert not np.allclose(second.intersection_points[1], first.intersection_points[1])
    third = build_scene(moved, StereonetOptions(grid="polar", method="equal_area"), previous=second)
    assert third.grid is not second.grid  # another projection: nothing kept


def test_the_labels_say_the_name_and_the_orientation():
    from ogr_coreblock.ui.stereonet import StereoLine, StereoPlane
    from ogr_coreblock.ui.stereonet.scene import line_label, plane_label

    assert plane_label(StereoPlane("j", "J1", 45.0, 125.0, "red")) == "J1 45/125"
    assert plane_label(StereoPlane("j", "J1", 45.26, 359.97, "red")) == "J1 45.3/0"
    assert plane_label(StereoPlane("j", "", 5.0, 365.0, "red")) == "5/5"
    assert line_label(StereoLine("t", "Tunnel", 45.0, 0.0, "black")) == "Tunnel 45/0"
    assert line_label(StereoLine("t", "", 45.0, 0.0, "black")) == ""


# ------------------------------------------------------------ T4: edits and the status text


def test_dragging_a_pole_gives_the_plane_of_the_pole_under_the_cursor():
    from ogr_coreblock.ui.stereonet.scene import plane_from_pole_point, snap

    for method in ("equal_angle", "equal_area"):
        for hemisphere in ("lower", "upper"):
            point = np.array([0.31, -0.42])
            line = unproject(point, method=method, hemisphere=hemisphere)
            expected = plane_from_pole(line.trend, line.plunge)
            dip, dd = plane_from_pole_point(point, method, hemisphere)
            assert abs(dip - expected.dip[0]) < 1e-9 and abs(dd - expected.dip_direction[0]) < 1e-9
            # and its pole is back under the cursor
            back = project(plane_normal(dip, dd).vector, method=method, hemisphere=hemisphere).point[0]
            _close(back, point, 1e-9)
    assert snap(44.6, 125.4, free=False) == (45.0, 125.0)
    assert snap(44.6, 125.4, free=True) == (44.6, 125.4)
    assert snap(30.0, 359.6, free=False) == (30.0, 0.0)  # 360 is written 0
    assert snap(89.7, 10.2, free=False) == (90.0, 10.0)


def test_a_pole_dragged_past_the_border_goes_to_the_other_side():
    from ogr_coreblock.ui.stereonet.scene import plane_from_pole_point

    # the pole of a plane dipping 80° towards 000 is near the border at 180; past it, the plane dips
    # more than 90° would: it is the plane dipping towards 180 instead (spec 003, RF-7)
    inside = plane_from_pole_point(np.array([0.0, -0.95]), "equal_angle", "lower")
    outside = plane_from_pole_point(np.array([0.0, -1.05]), "equal_angle", "lower")
    assert abs(inside[1] - 0.0) < 1e-9 and 85.0 < inside[0] < 90.0
    assert abs(outside[1] - 180.0) < 1e-9 and 85.0 < outside[0] < 90.0
    assert plane_from_pole_point(np.array([0.0, -1.5]), "equal_area", "lower") is None  # beyond √2


def test_dragging_a_great_circle_turns_the_plane_the_least_to_the_cursor():
    from ogr_coreblock.ui.stereonet.scene import plane_through_point

    rng = np.random.default_rng(14)
    for _ in range(50):
        dip, dd = rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0)
        n0 = plane_normal(dip, dd).vector[0]
        point = rng.uniform(-0.9, 0.9, 2)
        for method in ("equal_angle", "equal_area"):
            new = plane_through_point(n0, point, method, "lower")
            line = unproject(point, method=method).vector[0]
            n = plane_normal(*new).vector[0]
            assert abs(np.dot(n, line)) < 1e-9  # the plane holds the line under the cursor
            # the least turn: n is n0 without its component along the line
            expected = n0 - np.dot(n0, line) * line
            expected /= np.linalg.norm(expected)
            assert abs(abs(np.dot(n, expected)) - 1.0) < 1e-9
    pole = project(plane_normal(40.0, 10.0).vector).point[0]
    assert plane_through_point(plane_normal(40.0, 10.0).vector[0], pole, "equal_angle", "lower") is None


def test_the_status_text_reads_the_cursor_as_a_plane_and_as_a_line():
    from ogr_coreblock.ui.stereonet.scene import status_text

    point = project(line_vector(305.0, 45.0).vector).point[0]
    text = status_text(point, "equal_angle", "lower")
    assert text == "Plane (dip/dip direction): 45.0/125.0  ·  Line (trend/plunge): 305.0/45.0", text
    assert status_text(point, "equal_angle", "lower", "J1").startswith("J1  ·  Plane")
    assert status_text(np.array([0.0, 1.2]), "equal_angle", "lower") == ""  # outside the net


# ------------------------------------------------------------ T5: labels


def _overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def test_thirty_close_labels_never_overlap():
    from ogr_coreblock.ui.stereonet.scene import place_labels

    rng = np.random.default_rng(3)
    anchors = np.column_stack([300.0 + rng.normal(0, 8, 30), 300.0 + rng.normal(0, 8, 30)])
    centre = (300.0, 300.0)
    sizes = [(60.0, 14.0)] * 30
    short = [(18.0, 14.0)] * 30
    obstacles = [(290.0, 10.0, 20.0, 14.0)]
    placed = place_labels(anchors, sizes, short, centre, (0.0, 0.0, 600.0, 600.0), obstacles)
    rects = [p[1] for p in placed if p is not None]
    assert len(rects) >= 5, len(rects)
    for i, a in enumerate(rects):
        assert not _overlap(a, obstacles[0])
        assert 0.0 <= a[0] and a[0] + a[2] <= 600.0 and 0.0 <= a[1] and a[1] + a[3] <= 600.0
        for b in rects[i + 1:]:
            assert not _overlap(a, b), (a, b)
    kinds = {p[0] for p in placed if p is not None}
    assert kinds <= {"full", "short"}


def test_in_a_small_net_labels_are_shortened_or_hidden():
    from ogr_coreblock.ui.stereonet.scene import place_labels

    anchors = np.array([[100.0, 100.0], [104.0, 100.0], [100.0, 104.0]])
    placed = place_labels(anchors, [(250.0, 14.0)] * 3, [(20.0, 14.0)] * 3, (100.0, 100.0), (0.0, 0.0, 200.0, 200.0), [])
    assert [p[0] for p in placed if p is not None] == ["short", "short", "short"] or None in placed
    assert all(p is None or p[0] == "short" for p in placed)  # a 250 px label never fits in 200 px
    placed = place_labels(anchors, [(500.0, 14.0)] * 3, [(500.0, 14.0)] * 3, (100.0, 100.0), (0.0, 0.0, 200.0, 200.0), [])
    assert placed == [None, None, None]
