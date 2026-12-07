# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The water force on plane polygons (spec 007, RF-1, RF-4, RF-6 to RF-9, RF-11, RF-13, RF-14,
RF-16 to RF-18).

``polygons`` (N, F, K, 3): F plane convex polygons per case, of up to K vertices in order around
them, in metres, with NaN after the last vertex (a polygon all NaN is a face that does not exist).
Their outward normal is, by default, the right-hand normal of the order of their vertices
(anticlockwise seen from outside, as spec 004 gives its faces). The force of a polygon is the
integral of the water pressure over it, against its outward normal: into the block.
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ..orientation.codes import Code
from . import _integrate
from .results import PolygonsResult, WaterForceResult

#: a vertex farther from the plane of its polygon (Newell's normal through its first vertex) than
#: this part of its diameter: not plane
_PLANAR = 1e-6
#: a polygon whose area is below this part of its diameter squared has no area
_FLAT = 1e-12
#: a turn the other way between two edges, or a fan triangle against the polygon, beyond this part
_CONVEX = 1e-9
#: an outward normal closer to the plane of its polygon than this (sine of the angle): in the plane
_IN_PLANE = 1e-9


def _shape(polygons) -> tuple[int, int]:
    shape = np.shape(polygons)
    if len(shape) not in (3, 4) or shape[-1] != 3 or shape[-2] < 1 or shape[-3] < 1:
        raise ValueError(f"polygons must be (F, K, 3) or (N, F, K, 3), got shape {shape}")
    return shape[-3], shape[-2]


def _vertex_pressure(pressure, f: int, k: int) -> np.ndarray:
    """The pressure at the vertices as (F, K) or (n, F, K): a scalar is the same everywhere, and a
    batch (n, F, K) may have axes of 1 that spread."""

    pressure = np.asarray(pressure, dtype=float)
    if pressure.ndim == 0:
        return np.broadcast_to(pressure, (f, k))
    if pressure.ndim == 2:
        if pressure.shape != (f, k):
            raise ValueError(f"the pressure of one case must be (F, K) = {(f, k)}, got {pressure.shape}")
        return pressure
    if pressure.ndim == 3:
        try:
            return np.broadcast_to(pressure, (pressure.shape[0], f, k))
        except ValueError:
            raise ValueError(f"the pressure must be (N, F, K) with (F, K) = {(f, k)}, got {pressure.shape}") from None
    raise ValueError(f"the pressure must be a scalar, (F, K) or (N, F, K), got shape {pressure.shape}")


class _Polygons:
    """The geometry of a batch of polygons (N, F, K, 3) and what is wrong with each case."""

    def __init__(self, polygons: np.ndarray, codes: _batch.Codes):
        pad = np.isnan(polygons).all(axis=-1)
        self.real = ~pad
        broken = (~np.isfinite(polygons).all(axis=-1) & ~pad).any(axis=(1, 2))
        broken |= (pad[..., :-1] & ~pad[..., 1:]).any(axis=(1, 2))  # padding before a vertex
        codes.flag(broken, Code.POLYGON_NOT_FINITE)
        self.count = self.real.sum(axis=-1)
        points = np.where(self.real[..., None] & ~broken[:, None, None, None], polygons, 0.0)
        self.origin = points[..., 0, :]
        local = np.where(self.real[..., None], points - self.origin[..., None, :], 0.0)
        self.local = local
        # Newell's vector area: the padding is at the origin (vertex 0), so it adds nothing
        following = np.roll(local, -1, axis=-2)
        vector = 0.5 * np.cross(local, following).sum(axis=-2)
        size = np.linalg.norm(vector, axis=-1)
        gap = local[..., :, None, :] - local[..., None, :, :]
        both = self.real[..., :, None] & self.real[..., None, :]
        self.diameter = np.sqrt(np.where(both, np.einsum("...d,...d->...", gap, gap), 0.0)).max(axis=(-2, -1))
        self.empty = (self.count < 3) | ~(size > _FLAT * self.diameter ** 2)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.normal = np.where(self.empty[..., None], np.nan, vector / size[..., None])
        self.area = np.where(self.empty, 0.0, size)
        normal = np.nan_to_num(self.normal)
        full = ~self.empty
        # plane: every vertex within _PLANAR of the diameter from the plane through vertex 0
        off = np.abs(np.einsum("nfkd,nfd->nfk", local, normal))
        codes.flag((full & (np.where(self.real, off, 0.0).max(axis=-1) > _PLANAR * self.diameter)).any(axis=1),
                   Code.POLYGON_NOT_PLANAR)
        # convex: every turn the same way round the normal, and the fan from vertex 0 not wound twice
        index = np.arange(local.shape[-2])
        nxt = np.where(index[None, None, :] + 1 < self.count[..., None], index + 1, 0)
        ahead = np.take_along_axis(local, nxt[..., None], axis=-2)
        edges = np.where(self.real[..., None], ahead - local, 0.0)
        after = np.take_along_axis(edges, nxt[..., None], axis=-2)
        turn = np.einsum("nfkd,nfd->nfk", np.cross(edges, after), normal)
        lengths = np.linalg.norm(edges, axis=-1) * np.linalg.norm(after, axis=-1)
        against = (turn < -_CONVEX * lengths) & self.real
        fan = 0.5 * np.einsum("nfkd,nfd->nfk", np.cross(local[..., :-1, :], local[..., 1:, :]), normal)
        wound = np.abs(fan).sum(axis=-1) > (1.0 + _CONVEX) * self.area
        codes.flag((full & (against.any(axis=-1) | wound)).any(axis=1), Code.POLYGON_NOT_CONVEX)


def _side(outward, polygons: _Polygons, codes: _batch.Codes) -> np.ndarray:
    """+1 or −1 per polygon: the outward normal is ±n̂, n̂ the right-hand normal of its vertices."""

    if outward is None:
        return np.ones(polygons.area.shape)
    full = ~polygons.empty
    bad = ~np.isfinite(outward).all(axis=-1) & full
    codes.flag(bad.any(axis=1), Code.VECTOR_NOT_FINITE)
    length = np.linalg.norm(np.where(bad[..., None], 0.0, outward), axis=-1)
    codes.flag((full & ~bad & (length == 0.0)).any(axis=1), Code.VECTOR_ZERO)
    along = np.einsum("nfd,nfd->nf", np.where(bad[..., None], 0.0, outward), np.nan_to_num(polygons.normal))
    codes.flag((full & ~bad & (length > 0.0) & ~(np.abs(along) > _IN_PLANE * length)).any(axis=1),
               Code.OUTWARD_IN_PLANE)
    return np.where(along < 0.0, -1.0, 1.0)


def _fan(local: np.ndarray, values: np.ndarray, count: np.ndarray):
    """The triangles (0, j, j + 1) of each polygon (…, K − 2, 3, 3), their values (…, K − 2, 3) and
    whether each is a real triangle (…, K − 2); none when K < 3."""

    j = np.arange(1, local.shape[-2] - 1)
    real = (j + 1) < count[..., None]
    first = np.repeat(local[..., :1, :], len(j), axis=-2)
    corners = np.stack([first, local[..., j, :], local[..., j + 1, :]], axis=-2)
    triangle_values = np.stack([np.repeat(values[..., :1], len(j), axis=-1), values[..., j], values[..., j + 1]],
                               axis=-1)
    return corners, triangle_values, real


def _integrate_vertices(polygons: _Polygons, values: np.ndarray, use: np.ndarray):
    """∫ max(0, u), ∫ max(0, u) x (relative to vertex 0), the wetted area, the largest pressure and
    whether some pressure was negative, per polygon (N, F), for the polygons ``use``."""

    values = np.where(use[..., None] & polygons.real, values, 0.0)
    corners, triangle_values, real = _fan(polygons.local, values, polygons.count)
    triangle_values = np.where(real[..., None], triangle_values, 0.0)
    integral, moment, wetted = _integrate.clipped(corners, triangle_values)
    largest = np.where(polygons.real, np.maximum(values, 0.0), 0.0).max(axis=-1)
    negative = (np.where(polygons.real, values, 0.0) < 0.0).any(axis=-1)
    return integral.sum(axis=-1), moment.sum(axis=-2), wetted.sum(axis=-1), largest, negative


#: the finest subdivision of a function: 4⁸ = 65 536 small triangles per triangle of the fan (RF-9)
MAX_LEVEL = 8


def _check_options(rel_tol, max_edge) -> tuple[float, float | None]:
    rel_tol = float(rel_tol)
    if not 0.0 < rel_tol < 1.0:
        raise ValueError(f"rel_tol must be in (0, 1), not {rel_tol!r}")
    if max_edge is not None:
        max_edge = float(max_edge)
        if not (np.isfinite(max_edge) and max_edge > 0.0):
            raise ValueError(f"max_edge must be a finite positive length, not {max_edge!r}")
    return rel_tol, max_edge


def _evaluate(function, points: np.ndarray) -> np.ndarray:
    values = np.asarray(function(points), dtype=float)
    if values.shape != points.shape[:-1]:
        raise ValueError(f"the pressure function must give one value per point, {points.shape[:-1]}, "
                         f"got shape {values.shape}")
    return values


def _integrate_function(geometry: _Polygons, function, use: np.ndarray, codes: _batch.Codes, rel_tol: float,
                        max_edge: float | None):
    """The integrals of a function of points by subdivision (RF-9), per polygon (N, F): each
    triangle of the fan is cut into 4ᴸ small ones, the function is evaluated at their corners and
    each is integrated exactly with the pressure linear on it; level after level until the change
    of the force and of its moment is within ``rel_tol`` (and the small triangles within
    ``max_edge``), or ``MAX_LEVEL``. The error is that last change, relative to the force."""

    n, f = use.shape
    corners, _, real = _fan(geometry.local, np.zeros(geometry.local.shape[:-1]), geometry.count)
    t = corners.shape[2]
    integral, wetted, largest, error = (np.zeros((n, f)) for _ in range(4))
    moment = np.zeros((n, f, 3))
    negative = np.zeros((n, f), dtype=bool)
    edges = np.linalg.norm(corners - np.roll(corners, 1, axis=-2), axis=-1).max(axis=-1)
    longest = np.where(real, edges, 0.0).max(axis=-1, initial=0.0)
    need = np.zeros((n, f))
    if max_edge is not None:
        with np.errstate(divide="ignore"):
            need = np.clip(np.ceil(np.log2(np.maximum(longest, max_edge) / max_edge)), 0, MAX_LEVEL)
    active = use & (t > 0)
    level, before = 0, None
    while active.any():
        weights = _integrate.grid(level)[0]
        cases, faces = np.nonzero(active)
        local = weights @ corners[cases, faces]  # (A, T, G, 3)
        asked = real[cases, faces]
        points = np.full((n, f, t, len(weights), 3), np.nan)
        points[cases, faces] = np.where(asked[..., None, None], local + geometry.origin[cases, faces][:, None, None],
                                        np.nan)
        values = _evaluate(function, points.reshape(n, f, -1, 3)).reshape(n, f, t, len(weights))[cases, faces]
        broken = (asked[..., None] & ~np.isfinite(values)).any(axis=(1, 2))
        codes.flag(np.isin(np.arange(n), cases[broken]), Code.PRESSURE_NOT_FINITE)
        values = np.where(asked[..., None] & ~broken[:, None, None], values, 0.0)
        now_integral, now_moment, now_wetted = _integrate.subdivided(corners[cases, faces], values, level)
        now_integral, now_moment, now_wetted = now_integral.sum(axis=1), now_moment.sum(axis=1), now_wetted.sum(axis=1)
        integral[cases, faces], moment[cases, faces], wetted[cases, faces] = now_integral, now_moment, now_wetted
        largest[cases, faces] = np.maximum(values, 0.0).max(axis=(1, 2))
        negative[cases, faces] |= (values < 0.0).any(axis=(1, 2))
        if before is not None:
            old_integral, old_moment = before[0][cases, faces], before[1][cases, faces]
            change = np.maximum(np.abs(now_integral - old_integral),
                                np.linalg.norm(now_moment - old_moment, axis=-1)
                                / np.maximum(geometry.diameter[cases, faces], 1e-300))
            scale = np.maximum(now_integral, old_integral)
            error[cases, faces] = np.where(scale > 0.0, change / np.where(scale > 0.0, scale, 1.0), 0.0)
        done = (error[cases, faces] <= rel_tol) & (level >= need[cases, faces]) & (before is not None)
        done |= (level >= MAX_LEVEL) | broken
        active[cases[done], faces[done]] = False
        before = (integral.copy(), moment.copy())
        level += 1
    return integral, moment, wetted, largest, negative, error


def water_force(polygons, pressure, *, outward=None, wet=None, rel_tol: float = 1e-4,
                max_edge: float | None = None) -> WaterForceResult:
    """The water force on F plane convex polygons of each case (spec 007, RF-6 to RF-9, RF-11,
    RF-13, RF-17, RF-18).

    ``polygons`` (N, F, K, 3) in m, the vertices of each polygon in order, NaN after the last.
    ``pressure`` is either the nominal pressure at the vertices (N, F, K) in kPa (a scalar is the
    same everywhere; (F, K) is one case), linear on each triangle (0, j, j + 1) of the fan from the
    first vertex and integrated exactly (RF-8): the pressures of
    :func:`~ogr_coreblock.water.water_table_pressure` or
    :func:`~ogr_coreblock.water.linear_pressure` at the vertices, or a pressure that is linear by
    pieces, given as one polygon per piece (or with a vertex more where it bends and the fan starting
    on that line); or a function of points (RF-4, RF-9), see below. Only u > 0 acts (no suction, RF-11): each triangle is cut by its line of zero pressure.

    ``outward`` (N, F, 3): a vector on the outer side of each polygon, of any length and not in its
    plane; by default the right-hand normal of the order of its vertices, anticlockwise seen from
    outside as spec 004 gives its faces. The force is U = ∫ u dA against it, into the block (RF-6),
    as the theory manuals of wedges of both reference programs write it (Hoek and Bray 1981).
    ``wet`` (N, F) booleans: a dry polygon gives no force and its pressure is not used (RF-13).

    A function ``pressure(points)`` gets the points (N, F, Q, 3) of each case and polygon, the case
    first (so that it may depend on the sample), with NaN where nothing is asked (a dry polygon, one
    already done, the padding), and gives the nominal pressure (N, F, Q) in kPa; what it gives at the
    NaN points is not used, and it must not fail on them. Each triangle of the fan is cut into 4ᴸ
    small ones and the pressure is taken as linear on each, between its values at their corners; the
    level L grows until the change of the force and of its moment from the level before is within
    ``rel_tol`` of the force and the small triangles have sides within ``max_edge`` (m, if given:
    the spacing of a grid of pressures, so that no peak falls between the points), up to
    ``MAX_LEVEL``. That last change is the ``error`` of the result: with the second-order
    convergence of a linear interpolation it bounds the error of the result, which is about a third
    of it; beyond ``MAX_LEVEL`` it may be larger than ``rel_tol``.

    A polygon with fewer than three vertices or no area gives nothing and is not an error (RF-17).
    Codes: ``POLYGON_NOT_FINITE``, ``POLYGON_NOT_PLANAR``, ``POLYGON_NOT_CONVEX``,
    ``PRESSURE_NOT_FINITE`` (at a vertex, or given by the function at a point asked), then
    ``VECTOR_NOT_FINITE``, ``VECTOR_ZERO`` and ``OUTWARD_IN_PLANE`` for ``outward``, the first in
    this order (a function is only asked for the cases without another code). A ``rel_tol`` outside (0, 1), a ``max_edge`` that is not a finite positive length, or a
    function that gives another shape is the caller's mistake (``ValueError``). See :class:`WaterForceResult` for what it gives;
    ``total`` is the force spec 006 takes among the active forces (RF-18).

    Units: polygons, centres and ``max_edge`` in m; pressures in kPa; forces in kN; areas in m²; ``outward``
    without unit; ``rel_tol`` and ``error`` (relative) without unit."""

    f, k = _shape(polygons)
    rel_tol, max_edge = _check_options(rel_tol, max_edge)
    function = pressure if callable(pressure) else None
    items = [(polygons, (f, k, 3))]
    if function is None:
        items.append((_vertex_pressure(pressure, f, k), (f, k)))
    if outward is not None:
        items.append((outward, (f, 3)))
    if wet is not None:
        items.append((np.asarray(wet, dtype=bool), (f,)))
    arrays, n = _batch.to_batch(*items)
    polygons = arrays[0]
    values = arrays[1] if function is None else None
    outward = arrays[1 if function is not None else 2] if outward is not None else None
    wet = (arrays[-1] != 0.0) if wet is not None else np.ones((n, f), dtype=bool)
    codes = _batch.Codes(n)
    geometry = _Polygons(polygons, codes)
    use = wet & ~geometry.empty
    if function is None:
        codes.flag((use[..., None] & geometry.real & ~np.isfinite(values)).any(axis=(1, 2)),
                   Code.PRESSURE_NOT_FINITE)
    side = _side(outward, geometry, codes)
    use &= codes.valid[:, None]
    if function is None:
        integral, moment, wetted, largest, negative = _integrate_vertices(geometry, values, use)
        error = np.zeros((n, f))
    else:
        integral, moment, wetted, largest, negative, error = _integrate_function(geometry, function, use, codes,
                                                                                 rel_tol, max_edge)
        use &= codes.valid[:, None]
    return _result(geometry, side, use, codes, integral, moment, wetted, largest, negative, error)


def _result(geometry: _Polygons, side, use, codes: _batch.Codes, integral, moment, wetted, largest, negative,
            error) -> WaterForceResult:
    integral = np.where(use, integral, 0.0)
    direction = -side[..., None] * np.nan_to_num(geometry.normal)
    force = integral[..., None] * direction + 0.0  # no −0 where there is no force
    with np.errstate(invalid="ignore", divide="ignore"):
        centre = np.where((integral > 0.0)[..., None], geometry.origin + moment / integral[..., None], np.nan)
        mean = np.where(geometry.area > 0.0, integral / geometry.area, 0.0)
    ok = codes.valid
    cases = ok[:, None]
    return WaterForceResult(
        force=np.where(cases[..., None], force, np.nan),
        magnitude=np.where(cases, integral, np.nan),
        centre=np.where(cases[..., None], centre, np.nan),
        area=np.where(cases, geometry.area, np.nan),
        wetted_area=np.where(cases & use, wetted, np.where(cases, 0.0, np.nan)),
        mean_pressure=np.where(cases, mean, np.nan),
        max_pressure=np.where(cases & use, largest, np.where(cases, 0.0, np.nan)),
        clipped=cases & use & negative,
        error=np.where(cases & use, error, np.where(cases, 0.0, np.nan)),
        total=codes.nan(force.sum(axis=1)),
        valid=ok,
        code=codes.code,
    )


def face_polygons(vertices, faces) -> PolygonsResult:
    """The polygons of the faces of a block of spec 004 (spec 007, RF-16), to give to
    :func:`water_force`.

    ``vertices`` (N, P, V, 3) and ``faces`` (N, P, m, W) are those of
    :class:`~ogr_coreblock.geometry.BlockResult`: for each convex part, its vertices, and for each
    half-space the indices of the vertices of its face in that part, anticlockwise seen from outside,
    −1 after the last. The polygon f = i · P + k is the face of the half-space i in the part k, with
    its vertices in that order (so its right-hand normal is the outward one) and NaN after the last;
    a half-space that gives no face in a part (a partition, or one the part does not use) gives a
    polygon all NaN. Codes: ``POINT_NOT_FINITE`` for a vertex used by a face that is NaN or infinite.
    An index below −1 or beyond the vertices is the caller's mistake (``ValueError``).

    Units: vertices and polygons in m; indices without unit."""

    vertices = np.asarray(vertices, dtype=float)
    faces = np.asarray(faces)
    if vertices.ndim not in (3, 4) or vertices.shape[-1] != 3:
        raise ValueError(f"vertices must be (P, V, 3) or (N, P, V, 3), got shape {vertices.shape}")
    if faces.ndim != vertices.ndim:
        raise ValueError(f"faces must be (P, m, W) or (N, P, m, W) like the vertices, got shape {faces.shape}")
    p, v = vertices.shape[-3], vertices.shape[-2]
    m, w = faces.shape[-2], faces.shape[-1]
    if not np.issubdtype(faces.dtype, np.integer):
        raise ValueError(f"faces must be indices (integers), got {faces.dtype}")
    if faces.size and (faces.min() < -1 or faces.max() >= v):
        raise ValueError(f"a face refers to a vertex out of range [−1, {v})")
    (vertices, faces), n = _batch.to_batch((vertices, (p, v, 3)), (faces, (p, m, w)))
    faces = faces.astype(np.int64)
    used = faces >= 0
    parts = np.arange(p)[None, :, None, None]
    picked = vertices[np.arange(n)[:, None, None, None], parts, np.where(used, faces, 0)]
    codes = _batch.Codes(n)
    codes.flag((used[..., None] & ~np.isfinite(picked)).any(axis=(1, 2, 3, 4)), Code.POINT_NOT_FINITE)
    # (N, P, m, W, 3) → (N, m, P, W, 3): half-space first, part second
    polygons = np.where(used[..., None], picked, np.nan).transpose(0, 2, 1, 3, 4).reshape(n, m * p, w, 3)
    half_space = np.broadcast_to(np.repeat(np.arange(m), p), (n, m * p))
    part = np.broadcast_to(np.tile(np.arange(p), m), (n, m * p))
    ok = codes.valid[:, None]
    return PolygonsResult(
        polygons=np.where(ok[..., None, None], polygons, np.nan),
        half_space=np.where(ok, half_space, -1),
        part=np.where(ok, part, -1),
        valid=codes.valid,
        code=codes.code,
    )
