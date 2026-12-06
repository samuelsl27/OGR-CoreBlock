# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002, «Validación numérica»: every calculation against an EXTERNAL reference (AGENTS.md,
rule 1). Each test names its source; the material is in ``../Referencias/`` and in the
``Referencias/`` of the two programs (not published).

This is a validation file: it is never changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import (
    angle_between_lines,
    angle_between_planes,
    angle_line_plane,
    apparent_dip,
    dip_direction_from_strike,
    intersection_line,
    line_from_vector,
    line_vector,
    local_axes,
    plane_from_pole,
    plane_normal,
    pole_from_plane,
    project_on_plane,
    strike_from_dip_direction,
    vectors_to_local,
)


def _printed_tolerance(printed: str) -> float:
    """Half a unit of the last printed digit of a number, plus the rounding of the reference."""

    decimals = len(printed.split(".")[1]) if "." in printed else 0
    return 0.5 * 10.0 ** -decimals + 1e-12


# ------------------------------------------------------------ RF-4: normals


def test_normals_of_the_vector_example_of_wyllie_and_mah_2004():
    """Wyllie and Mah (2004), Rock Slope Engineering, 4th ed., appendix III, example: the unit
    normals a, b, d, f and f5 of planes 1 to 5 (the equations of Hoek and Bray 1981, appendix 2).
    Printed to 5 decimals: ±5e-6."""

    dip = [45.0, 70.0, 12.0, 65.0, 70.0]
    dip_direction = [105.0, 235.0, 195.0, 185.0, 165.0]
    printed = [
        (0.68301, -0.18301, 0.70711),
        (-0.76975, -0.53899, 0.34202),
        (-0.05381, -0.20083, 0.97815),
        (-0.07899, -0.90286, 0.42262),
        (0.24321, -0.90767, 0.34202),
    ]
    result = plane_normal(dip, dip_direction)
    assert result.valid.all()
    assert np.allclose(result.vector, printed, rtol=0, atol=5e-6 + 1e-12), result.vector


def test_normals_of_the_verification_manual_of_the_stereonet_program():
    """Verification manual of the stereonet reference program, problem 1 (mean of 10 planes),
    §1.3: the unit vectors x, y, z of each plane, printed with 6 significant digits. Each component
    within half a unit of its last printed digit."""

    rows = [
        (68, 118, "0.818655", "-0.43529", "0.374607"),
        (63, 109, "0.842463", "-0.29008", "0.45399"),
        (53, 119, "0.698502", "-0.38719", "0.601815"),
        (76, 106, "0.932708", "-0.26745", "0.241922"),
        (70, 118, "0.829699", "-0.44116", "0.34202"),
        (61, 101, "0.85855", "-0.16689", "0.48481"),
        (72, 102, "0.930274", "-0.19774", "0.309017"),
        (52, 112, "0.730631", "-0.29519", "0.615661"),
        (74, 117, "0.85649", "-0.4364", "0.275637"),
        (67, 113, "0.847329", "-0.35967", "0.390731"),
    ]
    result = plane_normal([r[0] for r in rows], [r[1] for r in rows])
    for vector, row in zip(result.vector, rows):
        for value, printed in zip(vector, row[2:]):
            assert abs(value - float(printed)) <= _printed_tolerance(printed), (row, vector)


# ------------------------------------------------------------ RF-4, RF-9: pole and strike


def test_the_four_notations_of_one_plane_in_the_thesis_of_the_stereonet_program():
    """Thesis of the stereonet reference program, table 2.1: the plane 55/300 is strike
    210/55 by the right-hand rule, strike 030/55 by the left-hand rule and pole 120/35."""

    assert np.allclose(strike_from_dip_direction(300.0, "right").azimuth, 210.0, rtol=0, atol=1e-12)
    assert np.allclose(strike_from_dip_direction(300.0, "left").azimuth, 30.0, rtol=0, atol=1e-12)
    assert np.allclose(dip_direction_from_strike(210.0, "right").azimuth, 300.0, rtol=0, atol=1e-12)
    assert np.allclose(dip_direction_from_strike(30.0, "left").azimuth, 300.0, rtol=0, atol=1e-12)
    pole = pole_from_plane(55.0, 300.0)
    assert np.allclose([pole.trend[0], pole.plunge[0]], [120.0, 35.0], rtol=0, atol=1e-12)
    plane = plane_from_pole(120.0, 35.0)
    assert np.allclose([plane.dip[0], plane.dip_direction[0]], [55.0, 300.0], rtol=0, atol=1e-12)


def test_strike_and_dip_direction_in_wyllie_and_mah_2004_figure_2_4():
    """Wyllie and Mah (2004), figure 2.4: a plane of dip direction 135° has strike N45°E (045°)
    by the right-hand rule."""

    assert np.allclose(strike_from_dip_direction(135.0, "right").azimuth, 45.0, rtol=0, atol=1e-12)


# ------------------------------------------------------------ RF-17: sliding on one plane


def test_sliding_direction_on_one_joint_in_tutorial_01_of_the_tunnel_program():
    """Tutorial 01 of the tunnel reference program (analysis of its interface, results, wedge 9,
    «sliding on joint 1»): J1 60/030 slides along trend/plunge 30/60. The direction is the weight
    projected on the joint. The table rounds to the degree: ±0.5°."""

    tangential = project_on_plane([0.0, 0.0, -1.0], plane_normal(60.0, 30.0).vector).tangential
    line = line_from_vector(tangential)
    assert abs(line.trend[0] - 30.0) <= 0.5 and abs(line.plunge[0] - 60.0) <= 0.5, line


def test_sliding_direction_on_one_joint_in_the_theory_manual_of_the_tunnel_program():
    """Theory manual of the tunnel reference program, §7.3: on joint 1 (45/000) the sliding
    direction is s1 = (0, −0.7071, −0.7071) in x East, y up, z South, that is 000/45 (spec 002:
    ±0.005°)."""

    tangential = project_on_plane([0.0, 0.0, -1.0], plane_normal(45.0, 0.0).vector).tangential
    line = line_from_vector(tangential)
    assert abs(line.trend[0] - 0.0) <= 0.005 and abs(line.plunge[0] - 45.0) <= 0.005, line


# ------------------------------------------------------------ RF-12: apparent dip


def test_apparent_dip_in_the_symmetric_wedges_of_the_slope_verification_manuals():
    """Verification manuals of the slope reference program (wedge geometry): in the symmetric wedge
    of joints 45/141 and 45/219 the line of intersection plunges 37.8524° towards 180°, and in the
    one of 50/119 and 50/241, 30.0182° towards 180°. By symmetry that plunge is the apparent dip of
    each joint in the direction 180°. Printed to 4 decimals: ±1e-4°."""

    result = apparent_dip([45.0, 45.0, 50.0, 50.0], [141.0, 219.0, 119.0, 241.0], 180.0)
    assert np.allclose(result.angle, [37.8524, 37.8524, 30.0182, 30.0182], rtol=0, atol=1e-4), result.angle


# ------------------------------------------------------------ RF-13: lines of intersection


def _intersection(plane_1, plane_2):
    result = intersection_line(plane_normal(*plane_1).vector, plane_normal(*plane_2).vector)
    assert result.valid.all()
    return result.trend[0], result.plunge[0]


def _close_line(found, expected, tolerance) -> bool:
    trend_difference = (found[0] - expected[0] + 180.0) % 360.0 - 180.0
    return abs(trend_difference) <= tolerance and abs(found[1] - expected[1]) <= tolerance


def test_intersections_in_tutorial_01_of_the_tunnel_program():
    """Tutorial 01 of the tunnel reference program (analysis of its interface, results): joints J1
    60/030, J2 60/150, J3 60/270; wedge 3 slides along the intersection of J1 and J3, 330/41, and
    wedge 10 along that of J2 and J3, 210/41. The table rounds to the degree: ±0.5°."""

    assert _close_line(_intersection((60, 30), (60, 270)), (330.0, 41.0), 0.5)
    assert _close_line(_intersection((60, 150), (60, 270)), (210.0, 41.0), 0.5)


def test_intersections_in_the_theory_manual_of_the_tunnel_program():
    """Theory manual of the tunnel reference program, §7.3: joints 45/000, 45/060 and 45/300 give
    s12 = 030/40.89, s13 = 330/40.89 and s23 = 000/26.57. Printed to 2 decimals: ±0.005°."""

    assert _close_line(_intersection((45, 0), (45, 60)), (30.0, 40.89), 0.005)
    assert _close_line(_intersection((45, 0), (45, 300)), (330.0, 40.89), 0.005)
    assert _close_line(_intersection((45, 60), (45, 300)), (0.0, 26.57), 0.005)


def test_intersections_in_the_slope_verification_manuals():
    """Verification manuals of the slope reference program (wedge geometry): 45/195 and 70/105 →
    175/43.2192; 75/33.5 and 75/248 → 320.75/47.8996; 41/030 and 41/150 → 090/23.4919. Printed to 4
    decimals: ±1e-4°."""

    assert _close_line(_intersection((45, 195), (70, 105)), (175.0, 43.2192), 1e-4)
    assert _close_line(_intersection((75, 33.5), (75, 248)), (320.75, 47.8996), 1e-4)
    assert _close_line(_intersection((41, 30), (41, 150)), (90.0, 23.4919), 1e-4)


def test_intersections_of_the_vector_example_of_wyllie_and_mah_2004():
    """Wyllie and Mah (2004), appendix III, example: the vectors along the lines of intersection
    i (planes 1, 2), g (1, 4), g5 (1, 5), j (3, 4) and j5 (3, 5), printed to 5 significant digits.
    Their directions, up to the sense, within 1e-4 as unit vectors."""

    planes = {1: (45, 105), 2: (70, 235), 3: (12, 195), 4: (65, 185), 5: (70, 165)}
    printed = {
        (2, 1): (-0.31853, 0.77790, 0.50901),     # i = b x a
        (4, 1): (-0.56107, 0.34451, 0.63112),     # g = f x a
        (5, 1): (-0.57923, 0.061627, 0.57544),    # g5 = f5 x a
        (4, 3): (-0.79826, 0.05452, -0.03272),    # j = f x d
        (5, 3): (-0.81915, -0.25630, -0.09769),   # j5 = f5 x d
    }
    for (first, second), vector in printed.items():
        result = intersection_line(plane_normal(*planes[first]).vector, plane_normal(*planes[second]).vector)
        expected = np.array(vector) / np.linalg.norm(vector)
        found = result.vector[0]
        assert min(np.abs(found - expected).max(), np.abs(found + expected).max()) <= 1e-4, (first, second, found)


def test_intersections_drawn_on_the_stereonet_in_wyllie_and_mah_2004():
    """Wyllie and Mah (2004), chapter 2, constructions on the net (graphical: ±1°): figure 2.14,
    planes 50/130 and 30/250 meet in plunge 20.5°, trend 200.5°; example problem 2.1, the mean
    planes 78/305 and 40/081 meet in 27/029 (plunge/trend)."""

    assert _close_line(_intersection((50, 130), (30, 250)), (200.5, 20.5), 1.0)
    assert _close_line(_intersection((78, 305), (40, 81)), (29.0, 27.0), 1.0)


# ------------------------------------------------------------ RF-16: angles


def test_angle_between_normals_in_the_slope_verification_manual():
    """Verification manual of the slope reference program (wedge geometry): the angle
    between the normals of 45/141 and 45/219 is 52.8463°. Printed to 4 decimals: ±1e-4°."""

    result = angle_between_planes(plane_normal(45.0, 141.0).vector, plane_normal(45.0, 219.0).vector)
    assert abs(result.angle[0] - 52.8463) <= 1e-4, result.angle


def test_apex_angle_in_tutorial_01_of_the_tunnel_program():
    """Tutorial 01 of the tunnel reference program (analysis of its interface, results): the apex
    angle of every wedge is 79.11°, the angle between the intersection of two joints and the third
    (I-005, RF-12) for J1 60/030, J2 60/150, J3 60/270. Printed to 2 decimals: ±0.005°."""

    joints = plane_normal([60.0, 60.0, 60.0], [30.0, 150.0, 270.0]).vector
    for first, second, third in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
        line = intersection_line(joints[first], joints[second]).vector
        angle = angle_line_plane(line, joints[third]).angle[0]
        assert abs(angle - 79.11) <= 0.005, (first, second, third, angle)


def test_angles_measured_on_the_stereonet_in_wyllie_and_mah_2004():
    """Wyllie and Mah (2004), chapter 2 (graphical: ±1°): figure 2.15, the angle between the lines
    54/240 and 40/140 (plunge/trend) is 64°; example problem 2.1, the angle between the mean poles
    of the sets 78/305 and 20/163 is 86°."""

    lines = line_vector([240.0, 140.0], [54.0, 40.0]).vector
    assert abs(angle_between_lines(lines[0], lines[1]).angle[0] - 64.0) <= 1.0
    poles = plane_normal([78.0, 20.0], [305.0, 163.0]).vector
    assert abs(angle_between_planes(poles[0], poles[1]).angle[0] - 86.0) <= 1.0


# ------------------------------------------------------------ RF-18: local axes


def test_normals_in_local_axes_in_the_theory_manual_of_the_tunnel_program():
    """Theory manual of the tunnel reference program, §7.2: a tunnel of trend 000 and plunge 0 with
    the axes x East, y up, z South, and the joints 45/000, 45/060, 45/300 with their normals into
    the wedge n1 = (0, 0.7071, −0.7071), n2 = (−0.6124, −0.7071, 0.3536), n3 = (0.6124, −0.7071,
    0.3536). n1 is the upward normal and n2, n3 the downward ones (block code ULL). Printed to 4
    decimals: ±1e-4."""

    axes = local_axes(0.0, 0.0).axes
    normals = vectors_to_local(axes, plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector).vector
    printed = [(0.0, 0.7071, -0.7071), (-0.6124, -0.7071, 0.3536), (0.6124, -0.7071, 0.3536)]
    signs = [1.0, -1.0, -1.0]
    for normal, vector, sign in zip(normals, printed, signs):
        assert np.allclose(sign * normal, vector, rtol=0, atol=1e-4), (normal, vector)
