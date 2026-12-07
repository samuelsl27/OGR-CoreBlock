# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Operations on planes and lines (spec 002, RF-11 to RF-17, RF-21).

Planes and lines enter as vectors (normals and directions, of any non-zero length, scaled to 1
inside) and the orientations go in and out through :mod:`~ogr_coreblock.orientation.conventions`
(plan 002). Global axes x East, y North, z up; lengths in metres, angles in degrees. Every
function works in batches and returns a named tuple of arrays with ``valid`` and ``code``.
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ._degrees import NUMERIC_ZERO, atan2d, cosd, sind
from ._vectors import line_angles, unit, upward
from .codes import Code
from .conventions import _check_plane
from .results import (
    AngleResult,
    IntersectionResult,
    PlaneEquationResult,
    PointResult,
    ProjectionResult,
    VectorResult,
)

#: A point closer than this to a plane is on it: its side is undetermined (spec 002, RF-21)
ON_PLANE_TOL_M = 1e-9

#: The default angular tolerance, in degrees, of the decisions «parallel» and «no single point»
#: (spec 002, RF-14, RF-15): a numerical one. A program with an engineering rule (joints closer
#: than 1° are parallel) passes its own.
DEFAULT_TOL_DEG = 1e-4


def _sin_tol(tol) -> float:
    """The sine of an angular tolerance in degrees; a tolerance outside [0°, 90°) is the caller's
    mistake, not a case's."""

    tol = float(tol)
    if not (0.0 <= tol < 90.0):
        raise ValueError(f"tol must be an angle in degrees in [0, 90), not {tol!r}")
    return float(np.sin(np.radians(tol)))


def _dot(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.einsum("ij,ij->i", a, b)


# ------------------------------------------------------------ planes through points (RF-11, RF-21)


def plane_equation(normal, point) -> PlaneEquationResult:
    """The plane n · x = d through a point (spec 002, RF-11).

    ``normal`` may have any length and sense: n is the canonical unit normal of RF-4 (pointing up;
    a horizontal one keeps its sense) and d = n · point, in metres.

    Units: ``point`` and ``d`` in m; the normal without unit."""

    (normal, point), n = _batch.to_batch((normal, 1), (point, 1))
    codes = _batch.Codes(n)
    u = upward(unit(normal, codes))
    codes.not_finite(point, Code.POINT_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        d = _dot(u, point)
    return PlaneEquationResult(codes.nan(u), codes.nan(d), codes.valid, codes.code)


def normal_towards(normal, d, point) -> VectorResult:
    """The unit normal of the plane n · x = d turned towards a point P (spec 002, RF-21).

    It is the normal of RF-4 or its opposite: the one that makes n · P > d. ``normal`` and ``d``
    describe the plane with any length and sense of the normal (they are scaled together). A point
    within ``ON_PLANE_TOL_M`` (1e-9 m) of the plane is ``POINT_ON_PLANE``: it has no side. This is
    how a block turns a normal inwards, outwards or towards an excavation.

    Units: ``d`` and ``point`` in m; the normals without unit."""

    (normal, d, point), n = _batch.to_batch((normal, 1), (d, 0), (point, 1))
    codes = _batch.Codes(n)
    with np.errstate(invalid="ignore"):
        length = np.linalg.norm(normal, axis=1)
    u = unit(normal, codes)
    codes.not_finite(d, Code.DISTANCE_NOT_FINITE)
    codes.not_finite(point, Code.POINT_NOT_FINITE)
    with np.errstate(invalid="ignore", divide="ignore"):
        side = _dot(u, point) - d / length
    codes.flag(np.abs(side) <= ON_PLANE_TOL_M, Code.POINT_ON_PLANE)
    turned = np.where((side < 0.0)[:, None], -u, u)
    return VectorResult(codes.nan(turned), codes.valid, codes.code)


# ------------------------------------------------------------ components of a vector (RF-17)


def project_on_plane(vector, normal) -> ProjectionResult:
    """The components of a vector in a plane and along its normal (spec 002, RF-17).

    normal = (v · n̂) n̂ and tangential = v − (v · n̂) n̂, so that their sum is the vector. The
    tangential component of the weight on a joint is the direction of sliding on it (Hoek and Bray
    1981). The vector may be null; the normal may not.

    Units: the two components in the unit of ``vector`` (a force in kN, a direction without unit); the normal
    without unit."""

    (vector, normal), n = _batch.to_batch((vector, 1), (normal, 1))
    codes = _batch.Codes(n)
    codes.not_finite(vector, Code.VECTOR_NOT_FINITE)
    u = unit(normal, codes)
    with np.errstate(invalid="ignore"):
        along = _dot(vector, u)[:, None] * u
        tangential = vector - along
    return ProjectionResult(codes.nan(tangential), codes.nan(along), codes.valid, codes.code)


# ------------------------------------------------------------ apparent dip (RF-12)


def apparent_dip(dip, dip_direction, direction) -> AngleResult:
    """The apparent dip ψ of a plane in a direction β (spec 002, RF-12).

    tan ψ = tan δ · cos(α − β) (Hoek and Bray 1981, ch. 3), computed as
    ψ = atan2(sin δ · cos(α − β), cos δ) so that a vertical plane gives ±90°. ψ is the dip of the
    line where the plane meets the vertical plane of direction β: negative when the plane rises in
    that direction. A vertical plane looked at along its strike (δ = 90°, β = α ± 90°) is that
    vertical plane itself: ``APPARENT_DIP_UNDEFINED``. One direction may serve a batch of planes.

    Units: dip, dip direction, direction and apparent dip in degrees."""

    (dip, dip_direction, direction), n = _batch.to_batch((dip, 0), (dip_direction, 0), (direction, 0))
    codes = _batch.Codes(n)
    _check_plane(codes, dip, dip_direction)
    codes.not_finite(direction, Code.AZIMUTH_NOT_FINITE)
    y = sind(dip) * cosd(dip_direction - direction)
    x = cosd(dip)
    codes.flag((np.abs(y) <= NUMERIC_ZERO) & (np.abs(x) <= NUMERIC_ZERO), Code.APPARENT_DIP_UNDEFINED)
    return AngleResult(codes.nan(atan2d(y, x)), codes.valid, codes.code)


# ------------------------------------------------------------ line of intersection (RF-13, RF-14)


def intersection_line(normal_1, normal_2, tol: float = DEFAULT_TOL_DEG) -> IntersectionResult:
    """The line of intersection of two planes given by their normals (spec 002, RF-13, RF-14).

    The direction is n₁ × n₂ (Hoek and Bray 1981, appendix 2; Wyllie and Mah 2004, eq. III.10),
    scaled to 1 and turned to point down, with its trend and plunge; the order of the planes does
    not matter. A horizontal line (|l_z| <= sin(tol)) is given with its trend in [0°, 180°).

    Two planes are parallel when |n̂₁ × n̂₂| < sin(tol), or exactly parallel: ``PARALLEL`` for that
    case, without stopping the batch. ``tol`` is in degrees, 1e-4° by default.

    Units: trend, plunge and ``tol`` in degrees; the normals and the direction without unit."""

    sin_tol = _sin_tol(tol)
    (normal_1, normal_2), n = _batch.to_batch((normal_1, 1), (normal_2, 1))
    codes = _batch.Codes(n)
    u1, u2 = unit(normal_1, codes), unit(normal_2, codes)
    cross = np.cross(u1, u2)
    size = np.linalg.norm(cross, axis=1)
    codes.flag((size < sin_tol) | (size == 0.0), Code.PARALLEL)
    line = cross / np.where(codes.valid, size, 1.0)[:, None]
    horizontal = np.abs(line[:, 2]) <= sin_tol
    # down when it dips; when horizontal, the sense whose trend is in [0°, 180°)
    east, north = line[:, 0], line[:, 1]
    westward = (east < -NUMERIC_ZERO) | ((np.abs(east) <= NUMERIC_ZERO) & (north < 0.0))
    flip = np.where(horizontal, westward, line[:, 2] > 0.0)
    line = np.where(flip[:, None], -line, line)
    trend, plunge, _ = line_angles(line)
    return IntersectionResult(codes.nan(line), codes.nan(trend), codes.nan(plunge), codes.valid,
                              codes.code)


# ------------------------------------------------------------ point common to three planes (RF-15)


def three_plane_point(normals, ds, tol: float = DEFAULT_TOL_DEG) -> PointResult:
    """The point common to three planes nᵢ · x = dᵢ (spec 002, RF-15).

    ``normals`` has shape (N, 3, 3), the three normals of each case by rows, of any length;
    ``ds`` has shape (N, 3), in metres. With the unit normals n̂ᵢ and eᵢ = dᵢ / |nᵢ|,

        x = [e₁ (n̂₂ × n̂₃) + e₂ (n̂₃ × n̂₁) + e₃ (n̂₁ × n̂₂)] / [n̂₁ · (n̂₂ × n̂₃)]

    (Cramer's rule for the 3 × 3 system written with cross products: Goldman 1990, «Intersection
    of three planes», Graphics Gems), case by case, so that a singular case does not stop the
    batch. When |n̂₁ · (n̂₂ × n̂₃)| < sin(tol) (two planes parallel, or the three through one line)
    there is no single point: ``NO_UNIQUE_POINT``. ``tol`` in degrees, 1e-4° by default.

    Units: ``ds`` and the point in m; ``tol`` in degrees; the normals without unit."""

    sin_tol = _sin_tol(tol)
    (normals, ds), n = _batch.to_batch((normals, 2), (ds, 1))
    codes = _batch.Codes(n)
    codes.not_finite(normals, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        lengths = np.linalg.norm(normals, axis=2)
    codes.flag((lengths == 0.0).any(axis=1), Code.VECTOR_ZERO)
    codes.not_finite(ds, Code.DISTANCE_NOT_FINITE)
    safe = np.where(codes.valid[:, None], lengths, 1.0)
    u = np.where(codes.valid[:, None, None], normals / safe[:, :, None], np.eye(3))
    e = np.where(codes.valid[:, None], ds / safe, 0.0)
    c23, c31, c12 = np.cross(u[:, 1], u[:, 2]), np.cross(u[:, 2], u[:, 0]), np.cross(u[:, 0], u[:, 1])
    triple = np.einsum("ij,ij->i", u[:, 0], c23)
    codes.flag((np.abs(triple) < sin_tol) | (triple == 0.0), Code.NO_UNIQUE_POINT)
    point = (e[:, :1] * c23 + e[:, 1:2] * c31 + e[:, 2:] * c12) / np.where(codes.valid, triple, 1.0)[:, None]
    return PointResult(codes.nan(point), codes.valid, codes.code)


# ------------------------------------------------------------ angles (RF-16)


def _sin_cos(a, b) -> tuple[np.ndarray, np.ndarray, _batch.Codes]:
    """|â × b̂| and â · b̂ of two batches of vectors, with their codes."""

    (a, b), n = _batch.to_batch((a, 1), (b, 1))
    codes = _batch.Codes(n)
    ua, ub = unit(a, codes), unit(b, codes)
    return np.linalg.norm(np.cross(ua, ub), axis=1), _dot(ua, ub), codes


def angle_between_planes(normal_1, normal_2) -> AngleResult:
    """The angle between two planes, the one between their normals, in [0°, 90°] (spec 002, RF-16).

    θ = atan2(|n̂₁ × n̂₂|, |n̂₁ · n̂₂|) (Priest 1985): the sense of the normals does not matter. The
    dihedral angle inside a block, from its outward normals, is 180° minus
    :func:`angle_between_lines` with ``directed=True``.

    Units: the angle in degrees; the normals without unit."""

    sin, cos, codes = _sin_cos(normal_1, normal_2)
    return AngleResult(codes.nan(atan2d(sin, np.abs(cos))), codes.valid, codes.code)


def angle_between_lines(direction_1, direction_2, directed: bool = False) -> AngleResult:
    """The angle between two lines (spec 002, RF-16).

    Without sense (``directed=False``, axes and poles): in [0°, 90°]. With sense (``directed=True``,
    vectors): in [0°, 180°]. θ = atan2(|â × b̂|, â · b̂) (Priest 1985), with atan2 and not arccos so
    that it keeps its precision near 0° and 180° (plan 002).

    Units: the angle in degrees; the directions without unit."""

    sin, cos, codes = _sin_cos(direction_1, direction_2)
    angle = atan2d(sin, cos if directed else np.abs(cos))
    return AngleResult(codes.nan(angle), codes.valid, codes.code)


def angle_line_plane(direction, normal) -> AngleResult:
    """The angle between a line and a plane, in [0°, 90°] (spec 002, RF-16).

    The complement of the angle between the line and the normal: θ = atan2(|l̂ · n̂|, |l̂ × n̂|)
    (Priest 1985): 0° for a line in the plane, 90° for a line along its normal. With the line of
    intersection of two joints and the third joint, it is the apex angle of a wedge (I-005).

    Units: the angle in degrees; the direction and the normal without unit."""

    sin, cos, codes = _sin_cos(direction, normal)
    return AngleResult(codes.nan(atan2d(np.abs(cos), sin)), codes.valid, codes.code)
