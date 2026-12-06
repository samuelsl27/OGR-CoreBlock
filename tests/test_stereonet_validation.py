# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, «Validación numérica»: the stereonet against EXTERNAL references (AGENTS.md, rule 1).

The sources are in ``../Referencias/Bibliografia/`` (not published): the lecture notes of Amadei,
«Hemispherical projection methods», which reproduce the equations of Priest (1985); Brady and Brown
(2004), «Rock Mechanics for Underground Mining», §9.2.2; the thesis of the stereonet reference
program (figure 3.4 «after Priest 1985», eq. 3.2 and its code) and its help.

This is a validation file: it is never changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import (
    great_circle_arc,
    line_vector,
    net,
    plane_normal,
    project,
    small_circle,
    small_circle_arc,
    unproject,
)

R2 = np.sqrt(2.0)


def _line(trend, plunge):
    return line_vector(trend, plunge).vector


def _towards(azimuth: float) -> np.ndarray:
    return np.array([np.sin(np.radians(azimuth)), np.cos(np.radians(azimuth))])


# ------------------------------------------------------------ RF-1, RF-2, RF-3, RF-4


def test_projection_of_a_line_in_amadei_equations_1_2_and_8():
    """Amadei, eq. 1-2 (equal angle): x = R tan(π/4 − ψ/2) sin β, y = R tan(π/4 − ψ/2) cos β; eq. 8
    (equal area): Oa = R √2 cos(π/4 + ψ/2). The thesis of the stereonet reference program gives the
    same (eq. 3.2, r = R √2 cos(45 + plunge/2), and its routine RADIALTOWORLD). With plunge 45°:
    0.414214 and 0.541196 (spec 003). R = 1."""

    for trend, plunge in ((30.0, 40.0), (200.0, 65.0), (315.0, 45.0), (90.0, 0.0), (0.0, 90.0)):
        psi = np.radians(plunge)
        angle = np.tan(np.pi / 4 - psi / 2) * _towards(trend)
        area = R2 * np.cos(np.pi / 4 + psi / 2) * _towards(trend)
        v = _line(trend, plunge)
        assert np.allclose(project(v).point[0], angle, rtol=0, atol=1e-12), (trend, plunge)
        assert np.allclose(project(v, method="equal_area").point[0], area, rtol=0, atol=1e-12), (trend, plunge)
    assert abs(np.hypot(*project(_line(0.0, 45.0)).point[0]) - 0.414214) <= 5e-7
    assert abs(np.hypot(*project(_line(0.0, 45.0), method="equal_area").point[0]) - 0.541196) <= 5e-7


def test_upper_hemisphere_in_amadei_equation_4_and_the_stereonet_help():
    """Amadei, eq. 4 and figure 2d: in the upper hemisphere the line OA' (pointing up) falls inside
    the circle at R tan(π/4 − ψ/2) towards β + 180°. The help of the stereonet reference program:
    «an Upper hemisphere plot is therefore equivalent to a Lower hemisphere plot rotated by 180
    degrees» (seen from above)."""

    for trend, plunge in ((30.0, 40.0), (250.0, 10.0)):
        psi = np.radians(plunge)
        expected = np.tan(np.pi / 4 - psi / 2) * _towards(trend + 180.0)
        assert np.allclose(project(_line(trend, plunge), hemisphere="upper").point[0], expected, atol=1e-12)


def test_pole_of_a_plane_in_amadei_equation_12():
    """Amadei, eq. 12: the normal of a plane of dip ψ and dip direction β projects (lower hemisphere,
    equal angle) at On = R tan(ψ/2), at x = −On sin β, y = −On cos β."""

    for dip, dip_direction in ((40.0, 320.0), (45.0, 210.0), (70.0, 15.0)):
        expected = -np.tan(np.radians(dip / 2)) * _towards(dip_direction)
        pole = project(plane_normal(dip, dip_direction).vector).point[0]  # a normal has no sense here
        assert np.allclose(pole, expected, rtol=0, atol=1e-12), (dip, dip_direction)


# ------------------------------------------------------------ RF-7: beyond the disc


def test_the_opposite_line_outside_the_circle_in_amadei_and_brady_and_brown():
    """Amadei, eq. 1 and 3: the lower-hemisphere projection of OA' (the opposite of OA) falls
    outside the reference circle, on the opposite side, with Oa · Oa' = R². Brady and Brown (2004),
    eq. 9.1-9.2: OA₀ = R tan(α/2) inside and OB₀ = R cot(α/2) outside. So the inverse of a point
    outside is the opposite of the line at −P/|P|²."""

    for trend, plunge in ((30.0, 40.0), (200.0, 5.0), (111.0, 80.0)):
        inside = project(_line(trend, plunge)).point[0]
        outside = -inside / np.dot(inside, inside)
        result = unproject(outside)
        assert result.outside[0] and np.allclose(result.vector[0], -_line(trend, plunge)[0], atol=1e-12)
        assert np.isclose(np.hypot(*inside) * np.hypot(*outside), 1.0, rtol=0, atol=1e-12)


# ------------------------------------------------------------ RF-9: exact circles


def test_great_circle_in_amadei_equations_9_to_11_and_the_thesis_figure_3_4():
    """Amadei, eq. 9-10 (lower hemisphere): R' = R / cos ψ and the centre at OO' = R tan ψ towards
    β + 180° (x = −OO' sin β, y = −OO' cos β); eq. 11 (upper): the centre towards β. The thesis of
    the stereonet reference program, figure 3.4 (after Priest 1985): R_g = R / sin β_n."""

    for dip, dip_direction in ((20.0, 320.0), (45.0, 210.0), (65.0, 185.0)):
        n = plane_normal(dip, dip_direction).vector
        for hemisphere, sign in (("lower", -1.0), ("upper", 1.0)):
            arc = great_circle_arc(n, hemisphere=hemisphere)
            centre = sign * np.tan(np.radians(dip)) * _towards(dip_direction)
            assert np.allclose(arc.centre[0], centre, rtol=0, atol=1e-12), (dip, dip_direction, hemisphere)
            assert np.isclose(arc.radius[0], 1.0 / np.cos(np.radians(dip)), rtol=0, atol=1e-12)


def test_cone_in_amadei_equations_5_and_6():
    """Amadei, eq. 5-6: a cone of axis (β, ψ) and semi-angle φ projects (equal angle, lower) as a
    circle of radius r = R/2 [tan(π/4 − (ψ−φ)/2) − tan(π/4 − (ψ+φ)/2)] and centre at
    Oc = R/2 [tan(π/4 − (ψ−φ)/2) + tan(π/4 − (ψ+φ)/2)] towards β."""

    for trend, plunge, phi in ((40.0, 50.0, 20.0), (300.0, 70.0, 10.0), (180.0, 35.0, 30.0)):
        a = np.radians((plunge - phi) / 2)
        b = np.radians((plunge + phi) / 2)
        radius = 0.5 * (np.tan(np.pi / 4 - a) - np.tan(np.pi / 4 - b))
        oc = 0.5 * (np.tan(np.pi / 4 - a) + np.tan(np.pi / 4 - b))
        arc = small_circle_arc(_line(trend, plunge), phi)
        assert np.isclose(arc.radius[0], radius, rtol=0, atol=1e-12)
        assert np.allclose(arc.centre[0], oc * _towards(trend), rtol=0, atol=1e-12)


def test_small_circles_of_the_equatorial_and_polar_nets_in_amadei():
    """Amadei, §4: the small circles of the equatorial net (cones of horizontal N-S axis and
    half-apex angle φ) have radius R tan φ and centre at R / cos φ from O; §3: those of the polar
    net (cones about the vertical) have radius R tan(φ/2)."""

    for phi in (10.0, 30.0, 60.0):
        north = small_circle_arc(_line(0.0, 0.0), phi)
        assert np.isclose(north.radius[0], np.tan(np.radians(phi)), rtol=0, atol=1e-12)
        assert np.allclose(north.centre[0], [0.0, 1.0 / np.cos(np.radians(phi))], rtol=0, atol=1e-12)
        polar = small_circle_arc(_line(0.0, 90.0), phi)
        assert np.isclose(polar.radius[0], np.tan(np.radians(phi / 2)), rtol=0, atol=1e-12)
        assert np.allclose(polar.centre[0], [0.0, 0.0], rtol=0, atol=1e-12)


# ------------------------------------------------------------ RF-10: equal area keeps the area


def _area(polygon: np.ndarray) -> float:
    x, y = polygon[:, 0], polygon[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))


def test_area_of_a_cone_in_equal_area_in_amadei_2_3():
    """Amadei, §2.3: «for any given value of φ, the area enclosed in the projection of the small
    circle is constant for all values of ψ». On a net of radius 1 the lower hemisphere (area 2π on
    the unit sphere) becomes the disc (area π), so a cone of semi-angle θ encloses π (1 − cos θ)."""

    theta = 12.0
    expected = np.pi * (1.0 - np.cos(np.radians(theta)))
    for plunge in (90.0, 60.0, 30.0, 15.0):
        curve = small_circle(_line(123.0, plunge), theta, method="equal_area", step=0.05).curve[0]
        polygon = curve[~np.isnan(curve).any(axis=1)]
        assert abs(_area(polygon) / expected - 1.0) <= 1e-6, plunge


# ------------------------------------------------------------ RF-12, RF-13: nets


def test_custom_net_of_axis_000_45_in_the_stereonet_help():
    """Help of the stereonet reference program, stereonet overlay: «Custom Stereonet Overlay (Trend /
    Plunge of Axis = 000 / 45)»: its meridians meet at a point due North about 0.4 R from the
    centre (equal angle: tan 22.5° = 0.414). Read from its figure: ±0.05."""

    grid = net(_line(0.0, 45.0), step=0.01)
    target = np.array([0.0, np.tan(np.radians(22.5))])
    assert abs(target[1] - 0.4) <= 0.05
    for meridian in grid.meridians[0]:
        points = meridian[~np.isnan(meridian).any(axis=1)]
        assert np.hypot(*(points - target).T).min() <= 1e-3  # sampled every 0.01°: it passes there
