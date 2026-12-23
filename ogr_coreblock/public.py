# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The public interface of OGR CoreBlock, declared in one place (spec 001, RF-7).

What OGR SupraBlock and OGR InfraBlock may use is what this table lists;
anything else may change without notice. A change to an entry follows the
versioning rule of AGENTS.md («Un núcleo y dos programas», rule 5).

Every calculation works in batches (AGENTS.md, rule 3): it takes arrays of N
cases and returns arrays whose first dimension is N, so one block and ten
thousand samples are the same call. Its entry carries an example of ONE case
(a function of a ``numpy.random.Generator`` that returns its positional
arguments); ``tests/test_package.py`` stacks examples into batches and
checks the batch gives, case by case, what the cases give one at a time.

Each spec that adds a public name adds its entry here, in the same task.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import numpy as np

#: calculation: a function over batches; type: a class or a data structure; constant: a value
KINDS = ("calculation", "type", "constant")


@dataclass(frozen=True)
class Entry:
    """One public name: its full dotted path, its kind and, for a calculation, one case."""

    name: str
    kind: str
    example: Callable[[Any], tuple] | None = None


def _random_tetrahedron(rng):
    """One case of a block (spec 004): the four outward normals of a regular tetrahedron about the
    origin, shaken, and their distances. Nearly always bounded."""

    corners = np.array([[1.0, 1.0, 1.0], [1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]])
    return -corners + rng.normal(scale=0.2, size=(4, 3)), rng.uniform(0.5, 2.0, 4)


def _random_axes(rng):
    """One case of local axes (spec 002, RF-18), for the examples of the functions that take them."""

    from ogr_coreblock.orientation import local_axes

    return local_axes(rng.uniform(0.0, 360.0), rng.uniform(0.0, 90.0)).axes[0]


def _random_joint_set(rng):
    """One set of 12 joints (spec 011): their planes about a mean, their quantities (0 to 3, at least
    one that counts) and their Terzaghi weights."""

    quantity = rng.integers(0, 4, 12).astype(float)
    quantity[0] = 1.0
    return (rng.uniform(20.0, 60.0, 12), rng.uniform(80.0, 140.0, 12), quantity, rng.uniform(1.0, 3.0, 12))


def _random_traverse_pole(rng):
    """One pole and its traverse (spec 011): a plane, the kind of traverse (a line or a plane), its
    orientation and a minimum bias angle."""

    kind = int(rng.integers(1, 3))
    orientation = [rng.uniform(0.0, 360.0), rng.uniform(-90.0, 90.0)] if kind == 1 else         [rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0)]
    return rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0), kind, np.array(orientation), rng.uniform(5.0, 25.0)


def _random_joint(rng):
    """One case of a joint property (spec 005): a model, its four parameters within range and a
    waviness angle."""

    model = int(rng.integers(1, 4))
    params = {
        1: [rng.uniform(0.0, 50.0), rng.uniform(0.0, 60.0), rng.uniform(0.0, 50.0), 0.0],
        2: [rng.uniform(0.0, 20.0), rng.uniform(1e3, 1e5), rng.uniform(15.0, 40.0), 0.0],
        3: [rng.uniform(0.0, 2.0), rng.uniform(0.3, 1.5), rng.uniform(0.0, 10.0), rng.uniform(0.0, 20.0)],
    }[model]
    return model, np.array(params), rng.uniform(0.0, 20.0)


def _random_forces(rng):
    """One case of the faces and forces of a block (spec 006): three outward normals at random, a
    weight and another active force."""

    return rng.normal(size=(3, 3)), rng.uniform(0.0, 2000.0), rng.normal(scale=300.0, size=3)


def _random_block(rng):
    """One case of the equilibrium of a block (spec 006): three faces with their areas and joint
    properties, a weight and the active and passive forces."""

    normals, weight, active = _random_forces(rng)
    joints = [_random_joint(rng) for _ in range(3)]
    model, params, waviness = (np.array([joint[i] for joint in joints]) for i in range(3))
    return (normals, rng.uniform(0.0, 50.0, 3), model, params, waviness, weight, active,
            rng.normal(scale=100.0, size=3))


def _random_polygons(rng, f=2, k=4):
    """One case of the faces of spec 007: F convex polygons of K vertices on random planes (the
    vertices round a circle at sorted angles), and a nominal pressure at their vertices that is
    negative on some of them."""

    polygons = []
    for _ in range(f):
        angles = np.sort(rng.uniform(0.0, 2.0 * np.pi, k))
        flat = np.stack([np.cos(angles), np.sin(angles), np.zeros(k)], axis=1) * rng.uniform(1.0, 10.0)
        turn = np.linalg.qr(rng.normal(size=(3, 3)))[0]
        polygons.append(flat @ turn.T + rng.uniform(-20.0, 20.0, 3))
    return np.array(polygons), rng.uniform(-30.0, 100.0, (f, k))


def _random_faces(rng):
    """One case of the faces of a block of spec 004: the vertices and faces of a random tetrahedron."""

    from ogr_coreblock.geometry import block

    result = block(*_random_tetrahedron(rng))
    return result.vertices[0], result.faces[0]



def _random_bolt_property(rng, m=3, k=4):
    """One case of the properties of m bolts (spec 008): a type each (any of the seven), parameters
    within range, and a user table of k growing distances (with a row of padding)."""

    kind = rng.integers(1, 8, size=m)
    params = rng.uniform(0.0, 300.0, (m, 6))
    params[:, 4] = rng.uniform(0.0, 12.0, m)
    table = np.full((m, k, 2), np.nan)
    table[:, :-1, 0] = np.cumsum(rng.uniform(0.5, 3.0, (m, k - 1)), axis=1) - 0.5
    table[:, :-1, 1] = rng.uniform(0.0, 200.0, (m, k - 1))
    return kind, params, table


def _random_capacity(rng, m=3):
    """One case of the capacity of m bolts (spec 008): their property, Lw, La and L."""

    kind, params, table = _random_bolt_property(rng, m)
    length = rng.uniform(2.0, 10.0, m)
    anchored = length * rng.uniform(0.0, 1.0, m)
    inside = (length - anchored) * rng.uniform(0.0, 1.0, m)
    return kind, params, inside, anchored, length, table


def _random_diagram(rng, k=5):
    """One case of a force diagram (spec 008): one bolt property, its length and k distances on it."""

    kind, params, table = _random_bolt_property(rng, 1)
    length = rng.uniform(2.0, 10.0)
    return kind[0], params[0], length, np.sort(rng.uniform(0.0, length, k)), table[0]


def _random_bolt_drawing(rng):
    """One case of a bolt diagram in space (spec 008): its property, its two ends, three axes and its table."""

    kind, params, table = _random_bolt_property(rng, 1)
    return kind[0], params[0], rng.uniform(-5.0, 5.0, 3), rng.uniform(6.0, 9.0, 3), rng.normal(size=(3, 3)), table[0]


def _random_bolt_forces(rng, m=3):
    """One case of the forces of m bolts (spec 008): their capacity case, their directions, the
    normals of the joints they leave by and the direction of movement of the block."""

    kind, params, inside, anchored, length, table = _random_capacity(rng, m)
    movement = rng.normal(size=3)
    return (kind, params, inside, anchored, length, rng.normal(size=(m, 3)), rng.normal(size=(m, 3)),
            movement / np.linalg.norm(movement), table)


def _random_block_faces(rng):
    """One case of the faces of a block of spec 004 (spec 008): the normals, areas and edge lengths of
    a random tetrahedron."""

    from ogr_coreblock.geometry import block

    result = block(*_random_tetrahedron(rng))
    return result.face_normal[0], result.face_area[0], result.edge_length[0]


def _random_shotcrete(rng):
    """One case of shotcrete on a block (spec 008): its faces, their kinds, which have shotcrete and
    the properties of each."""

    return (*_random_block_faces(rng), rng.integers(0, 2, 4), rng.integers(0, 2, 4).astype(bool),
            rng.uniform(0.05, 0.3, 4), rng.uniform(500.0, 2000.0, 4), rng.uniform(22.0, 26.0, 4))


def _random_pressure(rng):
    """One case of a support pressure on a block (spec 008): its faces, a pressure and a direction
    for each (half of them along the normal)."""

    normals, areas, _ = _random_block_faces(rng)
    direction = rng.normal(size=(4, 3))
    direction[rng.integers(0, 2, 4).astype(bool)] = np.nan
    return normals, areas, rng.uniform(0.0, 100.0, 4), direction

def _random_factors(rng):
    """One case of the partial factors of a design standard (spec 009): fifteen factors around 1, the
    favourable variable one in [0, 1)."""

    factors = rng.uniform(0.8, 1.6, 15)
    factors[3] = rng.uniform(0.0, 1.0)
    return factors

def _random_distribution(rng):
    """One case of a distribution (spec 010): any of the eight kinds, a mean in [1, 10], a deviation and
    relative limits that usually define it (sometimes not: a batch must keep each case's code)."""

    mean = rng.uniform(1.0, 10.0)
    return (rng.integers(1, 9),
            np.array([mean, rng.uniform(0.1, 1.0), rng.uniform(0.0, 3.0), rng.uniform(0.0, 3.0)]))

def _random_results(rng, n=12):
    """One set of n results of blocks (spec 010): factors of safety around 1, some infinitely stable
    and some invalid, with their valid flags."""

    fs = rng.lognormal(0.1, 0.4, n)
    fs[rng.random(n) < 0.15] = np.inf
    return fs, rng.random(n) > 0.15

def _random_conversion(rng):
    """One value to convert (spec 012): any quantity, any system and, now and then, a power other than
    1 (a compound unit)."""

    power = 1.0 if rng.random() < 0.5 else rng.uniform(-1.0, 2.0)
    return rng.uniform(-1e3, 1e3), rng.integers(1, 14), rng.integers(1, 7), power

def _random_scaling(rng):
    """One block to scale (spec 013): a random tetrahedron, a centre near its middle, a limit of
    persistence per face, of volume and of extent (some absent), a unit weight and a direction."""

    normals, ds = _random_tetrahedron(rng)
    persistence = rng.uniform(0.5, 4.0, 4)
    persistence[rng.random(4) < 0.5] = np.nan
    return (normals, ds, rng.normal(scale=0.1, size=3), np.full(4, np.nan), persistence,
            rng.uniform(0.05, 3.0), np.nan, np.nan, np.nan, rng.uniform(0.5, 4.0), rng.uniform(20.0, 30.0),
            rng.normal(size=3))

#: The public interface, by spec.
PUBLIC: tuple[Entry, ...] = (
    # spec 002: orientations of planes and lines
    Entry("ogr_coreblock.orientation.Code", "type"),
    Entry("ogr_coreblock.orientation.AzimuthResult", "type"),
    Entry("ogr_coreblock.orientation.AngleResult", "type"),
    Entry("ogr_coreblock.orientation.normalize_azimuth", "calculation",
          lambda rng: (rng.uniform(-720.0, 720.0),)),
    Entry("ogr_coreblock.orientation.azimuth_difference", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0), rng.uniform(0.0, 360.0))),
    Entry("ogr_coreblock.orientation.opposite_azimuth", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0),)),
    Entry("ogr_coreblock.orientation.VectorResult", "type"),
    Entry("ogr_coreblock.orientation.PlaneResult", "type"),
    Entry("ogr_coreblock.orientation.plane_normal", "calculation",
          lambda rng: (rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0))),
    Entry("ogr_coreblock.orientation.plane_from_normal", "calculation",
          lambda rng: (rng.normal(size=3),)),
    Entry("ogr_coreblock.orientation.LineResult", "type"),
    Entry("ogr_coreblock.orientation.line_vector", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0), rng.uniform(-90.0, 90.0))),
    Entry("ogr_coreblock.orientation.line_from_vector", "calculation",
          lambda rng: (rng.normal(size=3),)),
    Entry("ogr_coreblock.orientation.to_lower_hemisphere", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0), rng.uniform(-90.0, 90.0))),
    Entry("ogr_coreblock.orientation.pole_from_plane", "calculation",
          lambda rng: (rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0))),
    Entry("ogr_coreblock.orientation.plane_from_pole", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0), rng.uniform(-90.0, 90.0))),
    Entry("ogr_coreblock.orientation.strike_from_dip_direction", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0),)),
    Entry("ogr_coreblock.orientation.dip_direction_from_strike", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0),)),
    Entry("ogr_coreblock.orientation.apply_declination", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0), rng.uniform(-30.0, 30.0))),
    Entry("ogr_coreblock.orientation.ON_PLANE_TOL_M", "constant"),
    Entry("ogr_coreblock.orientation.PlaneEquationResult", "type"),
    Entry("ogr_coreblock.orientation.ProjectionResult", "type"),
    Entry("ogr_coreblock.orientation.plane_equation", "calculation",
          lambda rng: (rng.normal(size=3), rng.uniform(-50.0, 50.0, 3))),
    Entry("ogr_coreblock.orientation.normal_towards", "calculation",
          lambda rng: (rng.normal(size=3), rng.uniform(-5.0, 5.0), rng.uniform(-50.0, 50.0, 3))),
    Entry("ogr_coreblock.orientation.project_on_plane", "calculation",
          lambda rng: (rng.normal(size=3), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.apparent_dip", "calculation",
          lambda rng: (rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0), rng.uniform(0.0, 360.0))),
    Entry("ogr_coreblock.orientation.DEFAULT_TOL_DEG", "constant"),
    Entry("ogr_coreblock.orientation.IntersectionResult", "type"),
    Entry("ogr_coreblock.orientation.intersection_line", "calculation",
          lambda rng: (rng.normal(size=3), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.PointResult", "type"),
    Entry("ogr_coreblock.orientation.three_plane_point", "calculation",
          lambda rng: (rng.normal(size=(3, 3)), rng.uniform(-50.0, 50.0, 3))),
    Entry("ogr_coreblock.orientation.angle_between_planes", "calculation",
          lambda rng: (rng.normal(size=3), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.angle_between_lines", "calculation",
          lambda rng: (rng.normal(size=3), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.angle_line_plane", "calculation",
          lambda rng: (rng.normal(size=3), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.AxesResult", "type"),
    Entry("ogr_coreblock.orientation.local_axes", "calculation",
          lambda rng: (rng.uniform(0.0, 360.0), rng.uniform(0.0, 90.0))),
    Entry("ogr_coreblock.orientation.vectors_to_local", "calculation",
          lambda rng: (_random_axes(rng), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.vectors_to_global", "calculation",
          lambda rng: (_random_axes(rng), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.points_to_local", "calculation",
          lambda rng: (_random_axes(rng), rng.uniform(-50.0, 50.0, 3), rng.uniform(-50.0, 50.0, 3))),
    Entry("ogr_coreblock.orientation.points_to_global", "calculation",
          lambda rng: (_random_axes(rng), rng.uniform(-50.0, 50.0, 3), rng.uniform(-50.0, 50.0, 3))),
    Entry("ogr_coreblock.orientation.TensorResult", "type"),
    Entry("ogr_coreblock.orientation.tensors_to_local", "calculation",
          lambda rng: (_random_axes(rng), rng.normal(size=(3, 3)))),
    Entry("ogr_coreblock.orientation.tensors_to_global", "calculation",
          lambda rng: (_random_axes(rng), rng.normal(size=(3, 3)))),
    Entry("ogr_coreblock.orientation.planes_to_local", "calculation",
          lambda rng: (_random_axes(rng), rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0))),
    Entry("ogr_coreblock.orientation.planes_from_local", "calculation",
          lambda rng: (_random_axes(rng), rng.normal(size=3))),
    Entry("ogr_coreblock.orientation.lines_to_local", "calculation",
          lambda rng: (_random_axes(rng), rng.uniform(0.0, 360.0), rng.uniform(-90.0, 90.0))),
    Entry("ogr_coreblock.orientation.lines_from_local", "calculation",
          lambda rng: (_random_axes(rng), rng.normal(size=3))),
    # spec 003: the stereonet
    Entry("ogr_coreblock.orientation.DiscPointResult", "type"),
    Entry("ogr_coreblock.orientation.DiscLineResult", "type"),
    Entry("ogr_coreblock.orientation.CurveResult", "type"),
    Entry("ogr_coreblock.orientation.CircleResult", "type"),
    Entry("ogr_coreblock.orientation.NetResult", "type"),
    Entry("ogr_coreblock.orientation.SegmentResult", "type"),
    Entry("ogr_coreblock.orientation.project", "calculation", lambda rng: (rng.normal(size=3),)),
    Entry("ogr_coreblock.orientation.unproject", "calculation", lambda rng: (rng.uniform(-1.2, 1.2, 2),)),
    Entry("ogr_coreblock.orientation.great_circle", "calculation", lambda rng: (rng.normal(size=3),)),
    Entry("ogr_coreblock.orientation.great_circle_arc", "calculation", lambda rng: (rng.normal(size=3),)),
    Entry("ogr_coreblock.orientation.small_circle", "calculation",
          lambda rng: (rng.normal(size=3), rng.uniform(0.0, 180.0))),
    Entry("ogr_coreblock.orientation.small_circle_arc", "calculation",
          lambda rng: (rng.normal(size=3), rng.uniform(0.0, 180.0))),
    Entry("ogr_coreblock.orientation.friction_cone", "calculation", lambda rng: (rng.uniform(0.0, 90.0),)),
    Entry("ogr_coreblock.orientation.net", "calculation", lambda rng: (rng.normal(size=3),)),
    Entry("ogr_coreblock.orientation.border_point", "calculation", lambda rng: (rng.uniform(0.0, 360.0),)),
    Entry("ogr_coreblock.orientation.azimuth_line", "calculation", lambda rng: (rng.uniform(0.0, 360.0),)),
    # spec 004: blocks
    Entry("ogr_coreblock.geometry.FaceKind", "type"),
    Entry("ogr_coreblock.geometry.BlockLayout", "type"),
    Entry("ogr_coreblock.geometry.PyramidResult", "type"),
    Entry("ogr_coreblock.geometry.pyramid", "calculation", lambda rng: (rng.normal(size=(3, 3)),)),
    Entry("ogr_coreblock.geometry.DigitsResult", "type"),
    Entry("ogr_coreblock.geometry.CodeNumberResult", "type"),
    Entry("ogr_coreblock.geometry.HalfSpacesResult", "type"),
    Entry("ogr_coreblock.geometry.code_digits", "calculation", lambda rng: (rng.integers(0, 8),)),
    Entry("ogr_coreblock.geometry.code_number", "calculation", lambda rng: (rng.integers(0, 2, size=3),)),
    Entry("ogr_coreblock.geometry.code_half_spaces", "calculation",
          lambda rng: (rng.normal(size=(3, 3)), rng.uniform(-5.0, 5.0, 3), rng.integers(0, 8))),
    Entry("ogr_coreblock.geometry.RemovabilityResult", "type"),
    Entry("ogr_coreblock.geometry.removability", "calculation",
          lambda rng: (rng.normal(size=(3, 3)), rng.integers(0, 8), rng.normal(size=(1, 3)))),
    Entry("ogr_coreblock.geometry.REL_TOL", "constant"),
    Entry("ogr_coreblock.geometry.BlockResult", "type"),
    Entry("ogr_coreblock.geometry.block", "calculation", _random_tetrahedron),
    Entry("ogr_coreblock.geometry.cut", "calculation",
          lambda rng: (*_random_tetrahedron(rng), rng.normal(size=3), rng.uniform(-1.0, 1.0))),
    Entry("ogr_coreblock.geometry.TraceResult", "type"),
    Entry("ogr_coreblock.geometry.HeightResult", "type"),
    Entry("ogr_coreblock.geometry.LengthResult", "type"),
    Entry("ogr_coreblock.geometry.trace_lengths", "calculation", lambda rng: (rng.uniform(0.0, 5.0, (4, 4)),)),
    Entry("ogr_coreblock.geometry.apex_height", "calculation",
          lambda rng: (rng.normal(size=(6, 3)), rng.normal(size=(2, 3)), rng.normal(size=2))),
    Entry("ogr_coreblock.geometry.extent", "calculation", lambda rng: (rng.normal(size=(6, 3)), rng.normal(size=3))),
    Entry("ogr_coreblock.geometry.face_angle", "calculation",
          lambda rng: (rng.normal(size=3), rng.normal(size=3), rng.normal(size=3))),
    Entry("ogr_coreblock.geometry.CrossingResult", "type"),
    Entry("ogr_coreblock.geometry.segment_crossing", "calculation",
          lambda rng: (*_random_tetrahedron(rng), rng.uniform(-3.0, 3.0, 3), rng.uniform(-3.0, 3.0, 3))),
    # spec 005: the strength of joints
    Entry("ogr_coreblock.strength.StrengthModel", "type"),
    Entry("ogr_coreblock.strength.ParameterInfo", "type"),
    Entry("ogr_coreblock.strength.ModelInfo", "type"),
    Entry("ogr_coreblock.strength.MODELS", "constant"),
    Entry("ogr_coreblock.strength.PARAMETER_SLOTS", "constant"),
    Entry("ogr_coreblock.strength.WAVINESS", "constant"),
    Entry("ogr_coreblock.strength.WAVINESS_FORMULA", "constant"),
    Entry("ogr_coreblock.strength.HOEK_MAX_ANGLE", "constant"),
    Entry("ogr_coreblock.strength.StrengthResult", "type"),
    Entry("ogr_coreblock.strength.shear_strength", "calculation",
          lambda rng: (*_random_joint(rng), rng.uniform(-50.0, 500.0))),
    Entry("ogr_coreblock.strength.ForceResult", "type"),
    Entry("ogr_coreblock.strength.shear_force", "calculation",
          lambda rng: (*_random_joint(rng), rng.uniform(-500.0, 5000.0), rng.uniform(0.0, 50.0),
                       rng.integers(0, 2))),
    Entry("ogr_coreblock.strength.InstantaneousResult", "type"),
    Entry("ogr_coreblock.strength.instantaneous", "calculation",
          lambda rng: (*_random_joint(rng), rng.uniform(-50.0, 500.0))),
    Entry("ogr_coreblock.strength.StrengthCurveResult", "type"),
    Entry("ogr_coreblock.strength.strength_curve", "calculation",
          lambda rng: (*_random_joint(rng), rng.uniform(-50.0, 0.0), rng.uniform(1.0, 500.0))),
    # spec 005, change of 2026-12-17: one property value by value (RF-20), not in batches (AGENTS.md, rule 3)
    Entry("ogr_coreblock.strength.JointStrength", "type"),
    # spec 006: the equilibrium of a rigid block
    Entry("ogr_coreblock.mechanics.FailureMode", "type"),
    Entry("ogr_coreblock.mechanics.FsDefinition", "type"),
    Entry("ogr_coreblock.mechanics.ModeResult", "type"),
    Entry("ogr_coreblock.mechanics.EquilibriumResult", "type"),
    Entry("ogr_coreblock.mechanics.FilterResult", "type"),
    Entry("ogr_coreblock.mechanics.sliding_direction", "calculation", _random_forces),
    Entry("ogr_coreblock.mechanics.block_equilibrium", "calculation", _random_block),
    Entry("ogr_coreblock.mechanics.mode_allowed", "calculation",
          lambda rng: (rng.integers(1, 6), rng.integers(0, 3, size=2))),
    # spec 007: water pressures on a face
    Entry("ogr_coreblock.water.WATER_UNIT_WEIGHT", "constant"),
    Entry("ogr_coreblock.water.PressureResult", "type"),
    Entry("ogr_coreblock.water.WaterForceResult", "type"),
    Entry("ogr_coreblock.water.PolygonsResult", "type"),
    Entry("ogr_coreblock.water.water_table_pressure", "calculation",
          lambda rng: (rng.uniform(-20.0, 20.0, (4, 3)), rng.uniform(-10.0, 10.0), rng.uniform(0.0, 1.0),
                       rng.uniform(9.0, 11.0))),
    Entry("ogr_coreblock.water.water_surface_pressure", "calculation",
          lambda rng: (rng.uniform(-20.0, 20.0, (4, 3)), rng.uniform(-10.0, 10.0, 4), rng.uniform(0.0, 1.0),
                       rng.uniform(9.0, 11.0))),
    Entry("ogr_coreblock.water.linear_pressure", "calculation",
          lambda rng: (rng.uniform(-20.0, 20.0, (4, 3)), rng.uniform(-20.0, 20.0, (3, 3)),
                       rng.uniform(-50.0, 200.0, 3))),
    Entry("ogr_coreblock.water.water_force", "calculation", _random_polygons),
    Entry("ogr_coreblock.water.face_polygons", "calculation", _random_faces),
    # spec 008: support (bolts, shotcrete and pressure)
    Entry("ogr_coreblock.support.BoltType", "type"),
    Entry("ogr_coreblock.support.EfficiencyMethod", "type"),
    Entry("ogr_coreblock.support.DeformationMode", "type"),
    Entry("ogr_coreblock.support.BoltFailure", "type"),
    Entry("ogr_coreblock.support.BoltParameter", "type"),
    Entry("ogr_coreblock.support.BoltTypeInfo", "type"),
    Entry("ogr_coreblock.support.BOLT_PARAMETER_SLOTS", "constant"),
    Entry("ogr_coreblock.support.BOLT_PARAMETERS", "constant"),
    Entry("ogr_coreblock.support.BOLT_TYPES", "constant"),
    Entry("ogr_coreblock.support.SHOTCRETE_THICKNESS", "constant"),
    Entry("ogr_coreblock.support.SHOTCRETE_STRENGTH", "constant"),
    Entry("ogr_coreblock.support.SHOTCRETE_UNIT_WEIGHT", "constant"),
    Entry("ogr_coreblock.support.BoltCrossingResult", "type"),
    Entry("ogr_coreblock.support.CapacityResult", "type"),
    Entry("ogr_coreblock.support.BoltForceResult", "type"),
    Entry("ogr_coreblock.support.ShotcreteResult", "type"),
    Entry("ogr_coreblock.support.PressureForceResult", "type"),
    Entry("ogr_coreblock.support.bolt_capacity", "calculation", _random_capacity),
    Entry("ogr_coreblock.support.force_diagram", "calculation", _random_diagram),
    Entry("ogr_coreblock.support.DIAGRAM_SAMPLES", "constant"),
    Entry("ogr_coreblock.support.BoltDiagramResult", "type"),
    Entry("ogr_coreblock.support.IntersectionMarkResult", "type"),
    Entry("ogr_coreblock.support.bolt_diagram", "calculation", _random_bolt_drawing),
    Entry("ogr_coreblock.support.intersection_mark", "calculation",
          lambda rng: (rng.uniform(-5.0, 5.0, 3), rng.uniform(6.0, 9.0, 3), rng.uniform(0.0, 1.5),
                       rng.normal(size=(3, 3)))),
    Entry("ogr_coreblock.support.bolt_forces", "calculation", _random_bolt_forces),
    Entry("ogr_coreblock.support.shotcrete_force", "calculation", _random_shotcrete),
    Entry("ogr_coreblock.support.pressure_force", "calculation", _random_pressure),
    Entry("ogr_coreblock.support.bolt_crossing", "calculation",
          lambda rng: (*_random_tetrahedron(rng), rng.integers(0, 2, 4), rng.uniform(-3.0, 3.0, (3, 3)),
                       rng.normal(size=(3, 3)), rng.uniform(1.0, 6.0, 3))),
    # spec 009: design standards and partial factors
    Entry("ogr_coreblock.design.Factor", "type"),
    Entry("ogr_coreblock.design.FactorInfo", "type"),
    Entry("ogr_coreblock.design.FACTORS", "constant"),
    Entry("ogr_coreblock.design.FACTOR_SLOTS", "constant"),
    Entry("ogr_coreblock.design.LoadAction", "type"),
    Entry("ogr_coreblock.design.LoadEffect", "type"),
    Entry("ogr_coreblock.design.FactorError", "type"),
    Entry("ogr_coreblock.design.DesignStandard", "type"),
    Entry("ogr_coreblock.design.STANDARDS", "constant"),
    Entry("ogr_coreblock.design.NONE", "constant"),
    Entry("ogr_coreblock.design.StandardsFile", "type"),
    Entry("ogr_coreblock.design.ImportResult", "type"),
    Entry("ogr_coreblock.design.StandardFileError", "type"),
    Entry("ogr_coreblock.design.design_joint", "calculation", lambda rng: (*_random_joint(rng), _random_factors(rng))),
    Entry("ogr_coreblock.design.design_weight", "calculation",
          lambda rng: (rng.uniform(0.0, 2000.0), _random_factors(rng))),
    Entry("ogr_coreblock.design.design_load", "calculation",
          lambda rng: (rng.normal(scale=100.0, size=3), rng.integers(1, 3), rng.integers(1, 4), _random_factors(rng))),
    Entry("ogr_coreblock.design.design_water", "calculation",
          lambda rng: (rng.normal(scale=100.0, size=3), _random_factors(rng))),
    Entry("ogr_coreblock.design.design_seismic", "calculation",
          lambda rng: (rng.uniform(0.0, 0.3), _random_factors(rng))),
    Entry("ogr_coreblock.design.design_bolts", "calculation",
          lambda rng: (*_random_bolt_property(rng), _random_factors(rng))),
    Entry("ogr_coreblock.design.design_shotcrete", "calculation",
          lambda rng: (rng.uniform(500.0, 2000.0, 4), _random_factors(rng))),
    Entry("ogr_coreblock.design.JointDesignResult", "type"),
    Entry("ogr_coreblock.design.DesignValueResult", "type"),
    Entry("ogr_coreblock.design.BoltDesignResult", "type"),
    # spec 010: distributions, sampling and probabilistic results
    Entry("ogr_coreblock.statistics.Distribution", "type"),
    Entry("ogr_coreblock.statistics.DistributionInfo", "type"),
    Entry("ogr_coreblock.statistics.DISTRIBUTIONS", "constant"),
    Entry("ogr_coreblock.statistics.DISTRIBUTION_SLOTS", "constant"),
    Entry("ogr_coreblock.statistics.DistributionCheckResult", "type"),
    Entry("ogr_coreblock.statistics.ParametersResult", "type"),
    Entry("ogr_coreblock.statistics.DensityResult", "type"),
    Entry("ogr_coreblock.statistics.QuantileResult", "type"),
    Entry("ogr_coreblock.statistics.KsResult", "type"),
    Entry("ogr_coreblock.statistics.DispersionResult", "type"),
    Entry("ogr_coreblock.statistics.FisherSampleResult", "type"),
    Entry("ogr_coreblock.statistics.SampleResult", "type"),
    Entry("ogr_coreblock.statistics.ValueStatisticsResult", "type"),
    Entry("ogr_coreblock.statistics.FsStatisticsResult", "type"),
    Entry("ogr_coreblock.statistics.ReliabilityResult", "type"),
    Entry("ogr_coreblock.statistics.HistogramResult", "type"),
    Entry("ogr_coreblock.statistics.PercentileResult", "type"),
    Entry("ogr_coreblock.statistics.BestFitResult", "type"),
    Entry("ogr_coreblock.statistics.check_distribution", "calculation", _random_distribution),
    Entry("ogr_coreblock.statistics.three_sigma", "calculation", _random_distribution),
    Entry("ogr_coreblock.statistics.distribution_density", "calculation",
          lambda rng: (*_random_distribution(rng), rng.uniform(-2.0, 14.0, 6))),
    Entry("ogr_coreblock.statistics.distribution_quantile", "calculation",
          lambda rng: (*_random_distribution(rng), rng.uniform(0.0, 1.0, 6))),
    Entry("ogr_coreblock.statistics.ks_statistic", "calculation",
          lambda rng: (*_random_distribution(rng), rng.uniform(-2.0, 14.0, 8))),
    Entry("ogr_coreblock.statistics.fisher_k", "calculation", lambda rng: (rng.uniform(1.0, 40.0),)),
    Entry("ogr_coreblock.statistics.fisher_deviation", "calculation", lambda rng: (rng.uniform(1.0, 200.0),)),
    Entry("ogr_coreblock.statistics.fisher_orientations", "calculation",
          lambda rng: (rng.uniform(0.0, 90.0), rng.uniform(0.0, 360.0), rng.uniform(1.0, 100.0),
                       rng.uniform(0.0, 1.0, (5, 2)))),
    Entry("ogr_coreblock.statistics.value_statistics", "calculation", _random_results),
    Entry("ogr_coreblock.statistics.fs_statistics", "calculation",
          lambda rng: (*_random_results(rng), rng.uniform(0.8, 1.5))),
    Entry("ogr_coreblock.statistics.reliability_index", "calculation",
          lambda rng: (rng.uniform(0.5, 3.0), rng.uniform(0.0, 1.0))),
    Entry("ogr_coreblock.statistics.DEFAULT_BINS", "constant"),
    Entry("ogr_coreblock.statistics.histogram", "calculation", _random_results),
    Entry("ogr_coreblock.statistics.percentiles", "calculation",
          lambda rng: (*_random_results(rng), rng.uniform(0.0, 100.0, 3))),
    Entry("ogr_coreblock.statistics.best_fit", "calculation", _random_results),
    Entry("ogr_coreblock.statistics.SamplingMethod", "type"),
    Entry("ogr_coreblock.statistics.DEFAULT_SEED", "constant"),
    Entry("ogr_coreblock.statistics.DEFAULT_CORRELATION", "constant"),
    Entry("ogr_coreblock.statistics.RandomVariable", "type"),
    Entry("ogr_coreblock.statistics.FisherVariable", "type"),
    Entry("ogr_coreblock.statistics.PlaneVariable", "type"),
    Entry("ogr_coreblock.statistics.Correlation", "type"),
    Entry("ogr_coreblock.statistics.SamplingError", "type"),
    Entry("ogr_coreblock.statistics.Sampling", "type"),
    Entry("ogr_coreblock.statistics.normalize_plane", "calculation",
          lambda rng: (rng.uniform(-30.0, 120.0), rng.uniform(-90.0, 450.0))),
    # spec 011: importing joints and the statistics of a set
    Entry("ogr_coreblock.statistics.TraverseKind", "type"),
    Entry("ogr_coreblock.statistics.DEFAULT_CONE_LEVELS", "constant"),
    Entry("ogr_coreblock.statistics.DEFAULT_MIN_BIAS", "constant"),
    Entry("ogr_coreblock.statistics.SetStatisticsResult", "type"),
    Entry("ogr_coreblock.statistics.WeightResult", "type"),
    Entry("ogr_coreblock.statistics.set_statistics", "calculation", _random_joint_set),
    Entry("ogr_coreblock.statistics.terzaghi_weights", "calculation", _random_traverse_pole),
    Entry("ogr_coreblock.io.JointSource", "type"),
    Entry("ogr_coreblock.io.OrientationFormat", "type"),
    Entry("ogr_coreblock.io.JointSet", "type"),
    Entry("ogr_coreblock.io.UserPlane", "type"),
    Entry("ogr_coreblock.io.RowIssue", "type"),
    Entry("ogr_coreblock.io.ImportSummary", "type"),
    Entry("ogr_coreblock.io.JointImportError", "type"),
    Entry("ogr_coreblock.io.JointImport", "type"),
    # spec 013: scaling blocks
    Entry("ogr_coreblock.geometry.ScaleParameter", "type"),
    Entry("ogr_coreblock.geometry.MeasuresResult", "type"),
    Entry("ogr_coreblock.geometry.ScaleResult", "type"),
    Entry("ogr_coreblock.geometry.LineScaleResult", "type"),
    Entry("ogr_coreblock.geometry.block_measures", "calculation",
          lambda rng: (*_random_tetrahedron(rng), rng.uniform(20.0, 30.0), rng.normal(size=3))),
    Entry("ogr_coreblock.geometry.scaled_half_spaces", "calculation",
          lambda rng: (*_random_tetrahedron(rng), rng.normal(scale=0.1, size=3), rng.uniform(0.05, 1.0))),
    Entry("ogr_coreblock.geometry.scale_block", "calculation", _random_scaling),
    Entry("ogr_coreblock.geometry.scale_to_line", "calculation",
          lambda rng: (*_random_tetrahedron(rng), rng.normal(scale=3.0, size=3), rng.normal(scale=2.0, size=3),
                       rng.normal(size=3))),
    # spec 012: units of the user
    Entry("ogr_coreblock.units.UnitError", "type"),
    Entry("ogr_coreblock.units.Quantity", "type"),
    Entry("ogr_coreblock.units.QuantityInfo", "type"),
    Entry("ogr_coreblock.units.QUANTITIES", "constant"),
    Entry("ogr_coreblock.units.UnitSystem", "type"),
    Entry("ogr_coreblock.units.SystemInfo", "type"),
    Entry("ogr_coreblock.units.SYSTEMS", "constant"),
    Entry("ogr_coreblock.units.DEFAULT_SYSTEM", "constant"),
    Entry("ogr_coreblock.units.to_internal", "calculation", _random_conversion),
    Entry("ogr_coreblock.units.from_internal", "calculation", _random_conversion),
    Entry("ogr_coreblock.units.Decimals", "type"),
    Entry("ogr_coreblock.units.DEFAULT_DECIMALS", "constant"),
    Entry("ogr_coreblock.units.MAX_DECIMALS", "constant"),
    # spec 014: the stereonet widget, only with the [gui] extra (tests/test_package.py skips these
    # names without it); interface pieces, not calculations: no batches
    Entry("ogr_coreblock.ui.stereonet.StereonetWidget", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereonetCanvas", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereonetOptionsDialog", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereonetData", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereonetOptions", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereoPlane", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereoIntersection", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereoLine", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereoCone", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereoCloud", "type"),
    Entry("ogr_coreblock.ui.stereonet.StereoFamily", "type"),
    Entry("ogr_coreblock.ui.colours.STATE_COLOURS", "constant"),
    # spec 015: the 3D view, only with the [gui] extra, as spec 014's; interface pieces and their
    # switch of VTK (RF-15), not calculations: no batches
    Entry("ogr_coreblock.ui.view3d.View3DWidget", "type"),
    Entry("ogr_coreblock.ui.view3d.View3DCanvas", "type"),
    Entry("ogr_coreblock.ui.view3d.View3DData", "type"),
    Entry("ogr_coreblock.ui.view3d.View3DOptions", "type"),
    Entry("ogr_coreblock.ui.view3d.Block3D", "type"),
    Entry("ogr_coreblock.ui.view3d.Handle3D", "type"),  # change of 2026-12-11 of spec 015
    Entry("ogr_coreblock.ui.view3d.Surface3D", "type"),
    Entry("ogr_coreblock.ui.view3d.Segments3D", "type"),
    Entry("ogr_coreblock.ui.view3d.Arrows3D", "type"),
    Entry("ogr_coreblock.ui.view3d.ScalarField3D", "type"),
    Entry("ogr_coreblock.ui.view3d.rendering_available", "type"),
    Entry("ogr_coreblock.ui.view3d.set_rendering_allowed", "type"),
    # change of 2026-12-20 (2) of spec 015 (RF-15): the child with which a frozen program is asked
    Entry("ogr_coreblock.ui.view3d.PROBE_OPTION", "constant"),
    Entry("ogr_coreblock.ui.view3d.probe_main", "type"),
    Entry("ogr_coreblock.ui.colours.BLOCK_PALETTE", "constant"),
    # change of 2026-12-15 (2) of spec 016: the palette without Qt, for the core of a program
    Entry("ogr_coreblock.colours.BLOCK_PALETTE", "constant"),
    Entry("ogr_coreblock.colours.block_colour", "type"),
    Entry("ogr_coreblock.colours.BOLT_FAILURE_COLOURS", "constant"),
    # spec 016: the common editors, only with the [gui] extra, as specs 014 and 015; interface pieces and
    # their data, not calculations: no batches
    Entry("ogr_coreblock.ui.editors.BoltPropertiesDialog", "type"),
    Entry("ogr_coreblock.ui.editors.BoltPropertiesEditor", "type"),
    Entry("ogr_coreblock.ui.editors.BoltProperty", "type"),
    Entry("ogr_coreblock.ui.editors.Chart", "type"),
    Entry("ogr_coreblock.ui.editors.ColourButton", "type"),  # change of 2026-12-15 (2) of spec 016
    Entry("ogr_coreblock.ui.editors.DesignStandardDialog", "type"),
    Entry("ogr_coreblock.ui.editors.DesignStandardEditor", "type"),
    Entry("ogr_coreblock.ui.editors.DistributionDialog", "type"),
    Entry("ogr_coreblock.ui.editors.DistributionEditor", "type"),
    Entry("ogr_coreblock.ui.editors.DistributionValue", "type"),
    Entry("ogr_coreblock.ui.editors.EditorDialog", "type"),
    Entry("ogr_coreblock.ui.editors.ExtraColumn", "type"),
    Entry("ogr_coreblock.ui.editors.FactorsTable", "type"),
    Entry("ogr_coreblock.ui.editors.JointOrientationDialog", "type"),
    Entry("ogr_coreblock.ui.editors.JointOrientationTable", "type"),
    Entry("ogr_coreblock.ui.editors.JointProperty", "type"),
    Entry("ogr_coreblock.ui.editors.JointPropertiesDialog", "type"),
    Entry("ogr_coreblock.ui.editors.JointPropertiesEditor", "type"),
    Entry("ogr_coreblock.ui.editors.JointRow", "type"),
    Entry("ogr_coreblock.ui.editors.OrientationValues", "type"),
    Entry("ogr_coreblock.ui.editors.Shotcrete", "type"),
    Entry("ogr_coreblock.ui.editors.ShotcreteDialog", "type"),
    Entry("ogr_coreblock.ui.editors.ShotcreteEditor", "type"),
    # change of 2026-12-15 (2) of spec 016: the list of shotcrete properties (RF-26)
    Entry("ogr_coreblock.ui.editors.ShotcreteProperty", "type"),
    Entry("ogr_coreblock.ui.editors.ShotcretePropertiesDialog", "type"),
    Entry("ogr_coreblock.ui.editors.ShotcretePropertiesEditor", "type"),
    Entry("ogr_coreblock.ui.editors.StandardChoice", "type"),
    Entry("ogr_coreblock.ui.editors.Units", "type"),
    Entry("ogr_coreblock.ui.editors.UserBoltTable", "type"),
    Entry("ogr_coreblock.ui.editors.ValueBox", "type"),
    Entry("ogr_coreblock.ui.editors.shotcrete_strength_from_compressive", "type"),
)
