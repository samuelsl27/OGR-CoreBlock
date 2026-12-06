# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006: the codes, the results and the kinematics of a rigid block (RF-4 to RF-7, RF-16,
RF-20, RF-23).

The normals given to the core are the outward ones of spec 004; the manuals write their formulas
with the inward ones, n̂ᵢ, their opposites.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import plane_normal

UP = np.array([0.0, 0.0, 1.0])


def _down(weight):
    return np.array([0.0, 0.0, -weight])


# ------------------------------------------------------------ T1: codes and results


def test_the_modes_and_the_definitions_have_fixed_values():
    from ogr_coreblock.mechanics import FailureMode, FsDefinition

    assert {m.name: int(m) for m in FailureMode} == {
        "NONE": 0, "STABLE": 1, "FALLS": 2, "LIFTS": 3, "SLIDING_ONE": 4, "SLIDING_TWO": 5}
    assert {d.name: int(d) for d in FsDefinition} == {
        "NONE": 0, "UNSUPPORTED": 1, "SUPPORTED": 2, "FALLING": 3}


def test_the_results_have_the_fields_of_the_plan():
    from ogr_coreblock.mechanics import EquilibriumResult, FilterResult, ModeResult

    assert ModeResult._fields == ("mode", "faces", "direction", "trend", "plunge", "force", "valid", "code")
    assert EquilibriumResult._fields == (
        "mode", "faces", "direction", "trend", "plunge", "force", "normal_force", "normal_stress",
        "shear_resistance", "tensile_resistance", "driving_force", "resisting_force", "fs_unsupported",
        "fs_supported", "fs_falling", "fs", "governing", "required_pressure", "pressure_code", "valid", "code")
    assert FilterResult._fields == ("admitted", "valid", "code")


# ------------------------------------------------------------ T2: the kinematics (private)


def _choose(outward, force):
    """The mode, faces and direction of one block from the private kinematics."""

    from ogr_coreblock.mechanics import _kinematics

    outward = np.asarray(outward, dtype=float)
    inward = -outward / np.linalg.norm(outward, axis=-1, keepdims=True)
    mode, faces, direction = _kinematics.choose(inward[None], np.asarray(force, dtype=float)[None])
    return int(mode[0]), tuple(int(f) for f in faces[0]), direction[0]


def _normal_forces(outward, force, mode, faces):
    from ogr_coreblock.mechanics import _kinematics

    outward = np.asarray(outward, dtype=float)
    inward = -outward / np.linalg.norm(outward, axis=-1, keepdims=True)
    return _kinematics.normal_forces(inward[None], np.asarray(force, dtype=float)[None], np.array([mode]),
                                     np.array([faces]))[0]


def test_a_block_on_one_plane_slides_down_it():
    """Closed form: a block on a plane of 30° slides down its dip with N = W cos 30° and the
    driving force W sin 30° (Hoek and Bray 1981, plane failure)."""

    from ogr_coreblock.mechanics import FailureMode

    up = plane_normal(30.0, 120.0).vector[0]
    mode, faces, s = _choose([-up], _down(100.0))
    assert mode == FailureMode.SLIDING_ONE and faces == (0, -1)
    expected = np.array([np.sin(np.radians(120.0)), np.cos(np.radians(120.0)), 0.0]) * np.cos(np.radians(30.0))
    expected[2] = -np.sin(np.radians(30.0))
    assert np.allclose(s, expected, rtol=0, atol=1e-12)
    assert abs(_down(100.0) @ s - 100.0 * np.sin(np.radians(30.0))) < 1e-12
    n = _normal_forces([-up], _down(100.0), mode, faces)
    assert abs(n[0] - 100.0 * np.cos(np.radians(30.0))) < 1e-12


def test_a_block_pushed_up_off_its_planes_lifts_and_one_pulled_down_falls():
    from ogr_coreblock.mechanics import FailureMode

    roof = [[0.0, 0.0, 1.0]]  # the block hangs below a horizontal joint: its outward normal is up
    assert _choose(roof, _down(10.0))[0] == FailureMode.FALLS
    floor = [[0.0, 0.0, -1.0]]  # the block stands on a horizontal joint
    mode, faces, s = _choose(floor, [0.0, 0.0, 10.0])
    assert mode == FailureMode.LIFTS and faces == (-1, -1) and np.allclose(s, UP)
    assert _normal_forces(floor, [0.0, 0.0, 10.0], mode, faces).tolist() == [0.0]


def test_a_block_pushed_against_a_plane_is_stable():
    from ogr_coreblock.mechanics import FailureMode

    mode, faces, s = _choose([[0.0, 0.0, -1.0]], _down(10.0))
    assert mode == FailureMode.STABLE and faces == (-1, -1) and np.isnan(s).all()


def test_no_force_is_stable():
    from ogr_coreblock.mechanics import FailureMode

    assert _choose([[0.0, 0.0, -1.0], [1.0, 0.0, 0.0]], np.zeros(3))[0] == FailureMode.STABLE


def test_a_symmetric_wedge_slides_along_its_line_with_equal_normal_forces():
    """Closed form: two joints of equal dip symmetric about the slope direction; the wedge above
    them slides along their line of intersection and each takes the same normal force (Hoek and
    Bray 1981, the wedge)."""

    from ogr_coreblock.mechanics import FailureMode

    up = plane_normal([50.0, 50.0], [140.0, 220.0]).vector
    mode, faces, s = _choose(-up, _down(1000.0))
    assert mode == FailureMode.SLIDING_TWO and faces == (0, 1)
    line = np.cross(up[0], up[1])
    line = line / np.linalg.norm(line) * np.sign(-line[2])
    assert np.allclose(s, line, rtol=0, atol=1e-12)
    n = _normal_forces(-up, _down(1000.0), mode, faces)
    assert abs(n[0] - n[1]) < 1e-9 and n[0] > 0.0


def test_the_normal_forces_of_two_faces_balance_the_force_across_the_line():
    """Hoek and Bray (1981): with the forces Nᵢ n̂ᵢ the resultant F + N₁ n̂₁ + N₂ n̂₂ is along the
    line of intersection."""

    rng = np.random.default_rng(1)
    for _ in range(50):
        outward = rng.normal(size=(2, 3))
        force = rng.normal(size=3)
        n = _normal_forces(outward, force, 5, (0, 1))
        inward = -outward / np.linalg.norm(outward, axis=1, keepdims=True)
        rest = force + n[0] * inward[0] + n[1] * inward[1]
        line = np.cross(inward[0], inward[1])
        assert np.linalg.norm(np.cross(rest, line)) < 1e-9 * (1.0 + np.linalg.norm(force)) * np.linalg.norm(line)


def test_parallel_faces_give_no_line_of_intersection():
    """Two parallel joints, the same or opposite: their «intersection» is never a candidate, and a
    slab held above and below cannot move down."""

    from ogr_coreblock.mechanics import FailureMode, _kinematics

    rng = np.random.default_rng(3)
    for second in ([0.0, 0.0, -1.0], [0.0, 0.0, 1.0]):
        inward = -np.broadcast_to(np.array([[0.0, 0.0, -1.0], second]), (1000, 2, 3))
        mode, _, _ = _kinematics.choose(inward, rng.normal(size=(1000, 3)))
        assert not (mode == FailureMode.SLIDING_TWO).any()
    assert _choose([[0.0, 0.0, -1.0], [0.0, 0.0, 1.0]], [0.0, 0.0, -1.0])[0] == FailureMode.STABLE


def test_a_force_in_the_plane_of_a_joint_slides_on_it():
    from ogr_coreblock.mechanics import FailureMode

    mode, faces, s = _choose([[0.0, 0.0, -1.0]], [3.0, 4.0, 0.0])
    assert mode == FailureMode.SLIDING_ONE and np.allclose(s, [0.6, 0.8, 0.0])


def test_the_first_valid_candidate_in_the_order_of_rf_5_is_chosen_with_three_faces():
    """The roof wedge of the worked example of the tunnel theory manual (§7): of the seven
    candidates the one for joint 1 is valid, and A · n̂₁ = −6.4434 t, ŝ₁ · n̂₂ = ŝ₁ · n̂₃ = 0.25
    (printed; the manual multiplies by its normals rounded to 0.7071, hence 2e-4 on A · n̂₁)."""

    from ogr_coreblock.geometry import code_half_spaces
    from ogr_coreblock.mechanics import FailureMode

    up = plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector
    outward = code_half_spaces(up, np.zeros(3), 0b011).normals[0]
    force = _down(2.7 * 3.375)
    mode, faces, s = _choose(outward, force)
    assert mode == FailureMode.SLIDING_ONE and faces == (0, -1)
    inward = -outward / np.linalg.norm(outward, axis=1, keepdims=True)
    assert abs(force @ inward[0] + 6.4434) < 2e-4
    assert np.allclose(s @ inward[1:].T, 0.25, rtol=0, atol=1e-4)


def test_the_chosen_direction_never_has_a_driving_force_of_zero_or_less():
    """RF-16: over random blocks of one to four faces, a chosen direction always has A · ŝ > 0,
    and a sliding one lies in the planes it slides on and leaves the others."""

    from ogr_coreblock.mechanics import FailureMode, _kinematics

    rng = np.random.default_rng(2)
    for m in (1, 2, 3, 4):
        outward = rng.normal(size=(10000, m, 3))
        inward = -outward / np.linalg.norm(outward, axis=-1, keepdims=True)
        force = rng.normal(size=(10000, 3))
        mode, faces, s = _kinematics.choose(inward, force)
        moving = mode != FailureMode.STABLE
        assert (np.einsum("ij,ij->i", force[moving], s[moving]) > 0.0).all()
        for k in range(m):
            dot = np.einsum("ij,ij->i", s, inward[:, k])
            sliding_on_k = moving & ((faces[:, 0] == k) | (faces[:, 1] == k))
            assert np.allclose(dot[sliding_on_k], 0.0, atol=1e-9)
            assert (dot[moving & ~sliding_on_k] > 0.0).all()


# ------------------------------------------------------------ T3: sliding_direction (RF-1, RF-3, RF-23)


def test_the_weight_points_down_and_the_other_active_forces_add_to_it():
    from ogr_coreblock.mechanics import FailureMode, sliding_direction

    roof = [[0.0, 0.0, 1.0]]
    result = sliding_direction(roof, 10.0)
    assert result.valid[0] and result.mode[0] == FailureMode.FALLS
    assert np.allclose(result.force[0], [0.0, 0.0, -10.0])
    assert result.trend[0] == 0.0 and result.plunge[0] == 90.0
    pushed = sliding_direction(roof, 10.0, [0.0, 0.0, 25.0])  # rule 7: the active force moves A
    assert pushed.mode[0] == FailureMode.STABLE and np.allclose(pushed.force[0], [0.0, 0.0, 15.0])
    assert np.isnan(pushed.direction[0]).all() and np.isnan(pushed.trend[0])


def test_a_seismic_force_along_a_vector_is_k_times_the_weight():
    from ogr_coreblock.mechanics import sliding_direction

    roof = [[0.0, 0.0, 1.0]]
    result = sliding_direction(roof, 100.0, seismic=0.2, seismic_direction=[0.0, 5.0, 0.0])
    assert np.allclose(result.force[0], [0.0, 20.0, -100.0])
    assert abs(result.trend[0] - 0.0) < 1e-12 and abs(result.plunge[0] - np.degrees(np.arctan(5.0))) < 1e-9


def test_a_seismic_force_along_the_sliding_direction_changes_neither_mode_nor_direction():
    """Spec 006, «Decisiones»: a force along ŝ keeps the chosen candidate; over random blocks of
    two and three faces, with the seismic force along the direction without it."""

    from ogr_coreblock.mechanics import FailureMode, sliding_direction

    rng = np.random.default_rng(4)
    for m in (2, 3):
        normals = rng.normal(size=(10000, m, 3))
        weight = rng.uniform(0.0, 100.0, 10000)
        active = rng.normal(scale=50.0, size=(10000, 3))
        static = sliding_direction(normals, weight, active)
        seismic = sliding_direction(normals, weight, active, seismic=rng.uniform(0.0, 0.5, 10000))
        assert (static.mode == seismic.mode).all() and (static.faces == seismic.faces).all()
        moving = static.mode != FailureMode.STABLE
        assert np.allclose(static.direction[moving], seismic.direction[moving], rtol=0, atol=1e-9)


def test_a_stable_block_takes_the_seismic_force_along_its_active_force():
    """Without a direction of movement the seismic force goes along A without it, which only
    scales A: the block stays stable."""

    from ogr_coreblock.mechanics import FailureMode, sliding_direction

    result = sliding_direction([[0.0, 0.0, -1.0]], 100.0, seismic=0.3)
    assert result.mode[0] == FailureMode.STABLE and np.allclose(result.force[0], [0.0, 0.0, -130.0])


def test_each_bad_datum_has_its_code_and_does_not_touch_the_others():
    from ogr_coreblock.mechanics import FailureMode, sliding_direction
    from ogr_coreblock.orientation import Code

    normals = np.tile([[0.0, 0.0, 1.0], [1.0, 0.0, 1.0]], (7, 1, 1))
    weight = np.full(7, 10.0)
    active = np.zeros((7, 3))
    seismic = np.zeros(7)
    direction = np.full((7, 3), np.nan)
    normals[1, 1] = 0.0
    normals[2, 0, 0] = np.inf
    weight[3] = -1.0
    active[4, 2] = np.nan
    seismic[5] = -0.1
    direction[6] = [np.inf, 0.0, 0.0]
    seismic[6] = 0.1
    result = sliding_direction(normals, weight, active, seismic=seismic, seismic_direction=direction)
    assert result.code.tolist() == [0, Code.VECTOR_ZERO, Code.VECTOR_NOT_FINITE, Code.WEIGHT_INVALID,
                                    Code.FORCE_NOT_FINITE, Code.SEISMIC_COEFFICIENT_INVALID,
                                    Code.VECTOR_NOT_FINITE]
    assert result.mode[0] == FailureMode.FALLS
    assert (result.mode[1:] == FailureMode.NONE).all() and (result.faces[1:] == -1).all()
    assert np.isnan(result.force[1:]).all() and np.isnan(result.trend[1:]).all()
    zero = sliding_direction([[0.0, 0.0, 1.0]], 10.0, seismic=0.1, seismic_direction=[0.0, 0.0, 0.0])
    assert zero.code[0] == Code.VECTOR_ZERO


def test_shapes_that_do_not_fit_are_the_callers_mistake():
    from ogr_coreblock.mechanics import sliding_direction

    for normals in (np.zeros(3), np.zeros((2, 2)), np.zeros((2, 0, 3))):
        try:
            sliding_direction(normals, 1.0)
        except ValueError:
            pass
        else:
            raise AssertionError(f"normals of shape {normals.shape} were accepted")
