# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Orientations of planes and lines, and the elementary geometry on them (spec 002).

Global axes x East, y North, z up, in metres (RF-1). A plane is given by its dip δ in [0°, 90°]
and its dip direction α in [0°, 360°) from North, clockwise (RF-2); a line by its trend in
[0°, 360°) and its plunge in [−90°, 90°], positive downwards (RF-3). All angles are degrees.

Every calculation works in batches and returns a named tuple of arrays with ``valid`` and
``code`` (:class:`Code`) for each case (RF-7, RF-20).
"""

from __future__ import annotations

from .codes import Code
from .conventions import (
    apply_declination,
    azimuth_difference,
    dip_direction_from_strike,
    line_from_vector,
    line_vector,
    normalize_azimuth,
    opposite_azimuth,
    plane_from_normal,
    plane_from_pole,
    plane_normal,
    pole_from_plane,
    strike_from_dip_direction,
    to_lower_hemisphere,
)
from .frames import (
    lines_from_local,
    lines_to_local,
    local_axes,
    planes_from_local,
    planes_to_local,
    points_to_global,
    points_to_local,
    tensors_to_global,
    tensors_to_local,
    vectors_to_global,
    vectors_to_local,
)
from .planes import (
    DEFAULT_TOL_DEG,
    ON_PLANE_TOL_M,
    angle_between_lines,
    angle_between_planes,
    angle_line_plane,
    apparent_dip,
    intersection_line,
    normal_towards,
    plane_equation,
    project_on_plane,
    three_plane_point,
)
from .results import (
    AngleResult,
    AxesResult,
    AzimuthResult,
    IntersectionResult,
    LineResult,
    PlaneEquationResult,
    PlaneResult,
    PointResult,
    ProjectionResult,
    TensorResult,
    VectorResult,
)

__all__ = [
    "DEFAULT_TOL_DEG",
    "ON_PLANE_TOL_M",
    "AngleResult",
    "AxesResult",
    "AzimuthResult",
    "Code",
    "IntersectionResult",
    "LineResult",
    "PlaneEquationResult",
    "PlaneResult",
    "PointResult",
    "ProjectionResult",
    "TensorResult",
    "VectorResult",
    "angle_between_lines",
    "angle_between_planes",
    "angle_line_plane",
    "apparent_dip",
    "apply_declination",
    "azimuth_difference",
    "dip_direction_from_strike",
    "intersection_line",
    "line_from_vector",
    "line_vector",
    "lines_from_local",
    "lines_to_local",
    "local_axes",
    "normal_towards",
    "normalize_azimuth",
    "opposite_azimuth",
    "plane_equation",
    "plane_from_normal",
    "plane_from_pole",
    "plane_normal",
    "planes_from_local",
    "planes_to_local",
    "points_to_global",
    "points_to_local",
    "pole_from_plane",
    "project_on_plane",
    "strike_from_dip_direction",
    "tensors_to_global",
    "tensors_to_local",
    "three_plane_point",
    "to_lower_hemisphere",
    "vectors_to_global",
    "vectors_to_local",
]
