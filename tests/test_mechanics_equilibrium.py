# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006: the factors of safety of a rigid block, its support pressure and the filter of modes
(RF-6 to RF-22), on closed forms and identities. The external cases are in
``test_mechanics_validation.py``."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code, plane_normal
from ogr_coreblock.strength import StrengthModel

MC, BB = StrengthModel.MOHR_COULOMB, StrengthModel.BARTON_BANDIS


def _tan(degrees):
    return np.tan(np.radians(degrees))


def _plane(dip=30.0, dip_direction=120.0):
    """The outward normal of the face of a block that rests on a plane: the downward normal."""

    return -plane_normal(dip, dip_direction).vector


def _mc(cohesion=0.0, friction=35.0, tensile=0.0):
    return [cohesion, friction, tensile, 0.0]


# ------------------------------------------------------------ T4: without support (RF-8, RF-10, RF-6, RF-22)


def test_a_block_on_a_plane_has_the_factor_of_safety_of_plane_failure():
    """Closed form (Hoek and Bray 1981, plane failure, dry and without a crack):
    FS = (c · A + W cos ψ tan φ) / (W sin ψ)."""

    from ogr_coreblock.mechanics import FailureMode, FsDefinition, block_equilibrium

    w, a, c, phi, psi = 1500.0, 40.0, 12.0, 32.0, 38.0
    result = block_equilibrium(_plane(psi), [a], MC, [_mc(c, phi)], 0.0, w)
    assert result.valid[0] and result.mode[0] == FailureMode.SLIDING_ONE
    psi_r = np.radians(psi)
    expected = (c * a + w * np.cos(psi_r) * _tan(phi)) / (w * np.sin(psi_r))
    assert abs(result.fs[0] - expected) <= 1e-12 * expected
    assert result.governing[0] == FsDefinition.UNSUPPORTED
    assert abs(result.driving_force[0] - w * np.sin(psi_r)) <= 1e-9
    assert abs(result.normal_force[0, 0] - w * np.cos(psi_r)) <= 1e-9
    assert abs(result.normal_stress[0, 0] - w * np.cos(psi_r) / a) <= 1e-12 * w
    assert abs(result.resisting_force[0] - result.shear_resistance[0, 0]) <= 1e-9
    assert result.fs_unsupported[0] == result.fs_supported[0] == result.fs[0]
    assert result.fs_falling[0] == 0.0


def test_a_face_the_block_leaves_gives_no_cohesion():
    """Spec 005, RF-6: a block that slides on one face and leaves another keeps nothing of the
    cohesion of the one it leaves."""

    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    normals = [_plane(30.0, 120.0)[0], _plane(80.0, 120.0)[0]]
    result = block_equilibrium(normals, [10.0, 10.0], MC, [_mc(0.0, 30.0), _mc(50.0, 30.0)], 0.0, 100.0)
    assert result.mode[0] == FailureMode.SLIDING_ONE and result.faces[0, 0] == 0
    assert result.normal_force[0, 1] == 0.0 and result.shear_resistance[0, 1] == 0.0
    assert abs(result.fs[0] - _tan(30.0) / _tan(30.0)) <= 1e-12


def test_a_stable_block_has_an_infinite_factor_of_safety():
    from ogr_coreblock.mechanics import FailureMode, FsDefinition, block_equilibrium

    result = block_equilibrium([[0.0, 0.0, -1.0]], [5.0], MC, [_mc()], 0.0, [10.0, 20.0])
    assert (result.mode == FailureMode.STABLE).all() and (result.governing == FsDefinition.NONE).all()
    for fs in (result.fs, result.fs_unsupported, result.fs_supported, result.fs_falling):
        assert np.isposinf(fs).all()
    assert not np.isfinite(result.fs).any() and not np.isnan(result.fs).any()  # RF-22: told apart
    assert (result.driving_force == 0.0).all() and (result.resisting_force == 0.0).all()
    assert (result.normal_force == 0.0).all() and np.isnan(result.direction).all()


def test_each_bad_datum_of_a_face_has_its_code():
    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    normals = np.tile(_plane(), (5, 2, 1))
    areas = np.full((5, 2), 10.0)
    model = np.full((5, 2), MC)
    params = np.tile(_mc(), (5, 2, 1))
    areas[1, 1] = -1.0
    model[2, 1] = 7
    params[3, 0, 1] = 90.0
    params[4, 1, 0] = -5.0
    params[4, 0, 0] = np.nan  # the first face is the first bad datum
    result = block_equilibrium(normals, areas, model, params, 0.0, 100.0)
    assert result.code.tolist() == [0, Code.AREA_INVALID, Code.STRENGTH_MODEL_UNKNOWN,
                                    Code.FRICTION_ANGLE_OUT_OF_RANGE, Code.COHESION_INVALID]
    assert (result.mode[1:] == FailureMode.NONE).all() and np.isnan(result.fs[1:]).all()
    assert (result.pressure_code[1:] == result.code[1:]).all()


def test_the_maximum_angle_of_barton_bandis_moves_the_factor_of_safety():
    """Rule 7: with a joint of Barton-Bandis above 70° the maximum angle lowers the FS."""

    from ogr_coreblock.mechanics import block_equilibrium

    args = (_plane(30.0), [100.0], BB, [[15.0, 2000.0, 30.0, 0.0]], 0.0, 50.0)  # about 85°
    free, limited = block_equilibrium(*args), block_equilibrium(*args, max_angle=70.0)
    assert limited.fs[0] < free.fs[0]
    assert abs(limited.fs[0] - _tan(70.0) / _tan(30.0)) <= 1e-12 * limited.fs[0]


# ------------------------------------------------------------ T5: the three definitions (RF-11 to RF-15)


def test_without_passive_force_supported_and_unsupported_are_the_same():
    from ogr_coreblock.mechanics import FsDefinition, block_equilibrium

    rng = np.random.default_rng(5)
    normals = rng.normal(size=(2000, 3, 3))
    result = block_equilibrium(normals, rng.uniform(1.0, 50.0, (2000, 3)), MC,
                               np.tile(_mc(5.0, 30.0), (2000, 3, 1)), 0.0, rng.uniform(10.0, 1000.0, 2000),
                               rng.normal(scale=200.0, size=(2000, 3)))
    assert result.valid.all()
    same = np.isclose(result.fs_unsupported, result.fs_supported, rtol=1e-12, atol=0) | np.isposinf(result.fs)
    assert same.all()
    finite = np.isfinite(result.fs)
    assert (result.governing[finite] != FsDefinition.SUPPORTED).all()  # a tie goes to unsupported


def test_a_block_that_falls_with_nothing_holding_it_has_zero():
    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    result = block_equilibrium([[0.0, 0.0, 1.0]], [5.0], MC, [_mc(100.0)], 0.0, 30.0)
    assert result.mode[0] == FailureMode.FALLS
    assert result.fs[0] == result.fs_falling[0] == result.fs_unsupported[0] == 0.0
    assert result.driving_force[0] == 30.0 and result.resisting_force[0] == 0.0


def test_the_tensile_strength_of_the_faces_a_falling_block_leaves():
    """Closed form (RF-8, RF-12; no published case has σt > 0): a block below three joints that
    falls is held by Σ σt · Aᵢ · sin θᵢ, with sin θᵢ = ŝ₀ · n̂ᵢ, so FS = Σ σt Aᵢ (ŝ₀ · n̂ᵢ) / W."""

    from ogr_coreblock.geometry import code_half_spaces
    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    up = plane_normal([60.0, 60.0, 60.0], [30.0, 150.0, 270.0]).vector
    normals = code_half_spaces(up, np.zeros(3), 0b111).normals[0]
    areas, tension, weight = np.array([21.0, 26.0, 19.0]), np.array([3.0, 0.0, 7.0]), 1057.0
    params = [_mc(0.0, 35.0, t) for t in tension]
    result = block_equilibrium(normals, areas, MC, params, 0.0, weight)
    assert result.mode[0] == FailureMode.FALLS
    inward = -normals / np.linalg.norm(normals, axis=1, keepdims=True)
    sin_theta = inward @ [0.0, 0.0, -1.0]
    expected = (tension * areas * sin_theta).sum() / weight
    assert abs(result.fs[0] - expected) <= 1e-12 and result.fs_falling[0] == result.fs[0]
    assert np.allclose(result.tensile_resistance[0], tension * areas * sin_theta, rtol=1e-12, atol=0)


def test_a_passive_force_into_the_plane_adds_its_friction():
    """Closed form: a passive force p normal to the plane, towards it, adds p · tan φ to the
    resistance with the normal forces of A + P: FS = (c A + (W cos ψ + p) tan φ) / (W sin ψ)."""

    from ogr_coreblock.mechanics import FsDefinition, block_equilibrium

    w, a, c, phi, psi, p = 1000.0, 20.0, 5.0, 30.0, 40.0, 150.0
    into = plane_normal(psi, 120.0).vector[0] * -p  # along the downward normal of the plane
    result = block_equilibrium(_plane(psi), [a], MC, [_mc(c, phi)], 0.0, w, passive=into)
    psi_r = np.radians(psi)
    expected = (c * a + (w * np.cos(psi_r) + p) * _tan(phi)) / (w * np.sin(psi_r))
    assert abs(result.fs_supported[0] - expected) <= 1e-12 * expected
    assert result.governing[0] == FsDefinition.SUPPORTED and result.fs[0] == result.fs_supported[0]
    assert abs(result.normal_force[0, 0] - (w * np.cos(psi_r) + p)) <= 1e-9  # the forces of the governing one


def test_a_passive_force_that_pulls_a_face_open_takes_its_cohesion():
    """Spec 005, RF-7: a face still in contact but pulled open (N < 0 with A + P) resists nothing,
    cohesion included; the largest FS is then the unsupported one."""

    from ogr_coreblock.mechanics import FsDefinition, block_equilibrium

    off = plane_normal(30.0, 120.0).vector[0] * 100.0  # away from the plane: N = 86.6 − 100 < 0
    result = block_equilibrium(_plane(30.0), [10.0], MC, [_mc(50.0, 30.0)], 0.0, 100.0, passive=off)
    assert result.fs_supported[0] < result.fs_unsupported[0]
    assert result.governing[0] == FsDefinition.UNSUPPORTED


def test_methods_a_and_b_agree_at_one_and_part_either_side():
    """Spec 006, «Decisiones»: a support y against the movement, along it and with no normal
    component, gives FSA = R / (D − y) as active (method A) and FSB = (R + y) / D as passive
    (method B); they are equal when they are 1, B < A above 1 and B > A below (1e-12)."""

    from ogr_coreblock.mechanics import block_equilibrium

    w, a, phi, psi = 1000.0, 20.0, 30.0, 40.0
    base = block_equilibrium(_plane(psi), [a], MC, [_mc(0.0, phi)], 0.0, w)
    s, d, r = base.direction[0], base.driving_force[0], base.resisting_force[0]
    for y in (d - r, 0.5 * (d - r), 2.0 * (d - r)):  # FSB = 1, < 1, > 1
        support = -y * s
        passive = block_equilibrium(_plane(psi), [a], MC, [_mc(0.0, phi)], 0.0, w, passive=support)
        active = block_equilibrium(_plane(psi), [a], MC, [_mc(0.0, phi)], 0.0, w, active=support)
        fs_b, fs_a = passive.fs[0], active.fs[0]
        assert abs(fs_b - (r + y) / d) <= 1e-12 and abs(fs_a - r / (d - y)) <= 1e-12
        if np.isclose(fs_b, 1.0, rtol=1e-12):
            assert abs(fs_a - 1.0) <= 1e-12
        else:
            assert (fs_b < fs_a) == (fs_b > 1.0)


# ------------------------------------------------------------ T6: seismic and active forces (RF-1, RF-3, RF-14)


def test_the_equilibrium_moves_as_sliding_direction_says():
    """Both functions form A the same way: same mode, faces and direction over random blocks with
    seismic forces along vectors and along the direction of movement."""

    from ogr_coreblock.mechanics import block_equilibrium, sliding_direction

    rng = np.random.default_rng(6)
    n = 1000
    normals = rng.normal(size=(n, 3, 3))
    weight = rng.uniform(0.0, 500.0, n)
    active = rng.normal(scale=100.0, size=(n, 3))
    seismic = rng.uniform(0.0, 0.4, n)
    direction = rng.normal(size=(n, 3))
    direction[::2] = np.nan  # half of them along the direction of movement
    mode = sliding_direction(normals, weight, active, seismic=seismic, seismic_direction=direction)
    full = block_equilibrium(normals, 10.0, MC, _mc(), 0.0, weight, active, seismic=seismic,
                             seismic_direction=direction)
    assert (mode.mode == full.mode).all() and (mode.faces == full.faces).all()
    assert np.allclose(mode.direction, full.direction, equal_nan=True, rtol=0, atol=0)
    assert np.allclose(mode.force, full.force, rtol=0, atol=0)


def test_the_seismic_force_and_its_direction_move_the_factor_of_safety():
    """Rule 7: k lowers the FS of a block on a plane; along the sliding direction it lowers it more
    than horizontally across it."""

    from ogr_coreblock.mechanics import block_equilibrium

    args = (_plane(30.0, 120.0), [10.0], MC, [_mc(0.0, 40.0)], 0.0, 100.0)
    static = block_equilibrium(*args).fs[0]
    along = block_equilibrium(*args, seismic=0.1).fs[0]
    across = block_equilibrium(*args, seismic=0.1, seismic_direction=[np.cos(np.radians(120.0)),
                                                                     -np.sin(np.radians(120.0)), 0.0]).fs[0]
    assert along < static and along < across
    s = block_equilibrium(*args).direction[0]
    psi = np.radians(30.0)
    expected = 100.0 * np.cos(psi) * _tan(40.0) / (100.0 * np.sin(psi) + 10.0)  # k W along ŝ: D grows by k W
    assert abs(along - expected) <= 1e-12 and abs(np.linalg.norm(s) - 1.0) < 1e-12


# ------------------------------------------------------------ T7: the support pressure (RF-17, RF-18)


def _sliding_block(**options):
    """A block on a plane of 40° with FS < 1, its exposed face the vertical face in front of it
    (outward normal along the dip direction, 120°, area 8 m²)."""

    from ogr_coreblock.mechanics import block_equilibrium

    front = 8.0 * np.array([np.sin(np.radians(120.0)), np.cos(np.radians(120.0)), 0.0])
    options.setdefault("exposed", front)
    return block_equilibrium(_plane(40.0, 120.0), [20.0], MC, [_mc(0.0, 30.0)], 0.0, 1000.0, **options), front


def test_the_pressure_found_brings_the_block_to_the_design_factor_of_safety():
    from ogr_coreblock.mechanics import block_equilibrium

    for design in (1.0, 1.3, 2.0):
        result, front = _sliding_block(design_fs=design)
        assert result.fs[0] < design and result.pressure_code[0] == Code.OK
        p = result.required_pressure[0]
        with_it = block_equilibrium(_plane(40.0, 120.0), [20.0], MC, [_mc(0.0, 30.0)], 0.0, 1000.0,
                                    passive=-p * front)
        assert abs(with_it.fs[0] - design) <= 1e-9 * design, (design, with_it.fs[0])
    lower, _ = _sliding_block(design_fs=1.0)
    higher, _ = _sliding_block(design_fs=1.5)
    assert higher.required_pressure[0] > lower.required_pressure[0] > 0.0  # rule 7


def test_a_block_that_already_meets_the_design_needs_no_pressure():
    from ogr_coreblock.mechanics import block_equilibrium

    result, _ = _sliding_block(design_fs=0.5)
    assert result.required_pressure[0] == 0.0 and result.pressure_code[0] == Code.OK
    stable = block_equilibrium([[0.0, 0.0, -1.0]], [5.0], MC, [_mc()], 0.0, 10.0, exposed=[0.0, 0.0, 5.0])
    assert stable.required_pressure[0] == 0.0 and stable.pressure_code[0] == Code.OK


def test_a_pressure_that_cannot_help_is_unreachable():
    result, front = _sliding_block(exposed=np.zeros(3))
    assert np.isnan(result.required_pressure[0]) and result.pressure_code[0] == Code.PRESSURE_UNREACHABLE
    result, front = _sliding_block(exposed=-front)  # it would push the block out
    assert np.isnan(result.required_pressure[0]) and result.pressure_code[0] == Code.PRESSURE_UNREACHABLE
    assert result.valid[0] and np.isfinite(result.fs[0])  # a reason, not bad data


def test_without_an_exposed_face_no_pressure_is_asked():
    from ogr_coreblock.mechanics import block_equilibrium

    result = block_equilibrium(_plane(40.0, 120.0), [20.0], MC, [_mc(0.0, 30.0)], 0.0, 1000.0)
    assert np.isnan(result.required_pressure[0]) and result.pressure_code[0] == Code.PRESSURE_NOT_REQUESTED


def test_bad_design_data_have_their_codes():
    result, _ = _sliding_block(design_fs=[1.0, 0.0, np.inf], exposed=[[1.0, 0.0, 0.0], [1.0, 0.0, 0.0],
                                                                       [1.0, 0.0, 0.0]])
    assert result.code.tolist() == [0, Code.DESIGN_FS_INVALID, Code.DESIGN_FS_INVALID]
    result, _ = _sliding_block(exposed=[np.nan, 0.0, 0.0])
    assert result.code[0] == Code.EXPOSED_FACE_NOT_FINITE


def test_a_pressure_against_a_block_without_a_falling_bound_is_found_by_doubling():
    """A block sliding on a vertical face with its exposed face also vertical: the pressure does
    not oppose the falling direction (no bound from the falling FS), only the friction it adds."""

    from ogr_coreblock.mechanics import block_equilibrium

    wall = [[-1.0, 0.0, 0.0]]  # a vertical joint on the West of the block
    exposed = 4.0 * np.array([1.0, 0.0, 0.0])  # the exposed face on the East: pressure pushes West
    result = block_equilibrium(wall, [10.0], MC, [_mc(0.0, 30.0)], 0.0, 100.0, exposed=exposed)
    p = result.required_pressure[0]
    assert result.pressure_code[0] == Code.OK
    assert abs(4.0 * p * _tan(30.0) - 100.0) <= 1e-9 * 100.0  # N tan φ = W


# ------------------------------------------------------------ T8: the filter of modes (RF-19)

#: one block of each mode: stable, falls, lifts, slides on face 0, on face 2, on faces 0–1, on 1–2
MODES = np.array([1, 2, 3, 4, 4, 5, 5])
FACES = np.array([[-1, -1], [-1, -1], [-1, -1], [0, -1], [2, -1], [0, 1], [1, 2]])


def test_by_default_every_mode_passes():
    from ogr_coreblock.mechanics import mode_allowed

    result = mode_allowed(MODES, FACES)
    assert result.admitted.all() and result.valid.all()


def test_each_argument_excludes_its_mode():
    """Rule 7: each option of the filter moves which blocks pass."""

    from ogr_coreblock.mechanics import mode_allowed

    assert mode_allowed(MODES, FACES, stable=False).admitted.tolist() == [False] + [True] * 6
    assert mode_allowed(MODES, FACES, falls=False).admitted.tolist() == [True, False] + [True] * 5
    assert mode_allowed(MODES, FACES, lifts=False).admitted.tolist() == [True, True, False] + [True] * 4
    assert mode_allowed(MODES, FACES, single=False).admitted.tolist() == [True] * 3 + [False, False, True, True]
    assert mode_allowed(MODES, FACES, double=False).admitted.tolist() == [True] * 5 + [False, False]


def test_single_and_double_by_face_and_by_pair():
    from ogr_coreblock.mechanics import mode_allowed

    only_face_2 = mode_allowed(MODES, FACES, single=[False, False, True]).admitted
    assert only_face_2.tolist() == [True, True, True, False, True, True, True]
    pairs = np.zeros((3, 3), dtype=bool)
    pairs[1, 2] = True  # the pair (1, 2), either way round
    only_pair_12 = mode_allowed(MODES, FACES, double=pairs).admitted
    assert only_pair_12.tolist() == [True] * 5 + [False, True]
    assert mode_allowed(MODES, FACES, double=pairs.T).admitted.tolist() == only_pair_12.tolist()


def test_a_mode_or_a_face_out_of_range_is_unknown():
    from ogr_coreblock.mechanics import mode_allowed

    result = mode_allowed([0, 9, 4, 5], [[-1, -1], [-1, -1], [3, -1], [0, 5]], single=[True, True, True],
                          double=np.ones((3, 3), dtype=bool))
    assert not result.valid.any() and not result.admitted.any()
    assert (result.code == Code.FAILURE_MODE_UNKNOWN).all()


def test_the_filter_comes_from_the_result_of_the_equilibrium():
    from ogr_coreblock.mechanics import block_equilibrium, mode_allowed

    result = block_equilibrium(_plane(40.0, 120.0), [20.0], MC, [_mc(0.0, 30.0)], 0.0, [1000.0, 0.0])
    assert mode_allowed(result.mode, result.faces, single=False).admitted.tolist() == [False, True]
