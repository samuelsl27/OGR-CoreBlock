# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of spec 002 return (RF-7, RF-20).

Every result is a named tuple of arrays whose first dimension is the number of cases N, with two
common fields: ``valid`` (bool) and ``code`` (int, a :class:`~ogr_coreblock.orientation.Code`).
An invalid case has NaN in its values and False in its flags. Angles in degrees, lengths in
metres, vectors and points as ``(N, 3)`` arrays in the global axes x East, y North, z up.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class AzimuthResult(NamedTuple):
    """An azimuth in [0°, 360°), from North, clockwise."""

    azimuth: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class AngleResult(NamedTuple):
    """An angle in degrees (its range is the one of the calculation)."""

    angle: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class VectorResult(NamedTuple):
    """Vectors ``(N, 3)`` in the global axes (unit, unless the calculation says otherwise)."""

    vector: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class PlaneResult(NamedTuple):
    """Planes as dip in [0°, 90°] and dip direction in [0°, 360°).

    ``horizontal``: the plane has dip 0°; if it came from a normal, its dip direction is 0° (RF-8),
    and if it was given by angles, it keeps the dip direction given (RF-6)."""

    dip: np.ndarray
    dip_direction: np.ndarray
    horizontal: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class LineResult(NamedTuple):
    """Lines as trend in [0°, 360°) and plunge in [−90°, 90°], positive downwards.

    ``vertical``: the line is vertical; if it came from a vector, its trend is 0° (RF-8), and if it
    was given by angles, it keeps the trend given (RF-6)."""

    trend: np.ndarray
    plunge: np.ndarray
    vertical: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class PlaneEquationResult(NamedTuple):
    """Planes as n · x = d: ``normal`` the canonical unit normal (N, 3), ``d`` in metres."""

    normal: np.ndarray
    d: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class ProjectionResult(NamedTuple):
    """The two components (N, 3) of a vector with respect to a plane: in it and along its normal."""

    tangential: np.ndarray
    normal: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class IntersectionResult(NamedTuple):
    """Lines of intersection: the unit ``vector`` (N, 3) pointing down, and its trend and plunge."""

    vector: np.ndarray
    trend: np.ndarray
    plunge: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class PointResult(NamedTuple):
    """Points (N, 3) in metres, in the global axes."""

    point: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class AxesResult(NamedTuple):
    """Local axes as (N, 3, 3) matrices whose rows X, Y, Z are written in the global axes."""

    axes: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class TensorResult(NamedTuple):
    """Second-order tensors as (N, 3, 3) matrices."""

    tensor: np.ndarray
    valid: np.ndarray
    code: np.ndarray


# ------------------------------------------------------------ spec 003: the stereonet
# Coordinates on the net are in radii of the disc (R = 1), x East and y North, seen from above.


class DiscPointResult(NamedTuple):
    """Points of the net (N, 2). ``other_hemisphere``: the line pointed to the other hemisphere and
    is drawn at the point of its opposite (spec 003, RF-5)."""

    point: np.ndarray
    other_hemisphere: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class DiscLineResult(NamedTuple):
    """The lines that project at points of the net: unit ``vector`` (N, 3), trend and plunge.
    ``outside``: the point is outside the disc and the line in the other hemisphere (spec 003,
    RF-7); ``vertical``: the centre (trend 0°)."""

    vector: np.ndarray
    trend: np.ndarray
    plunge: np.ndarray
    outside: np.ndarray
    vertical: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class CurveResult(NamedTuple):
    """Polylines (N, M, 2) with NaN between pieces and at the end (spec 003, RF-17)."""

    curve: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class CircleResult(NamedTuple):
    """Exact circles of the equal-angle net: ``centre`` (N, 2) and ``radius`` (N,). ``straight``:
    the projection is a straight line, and centre and radius are NaN (spec 003, RF-9)."""

    centre: np.ndarray
    radius: np.ndarray
    straight: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class NetResult(NamedTuple):
    """A net: ``meridians`` (N, K₁, M, 2) and ``parallels`` (N, K₂, M, 2) as polylines."""

    meridians: np.ndarray
    parallels: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class SegmentResult(NamedTuple):
    """Straight segments of the net from ``start`` (N, 2) to ``end`` (N, 2)."""

    start: np.ndarray
    end: np.ndarray
    valid: np.ndarray
    code: np.ndarray
