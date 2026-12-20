# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008: support against external references («Validación numérica»; AGENTS.md, rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints. The reference
programs are not named (AGENTS.md, rule 9). The factor of safety is homogeneous in the unit of
force: a case given in tonnes or MN is computed in that unit (here, MN as kN · 1000). Not to be
changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.strength import StrengthModel
from test_support_bolts import slope_wedge

MC = StrengthModel.MOHR_COULOMB
INF = np.inf

#: Verification manual of the slope wedge program, §2, problem 1, table 2.1.5: (type, parameters
#: [T, P, A, B, Lb, S] in kN, kN/m and m, use shear, use the efficiency, FS). The bolt property of
#: each row is its «default capacity values»; the grouted dowel of 8 m is bonded along its last 8 m.
TABLE_2_1_5 = (
    ("MECHANICAL", (100.0, 100.0, 100.0, 0.0, INF, 10.0), False, False, 1.0140),
    ("MECHANICAL", (100.0, 100.0, 100.0, 0.0, INF, 10.0), False, True, 1.0057),
    ("MECHANICAL", (100.0, 100.0, 100.0, 0.0, INF, 10.0), True, False, 0.9905),
    ("GROUTED", (240.0, 100.0, 0.0, 340.0, INF, 20.0), False, False, 1.0497),
    ("GROUTED", (240.0, 100.0, 0.0, 340.0, INF, 20.0), False, True, 1.0297),
    ("GROUTED", (240.0, 100.0, 0.0, 340.0, INF, 20.0), True, False, 0.9924),
    ("GROUTED", (240.0, 100.0, 0.0, 340.0, 8.0, 20.0), False, False, 1.0140),
    ("GROUTED", (240.0, 100.0, 0.0, 340.0, 8.0, 20.0), False, True, 1.0057),
    ("CABLE", (200.0, 100.0, 0.0, 340.0, INF, 20.0), False, False, 1.0395),
    ("CABLE", (200.0, 100.0, 0.0, 340.0, INF, 20.0), False, True, 1.0229),
    ("CABLE", (200.0, 100.0, 0.0, 340.0, INF, 20.0), True, False, 0.9924),
    ("SPLIT_SET", (100.0, 50.0, 0.0, 30.0, INF, 10.0), False, False, 1.0140),
    ("SPLIT_SET", (100.0, 50.0, 0.0, 30.0, INF, 10.0), False, True, 1.0057),
    ("SPLIT_SET", (100.0, 50.0, 0.0, 30.0, INF, 10.0), True, False, 0.9905),
    ("SWELLEX", (100.0, 50.0, 0.0, 120.0, INF, 10.0), False, False, 1.0140),
    ("SWELLEX", (100.0, 50.0, 0.0, 120.0, INF, 10.0), False, True, 1.0057),
    ("SWELLEX", (100.0, 50.0, 0.0, 120.0, INF, 10.0), True, False, 0.9905),
    ("SIMPLE", (100.0, 0.0, 0.0, 0.0, INF, 0.0), False, False, 1.0140),
)


def _verification_fs():
    """The FS of the 18 rows of ``TABLE_2_1_5`` as one batch of 18 wedges with one bolt each."""

    from ogr_coreblock.geometry import block
    from ogr_coreblock.mechanics import block_equilibrium, sliding_direction
    from ogr_coreblock.support import BoltType, EfficiencyMethod, bolt_crossing, bolt_forces

    normals, ds, kinds = slope_wedge()
    wedge = block(normals, ds)
    head, north = np.array([-5.0, 0.0, 6.5]), np.array([0.0, 1.0, 0.0])
    crossing = bolt_crossing(normals, ds, kinds, [head], [north], [17.0])
    joints, areas = wedge.face_normal[0, :2], wedge.face_area[0, :2]
    weight = 27.0 * wedge.volume[0]
    movement = sliding_direction(joints, weight).direction[0]
    n = len(TABLE_2_1_5)
    kind = np.array([[int(BoltType[row[0]])] for row in TABLE_2_1_5])
    params = np.array([[row[1]] for row in TABLE_2_1_5])
    shear = np.array([[row[2]] for row in TABLE_2_1_5])
    method = np.array([[EfficiencyMethod.COSINE if row[3] else EfficiencyMethod.NONE] for row in TABLE_2_1_5])
    forces = bolt_forces(kind, params, crossing.inside[0], crossing.anchored[0], [17.0], [north],
                         crossing.normal[0], movement, efficiency=method, shear=shear, active=False)
    assert forces.valid.all()
    friction = np.array([[0.0, 35.0, 0.0, 0.0]] * 2)
    result = block_equilibrium(np.broadcast_to(joints, (n, 2, 3)), areas, MC, friction, 0.0, weight,
                               passive=forces.passive)
    return result.fs, crossing, forces


def test_the_bolt_model_verification_of_the_slope_wedge_program():
    """Verification manual of the slope wedge program, §2, problem 1 («Bolt Model Verification»,
    `../../SupraBlock/Referencias/Ejemplos/`): vertical slope face 90/180 of 10 m, upper face 0/180,
    joints 45/125 and 70/225 (φ = 35°, c = 0), γ = 0.027 MN/m³; a horizontal spot bolt of 17 m to the
    north with its head at (−5, 0, 6.5), passive, «Cosine» efficiency: the 18 FS of its table 2.1.5,
    printed to 4 decimals (±0.0001), with the geometry of spec 004 (the bolt leaves by joint 1, on
    which the wedge slides with joint 2: mode D) and the equilibrium of spec 006."""

    fs, crossing, forces = _verification_fs()
    assert crossing.reason[0, 0] == 0 and crossing.face[0, 0] == 0
    from ogr_coreblock.support import DeformationMode

    assert (forces.deformation == DeformationMode.D).all()
    expected = np.array([row[4] for row in TABLE_2_1_5])
    assert np.all(np.abs(fs - expected) <= 0.0001 + 1e-12), np.column_stack([fs, expected])


def test_the_worked_example_of_the_tunnel_theory_manual():
    """Theory manual of the reference program for tunnels, §7: the roof wedge ULL (3.375 m³,
    γ = 2.7 t/m³, three faces of 5.5114 m², φ = 35°, c = 0) slides on joint 1 along (0, −0.7071,
    −0.7071) in its axes; a bolt of 10 t vertically up through its centre, passive, «Cosine»
    efficiency: e = −b̂ · ŝ = 0.7071 (±1e-4), force 7.071 t up, and FS 0.933, the supported one
    (±0.001). The manual does not say which joint the bolt leaves by: on joint 1 (sliding, mode D)
    or on joint 2 (opening, mode A or C) the force is the same."""

    from ogr_coreblock.geometry import code_half_spaces
    from ogr_coreblock.mechanics import FsDefinition, block_equilibrium, sliding_direction
    from ogr_coreblock.orientation import plane_normal
    from ogr_coreblock.support import BoltType, DeformationMode, bolt_forces

    up = plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector
    normals = code_half_spaces(up, np.zeros(3), 0b011).normals[0]
    weight = 2.7 * 3.375
    movement = sliding_direction(normals, weight).direction[0]
    bolt = np.array([0.0, 0.0, 1.0])
    exits = np.array([normals[0], normals[1]])
    forces = bolt_forces([int(BoltType.MECHANICAL)] * 2, [[10.0, 10.0, 10.0, 0.0, INF, 0.0]] * 2, [1.0, 1.0],
                         [1.0, 1.0], [2.0, 2.0], [bolt, bolt], exits, movement)
    assert forces.deformation[0, 0] == DeformationMode.D
    assert forces.deformation[0, 1] in (DeformationMode.A, DeformationMode.C)
    assert np.all(np.abs(forces.efficiency[0] - 0.7071) < 1e-4)
    assert np.allclose(forces.force[0, 0], forces.force[0, 1]) and abs(forces.magnitude[0, 0] - 7.071) < 1e-3
    passive = forces.force[0, 0]
    result = block_equilibrium(normals, 5.5114, MC, [0.0, 35.0, 0.0, 0.0], 0.0, weight, passive=passive)
    assert result.governing[0] == FsDefinition.SUPPORTED and abs(result.fs[0] - 0.933) <= 0.001


def test_the_support_pressure_of_spec_006_applied_as_a_pressure_gives_the_design_factor_of_safety():
    """The starting case for tunnels (``test_mechanics_validation.TUNNEL``): the support pressure
    spec 006 finds for the side wall wedge 6 (design FS 1 and 1.5) and the end wedge 9, applied with
    ``pressure_force`` on its exposed face as a passive force, brings its FS to the design one
    (±1e-6): the same pressure, normal to the face and towards the rock."""

    from ogr_coreblock.mechanics import block_equilibrium
    from ogr_coreblock.orientation import line_vector
    from ogr_coreblock.support import pressure_force
    from test_mechanics_validation import TUNNEL, TUNNEL_PARAMS, _tunnel_normals

    for number, area, facing, design in ((6, 70.39, 135.0, 1.0), (6, 70.39, 135.0, 1.5), (9, 48.03, 45.0, 1.0)):
        case = TUNNEL[number]
        outward = line_vector(facing, 0.0).vector[0]
        args = (_tunnel_normals(case["code"]), case["areas"], MC, TUNNEL_PARAMS, 0.0, case["weight"])
        needed = block_equilibrium(*args, exposed=area * outward, design_fs=design).required_pressure[0]
        support = pressure_force([outward], [area], [needed])
        assert np.allclose(support.passive[0], -needed * area * outward)
        assert abs(block_equilibrium(*args, passive=support.passive[0]).fs[0] - design) < 1e-6, (number, design)


#: Verification 2.2 of the planar sliding program of the reference: a plane of 55° under a block of
#: 3311.32 kN (φ = 35°, c = 0) with one mechanically anchored bolt of 3000 kN (anchor, steel and plate),
#: trend 0 into the rock, without efficiency or shear, measured by hand in the reference program by
#: OGR SupraBlock (notes of 2026-12-20, its review 02, R02-02): (plunge, active, mode, FS, driving,
#: resisting) as the program prints them, the FS to 3 decimals or 2, the forces to 2 or 1 (kN).
PLANAR_2_2 = (
    (25.0, False, "D", 1.445, 2712.48, 3919.55),
    (25.0, True, "D", 1.551, 2191.53, 3398.61),
    (60.0, False, "F", 0.49, 2712.48, 1329.9),
    (60.0, True, "F", 0.49, 2712.48, 1329.9),
)


def test_a_bolt_in_mode_f_without_efficiency_does_not_push_the_planar_block():
    """Spec 008, change of 2026-12-20 (RF-11, RF-15): ``PLANAR_2_2``. The plane dips 55° to the south
    (its outward normal under the block, (0, sin 55°, −cos 55°)) and the bolt goes north into the rock.
    At 25° it gets longer (mode D) and gives its whole tension; at 60° it makes 65° with ŝ and gets
    shorter (mode F): the reference applies nothing, the FS of the block without bolt, passive or
    active; the tension along the bolt would have given 0.7247 and 0.8124. Tolerance: half the last
    digit printed, and for the forces as much again for the weight, itself printed to 0.01 kN."""

    from ogr_coreblock.mechanics import block_equilibrium, sliding_direction
    from ogr_coreblock.support import BoltFailure, BoltType, DeformationMode, EfficiencyMethod, bolt_forces

    dip = np.radians(55.0)
    joint = np.array([[0.0, np.sin(dip), -np.cos(dip)]])
    weight = 3311.32
    movement = sliding_direction(joint, weight).direction[0]
    params = [3000.0, 3000.0, 3000.0, 0.0, INF, 0.0]
    for plunge, active, mode, fs, driving, resisting in PLANAR_2_2:
        p = np.radians(plunge)
        bolt = np.array([0.0, np.cos(p), -np.sin(p)])
        forces = bolt_forces([int(BoltType.MECHANICAL)], [params], [5.0], [5.0], [10.0], [bolt], joint, movement,
                             efficiency=EfficiencyMethod.NONE, shear=False, active=active)
        assert forces.valid[0] and forces.deformation[0, 0] == DeformationMode[mode]
        result = block_equilibrium(joint, [1.0], MC, [0.0, 35.0, 0.0, 0.0], 0.0, weight,
                                   active=forces.active[0], passive=forces.passive[0])
        def half(printed):
            return 0.5 * 10.0 ** -len(repr(printed).split(".")[1])

        case = (plunge, active, result.fs[0], result.driving_force[0], result.resisting_force[0])
        assert abs(result.fs[0] - fs) <= half(fs) + 1e-12, case
        assert abs(result.driving_force[0] - driving) <= half(driving) + 0.005, case
        assert abs(result.resisting_force[0] - resisting) <= half(resisting) + 0.005, case
        if mode == "F":
            assert forces.magnitude[0, 0] == 0.0 and forces.failure[0, 0] == BoltFailure.COMPRESSION
        else:
            assert forces.magnitude[0, 0] == 3000.0 and forces.failure[0, 0] != BoltFailure.COMPRESSION
