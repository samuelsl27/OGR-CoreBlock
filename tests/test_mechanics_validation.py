# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006: the equilibrium of a rigid block against external references («Validación
numérica»; AGENTS.md, rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints. The reference
programs are not named (AGENTS.md, rule 9). The factor of safety is homogeneous in the unit of
force: a case given in tonnes or MN is computed in that unit. Not to be changed to make a change
pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.geometry import block, code_half_spaces
from ogr_coreblock.orientation import line_vector, plane_normal
from ogr_coreblock.strength import StrengthModel

MC = StrengthModel.MOHR_COULOMB


def _tan(degrees):
    return np.tan(np.radians(degrees))


def _mohr_coulomb(cohesion, friction):
    """The parameters (m, 4) of Mohr-Coulomb joints, without tension."""

    cohesion, friction = np.broadcast_arrays(np.asarray(cohesion, dtype=float), np.asarray(friction, dtype=float))
    return np.stack([cohesion, friction, np.zeros_like(cohesion), np.zeros_like(cohesion)], axis=-1)


# ------------------------------------------------------------ the starting case of the tunnel program


#: The starting case of the reference program for tunnels, its first tutorial (analysis of its
#: interface, `../../InfraBlock/Referencias/`, `04`): joints J1 60/030 (c = 10 kPa, φ = 35°), J2
#: 60/150 and J3 60/270 (c = 0, φ = 20°). Per wedge: joint code, weight (kN), joint areas (m²),
#: mode, sliding joints, sliding direction (trend, plunge), normal forces (kN), resisting and
#: driving forces (kN) and FS, as its table prints them (MN to 3 decimals).
TUNNEL = {
    1: dict(code=0b000, weight=2404.0, areas=(38.97, 28.84, 42.68), mode="stable"),
    3: dict(code=0b010, weight=998.0, areas=(8.52, 31.81, 23.29), mode="two", faces=(0, 2),
            line=(330.0, 41.0), normal=(570.0, 0.0, 570.0), resisting=692.0, driving=654.0, fs=1.059),
    6: dict(code=0b101, weight=2103.0, areas=(14.06, 52.28, 38.34), mode="one", faces=(1, -1),
            line=(150.0, 60.0), normal=(0.0, 1052.0, 0.0), resisting=383.0, driving=1822.0, fs=0.210),
    8: dict(code=0b111, weight=1057.0, areas=(21.04, 26.26, 19.13), mode="falls", faces=(-1, -1),
            line=(0.0, 90.0), normal=(0.0, 0.0, 0.0), resisting=0.0, driving=1057.0, fs=0.000),
    9: dict(code=0b011, weight=1187.0, areas=(35.71, 9.57, 26.14), mode="one", faces=(0, -1),
            line=(30.0, 60.0), normal=(594.0, 0.0, 0.0), resisting=773.0, driving=1028.0, fs=0.752),
    10: dict(code=0b100, weight=1187.0, areas=(35.71, 9.57, 26.14), mode="two", faces=(1, 2),
             line=(210.0, 41.0), normal=(0.0, 679.0, 679.0), resisting=494.0, driving=777.0, fs=0.635),
}
TUNNEL_JOINTS = plane_normal([60.0, 60.0, 60.0], [30.0, 150.0, 270.0]).vector
TUNNEL_PARAMS = _mohr_coulomb([10.0, 0.0, 0.0], [35.0, 20.0, 20.0])


def _tunnel_normals(code):
    """The outward normals of the three joint faces of the wedge of a code (spec 004)."""

    return code_half_spaces(TUNNEL_JOINTS, np.zeros(3), code).normals[0]


def _mode(name):
    from ogr_coreblock.mechanics import FailureMode

    return {"stable": FailureMode.STABLE, "falls": FailureMode.FALLS, "one": FailureMode.SLIDING_ONE,
            "two": FailureMode.SLIDING_TWO}[name]


def test_the_modes_and_directions_of_the_starting_case_for_tunnels():
    """The starting case for tunnels (``TUNNEL``): mode, sliding joints and direction of each
    wedge, the direction to ±0.5° (the table prints whole degrees)."""

    from ogr_coreblock.mechanics import sliding_direction

    for number, case in TUNNEL.items():
        result = sliding_direction(_tunnel_normals(case["code"]), case["weight"])
        assert result.valid[0] and result.mode[0] == _mode(case["mode"]), number
        if case["mode"] == "stable":
            continue
        assert tuple(result.faces[0]) == case["faces"], number
        trend, plunge = case["line"]
        assert abs((result.trend[0] - trend + 180.0) % 360.0 - 180.0) <= 0.5 or plunge == 90.0, number
        assert abs(result.plunge[0] - plunge) <= 0.5, (number, result.plunge[0])


def test_the_direction_of_the_worked_example_of_the_tunnel_theory_manual():
    """Theory manual of the reference program for tunnels, §7 (step 4): the roof wedge of code ULL
    slides on joint 1 along {0, −0.7071, −0.7071} in its axes x East, y up, z South, that is
    (0, 0.7071, −0.7071) in x East, y North, z up (printed to 4 decimals: 1e-4)."""

    from ogr_coreblock.mechanics import FailureMode, sliding_direction

    up = plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector
    normals = code_half_spaces(up, np.zeros(3), 0b011).normals[0]
    result = sliding_direction(normals, 2.7 * 3.375)
    assert result.mode[0] == FailureMode.SLIDING_ONE and result.faces[0, 0] == 0
    assert np.allclose(result.direction[0], [0.0, 0.7071, -0.7071], rtol=0, atol=1e-4)


#: Verification manual of the slope wedge program (`../../SupraBlock/Referencias/Ejemplos/`), §1,
#: problem 1 (tables 1.1.2–1.1.5): symmetric wedges T33, T35, T37 of joints (dip, 141) and
#: (dip, 219), φ, and the plunge of their line of intersection.
KOVARI_FRITZ = ((42.7, 33.0, 35.645), (45.0, 35.0, 37.852), (47.5, 37.0, 40.301))


def test_the_plunges_of_the_symmetric_wedges_of_the_slope_verification_manual():
    """Problem 1 of the verification manual (``KOVARI_FRITZ``): each wedge slides along its line of
    intersection, whose plunge is printed to 3 decimals (±0.001°)."""

    from ogr_coreblock.mechanics import FailureMode, sliding_direction

    for dip, _, plunge in KOVARI_FRITZ:
        result = sliding_direction(-plane_normal([dip, dip], [141.0, 219.0]).vector, 1000.0)
        assert result.mode[0] == FailureMode.SLIDING_TWO
        assert abs(result.plunge[0] - plunge) <= 0.001 and abs(result.trend[0] - 180.0) < 1e-9, dip


def test_the_factors_of_safety_and_forces_of_the_starting_case_for_tunnels():
    """The starting case for tunnels (``TUNNEL``): FS ±0.002 and normal, resisting and driving
    forces ±2 kN (the table rounds forces to 1 kN and the inputs to its printed digits)."""

    from ogr_coreblock.mechanics import block_equilibrium

    for number, case in TUNNEL.items():
        result = block_equilibrium(_tunnel_normals(case["code"]), case["areas"], MC, TUNNEL_PARAMS, 0.0,
                                   case["weight"])
        assert result.valid[0] and result.mode[0] == _mode(case["mode"]), number
        if case["mode"] == "stable":
            assert np.isposinf(result.fs[0]), number
            continue
        assert abs(result.fs[0] - case["fs"]) <= 0.002, (number, result.fs[0])
        assert np.allclose(result.normal_force[0], case["normal"], rtol=0, atol=2.0), (number, result.normal_force)
        assert abs(result.resisting_force[0] - case["resisting"]) <= 2.0, number
        assert abs(result.driving_force[0] - case["driving"]) <= 2.0, number


def _slope_wedge(joint_1, joint_2, upper, face, height):
    """The tetrahedral slope wedge of Hoek and Bray (1981) as ORWA and the verification manual of
    the slope wedge program build it (as in ``test_geometry_validation``): the joints and the slope
    face through the toe, the block above both joints and behind the face, and the upper face
    through the point of the crest on joint 1 at the height H. Planes as (dip, dip direction); the
    half-spaces in the order joint 1, joint 2, upper face, slope face."""

    n1, n2, nu, nf = plane_normal(*zip(joint_1, joint_2, upper, face)).vector
    crest = np.cross(nf, n1)
    crest = crest * height / crest[2]
    return block(np.array([-n1, -n2, nu, nf]), np.array([0.0, 0.0, nu @ crest, 0.0]))


def test_the_default_wedge_of_orwa():
    """ORWA (`../../SupraBlock/Referencias/Bibliografia/Otros_programas/ORWA/`), its default case:
    J1 45/105 (c = 2 t/m², φ = 20°), J2 70/235 (c = 5 t/m², φ = 30°), upper face 12/195, slope face
    65/185, H = 33 m, γ = 2.6 t/m³: slides along the intersection with FS 1.751 (±0.001), in tonnes."""

    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    wedge = _slope_wedge((45.0, 105.0), (70.0, 235.0), (12.0, 195.0), (65.0, 185.0), 33.0)
    result = block_equilibrium(wedge.face_normal[0, :2], wedge.face_area[0, :2], MC,
                               _mohr_coulomb([2.0, 5.0], [20.0, 30.0]), 0.0, 2.6 * wedge.volume[0])
    assert result.mode[0] == FailureMode.SLIDING_TWO
    assert abs(result.fs[0] - 1.751) <= 0.001, result.fs[0]


def _kovari_fritz(normals, friction, eta=0.0):
    """Kovari and Fritz (1976), as problems 1 and 2 of the verification manual of the slope wedge
    program write it, for a symmetric wedge with a horizontal seismic coefficient η along its
    direction: FS = k (cos α − η sin α) tan φ / (sin α + η cos α), with the wedge factor
    k = 1 / sin ω, ω half the angle between the joints across their line and α its plunge."""

    upward = -np.asarray(normals)
    omega = np.radians(180.0 - np.degrees(np.arccos(upward[0] @ upward[1]))) / 2.0
    line = np.cross(upward[0], upward[1])
    alpha = np.arcsin(abs(line[2]) / np.linalg.norm(line))
    return (np.cos(alpha) - eta * np.sin(alpha)) * _tan(friction) / (
        np.sin(omega) * (np.sin(alpha) + eta * np.cos(alpha)))


def test_the_symmetric_wedges_of_kovari_and_fritz():
    """Problem 1 of the verification manual of the slope wedge program (``KOVARI_FRITZ``): the FS
    of each symmetric wedge is the closed form of Kovari and Fritz (1976) (1e-9 relative); the
    manual reads them as FS ≈ 1 from its figure."""

    from ogr_coreblock.mechanics import block_equilibrium

    for dip, friction, _ in KOVARI_FRITZ:
        normals = -plane_normal([dip, dip], [141.0, 219.0]).vector
        result = block_equilibrium(normals, [1.0, 1.0], MC, _mohr_coulomb(0.0, friction), 0.0, 1000.0)
        expected = _kovari_fritz(normals, friction)
        assert abs(result.fs[0] - expected) <= 1e-9 * expected and abs(result.fs[0] - 1.0) < 0.01, dip


def test_the_static_wedges_of_kumsar_aydan_and_ulusay():
    """Verification manual of the slope wedge program, problems 2–4 (Kumsar, Aydan and Ulusay
    2000), printed to 4 decimals (±0.0001): wedge T30, joints 50/119 and 50/241, φ = 35°, FS
    1.6325; Ankara castle, 45/195 and 70/105, φ = 30°, FS 0.7123 (the paper measured 0.73); Dinar,
    75/33.5 and 75/248, φ = 40.8°, FS 2.0203. Without cohesion the FS does not depend on the size."""

    from ogr_coreblock.mechanics import block_equilibrium

    for joints, friction, fs in ((((50.0, 119.0), (50.0, 241.0)), 35.0, 1.6325),
                                 (((45.0, 195.0), (70.0, 105.0)), 30.0, 0.7123),
                                 (((75.0, 33.5), (75.0, 248.0)), 40.8, 2.0203)):
        normals = -plane_normal(*zip(*joints)).vector
        result = block_equilibrium(normals, [1.0, 1.0], MC, _mohr_coulomb(0.0, friction), 0.0, 1000.0)
        assert abs(result.fs[0] - fs) <= 0.0001, (joints, result.fs[0])


def test_the_default_wedge_of_the_slope_program():
    """The default project of the reference program for slopes (analysis of its interface,
    `../../SupraBlock/Referencias/`, `04`): joints 45/125 and 70/225, Mohr-Coulomb c = 0, φ = 35°,
    weight 6385.71 kN: FS 0.989 (±0.001), driving force 4212.42 kN and resisting force 4164.35 kN
    (±0.02 kN: the weight is printed to 0.01 kN)."""

    from ogr_coreblock.mechanics import block_equilibrium

    normals = -plane_normal([45.0, 70.0], [125.0, 225.0]).vector
    result = block_equilibrium(normals, [1.0, 1.0], MC, _mohr_coulomb(0.0, 35.0), 0.0, 6385.71)
    assert abs(result.fs[0] - 0.989) <= 0.001
    assert abs(result.driving_force[0] - 4212.42) <= 0.02 and abs(result.resisting_force[0] - 4164.35) <= 0.02


def test_the_worked_example_of_the_tunnel_theory_manual():
    """Theory manual of the reference program for tunnels, §7 (steps 1–7): the roof wedge of code
    ULL (3.375 m³, γ = 2.7 t/m³, three faces of 5.5114 m², φ = 35°, c = 0) with a bolt of 10 t up
    through its centre, passive with the cosine efficiency −b̂ · ŝ = 0.7071 (what spec 008 will
    give): falling FS 0.776, unsupported 0.700 and supported 0.933, which governs (±0.001); normal
    force with support 6.4434 − 5.0 = 1.4434 t (±2e-4: the manual multiplies by normals rounded to
    0.7071)."""

    from ogr_coreblock.mechanics import FsDefinition, block_equilibrium, sliding_direction

    up = plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector
    normals = code_half_spaces(up, np.zeros(3), 0b011).normals[0]
    weight, bolt = 2.7 * 3.375, np.array([0.0, 0.0, 1.0])
    s = sliding_direction(normals, weight).direction[0]
    efficiency = -bolt @ s
    assert abs(efficiency - 0.7071) < 1e-4
    result = block_equilibrium(normals, 5.5114, MC, _mohr_coulomb(0.0, 35.0), 0.0, weight,
                               passive=10.0 * efficiency * bolt)
    assert abs(result.fs_falling[0] - 0.776) <= 0.001
    assert abs(result.fs_unsupported[0] - 0.700) <= 0.001
    assert abs(result.fs_supported[0] - 0.933) <= 0.001
    assert result.governing[0] == FsDefinition.SUPPORTED and result.fs[0] == result.fs_supported[0]
    assert abs(result.normal_force[0, 0] - 1.4434) <= 2e-4


def test_the_simple_bolt_of_the_verification_manual_of_the_slope_wedge_program():
    """Verification manual of the slope wedge program, §2, problem 1: a vertical slope face 90/180
    of 10 m, upper face 0/180, joints 45/125 and 70/225 (φ = 35°, c = 0), γ = 0.027 MN/m³, and a
    bolt of «simple bolt force» 0.1 MN, passive, trend 0° plunge 0°: FS 1.014 (±0.001). The wedge
    of spec 004; without the bolt it would be 0.989."""

    from ogr_coreblock.mechanics import block_equilibrium

    wedge = _slope_wedge((45.0, 125.0), (70.0, 225.0), (0.0, 180.0), (90.0, 180.0), 10.0)
    assert wedge.valid[0]
    args = (wedge.face_normal[0, :2], wedge.face_area[0, :2], MC, _mohr_coulomb(0.0, 35.0), 0.0,
            27.0 * wedge.volume[0])
    bolt = 100.0 * line_vector(0.0, 0.0).vector[0]
    assert abs(block_equilibrium(*args, passive=bolt).fs[0] - 1.014) <= 0.001
    assert abs(block_equilibrium(*args).fs[0] - 0.989) <= 0.001


#: Verification manual of the slope wedge program, §1, problem 2 (tables 1.2.2–1.2.6): symmetric
#: wedges T27, T29, T30, T31 of joints (dip, 119) and (dip, 241), φ = 35°, and the horizontal seismic
#: coefficient, along the slope (trend 180°), that brings each to FS = 1 by the formula of Kumsar,
#: Aydan and Ulusay (2000).
KUMSAR_SEISMIC = ((46.4, 0.2709), (48.8, 0.2483), (50.0, 0.2365), (51.1, 0.2255))


def test_the_seismic_wedges_of_kumsar_aydan_and_ulusay():
    """Problem 2 (``KUMSAR_SEISMIC``): the FS with the seismic force is the formula of Kumsar et al.
    (2000) (1e-9 relative) and 1 to the digits of the printed coefficient (±0.001); problem 4
    (Dinar), k = 0.3303 horizontal along the trend of the sliding direction: FS 0.9872 (±0.0001)."""

    from ogr_coreblock.mechanics import block_equilibrium, sliding_direction

    for dip, k in KUMSAR_SEISMIC:
        normals = -plane_normal([dip, dip], [119.0, 241.0]).vector
        result = block_equilibrium(normals, [1.0, 1.0], MC, _mohr_coulomb(0.0, 35.0), 0.0, 1000.0, seismic=k,
                                   seismic_direction=[0.0, -1.0, 0.0])
        expected = _kovari_fritz(normals, 35.0, k)
        assert abs(result.fs[0] - expected) <= 1e-9 * expected and abs(result.fs[0] - 1.0) <= 0.001, dip
    normals = -plane_normal([75.0, 75.0], [33.5, 248.0]).vector
    s = sliding_direction(normals, 1000.0).direction[0]
    horizontal = np.array([s[0], s[1], 0.0])
    result = block_equilibrium(normals, [1.0, 1.0], MC, _mohr_coulomb(0.0, 40.8), 0.0, 1000.0, seismic=0.3303,
                               seismic_direction=horizontal)
    assert abs(result.fs[0] - 0.9872) <= 0.0001, result.fs[0]


def test_the_wedge_of_mount_mayuyama():
    """Verification manual of the slope wedge program, §1, problem 5 (Kumsar et al. 2000, case 5,
    table 1.5.2): joints 41/30 and 41/150 (φ = 35°, c = 0), weight 98870.95 MN and joint areas
    68404.636 and 69797.393 m² from its information view; the seismic force along the sliding
    direction and a water pressure u (MPa) on both joints, a force u · Aᵢ normal to each towards the
    block (spec 007 will give it). Static 1.9577; k = 0.3225 → 1.0822; u = 0.406 → 0.9608; k = 0.05
    and u = 0.3537 → 0.9678; k = 0.02 and u = 0.3414 → 1.0659 (±0.0001)."""

    from ogr_coreblock.mechanics import block_equilibrium

    normals = -plane_normal([41.0, 41.0], [30.0, 150.0]).vector
    inward = -normals
    areas, weight = np.array([68404.636, 69797.393]), 98870.95
    for k, u, fs in ((0.0, 0.0, 1.9577), (0.3225, 0.0, 1.0822), (0.0, 0.406, 0.9608), (0.05, 0.3537, 0.9678),
                     (0.02, 0.3414, 1.0659)):
        water = u * (areas[:, None] * inward).sum(axis=0)
        result = block_equilibrium(normals, areas, MC, _mohr_coulomb(0.0, 35.0), 0.0, weight, water, seismic=k)
        assert abs(result.fs[0] - fs) <= 0.0001, (k, u, result.fs[0])


def test_the_wedges_of_priest():
    """Verification manual of the slope wedge program, §1, problems 6 and 7 (Priest 1993, his two
    examples of tetrahedral blocks), with the wedge of spec 004 and a mean water pressure on each
    joint (a force u · Aᵢ normal to it towards the block). Problem 6: joints 47/203 (c = 10 kPa,
    φ = 40°, u = 5 kPa) and 52/287 (c = 20 kPa, φ = 35°, u = 15 kPa), upper face 5/225, slope face
    60/230, H = 6.7978 m, γ = 26 kN/m³ and a pylon of 180 kN along 168/70: slides on both, FS 1.4966,
    N 0.407 and 0.251 MN, D 0.893 MN, R 1.337 MN. Problem 7: joints 74/065 (c = 15 kPa, φ = 32°,
    u = 25 kPa) and 41/186 (c = 5 kPa, φ = 40°, u = 15 kPa), upper face 11/122, slope face 65/134,
    H = 6.8471 m, γ = 25 kN/m³: slides on joint 2, FS 0.8493, N 0 and 0.793 MN, D 1.117 MN,
    R 0.949 MN. FS ±0.0001, forces ±1 kN (printed in MN to 3 decimals)."""

    from ogr_coreblock.mechanics import FailureMode, block_equilibrium

    cases = (
        dict(planes=((47.0, 203.0), (52.0, 287.0), (5.0, 225.0), (60.0, 230.0)), height=6.7978, unit_weight=26.0,
             cohesion=(10.0, 20.0), friction=(40.0, 35.0), water=(5.0, 15.0), load=(180.0, 168.0, 70.0),
             mode=FailureMode.SLIDING_TWO, faces=(0, 1), fs=1.4966, normal=(407.0, 251.0), driving=893.0,
             resisting=1337.0),
        dict(planes=((74.0, 65.0), (41.0, 186.0), (11.0, 122.0), (65.0, 134.0)), height=6.8471, unit_weight=25.0,
             cohesion=(15.0, 5.0), friction=(32.0, 40.0), water=(25.0, 15.0), load=None,
             mode=FailureMode.SLIDING_ONE, faces=(1, -1), fs=0.8493, normal=(0.0, 793.0), driving=1117.0,
             resisting=949.0),
    )
    for case in cases:
        wedge = _slope_wedge(*case["planes"], case["height"])
        normals, areas = wedge.face_normal[0, :2], wedge.face_area[0, :2]
        active = (np.asarray(case["water"])[:, None] * areas[:, None] * -normals).sum(axis=0)
        if case["load"] is not None:
            force, trend, plunge = case["load"]
            active = active + force * line_vector(trend, plunge).vector[0]
        result = block_equilibrium(normals, areas, MC, _mohr_coulomb(case["cohesion"], case["friction"]), 0.0,
                                   case["unit_weight"] * wedge.volume[0], active)
        assert result.mode[0] == case["mode"] and tuple(result.faces[0]) == case["faces"], case["fs"]
        assert abs(result.fs[0] - case["fs"]) <= 0.0001, result.fs[0]
        assert np.allclose(result.normal_force[0], case["normal"], rtol=0, atol=1.0), result.normal_force
        assert abs(result.driving_force[0] - case["driving"]) <= 1.0
        assert abs(result.resisting_force[0] - case["resisting"]) <= 1.0


def test_the_support_pressures_of_the_starting_case_for_tunnels():
    """The starting case for tunnels (``TUNNEL``), wedges on flat faces, with the hand check of its
    analysis (`04`, «Presión de sostenimiento necesaria»): the pressure is passive and normal to the
    face. Wedge 3 (FS 1.059) needs none; wedge 6 on the vertical side wall of 70.39 m², facing the
    opening towards 135° (the tunnel trends 45°), 0.026 MPa and, with a design FS of 1.5, 0.042 MPa;
    the end wedges 9 and 10 on the vertical ends of 48.03 m², facing 45° and 225°, 0.005 MPa. The
    table prints MPa to 3 decimals: ±1 kPa."""

    from ogr_coreblock.mechanics import block_equilibrium

    def horizontal(trend):
        return line_vector(float(trend), 0.0).vector[0]

    for number, area, facing, design, pressure in ((3, 42.78, 135.0, 1.0, 0.0), (6, 70.39, 135.0, 1.0, 26.0),
                                                   (6, 70.39, 135.0, 1.5, 42.0), (9, 48.03, 45.0, 1.0, 5.0),
                                                   (10, 48.03, 225.0, 1.0, 5.0)):
        case = TUNNEL[number]
        result = block_equilibrium(_tunnel_normals(case["code"]), case["areas"], MC, TUNNEL_PARAMS, 0.0,
                                   case["weight"], exposed=area * horizontal(facing), design_fs=design)
        assert result.pressure_code[0] == 0, number
        assert abs(result.required_pressure[0] - pressure) <= 1.0, (number, design, result.required_pressure[0])
