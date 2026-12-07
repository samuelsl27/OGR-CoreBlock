# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007: the water forces against external references («Validación numérica»; AGENTS.md,
rule 1), with the geometry of spec 004 and the equilibrium of spec 006.

Each test says its source and its tolerance, fixed by the digits the source prints. The reference
programs are not named (AGENTS.md, rule 9). A case given in MN and MPa, or in lb and ft, is computed
in those units: the forces are homogeneous in them. Not to be changed to make a change pass
(AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.geometry import block
from ogr_coreblock.mechanics import block_equilibrium
from ogr_coreblock.orientation import plane_normal
from ogr_coreblock.strength import StrengthModel
from ogr_coreblock.water import (face_polygons, linear_pressure, water_force, water_surface_pressure,
                                 water_table_pressure)

MC = StrengthModel.MOHR_COULOMB


def _at_vertices(polygons, pressure):
    """The nominal pressure of a model with a name at the vertices of polygons (N, F, K, 3)."""

    n, f, k, _ = polygons.shape
    return pressure(polygons.reshape(n, f * k, 3)).nominal.reshape(n, f, k)


def _faces_of(result):
    """The polygons of the faces of a block of one convex part, one per half-space."""

    return face_polygons(result.vertices, result.faces).polygons


# ------------------------------------------------------------ Hoek (2007): Sau Mau Ping

#: Hoek (2007), Practical Rock Engineering, «A slope stability problem in Hong Kong», figures 5–7
#: and the table of symbols: the overall slope, H = 60 m, ψf = 50°, ψp = 35°, γr = 0.027 MN/m³,
#: γw = 0.01 MN/m³, c = 0.1 MPa, φ = 35°, α = 0.08 g; with no tension crack and with one of the depth
#: of eq. 6, 90 % full (zw = 0.9 z), as in problem 1 of the verification manual of the reference
#: program for plane failure, which prints FS 0.8184254 and 1.0654738 from these equations.
H, PSI_F, PSI_P, GAMMA_R, GAMMA_W, COHESION, PHI, ALPHA = 60.0, 50.0, 35.0, 0.027, 0.01, 0.1, 35.0, 0.08


def _cot(degrees):
    return 1.0 / np.tan(np.radians(degrees))


def _slice(crack: bool):
    """The slice 1 m thick (0 <= x <= 1) of the plane failure, dipping North: the sliding plane and
    the slope face through the toe (the origin), the upper face at z = H and, if asked, the vertical
    tension crack at the distance b behind the crest (eq. 7). Half-spaces: sliding plane, slope face,
    upper face, the two sides and the crack."""

    up_p = plane_normal(PSI_P, 0.0).vector[0]
    up_f = plane_normal(PSI_F, 0.0).vector[0]
    normals = [-up_p, up_f, [0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [1.0, 0.0, 0.0]]
    ds = [0.0, 0.0, H, 0.0, 1.0]
    if crack:
        b = H * (np.sqrt(_cot(PSI_F) * _cot(PSI_P)) - _cot(PSI_F))
        crest = -H * _cot(PSI_F)  # y of the crest
        normals.append([0.0, -1.0, 0.0])
        ds.append(-(crest - b))
    return block(np.array(normals), np.array(ds))


def _hoek_fs(wedge, force):
    """The FS of spec 006 for the slice sliding on its plane, with α W horizontal out of the slope."""

    return block_equilibrium(wedge.face_normal[0, :1], wedge.face_area[0, :1], MC, [COHESION, PHI, 0.0, 0.0],
                             0.0, GAMMA_R * wedge.volume[0], force, seismic=ALPHA,
                             seismic_direction=[0.0, 1.0, 0.0])


def test_the_plane_failure_of_hoek_with_a_tension_crack():
    """Hoek (2007), figure 7, eq. 5–11: z, b, A and W of the slice from the geometry of spec 004, the
    water forces U = γw zw A / 2 on the sliding plane (linear from γw zw at the base of the crack to
    0 at the toe, through the four corners of the plane: RF-5) and V = γw zw² / 2 in the crack (a
    level zw above its base: RF-14) to 1e-10 of the equations, and FS 1.0654738 (±1e-7) with the
    equilibrium of spec 006."""

    z = H * (1.0 - np.sqrt(_cot(PSI_F) * np.tan(np.radians(PSI_P))))
    zw = 0.9 * z
    area = (H - z) / np.sin(np.radians(PSI_P))
    weight = GAMMA_R * H ** 2 / 2.0 * ((1.0 - (z / H) ** 2) * _cot(PSI_P) - _cot(PSI_F))
    wedge = _slice(crack=True)
    assert wedge.valid[0]
    assert abs(wedge.face_area[0, 0] - area) <= 1e-10 * area
    assert abs(GAMMA_R * wedge.volume[0] - weight) <= 1e-10 * weight
    assert abs(wedge.face_area[0, 5] - z) <= 1e-10 * z
    polygons = _faces_of(wedge)
    plane = polygons[0, 0]
    corners = plane[~np.isnan(plane).all(axis=1)]
    base = H - z
    values = np.where(corners[:, 2] > base / 2.0, GAMMA_W * zw, 0.0)  # the base of the crack, the toe
    nominal = np.zeros(polygons.shape[:-1])
    nominal[0, 0] = linear_pressure(plane, corners, values).nominal[0]
    nominal[0, 5] = water_table_pressure(polygons[0, 5], base + zw, unit_weight=GAMMA_W).nominal[0]
    wet = np.zeros((1, polygons.shape[1]), dtype=bool)
    wet[0, [0, 5]] = True
    water = water_force(polygons, nominal, wet=wet)
    assert water.valid[0]
    u, v = water.magnitude[0, 0], water.magnitude[0, 5]
    assert abs(u - GAMMA_W * zw * area / 2.0) <= 1e-10 * u
    assert abs(v - GAMMA_W * zw ** 2 / 2.0) <= 1e-10 * v
    assert np.allclose(water.force[0, 5], [0.0, v, 0.0], rtol=0.0, atol=1e-12)  # out of the slope
    fs = _hoek_fs(wedge, water.total[0]).fs[0]
    assert abs(fs - 1.0654738) <= 1e-7, fs


def test_the_plane_failure_of_hoek_without_a_tension_crack():
    """Hoek (2007), figure 6, eq. 1–4: the pressure grows from 0 at the toe and at the top of the
    plane to its largest at mid-height, so U = γw H² / (4 sin ψp) = 15.6910 MN (printed to 4
    decimals) and FS 0.8184254 (±1e-7). The bend at mid-height is given three ways: two polygons, one
    with the vertices where it bends first in the fan (RF-8), and as a function (RF-9, to its
    error)."""

    wedge = _slice(crack=False)
    area = H / np.sin(np.radians(PSI_P))
    assert abs(wedge.face_area[0, 0] - area) <= 1e-10 * area
    expected = GAMMA_W * H ** 2 / (4.0 * np.sin(np.radians(PSI_P)))
    assert abs(expected - 15.6910) <= 5e-5
    plane = _faces_of(wedge)[0, 0]
    real = plane[~np.isnan(plane).all(axis=1)]
    toe = real[real[:, 2] < H / 2.0]
    top = real[real[:, 2] > H / 2.0]
    toe, top = toe[np.argsort(toe[:, 0])], top[np.argsort(top[:, 0])]
    middle = (toe + top) / 2.0
    peak = GAMMA_W * H / 2.0
    # two polygons, the lower and the upper half
    halves = np.array([[toe[0], toe[1], middle[1], middle[0]], [middle[0], middle[1], top[1], top[0]]])
    two = water_force(halves, [[0.0, 0.0, peak, peak], [peak, peak, 0.0, 0.0]])
    # one hexagon whose fan starts on the line where the pressure bends
    hexagon = np.array([middle[0], toe[0], toe[1], middle[1], top[1], top[0]])
    one = water_force(hexagon[None], [[peak, 0.0, 0.0, peak, 0.0, 0.0]])
    # a function of points: γw min(z, H − z)
    function = water_force(plane[None], lambda p: GAMMA_W * np.minimum(p[..., 2], H - p[..., 2]), rel_tol=1e-6)
    for result in (two, one):
        assert result.valid[0] and abs(result.magnitude[0].sum() - expected) <= 1e-10 * expected
    assert function.valid[0]
    assert abs(function.magnitude[0, 0] - expected) <= max(function.error[0, 0], 1e-12) * expected
    assert abs(function.magnitude[0, 0] - expected) <= 1e-4 * expected
    direction = -wedge.face_normal[0, 0]  # into the block, whatever the order of the vertices
    fs = _hoek_fs(wedge, expected * direction).fs[0]
    assert abs(fs - 0.8184254) <= 1e-7, fs
    assert np.allclose(two.total[0], one.total[0], rtol=1e-12, atol=1e-12)
    assert abs(abs(two.total[0] @ direction) - expected) <= 1e-10 * expected


# ------------------------------------------------------------ Wyllie and Mah (2004), appendix III


def _wyllie_and_mah_wedge():
    """Wyllie and Mah (2004), appendix III, example: planes 1–5 (dip/dip direction) 45/105, 70/235,
    12/195, 65/185 and 70/165; H1 = 100 ft, L = 40 ft along the trace of plane 1 on the upper face.
    The toe at the origin; the block above planes 1 and 2, below 3, behind 4 and in front of the
    crack 5. Half-spaces in that order."""

    n1, n2, n3, n4, n5 = plane_normal([45.0, 70.0, 12.0, 65.0, 70.0], [105.0, 235.0, 195.0, 185.0, 165.0]).vector
    crest = np.cross(n4, n1)
    crest = crest * 100.0 / crest[2]
    trace = np.cross(n1, n3)
    trace = trace / np.linalg.norm(trace) * (-1.0 if np.cross(n1, n3) @ n4 > 0.0 else 1.0)
    crack = crest + 40.0 * trace
    return block(np.array([-n1, -n2, n3, n4, -n5]), np.array([0.0, 0.0, n3 @ crest, 0.0, -n5 @ crack]))


def test_the_wet_wedge_of_wyllie_and_mah():
    """Wyllie and Mah (2004), appendix III, example (1a): γ = 160 lb/ft³, c₁ = 500 and c₂ = 1000
    lb/ft², φ₁ = 20° and φ₂ = 30°, the average pressure u₁ = u₂ = u₅ = 1084.3 lb/ft² (eq. III.59) on
    the joints and in the crack (RF-1): their areas, the weight, V = 2.0023·10⁶ lb, N1 =
    1.5171·10⁷ lb, N2 = 5.7892·10⁶ lb, S = 1.5886·10⁷ lb, Q = 1.8075·10⁷ lb (±0.05 %) and FS 1.1378
    (±0.0001)."""

    wedge = _wyllie_and_mah_wedge()
    assert wedge.valid[0]
    for got, printed in zip(wedge.face_area[0, [0, 1, 4]], (5565.01, 6428.1, 1846.6)):
        assert abs(got - printed) <= 5e-4 * printed, (got, printed)
    weight = 160.0 * wedge.volume[0]
    assert abs(weight - 2.8272e7) <= 5e-4 * 2.8272e7
    polygons = _faces_of(wedge)
    wet = np.array([[True, True, False, False, True]])
    water = water_force(polygons, 1084.3, wet=wet)
    assert abs(water.magnitude[0, 4] - 2.0023e6) <= 5e-4 * 2.0023e6
    result = block_equilibrium(wedge.face_normal[0, :2], wedge.face_area[0, :2], MC,
                               [[500.0, 20.0, 0.0, 0.0], [1000.0, 30.0, 0.0, 0.0]], 0.0, weight, water.total[0])
    for got, printed in ((result.normal_force[0, 0], 1.5171e7), (result.normal_force[0, 1], 5.7892e6),
                         (result.driving_force[0], 1.5886e7), (result.resisting_force[0], 1.8075e7)):
        assert abs(got - printed) <= 5e-4 * printed, (got, printed)
    assert abs(result.fs[0] - 1.1378) <= 1e-4, result.fs[0]


def test_the_dry_wedge_of_wyllie_and_mah_follows_their_own_equations():
    """Example (1b), dry (spec 007, «Decisiones», an anomaly of the source reported): the book prints
    N1 = 2.2565·10⁷ and N2 = 1.3853·10⁷ lb and FS 1.7360, but its eq. for contact on both planes
    with its printed coefficients, N1 = ρ W kz and N2 = μ W lz (ρ = μ = 1.03554, kz = 0.77047,
    lz = 0.47302), gives 2.2557·10⁷ and 1.3849·10⁷ lb, which is what the equilibrium of spec 006 gives
    (to the 5 digits of the coefficients); its FS is then 1.7356, 4·10⁻⁴ below the printed one."""

    wedge = _wyllie_and_mah_wedge()
    weight = 160.0 * wedge.volume[0]
    result = block_equilibrium(wedge.face_normal[0, :2], wedge.face_area[0, :2], MC,
                               [[500.0, 20.0, 0.0, 0.0], [1000.0, 30.0, 0.0, 0.0]], 0.0, weight)
    assert abs(result.normal_force[0, 0] - 1.03554 * weight * 0.77047) <= 5e-5 * result.normal_force[0, 0]
    assert abs(result.normal_force[0, 1] - 1.03554 * weight * 0.47302) <= 5e-5 * result.normal_force[0, 1]
    assert abs(result.fs[0] - 1.7360) <= 5e-4, result.fs[0]


# ------------------------------------------------------------ the verification manual of the slope wedge program

#: Verification manual of the reference program for wedges in slopes
#: (`../../SupraBlock/Referencias/Ejemplos/`), §3 (ponded water): joints 55/320 and 50/50, slope
#: face 60/0 of height 10 m, upper face 20/0, γ = 0.026 MN/m³, γw = 0.00981 MN/m³, φ = 35°; in MN,
#: MPa and m.
GAMMA, GAMMA_PONDED = 0.026, 0.00981


def _ponded_wedge():
    """The tetrahedral wedge of the manual, built as for ORWA in spec 006: the joints and the slope
    face through the toe, the upper face through the crest of joint 1 at 10 m. Half-spaces: joint 1,
    joint 2, upper face, slope face. Also the upper face and slope face as planes n · x = d (upward
    normals) for the water surface of the ground."""

    n1, n2, nu, nf = plane_normal([55.0, 50.0, 20.0, 60.0], [320.0, 50.0, 0.0, 0.0]).vector
    crest = np.cross(nf, n1)
    crest = crest * 10.0 / crest[2]
    wedge = block(np.array([-n1, -n2, nu, nf]), np.array([0.0, 0.0, nu @ crest, 0.0]))
    return wedge, (nu, nu @ crest), (nf, 0.0)


def _elevation(plane, points):
    """The z of the plane n · x = d above the x, y of the points."""

    normal, d = plane
    return (d - normal[0] * points[..., 0] - normal[1] * points[..., 1]) / normal[2]


def _ponded(pond, full, cohesion=0.0, tension=0.0):
    """The wedge of the manual with ponded water to ``pond`` m above the toe on its free faces and,
    if ``full``, its joints full: their water surface is the ground (slope face and upper face) or
    the pond where it is higher («pervious» faces, RF-3 through RF-4). Its water force and its
    equilibrium."""

    wedge, upper, face = _ponded_wedge()
    polygons = _faces_of(wedge)
    on_free = water_force(polygons, _at_vertices(polygons, lambda p: water_table_pressure(p, pond,
                                                                                         unit_weight=GAMMA_PONDED)),
                          wet=[[False, False, True, True]])

    def joints(points):
        flat = points.reshape(points.shape[0], -1, 3)
        surface = np.maximum(np.minimum(_elevation(upper, flat), _elevation(face, flat)), pond)
        return water_surface_pressure(flat, surface, unit_weight=GAMMA_PONDED).nominal.reshape(points.shape[:-1])

    total = on_free.total[0]
    if full:
        in_joints = water_force(polygons, joints, wet=[[True, True, False, False]], rel_tol=1e-6)
        assert in_joints.valid[0]
        total = total + in_joints.total[0]
    params = [[cohesion, 35.0, tension, 0.0]] * 2
    result = block_equilibrium(wedge.face_normal[0, :2], wedge.face_area[0, :2], MC, params, 0.0,
                               GAMMA * wedge.volume[0], total)
    return wedge, on_free, result


#: a water force that is zero but for the rounding of the vertices of the faces (MN; the forces of
#: the manual are ~1 MN)
ZERO_FORCE = 1e-12


def test_the_ponded_wedge_of_the_slope_verification_manual():
    """Problem 1: the slope face, 58.438 m², under 10 m of ponded water: 0.0981 MPa at the toe,
    1.9109 MN into the wedge; driving force 1.916 → 1.359 MN, resisting force 1.766 → 3.309 MN and
    FS 0.9218 → 2.4348 (printed to the last digit). The manual prints the inward normal of the face
    60/0 as (0, −0.8663, −0.5): it is (0, −cos 30°, −sin 30°) = (0, −0.8660, −0.5), a slip of the
    print that its own product −0.557 MN does not have.

    Without water, and on the upper face above the pond, the force is zero up to the rounding of the
    vertices: the toe (z = 0) and the crest (z = 10) come out of cutting planes and may lie 1e-16 m
    below the level on some processors, which leaves ~1e-51 MN; hence ``ZERO_FORCE``, not ``== 0``."""

    wedge, dry_water, dry = _ponded(0.0, False)
    _, ponded_water, ponded = _ponded(10.0, False)
    assert abs(wedge.face_area[0, 3] - 58.438) <= 5e-4
    assert dry_water.magnitude[0].sum() <= ZERO_FORCE
    assert abs(ponded_water.max_pressure[0, 3] - 0.0981) <= 5e-5
    assert abs(ponded_water.magnitude[0, 3] - 1.9109) <= 5e-5
    inward = [0.0, -np.cos(np.radians(30.0)), -0.5]
    assert np.allclose(ponded_water.force[0, 3] / ponded_water.magnitude[0, 3], inward, rtol=0.0, atol=1e-12)
    assert abs(dry.driving_force[0] - ponded.driving_force[0] - 0.557) <= 5e-4
    assert ponded_water.magnitude[0, 2] <= ZERO_FORCE  # the upper face is above the pond
    assert abs(dry.driving_force[0] - 1.916) <= 5e-4 and abs(ponded.driving_force[0] - 1.359) <= 5e-4
    assert abs(dry.resisting_force[0] - 1.766) <= 5e-4 and abs(ponded.resisting_force[0] - 3.309) <= 5e-4
    assert abs(dry.fs[0] - 0.9218) <= 1e-4 and abs(ponded.fs[0] - 2.4348) <= 1e-4


#: Problems 2 (c = 0) and 3 (c = σt = 0.02 MPa): FS with ponded water at 0, 5, 10 and 15 m and the
#: joints dry (0 % filled) or full (100 %), the faces pervious, as the manual prints them.
PONDED = {
    (0.0, 0.0): ((0.9218, 1.0610, 2.4348, 5.8483), (0.2763, 0.3165, 0.7128, 0.9218)),
    (0.02, 0.02): ((2.1388, 2.3239, 4.1504, 7.8026), (1.4933, 1.5793, 2.4284, 2.8761)),
}


def test_the_ponded_and_full_wedges_of_the_slope_verification_manual():
    """Problems 2 and 3: the 16 FS (±0.0001). With the joints full the water surface bends along the
    crest and at the pond: the joints are integrated as a function (RF-4, RF-9)."""

    for (cohesion, tension), by_filling in PONDED.items():
        for full, values in zip((False, True), by_filling):
            for pond, printed in zip((0.0, 5.0, 10.0, 15.0), values):
                fs = _ponded(pond, full, cohesion, tension)[2].fs[0]
                assert abs(fs - printed) <= 1e-4, (cohesion, full, pond, fs, printed)


def test_the_average_water_pressures_of_priest():
    """§1, problems 6 and 7 of the same manual (Priest 1993): the average pressure on each joint
    times its printed area gives the printed water force, 0.206, 0.306, 0.860 and 0.849 MN
    (±0.001 MN; RF-1 on a polygon of that area)."""

    for pressure, area, printed in ((0.005, 41.147, 0.206), (0.015, 20.428, 0.306), (0.025, 34.393, 0.860),
                                    (0.015, 56.613, 0.849)):
        side = np.sqrt(area)
        square = np.array([[0.0, 0.0, 0.0], [side, 0.0, 0.0], [side, side, 0.0], [0.0, side, 0.0]])
        result = water_force(square[None], pressure)
        assert abs(result.magnitude[0, 0] - printed) <= 1e-3 and abs(result.mean_pressure[0, 0] - pressure) < 1e-15
