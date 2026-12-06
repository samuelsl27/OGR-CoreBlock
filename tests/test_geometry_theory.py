# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004: block theory — pyramids, half-space codes, finiteness and removability (RF-11 to
RF-13, RF-17).

The external reference cases are in ``test_geometry_validation.py``.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.geometry import pyramid
from ogr_coreblock.orientation import Code

AXES = np.eye(3)


def _inside(normals, direction, slack=1e-12) -> bool:
    return bool(np.all(np.asarray(normals) @ direction <= slack)) and abs(np.linalg.norm(direction) - 1) < 1e-12


# ------------------------------------------------------------ T2: pyramids (RF-12, RF-17)


def test_an_octant_is_not_empty_and_its_direction_is_inside():
    result = pyramid(AXES)
    assert result.valid[0] and not result.empty[0]
    assert _inside(AXES, result.direction[0])


def test_the_six_faces_of_a_cube_leave_only_the_origin():
    result = pyramid(np.vstack([AXES, -AXES]))
    assert result.valid[0] and result.empty[0] and np.isnan(result.direction[0]).all()


def test_cones_that_contain_lines_or_planes_are_not_empty():
    one = pyramid([[0.0, 0.0, 1.0]])  # a half-space
    assert not one.empty[0] and _inside([[0, 0, 1]], one.direction[0])
    two = pyramid([[1.0, 0.0, 0.0], [-1.0, 0.0, 0.0]])  # a plane
    assert not two.empty[0] and _inside([[1, 0, 0], [-1, 0, 0]], two.direction[0])
    coplanar = np.array([[1.0, 0.0, 0.0], [-0.5, 0.8, 0.0], [-0.5, -0.8, 0.0]])  # a line, the z axis
    result = pyramid(coplanar)
    assert not result.empty[0] and _inside(coplanar, result.direction[0])
    assert abs(abs(result.direction[0, 2]) - 1.0) < 1e-12


def test_a_thin_cone_and_the_tolerance():
    # four planes through the z axis tilted 1e-5° in turns one way and the other: they leave only
    # the origin, by 1e-5°; empty with no tolerance, not empty with the default 1e-4° (rule 7: the
    # tolerance moves the answer)
    tilt = np.radians(1e-5)
    normals = np.array([[np.cos(tilt) * np.cos(a), np.cos(tilt) * np.sin(a), sign * np.sin(tilt)]
                        for a, sign in zip(np.radians([0.0, 90.0, 180.0, 270.0]), [1, -1, 1, -1])])
    assert pyramid(normals, tol=0.0).empty[0]
    assert not pyramid(normals).empty[0]


def test_a_batch_of_pyramids_and_bad_normals():
    normals = np.stack([AXES, np.vstack([AXES[:2], -AXES[2:]]), AXES, AXES])
    normals[2, 1] = np.nan
    normals[3, 0] = 0.0
    result = pyramid(normals)
    assert result.valid.tolist() == [True, True, False, False]
    assert result.code.tolist() == [Code.OK, Code.OK, Code.VECTOR_NOT_FINITE, Code.VECTOR_ZERO]
    assert np.isnan(result.direction[2:]).all() and not result.empty[2:].any()


# ------------------------------------------------------------ T3: half-space codes (RF-11)


def test_codes_and_digits_go_both_ways():
    from ogr_coreblock.geometry import code_digits, code_number

    digits = code_digits(np.arange(8), n_joints=3)
    assert digits.valid.all()
    assert digits.digits.tolist() == [[0, 0, 0], [0, 0, 1], [0, 1, 0], [0, 1, 1],
                                      [1, 0, 0], [1, 0, 1], [1, 1, 0], [1, 1, 1]]
    assert code_digits(3, n_joints=3).digits.tolist() == [[0, 1, 1]]  # ULL = 011 = 3
    for n in range(1, 7):
        every = np.arange(2 ** n)
        back = code_number(code_digits(every, n_joints=n).digits)
        assert back.valid.all() and back.number.tolist() == every.tolist(), n


def test_a_code_out_of_range_is_flagged():
    from ogr_coreblock.geometry import code_digits, code_number

    result = code_digits([8, -1, 2.5, np.nan, 7], n_joints=3)
    assert result.valid.tolist() == [False, False, False, False, True]
    assert (result.code[:4] == Code.BLOCK_CODE_OUT_OF_RANGE).all()
    assert (result.digits[:4] == -1).all()
    number = code_number([[0, 2, 1], [1, 1, 1]])
    assert number.valid.tolist() == [False, True] and number.number.tolist() == [-1, 7]
    assert number.code[0] == Code.BLOCK_CODE_OUT_OF_RANGE
    try:
        code_digits(1, n_joints=0)
    except ValueError:
        pass
    else:
        raise AssertionError("n_joints = 0 must be a programming error")


def test_the_half_spaces_of_a_code():
    from ogr_coreblock.geometry import code_half_spaces
    from ogr_coreblock.orientation import plane_normal

    up = plane_normal([30.0, 60.0], [10.0, 200.0]).vector  # canonical normals, pointing up
    ds = np.array([2.0, -1.0])
    lower_upper = code_half_spaces(up, ds, 0b10)  # joint 1 lower, joint 2 upper
    assert lower_upper.valid[0]
    assert np.allclose(lower_upper.normals[0], [up[0], -up[1]], atol=1e-15)
    assert np.allclose(lower_upper.ds[0], [2.0, 1.0])
    # a normal given pointing down, or longer, describes the same plane and the same code
    same = code_half_spaces([-3.0 * up[0], up[1]], [-6.0, -1.0], 0b10)
    assert np.allclose(same.normals, lower_upper.normals) and np.allclose(same.ds, lower_upper.ds)


def test_a_vertical_joint_has_its_upper_side_towards_its_dip_direction():
    from ogr_coreblock.geometry import code_half_spaces
    from ogr_coreblock.orientation import plane_normal

    east = plane_normal(90.0, 90.0).vector  # vertical, dipping East: the normal points East
    upper = code_half_spaces(east, [0.0], 0b0)  # the block on the upper side: x >= 0
    assert np.allclose(upper.normals[0, 0], [-1.0, 0.0, 0.0], atol=1e-15)
    assert code_half_spaces(east, [0.0], 0b1).normals[0, 0] @ [1.0, 0.0, 0.0] > 0.99


def test_bad_joints_in_a_code():
    from ogr_coreblock.geometry import code_half_spaces

    result = code_half_spaces([[[0, 0, 1.0]], [[0, 0, 0.0]], [[0, 0, 1.0]], [[0, 0, 1.0]]],
                              [[1.0], [1.0], [np.nan], [1.0]], [0, 0, 0, 2])
    assert result.code.tolist() == [Code.OK, Code.VECTOR_ZERO, Code.DISTANCE_NOT_FINITE,
                                    Code.BLOCK_CODE_OUT_OF_RANGE]


# ------------------------------------------------------------ T4: finiteness and removability (RF-13)

ROOF = [[0.0, 0.0, -1.0]]  # the rock above a horizontal roof: EP = {v : v_z >= 0}


def test_three_joints_in_general_position_give_eight_joint_pyramids():
    from ogr_coreblock.geometry import removability
    from ogr_coreblock.orientation import plane_normal

    up = plane_normal([40.0, 55.0, 70.0], [20.0, 140.0, 260.0]).vector
    result = removability(np.broadcast_to(up, (8, 3, 3)), np.arange(8), ROOF)
    assert result.valid.all()
    assert (result.reason != Code.EMPTY_JOINT_PYRAMID).all()  # no tapered block with 3 joints


def test_four_joints_give_a_tapered_block():
    from ogr_coreblock.geometry import removability

    s = np.sqrt(0.5)
    up = np.array([[s, 0, s], [-s, 0, s], [0, s, s], [0, -s, s]])
    result = removability(up, 0b1100, ROOF)  # outward: (s, 0, s), (−s, 0, s), (0, −s, −s), (0, s, −s)
    assert result.valid[0] and result.finite[0] and not result.removable[0]
    assert result.reason[0] == Code.EMPTY_JOINT_PYRAMID and np.isnan(result.direction[0]).all()


def test_a_joint_pyramid_that_meets_the_excavation_pyramid_is_infinite():
    from ogr_coreblock.geometry import removability

    s = np.sqrt(0.5)
    up = np.array([[s, 0, s], [-s, 0, s], [0, s, s]])
    result = removability(up, 0b000, ROOF)  # the block above the three joints contains the vertical
    assert not result.finite[0] and not result.removable[0]
    assert result.reason[0] == Code.INFINITE_BLOCK
    outward = -up
    assert np.all(outward @ result.direction[0] <= 1e-9) and result.direction[0, 2] >= -1e-12
    from ogr_coreblock.orientation import plane_normal

    triad = plane_normal([45.0, 45.0, 45.0], [0.0, 120.0, 240.0]).vector
    removable = removability(triad, 0b111, ROOF)  # below three joints that close: it falls out
    assert removable.finite[0] and removable.removable[0] and removable.reason[0] == 0


def test_bad_data_in_removability():
    from ogr_coreblock.geometry import removability

    up = np.broadcast_to(np.eye(3), (3, 3, 3)).copy()
    ep = np.broadcast_to(np.array(ROOF), (3, 1, 3)).copy()
    ep[2, 0, 0] = np.nan
    result = removability(up, [0, 9, 0], ep)
    assert result.code.tolist() == [Code.OK, Code.BLOCK_CODE_OUT_OF_RANGE, Code.VECTOR_NOT_FINITE]
    assert not result.finite[1:].any() and (result.reason[1:] == 0).all()


def test_the_tolerance_moves_the_answer_of_removability():
    # a joint pyramid whose three edges lie 1e-5° below the horizontal, all round: it meets the roof
    # EP only at the origin, by 1e-5°; within the default 1e-4° it touches it (rule 7)
    from ogr_coreblock.geometry import removability

    s = np.tan(np.radians(1e-5))
    edges = np.array([[1.0, 0.0, -s], [-0.5, 0.8, -s], [-0.5, -0.8, -s]])
    faces = []
    for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        normal = np.cross(edges[i], edges[j])
        faces.append(normal if normal @ edges[k] < 0 else -normal)  # outward: away from the third edge
    faces = np.array(faces)
    assert (faces[:, 2] > 0).all()  # upward normals: the block is on their lower sides, code 111
    assert removability(faces, 0b111, ROOF, tol=1e-6).finite[0]
    assert not removability(faces, 0b111, ROOF).finite[0]
