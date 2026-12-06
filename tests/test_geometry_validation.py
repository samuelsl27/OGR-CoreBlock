# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004: blocks and block theory against EXTERNAL references (AGENTS.md, rule 1).

Each test names its source and its tolerance. Not to be changed to make a change pass
(AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import local_axes, plane_normal, vectors_to_local


# ------------------------------------------------------------ RF-11: half-space codes


def test_the_digits_of_brady_and_brown_2004():
    """Brady and Brown (2004), §9.2: «0 and 1 represent the upper and lower half-spaces», one digit
    per joint set in the order of the sets. The upper half-space of a joint is the side its upward
    normal points to: digit 0 keeps the block on that side, so its outward normal points down."""

    from ogr_coreblock.geometry import code_half_spaces

    up = plane_normal([30.0, 60.0, 20.0], [90.0, 45.0, 330.0]).vector
    result = code_half_spaces(up, np.zeros(3), 0b011)
    assert result.valid[0]
    outward_z = result.normals[0, :, 2]
    assert outward_z[0] < 0.0 < outward_z[1] and outward_z[2] > 0.0


def test_the_wedge_ull_of_the_theory_manual_of_the_tunnel_program():
    """Theory manual of the tunnel reference program, §7.2: a tunnel of axis 000/00 (x East, y up,
    z South) and the joints 45/000, 45/060, 45/300; the normals into the roof wedge of code ULL
    (011) are n1 = (0, 0.7071, −0.7071), n2 = (−0.6124, −0.7071, 0.3536), n3 = (0.6124, −0.7071,
    0.3536). Printed to 4 decimals: ±1e-4. The outward normals of the code are their opposites."""

    from ogr_coreblock.geometry import code_half_spaces

    up = plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector
    outward = code_half_spaces(up, np.zeros(3), 0b011).normals[0]
    inward = vectors_to_local(local_axes(0.0, 0.0).axes, -outward).vector
    printed = [(0.0, 0.7071, -0.7071), (-0.6124, -0.7071, 0.3536), (0.6124, -0.7071, 0.3536)]
    assert np.allclose(inward, printed, rtol=0, atol=1e-4), inward


# ------------------------------------------------------------ RF-13: finiteness and removability


def test_the_removable_roof_block_of_brady_and_brown_2004():
    """Brady and Brown (2004), §9.2, after Goodman and Shi (1985): a roof in rock with the joints
    30/90, 60/45 and 20/330; of the eight joint pyramids only JP 101 gives a removable block (JP and
    EP have no intersection), and none is tapered. Exact."""

    from ogr_coreblock.geometry import removability

    up = plane_normal([30.0, 60.0, 20.0], [90.0, 45.0, 330.0]).vector
    result = removability(np.broadcast_to(up, (8, 3, 3)), np.arange(8), [[0.0, 0.0, -1.0]])
    assert result.valid.all()
    assert result.removable.tolist() == [code == 0b101 for code in range(8)]
    assert result.finite.tolist() == result.removable.tolist()


# ------------------------------------------------------------ RF-2, RF-5: closed forms


def _part(normals, ds):
    from ogr_coreblock.geometry._hull import convex_part

    return convex_part(np.asarray(normals, dtype=float)[None], np.asarray(ds, dtype=float)[None])


def test_the_unit_cube():
    """Closed form: the unit cube has volume 1, faces of area 1 and its centroid at its centre."""

    normals = np.vstack([np.eye(3), -np.eye(3)])
    part = _part(normals, [1.0, 1.0, 1.0, 0.0, 0.0, 0.0])
    assert abs(part.volume[0] - 1.0) <= 1e-12
    assert np.allclose(part.face_area[0], 1.0, rtol=1e-12, atol=0)
    assert np.allclose(part.centroid[0], 0.5, rtol=0, atol=1e-12)


def test_the_regular_tetrahedron():
    """Closed form: the regular tetrahedron of vertices (1, 1, 1), (1, −1, −1), (−1, 1, −1),
    (−1, −1, 1) has edge a = 2√2, volume a³ / (6√2) = 8/3, faces of area √3 a² / 4 = 2√3 and its
    centroid at the origin; the face opposite a vertex v has outward normal −v and lies at the
    inradius a / (2√6) = 1/√3 from the centre."""

    corners = np.array([[1.0, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]])
    part = _part(-corners, np.full(4, 1.0))  # −v · x <= 1  ⇔  (−v / √3) · x <= 1 / √3
    assert abs(part.volume[0] - 8.0 / 3.0) <= 1e-12 * 8.0 / 3.0
    assert np.allclose(part.face_area[0], 2.0 * np.sqrt(3.0), rtol=1e-12, atol=0)
    assert np.allclose(part.centroid[0], 0.0, rtol=0, atol=1e-12)


def test_the_trirectangular_tetrahedron():
    """Closed form: the tetrahedron x, y, z >= 0, x/a + y/b + z/c <= 1 has volume abc/6, centroid
    (a, b, c)/4, right faces of areas ab/2, bc/2, ca/2 and an oblique face of area
    ½ √(a²b² + b²c² + c²a²)."""

    a, b, c = 2.0, 3.0, 5.0
    normals = [[-1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0], [1 / a, 1 / b, 1 / c]]
    part = _part(normals, [0.0, 0.0, 0.0, 1.0])
    assert abs(part.volume[0] - a * b * c / 6) <= 1e-12 * a * b * c / 6
    assert np.allclose(part.centroid[0], [a / 4, b / 4, c / 4], rtol=1e-12, atol=0)
    oblique = 0.5 * np.sqrt(a * a * b * b + b * b * c * c + c * c * a * a)
    assert np.allclose(part.face_area[0], [b * c / 2, c * a / 2, a * b / 2, oblique], rtol=1e-12, atol=0)


def test_the_cube_cut_through_its_centre():
    """Closed form: the cube [−½, ½]³ cut by x + y + z <= 0 keeps half its volume, 1/2, and the cut
    is the regular hexagon of side √2/2 and area (3√3/2)(√2/2)² = 3√3/4."""

    from ogr_coreblock.geometry import block, cut

    normals = np.vstack([np.eye(3), -np.eye(3)])
    halves = cut(normals, np.full(6, 0.5), [1.0, 1.0, 1.0], 0.0)
    result = block(halves.normals, halves.ds)
    assert abs(result.volume[0] - 0.5) <= 1e-12 * 0.5
    assert abs(result.face_area[0, 6] - 3.0 * np.sqrt(3.0) / 4.0) <= 1e-12 * 3.0 * np.sqrt(3.0) / 4.0
    faces = result.faces[0, 0, 6]
    assert (faces >= 0).sum() == 6


# ------------------------------------------------------------ RF-5, RF-6, RF-8: pyramids on a flat free face


def _roof_pyramid(dips, dip_directions, apex_height=2.0):
    """Three joints through the apex (0, 0, h), the block below them (digits 1), standing on the
    free face z >= 0."""

    from ogr_coreblock.geometry import block, code_half_spaces
    from ogr_coreblock.orientation import plane_equation

    up = plane_normal(dips, dip_directions).vector
    apex = np.array([0.0, 0.0, apex_height])
    planes = plane_equation(up, apex)
    joints = code_half_spaces(planes.normal, planes.d, 0b111)
    normals = np.vstack([joints.normals[0], [0.0, 0.0, -1.0]])
    ds = np.append(joints.ds[0], 0.0)
    return block(normals, ds)


def test_the_volume_of_a_pyramid_on_a_flat_free_face_in_infrablock_spec_005():
    """The analytical case of OGR InfraBlock, spec 005, «Validación numérica»: on a flat roof, the
    roof wedge is a pyramid whose base is its exposed face, so V = A · h / 3 with A the exposed area
    and h the apex height (1e-12 relative)."""

    from ogr_coreblock.geometry import apex_height

    result = _roof_pyramid([50.0, 65.0, 40.0], [10.0, 140.0, 255.0])
    assert result.valid[0]
    h = apex_height(result.vertices[:, 0], [[0.0, 0.0, -1.0]], [0.0]).height[0]
    area = result.face_area[0, 3]
    assert abs(result.volume[0] - area * h / 3.0) <= 1e-12 * result.volume[0]
    assert abs(h - 2.0) <= 1e-12 * 2.0


def test_three_joints_of_equal_dip_at_120_degrees_in_infrablock_spec_005():
    """Same source: three joints of equal dip β, 120° apart in dip direction, give an equilateral
    base and h = r · tan β, with r the radius of its inscribed circle (r = 2A / perimeter, the
    perimeter being the total trace of the joints on the base). 1e-12 relative."""

    from ogr_coreblock.geometry import trace_lengths

    beta = 55.0
    result = _roof_pyramid([beta] * 3, [30.0, 150.0, 270.0])
    traces = trace_lengths(result.edge_length, over=[False, False, False, True]).total[0, :3]
    assert np.allclose(traces, traces[0], rtol=1e-12, atol=0)  # equilateral
    r = 2.0 * result.face_area[0, 3] / traces.sum()
    assert abs(2.0 - r * np.tan(np.radians(beta))) <= 1e-12 * 2.0


# ------------------------------------------------------------ RF-5, RF-8: the example of the tunnel theory manual


def test_the_roof_wedge_of_the_example_of_the_tunnel_theory_manual():
    """Theory manual of the tunnel reference program, §7 and its figure 2: a 3 m × 3 m square
    tunnel of axis 000/00 and the joints 45/000, 45/060, 45/300; the roof wedge of code ULL (011),
    of maximum size, has volume 3.375 m³, joint faces of 5.5114 m² each, an exposed face of
    3.90 m² and an apex height of 2.60 m (printed to the digits given: half a unit of the last).

    The manual does not print the vertices. The wedge is built as the maximum block on the flat
    roof: the three joints through an apex above the roof, the block on the sides of its code, cut
    by the roof; its exposed triangle grows with the height of the apex, and the largest that fits
    in the roof is the one whose extent across the tunnel (East) is the 3 m of its width. The
    maximum block is not part of spec 004 (RF-14 withdrawn): here it is only the way to place the
    planes; what is checked are the measures."""

    from ogr_coreblock.geometry import apex_height, block, code_half_spaces, extent
    from ogr_coreblock.orientation import plane_equation

    up = plane_normal([45.0, 45.0, 45.0], [0.0, 60.0, 300.0]).vector
    roof = ([0.0, 0.0, -1.0], 0.0)  # the rock above the roof z = 0

    def wedge(height):
        planes = plane_equation(up, [0.0, 0.0, height])
        joints = code_half_spaces(planes.normal, planes.d, 0b011)
        return block(np.vstack([joints.normals[0], roof[0]]), np.append(joints.ds[0], roof[1]))

    def exposed_width(result):
        face = result.faces[0, 0, 3]
        return extent(result.vertices[0, 0][face[face >= 0]], [1.0, 0.0, 0.0]).length[0]

    trial = wedge(1.0)
    result = wedge(3.0 / exposed_width(trial))  # the extent is proportional to the height
    assert result.valid[0]
    assert abs(exposed_width(result) - 3.0) <= 1e-12
    assert abs(result.volume[0] - 3.375) <= 0.0005
    assert np.allclose(result.face_area[0, :3], 5.5114, rtol=0, atol=0.00005)
    assert abs(result.face_area[0, 3] - 3.90) <= 0.005
    height = apex_height(result.vertices[:, 0], [roof[0]], [roof[1]]).height[0]
    assert abs(height - 2.60) <= 0.005


# ------------------------------------------------------------ RF-5–RF-7, RF-20: slope wedges


def _slope_wedge(joint_1, joint_2, upper, face, height):
    """The tetrahedral slope wedge of Hoek and Bray (1981) as ORWA and the verification manual of
    the slope wedge program build it: the joints and the slope face through the toe (the origin),
    the block above both joints and behind the face, and the upper face through the point of the
    crest on joint 1, at the height H of the slope above the toe («vertical distance between the
    bottom of the wedge and crest on Joint Set 1», help of ORWA). Planes as (dip, dip direction);
    the half-spaces in the order joint 1, joint 2, upper face, slope face."""

    from ogr_coreblock.geometry import block

    n1, n2, nu, nf = plane_normal(*zip(joint_1, joint_2, upper, face)).vector
    crest = np.cross(nf, n1)
    crest = crest * height / crest[2]
    return block(np.array([-n1, -n2, nu, nf]), np.array([0.0, 0.0, nu @ crest, 0.0]))


def test_the_default_wedge_of_orwa():
    """ORWA (`../../SupraBlock/Referencias/Bibliografia/Otros_programas/ORWA/`), its default case:
    J1 45/105, J2 70/235, upper face 12/195, slope face 65/185, H = 33 m. Its report gives the
    volume 8262.822 m³ and the areas of J1 and J2, 1018.109 and 1026.010 m² (spec 004: ±0.05)."""

    result = _slope_wedge((45.0, 105.0), (70.0, 235.0), (12.0, 195.0), (65.0, 185.0), 33.0)
    assert result.valid[0]
    assert abs(result.volume[0] - 8262.8) <= 0.05
    assert abs(result.face_area[0, 0] - 1018.1) <= 0.05 and abs(result.face_area[0, 1] - 1026.0) <= 0.05


#: Verification manual of the slope wedge program (`../../SupraBlock/Referencias/Ejemplos/`), §1,
#: problems 5, 6 and 7 (results and side panel of each): the planes as (dip, dip direction), H, and
#: the volume, the areas of joint 1, joint 2, the slope face and the upper face, the length of the
#: line of intersection, the trace lengths and persistences of joints 1 and 2 and the intersection
#: angles J1&J2 (slope face), J1&Crest (slope face), J1&Crest (upper face), J2&Crest (slope face),
#: J2&Crest (upper face), J1&J2 (upper face). Printed to 3 decimals.
VERIFICATION = {
    5: dict(planes=((41.0, 30.0), (41.0, 150.0), (0.0, 91.0), (35.0, 91.0)), height=300.0,
            volume=3954837.930, areas=(68404.636, 69797.393, 79050.057, 39548.379), line=752.599,
            traces=(546.116, 542.810), persistence=(752.599, 752.599),
            angles=(32.231, 73.282, 61.000, 74.487, 59.000, 60.000)),
    6: dict(planes=((47.0, 203.0), (52.0, 287.0), (5.0, 225.0), (60.0, 230.0)), height=6.7978,
            volume=45.201, areas=(41.147, 20.428, 38.955, 21.242), line=10.875,
            traces=(10.040, 8.611), persistence=(10.875, 10.875),
            angles=(64.311, 50.895, 29.260, 64.794, 60.365, 90.375)),
    7: dict(planes=((74.0, 65.0), (41.0, 186.0), (11.0, 122.0), (65.0, 134.0)), height=6.8471,
            volume=81.741, areas=(34.393, 56.613, 30.012, 40.263), line=15.772,
            traces=(10.490, 11.260), persistence=(15.772, 15.772),
            angles=(51.420, 80.574, 73.643, 48.006, 63.377, 42.980)),
}


def test_the_wedges_of_the_verification_manual_of_the_slope_wedge_program():
    """Problems 5, 6 and 7 of the verification manual (see ``VERIFICATION``); problem 6 is the
    first example of Priest (1993) and problem 5 uses the equations of Kovari and Fritz (1976).
    The traces are the larger of each joint on the slope face and on the upper face (help of that
    program: «For a given joint the maximum … is used»). One unit of the last printed digit."""

    from ogr_coreblock.geometry import face_angle, trace_lengths

    for problem, case in VERIFICATION.items():
        result = _slope_wedge(*case["planes"], case["height"])
        unit = 1e-3
        assert result.valid[0], problem
        assert abs(result.volume[0] - case["volume"]) <= unit, (problem, result.volume[0])
        areas = result.face_area[0, [0, 1, 3, 2]]  # the manual gives the slope face before the upper face
        assert np.allclose(areas, case["areas"], rtol=0, atol=unit), (problem, areas)
        assert abs(result.edge_length[0, 0, 1] - case["line"]) <= unit, problem
        traces = trace_lengths(result.edge_length, over=[False, False, True, True]).longest[0, :2]
        assert np.allclose(traces, case["traces"], rtol=0, atol=unit), (problem, traces)
        assert np.allclose(result.persistence[0, :2], case["persistence"], rtol=0, atol=unit), problem
        j1, j2, upper, face = result.face_normal[0]
        angles = [face_angle(*planes).angle[0] for planes in
                  ((face, j1, j2), (face, j1, upper), (upper, j1, face), (face, j2, upper), (upper, j2, face),
                   (upper, j1, j2))]
        assert np.allclose(angles, case["angles"], rtol=0, atol=1e-3), (problem, angles)
