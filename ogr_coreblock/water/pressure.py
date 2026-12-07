# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The water pressure of the models with a name, at any points (spec 007, RF-2, RF-3, RF-5, RF-10,
RF-12, RF-14).

``points`` are (N, K, 3): K points per case, in metres, axes x East, y North, z up; a point all
NaN is padding (the vertices of polygons of fewer than K vertices) and gets NaN without a code. Each
function gives the pressure cut at zero (no suction, RF-11) and the nominal one, which may be
negative: the one to give at the vertices of a polygon to :func:`~ogr_coreblock.water.water_force`,
so that the line of zero pressure is found exactly between them (RF-8).
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ..orientation.codes import Code
from .results import PressureResult

#: The unit weight of water by default, in kN/m³: that of both reference programs in metric units
#: (spec 007, RF-2). Spec 012 gives the one of each system of units.
WATER_UNIT_WEIGHT = 9.81

#: points through which a linear pressure is fitted are collinear below this ratio of their two
#: largest spreads (singular values)
_COLLINEAR = 1e-12
#: pressures given at points of a plane are not linear beyond this part of the largest of them
_NOT_LINEAR = 1e-6


def _points_count(points) -> int:
    shape = np.shape(points)
    if len(shape) not in (2, 3) or shape[-1] != 3:
        raise ValueError(f"points must be (K, 3) or (N, K, 3), got shape {shape}")
    return shape[-2]


def _padding(points: np.ndarray, codes: _batch.Codes) -> np.ndarray:
    """The points all NaN (N, K); a point with some other coordinate not finite gives its code."""

    pad = np.isnan(points).all(axis=-1)
    codes.flag((~np.isfinite(points).all(axis=-1) & ~pad).any(axis=1), Code.POINT_NOT_FINITE)
    return pad


def _result(codes: _batch.Codes, nominal: np.ndarray) -> PressureResult:
    nominal = codes.nan(nominal)
    with np.errstate(invalid="ignore"):
        pressure = np.where(np.isnan(nominal), np.nan, np.maximum(nominal, 0.0))
    return PressureResult(pressure, nominal, codes.valid, codes.code)


def _hydrostatic(points, elevation, hu, unit_weight, per_point: bool) -> PressureResult:
    """u = Hu · γw · (z_w − z) with ``elevation`` one per case (a level) or one per point (a
    surface)."""

    k = _points_count(points)
    (points, elevation, hu, unit_weight), n = _batch.to_batch(
        (points, (k, 3)), (elevation, (k,) if per_point else ()), (hu, ()), (unit_weight, ()))
    codes = _batch.Codes(n)
    pad = _padding(points, codes)
    if per_point:
        codes.flag((~np.isfinite(elevation) & ~pad).any(axis=1), Code.WATER_ELEVATION_NOT_FINITE)
    else:
        codes.not_finite(elevation, Code.WATER_ELEVATION_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(hu) & (hu >= 0.0) & (hu <= 1.0)), Code.HU_INVALID)
        codes.flag(~(np.isfinite(unit_weight) & (unit_weight > 0.0)), Code.UNIT_WEIGHT_INVALID)
    level = elevation if per_point else elevation[:, None]
    with np.errstate(invalid="ignore", over="ignore"):
        nominal = (hu * unit_weight)[:, None] * (level - points[..., 2])
    return _result(codes, nominal)


def water_table_pressure(points, elevation, hu=1.0, unit_weight=WATER_UNIT_WEIGHT) -> PressureResult:
    """The water pressure below a horizontal level, at K points of each case (spec 007, RF-2,
    RF-10, RF-14): u = Hu · γw · (z_w − z), the hydrostatic pressure of a water table (Hoek and Bray
    1981, ch. 7; Wyllie and Mah 2004, ch. 6) scaled by Hu.

    ``points`` (N, K, 3) in m; ``elevation`` z_w (N,) in m, the level of the water table, of ponded
    water or of the water in a tension crack (its base plus the height of water, RF-14); ``hu`` (N,)
    in [0, 1], 1 for hydrostatic conditions and less for the loss of head of seepage (the same as
    multiplying the height of water); ``unit_weight`` γw (N,) in kN/m³. Pressures in kPa.

    Codes: ``POINT_NOT_FINITE``, ``WATER_ELEVATION_NOT_FINITE``, ``HU_INVALID``,
    ``UNIT_WEIGHT_INVALID`` (RF-12), the first in this order.

    Units: points and ``elevation`` in m; ``unit_weight`` in kN/m³; pressures in kPa; ``hu`` without unit."""

    return _hydrostatic(points, elevation, hu, unit_weight, per_point=False)


def water_surface_pressure(points, surface, hu=1.0, unit_weight=WATER_UNIT_WEIGHT) -> PressureResult:
    """The water pressure below a water surface, at K points of each case (spec 007, RF-3, RF-10):
    u = Hu · γw · (z_w − z), with z_w the elevation of the surface above each point.

    ``points`` (N, K, 3) in m; ``surface`` (N, K) in m, the elevation of the water surface at the x,
    y of each point (the phreatic surface, or the ground surface taken as the piezometric line), as
    the program interpolates it; ``hu`` and ``unit_weight`` as in :func:`water_table_pressure`.

    Codes as in :func:`water_table_pressure`, with ``WATER_ELEVATION_NOT_FINITE`` for a surface NaN
    or infinite at some point.

    Units: points and ``surface`` in m; ``unit_weight`` in kN/m³; pressures in kPa; ``hu`` without unit."""

    return _hydrostatic(points, surface, hu, unit_weight, per_point=True)


def linear_pressure(points, at, values) -> PressureResult:
    """The linear pressure on a plane that takes the given values at J ≥ 3 of its points, at K
    points of each case (spec 007, RF-5, RF-10): the distributions of Hoek and Bray (1981) on a joint
    with a tension crack, largest at the base of the crack and nil at the trace of the joint on the
    free face.

    ``points`` (N, K, 3) and ``at`` (N, J, 3) in m; ``values`` (N, J) in kPa. The plane of ``at`` and
    the pressure u = a + b₁ ξ + b₂ η in two axes ξ, η of that plane are fitted by least squares; a
    point off the plane takes the pressure of its projection on it.

    Codes: ``POINT_NOT_FINITE`` (``points`` or ``at``), ``PRESSURE_NOT_FINITE`` (``values``),
    ``POINTS_COLLINEAR`` (``at`` does not span a plane) and ``PRESSURE_NOT_LINEAR`` (no linear
    pressure takes the values within 1e-6 of the largest of them). Fewer than three points is the
    caller's mistake (``ValueError``).

    Units: ``points`` and ``at`` in m; ``values`` and the pressures in kPa."""

    k = _points_count(points)
    j = _points_count(at)
    if j < 3:
        raise ValueError(f"a plane of pressure needs at least three points, got {j}")
    (points, at, values), n = _batch.to_batch((points, (k, 3)), (at, (j, 3)), (values, (j,)))
    codes = _batch.Codes(n)
    _padding(points, codes)
    codes.not_finite(at, Code.POINT_NOT_FINITE)
    codes.not_finite(values, Code.PRESSURE_NOT_FINITE)
    ok = codes.valid
    nominal = np.full((n, k), np.nan)
    if ok.any():
        at_ok, values_ok, points_ok = at[ok], values[ok], points[ok]
        centre = at_ok.mean(axis=1)
        spread = at_ok - centre[:, None]
        _, singular, axes = np.linalg.svd(spread)
        collinear = ~(singular[:, 1] > _COLLINEAR * singular[:, 0])
        # ξ, η along the two largest spreads; the fit u = a + b₁ ξ + b₂ η by least squares
        local = np.einsum("njd,nad->nja", spread, axes[:, :2])
        design = np.concatenate([np.ones((len(centre), j, 1)), local], axis=2)
        safe = np.where(collinear[:, None, None], np.eye(j, 3)[None], design)
        coefficients = np.einsum("nej,nj->ne", np.linalg.pinv(safe), values_ok)
        residual = np.einsum("nje,ne->nj", design, coefficients) - values_ok
        scale = np.abs(values_ok).max(axis=1)
        not_linear = ~collinear & (np.abs(residual).max(axis=1) > _NOT_LINEAR * scale)
        where = np.einsum("nkd,nad->nka", points_ok - centre[:, None], axes[:, :2])
        inside = coefficients[:, None, 0] + np.einsum("nka,na->nk", where, coefficients[:, 1:])
        index = np.nonzero(ok)[0]
        codes.flag(np.isin(np.arange(n), index[collinear]), Code.POINTS_COLLINEAR)
        codes.flag(np.isin(np.arange(n), index[not_linear]), Code.PRESSURE_NOT_LINEAR)
        nominal[ok] = inside
    return _result(codes, nominal)
