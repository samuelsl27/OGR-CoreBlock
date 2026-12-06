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

#: calculation: a function over batches; type: a class or a data structure; constant: a value
KINDS = ("calculation", "type", "constant")


@dataclass(frozen=True)
class Entry:
    """One public name: its full dotted path, its kind and, for a calculation, one case."""

    name: str
    kind: str
    example: Callable[[Any], tuple] | None = None


def _random_axes(rng):
    """One case of local axes (spec 002, RF-18), for the examples of the functions that take them."""

    from ogr_coreblock.orientation import local_axes

    return local_axes(rng.uniform(0.0, 360.0), rng.uniform(0.0, 90.0)).axes[0]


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
)
