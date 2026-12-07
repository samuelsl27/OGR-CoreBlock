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
)
