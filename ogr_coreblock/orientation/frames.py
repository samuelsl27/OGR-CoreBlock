# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Local axes defined by a line, and the rotation to and from them (spec 002, RF-18, RF-19).

The convention
--------------
For a line of trend t and plunge p that acts as the longitudinal axis (the axis of a tunnel), the
local axes, written in the global axes x East, y North, z up, are

- X = (cos t, −sin t, 0): horizontal, to the right of whoever looks towards the trend;
- Y = (sin p · sin t, sin p · cos t, cos p): the vertical projected on the plane perpendicular to
  the axis, which is the line t / (p − 90°): straight up when p = 0°, leaning towards the trend
  when p > 0°, and horizontal towards the trend when p = 90°;
- Z = (−cos p · sin t, −cos p · cos t, sin p): along the axis, against its trend (towards the
  viewer who looks at the section along the trend).

They are right-handed (X × Y = Z). They are built from the pair (t, p) as given, not from the vector
of the line: the trend of a vertical shaft still orients Y. The matrix ``axes`` has X, Y and Z as
its rows, so that a vector goes to local as v' = R v, a point as x' = R (x − O), a tensor as
σ' = R σ Rᵀ, and back with Rᵀ.

The axes of each program (RF-19)
--------------------------------
- **OGR InfraBlock** uses these local axes for its excavation (I-003, RF-2 and RF-3): X to the
  right, Y up with plunge 0° or towards the trend with plunge greater than 0°, Z along the axis
  towards the viewer, and the origin z = 0 in the plane of the apexes of the perimeter wedges. It
  declares where that origin is in global coordinates and passes it here. This is the convention of
  the help and of the theory manual of the tunnel reference program (§7: a tunnel of trend North
  has x East, y up, z South). One page of its help (seismic force) says «positive Z looking down the
  axis», which with X right and Y up would be left-handed: the theory manual and the right-hand rule
  are followed (decision of the owner, 2026-12-06).
- **OGR SupraBlock** uses the global axes of RF-1 (x East, y North, z up) with its origin at the
  midpoint of the crest of the slope (S-002, RF-1); it needs no rotation.

Every function works in batches and returns a named tuple of arrays with ``valid`` and ``code``.
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ._degrees import cosd, sind
from ._vectors import line_angles, plane_angles, unit
from .codes import Code
from .conventions import _check_line, _check_plane, line_vector, plane_normal
from .results import AxesResult, LineResult, PlaneResult, PointResult, TensorResult, VectorResult


def local_axes(trend, plunge) -> AxesResult:
    """The local axes of a line of trend t and plunge p (spec 002, RF-18), as the rows X, Y, Z of
    an (N, 3, 3) matrix in the global axes. See the module for the convention.

    Units: trend and plunge in degrees; the axes are unit vectors, without unit."""

    (trend, plunge), n = _batch.to_batch((trend, 0), (plunge, 0))
    codes = _batch.Codes(n)
    _check_line(codes, trend, plunge)
    st, ct, sp, cp = sind(trend), cosd(trend), sind(plunge), cosd(plunge)
    zero = np.zeros(n)
    axes = np.stack([
        np.stack([ct, -st, zero], axis=-1),
        np.stack([sp * st, sp * ct, cp], axis=-1),
        np.stack([-cp * st, -cp * ct, sp], axis=-1),
    ], axis=1)
    return AxesResult(codes.nan(axes), codes.valid, codes.code)


def _rotate(axes, values, core: int, code: Code) -> tuple[np.ndarray, np.ndarray, _batch.Codes]:
    (axes, values), n = _batch.to_batch((axes, 2), (values, core))
    codes = _batch.Codes(n)
    codes.not_finite(axes, Code.AXES_NOT_FINITE)
    codes.not_finite(values, code)
    return axes, values, codes


def vectors_to_local(axes, vectors) -> VectorResult:
    """Vectors from the global axes to the local ones: v' = R v (spec 002, RF-18).

    Units: the vectors keep their unit (a force in kN, a direction without unit); the axes without unit."""

    axes, vectors, codes = _rotate(axes, vectors, 1, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        local = np.einsum("nij,nj->ni", axes, vectors)
    return VectorResult(codes.nan(local), codes.valid, codes.code)


def vectors_to_global(axes, vectors) -> VectorResult:
    """Vectors from the local axes to the global ones: v = Rᵀ v' (spec 002, RF-18).

    Units: the vectors keep their unit (a force in kN, a direction without unit); the axes without unit."""

    axes, vectors, codes = _rotate(axes, vectors, 1, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        global_ = np.einsum("nji,nj->ni", axes, vectors)
    return VectorResult(codes.nan(global_), codes.valid, codes.code)


def _points(axes, origin, points):
    (axes, origin, points), n = _batch.to_batch((axes, 2), (origin, 1), (points, 1))
    codes = _batch.Codes(n)
    codes.not_finite(axes, Code.AXES_NOT_FINITE)
    codes.not_finite(origin, Code.POINT_NOT_FINITE)
    codes.not_finite(points, Code.POINT_NOT_FINITE)
    return axes, origin, points, codes


def points_to_local(axes, origin, points) -> PointResult:
    """Points from the global axes to the local ones with their origin O (given in global
    coordinates, metres): x' = R (x − O) (spec 002, RF-18).

    Units: points and origin in m; the axes without unit."""

    axes, origin, points, codes = _points(axes, origin, points)
    with np.errstate(invalid="ignore"):
        local = np.einsum("nij,nj->ni", axes, points - origin)
    return PointResult(codes.nan(local), codes.valid, codes.code)


def points_to_global(axes, origin, points) -> PointResult:
    """Points from the local axes to the global ones: x = Rᵀ x' + O (spec 002, RF-18).

    Units: points and origin in m; the axes without unit."""

    axes, origin, points, codes = _points(axes, origin, points)
    with np.errstate(invalid="ignore"):
        global_ = np.einsum("nji,nj->ni", axes, points) + origin
    return PointResult(codes.nan(global_), codes.valid, codes.code)



def tensors_to_local(axes, tensors) -> TensorResult:
    """Second-order tensors (stresses) from the global axes to the local ones: σ' = R σ Rᵀ (spec
    002, RF-18).

    Units: the tensors keep their unit (stresses in kPa); the axes without unit."""

    axes, tensors, codes = _rotate(axes, tensors, 2, Code.TENSOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        local = np.einsum("nij,njk,nlk->nil", axes, tensors, axes)
    return TensorResult(codes.nan(local), codes.valid, codes.code)


def tensors_to_global(axes, tensors) -> TensorResult:
    """Second-order tensors from the local axes to the global ones: σ = Rᵀ σ' R (spec 002, RF-18).

    Units: the tensors keep their unit (stresses in kPa); the axes without unit."""

    axes, tensors, codes = _rotate(axes, tensors, 2, Code.TENSOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        global_ = np.einsum("nji,njk,nkl->nil", axes, tensors, axes)
    return TensorResult(codes.nan(global_), codes.valid, codes.code)


# ------------------------------------------------------------ orientations (RF-18)


def _orientation(axes, first, second, check) -> tuple[np.ndarray, np.ndarray, np.ndarray, _batch.Codes]:
    (axes, first, second), n = _batch.to_batch((axes, 2), (first, 0), (second, 0))
    codes = _batch.Codes(n)
    codes.not_finite(axes, Code.AXES_NOT_FINITE)
    check(codes, first, second)
    return axes, first, second, codes


def planes_to_local(axes, dip, dip_direction) -> VectorResult:
    """The canonical normals of planes (RF-4) written in the local axes (spec 002, RF-18).

    Units: dip and dip direction in degrees; the axes and the normals without unit."""

    axes, dip, dip_direction, codes = _orientation(axes, dip, dip_direction, _check_plane)
    normal = plane_normal(np.where(codes.valid, dip, 0.0), np.where(codes.valid, dip_direction, 0.0)).vector
    local = np.einsum("nij,nj->ni", np.where(codes.valid[:, None, None], axes, 0.0), normal)
    return VectorResult(codes.nan(local), codes.valid, codes.code)


def planes_from_local(axes, normals) -> PlaneResult:
    """The dip and dip direction (in the global convention) of planes whose normals are given in
    the local axes (spec 002, RF-18, RF-5).

    Units: the axes and the normals without unit; dip and dip direction in degrees."""

    axes, normals, codes = _rotate(axes, normals, 1, Code.VECTOR_NOT_FINITE)
    u = unit(normals, codes)
    global_ = np.einsum("nji,nj->ni", np.where(codes.valid[:, None, None], axes, 0.0), u)
    dip, dip_direction, horizontal = plane_angles(global_)
    return PlaneResult(codes.nan(dip), codes.nan(dip_direction), codes.false(horizontal), codes.valid,
                       codes.code)


def lines_to_local(axes, trend, plunge) -> VectorResult:
    """The unit vectors of lines (RF-3) written in the local axes (spec 002, RF-18).

    Units: trend and plunge in degrees; the axes and the vectors without unit."""

    axes, trend, plunge, codes = _orientation(axes, trend, plunge, _check_line)
    vector = line_vector(np.where(codes.valid, trend, 0.0), np.where(codes.valid, plunge, 0.0)).vector
    local = np.einsum("nij,nj->ni", np.where(codes.valid[:, None, None], axes, 0.0), vector)
    return VectorResult(codes.nan(local), codes.valid, codes.code)


def lines_from_local(axes, vectors) -> LineResult:
    """The trend and plunge (in the global convention) of vectors given in the local axes, keeping
    their sense (spec 002, RF-18, RF-5).

    Units: the axes and the vectors without unit; trend and plunge in degrees."""

    axes, vectors, codes = _rotate(axes, vectors, 1, Code.VECTOR_NOT_FINITE)
    u = unit(vectors, codes)
    global_ = np.einsum("nji,nj->ni", np.where(codes.valid[:, None, None], axes, 0.0), u)
    trend, plunge, vertical = line_angles(global_)
    return LineResult(codes.nan(trend), codes.nan(plunge), codes.false(vertical), codes.valid, codes.code)
