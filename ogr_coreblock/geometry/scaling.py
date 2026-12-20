# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Scaling blocks (spec 013): the measures of a block that the user can limit, the block scaled
about a centre, the factor of each limit and the one that governs, and the reduction of a socket
wedge to a line.

Scaling a block by a factor s ∈ (0, 1] about a centre c takes each half-space that moves, n · x ≤ d,
to n · x ≤ n · c + s (d − n · c), and leaves the others as they are (RF-2). When the plane of every
half-space that does not move goes through c, the result is the homothetic block of ratio s and
centre c: «all linear wedge dimensions are scaled by the same factor», as the wedge-size tutorial of
the reference program for wedges in slopes says, and the factor of a limit is «the smallest ratio of
scaled dimension / original dimension». Which centre, and which half-spaces move, is the program's
choice (spec 013, «Decisiones»).
"""

from __future__ import annotations

from enum import IntEnum

import numpy as np

from .. import _batch
from ..orientation.codes import Code
from ..orientation.planes import DEFAULT_TOL_DEG
from ._hull import REL_TOL
from .layout import BlockLayout, FaceKind
from .polyhedra import block, trace_lengths
from .results import HalfSpacesResult, LineScaleResult, MeasuresResult, ScaleResult

#: the kinds of trace of RF-1: the longest on one free face (slopes) or their sum (tunnels)
TRACE_KINDS = ("longest", "total")


class ScaleParameter(IntEnum):
    """A parameter a block is scaled by (spec 013, RF-5), in the order that breaks ties. ``NONE``: the
    block is not scaled. −1 in a case that is not valid."""

    NONE = 0
    #: the trace of a half-space on the free faces
    TRACE_LENGTH = 1
    #: the largest distance between two points of a face
    PERSISTENCE = 2
    VOLUME = 3
    #: the volume times the unit weight
    WEIGHT = 4
    #: the area of the free faces
    EXPOSED_AREA = 5
    #: the largest distance of a vertex to the nearest plane of a free face
    APEX_HEIGHT = 6
    #: the length along a direction (the out-of-plane length of a tunnel wedge)
    EXTENT = 7


def _spread(value, core: tuple[int, ...], n: int) -> np.ndarray:
    """``value`` as n cases of shape ``core``: one case is spread to all; n cases are kept."""

    array = np.asarray(value, dtype=float)
    if array.shape == core:
        return np.broadcast_to(array, (n, *core))
    if array.shape == (n, *core):
        return array
    if array.ndim == 0:
        return np.broadcast_to(array, (n, *core))
    raise ValueError(f"expected shape {core} or {(n, *core)}, got {array.shape}")


def _measures(geometry, normals: np.ndarray, ds: np.ndarray, kinds: tuple[int, ...], unit_weight, direction,
              trace: str) -> MeasuresResult:
    """The measures of RF-1 of the blocks ``geometry`` (a :class:`BlockResult` of ``normals`` and
    ``ds``)."""

    n, m = geometry.persistence.shape
    free = np.array([kind == FaceKind.FREE for kind in kinds], dtype=bool)
    valid = geometry.valid
    traces = trace_lengths(np.nan_to_num(geometry.edge_length), over=free)
    trace_values = traces.longest if trace == "longest" else traces.total
    exposed = np.where(free[None, :], np.nan_to_num(geometry.face_area), 0.0).sum(axis=1)

    # the apex height over the planes of the free faces that are faces of this block
    vertices = geometry.vertices.reshape(n, -1 if n else int(np.prod(geometry.vertices.shape[1:3])), 3)
    there = np.isfinite(vertices).all(axis=2)
    points = np.where(there[..., None], vertices, 0.0)
    length = np.linalg.norm(normals, axis=2)
    safe = np.where(length > 0.0, length, 1.0)
    distance = np.abs(np.einsum("nkd,nvd->nvk", normals / safe[..., None], points) - (ds / safe)[:, None, :])
    planes = free[None, :] & ~geometry.redundant
    nearest = np.where(planes[:, None, :], distance, np.inf).min(axis=2, initial=np.inf)
    apex = np.where(there, nearest, -np.inf).max(axis=1, initial=-np.inf)
    apex = np.where(planes.any(axis=1) & there.any(axis=1), apex, np.nan)

    unit_weight = _spread(unit_weight, (), n)
    weight_ok = np.isfinite(unit_weight) & (unit_weight > 0.0)
    weight = np.where(weight_ok, geometry.volume * np.where(weight_ok, unit_weight, 0.0), np.nan)
    direction = _spread(direction, (3,), n)
    size = np.linalg.norm(direction, axis=1)
    direction_ok = np.isfinite(direction).all(axis=1) & (size > 0.0)
    u = np.where(direction_ok[:, None], direction, 0.0) / np.where(direction_ok, size, 1.0)[:, None]
    t = np.einsum("nvd,nd->nv", points, u)
    span = np.where(there, t, -np.inf).max(axis=1, initial=-np.inf) - np.where(there, t, np.inf).min(axis=1, initial=np.inf)
    extent = np.where(direction_ok & there.any(axis=1), span, np.nan)

    def blank(values):
        values = np.array(values, dtype=float)
        values[~valid] = np.nan
        return values

    return MeasuresResult(blank(trace_values), blank(geometry.persistence), blank(geometry.volume), blank(weight),
                          blank(exposed), blank(apex), blank(extent), valid, geometry.code)


def _check_trace(trace: str) -> str:
    if trace not in TRACE_KINDS:
        raise ValueError(f"trace must be one of {TRACE_KINDS}, not {trace!r}")
    return trace


def block_measures(normals, ds, unit_weight=np.nan, direction=np.nan, *, layout: BlockLayout | None = None,
                   trace: str = "longest", rel_tol: float = REL_TOL,
                   angle_tol: float = DEFAULT_TOL_DEG) -> MeasuresResult:
    """The measures of a block that the user can limit (spec 013, RF-1), with the definitions of spec
    004.

    The block nᵢ · x ≤ dᵢ as :func:`~ogr_coreblock.geometry.block` takes it, with its ``layout`` (also
    a block of convex parts); the faces of kind ``FREE`` are its free faces. ``trace``: the trace of
    each half-space on the free faces, the longest of them (``"longest"``, the slope programs: the
    larger on the slope face and on the upper face) or their sum (``"total"``, the tunnel program:
    along the excavation) (:func:`~ogr_coreblock.geometry.trace_lengths`); ``persistence``, the
    largest distance between two points of each face; ``volume``; ``weight``, the volume times
    ``unit_weight`` (NaN without a finite positive one); ``exposed_area``, the sum of the areas of the
    free faces; ``apex_height``, the largest distance of a vertex to the nearest plane of a free face
    that is a face of the block (spec 004, RF-8; NaN without free faces); ``extent``, the length
    along ``direction`` (spec 004, RF-9; NaN without one). A block that is not valid has the code of
    spec 004 and NaN. ``rel_tol`` and ``angle_tol`` as :func:`~ogr_coreblock.geometry.block`.

    Units: ``ds``, traces, persistences, the apex height and the extent in m; areas in m²; the volume
    in m³; ``unit_weight`` in kN/m³; the weight in kN; the normals and ``direction`` without unit."""

    trace = _check_trace(trace)
    normals = np.asarray(normals, dtype=float)
    geometry = block(normals, ds, layout, rel_tol, angle_tol)
    n, m = geometry.persistence.shape
    kinds = (BlockLayout.default(m) if layout is None else layout).kinds
    normals = np.nan_to_num(np.broadcast_to(normals, (n, m, 3)))
    ds = np.nan_to_num(np.broadcast_to(np.asarray(ds, dtype=float), (n, m)))
    return _measures(geometry, normals, ds, kinds, unit_weight, direction, trace)


def _moves(moves, layout: BlockLayout | None, m: int) -> np.ndarray:
    """Which of the m half-spaces move: ``moves`` if given, else the joints of ``layout`` (every one
    without a layout, whose half-spaces are all joints)."""

    if moves is None:
        kinds = (BlockLayout.default(m) if layout is None else layout).kinds
        return np.array([kind == FaceKind.JOINT for kind in kinds], dtype=bool)
    moves = np.asarray(moves, dtype=bool)
    if moves.shape != (m,):
        raise ValueError(f"moves must be {m} booleans, not of shape {moves.shape}")
    return moves


def _scale(normals: np.ndarray, ds: np.ndarray, centre: np.ndarray, factor, moves: np.ndarray) -> np.ndarray:
    """The d of the scaled half-spaces: n · c + s (d − n · c) where they move, d elsewhere (RF-2)."""

    at_centre = np.einsum("nkd,nd->nk", normals, centre)
    factor = np.asarray(factor, dtype=float)
    factor = factor[:, None] if factor.ndim == 1 else factor
    return np.where(moves, at_centre + factor * (ds - at_centre), ds)


def _centre_codes(normals: np.ndarray, ds: np.ndarray, centre: np.ndarray, moves: np.ndarray,
                  codes: _batch.Codes, rel_tol: float) -> None:
    """``POINT_NOT_FINITE`` for a centre with a NaN; ``SCALE_CENTRE_OUTSIDE`` for one outside a
    half-space that moves, beyond ``rel_tol`` of the size of the data."""

    codes.not_finite(centre, Code.POINT_NOT_FINITE)
    length = np.linalg.norm(normals, axis=2)
    safe = np.where(length > 0.0, length, 1.0)
    with np.errstate(invalid="ignore"):
        gap = (ds - np.einsum("nkd,nd->nk", normals, np.nan_to_num(centre))) / safe
        size = 1.0 + np.abs(ds / safe).max(axis=1, initial=0.0) + np.linalg.norm(np.nan_to_num(centre), axis=1)
        outside = (moves[None, :] & (gap < -rel_tol * size[:, None])).any(axis=1)
    codes.flag(outside, Code.SCALE_CENTRE_OUTSIDE)


def _check_half_spaces(normals, ds, centre, factor=None):
    """The batches of a scaling and their first codes (the half-spaces as spec 004 checks them)."""

    normals = np.asarray(normals, dtype=float)
    m = normals.shape[-2] if normals.ndim >= 2 else 0
    if m < 1:
        raise ValueError(f"a block needs at least one half-space; normals of shape {normals.shape}")
    items = [(normals, (m, 3)), (ds, (m,)), (centre, 1)] + ([] if factor is None else [(factor, 0)])
    arrays, n = _batch.to_batch(*items)
    codes = _batch.Codes(n)
    codes.not_finite(arrays[0], Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag((np.linalg.norm(arrays[0], axis=2) == 0.0).any(axis=1), Code.VECTOR_ZERO)
    codes.not_finite(arrays[1], Code.DISTANCE_NOT_FINITE)
    return arrays, m, n, codes


def scaled_half_spaces(normals, ds, centre, factor, *, layout: BlockLayout | None = None, moves=None,
                       rel_tol: float = REL_TOL) -> HalfSpacesResult:
    """The half-spaces of a block scaled by a factor s about a centre c (spec 013, RF-2, RF-3).

    Each half-space that moves, n · x ≤ d, becomes n · x ≤ n · c + s (d − n · c); the others stay.
    ``moves``: m booleans; by default the joints of ``layout`` (``FaceKind.JOINT``), and every
    half-space without a layout. When the plane of every half-space that does not move goes through
    c, the block is the homothetic one of ratio s and centre c (its vertices c + s (v − c)): that is
    the scaling of the reference programs («all linear wedge dimensions are scaled by the same
    factor»). With c inside every half-space that moves, the blocks are nested: the smaller the s, the
    smaller the block.

    ``normals`` (N, m, 3) and ``ds`` (N, m) as :func:`~ogr_coreblock.geometry.block` takes them;
    ``centre`` (N, 3); ``factor`` (N,) in (0, 1]. Codes: those of the half-spaces of spec 004,
    ``POINT_NOT_FINITE`` (the centre), ``SCALE_CENTRE_OUTSIDE`` (outside a half-space that moves,
    beyond ``rel_tol`` of the size of the data), ``SCALE_FACTOR_INVALID``.

    Units: ``ds``, ``centre`` and the result in m; the normals and ``factor`` without unit."""

    (normals, ds, centre, factor), m, n, codes = _check_half_spaces(normals, ds, centre, factor)
    moves = _moves(moves, layout, m)
    _centre_codes(normals, ds, centre, moves, codes, rel_tol)
    with np.errstate(invalid="ignore"):
        codes.flag(~((factor > 0.0) & (factor <= 1.0)), Code.SCALE_FACTOR_INVALID)
    ok = codes.valid
    scaled = _scale(np.where(ok[:, None, None], normals, 0.0), np.where(ok[:, None], ds, 0.0),
                    np.where(ok[:, None], centre, 0.0), np.where(ok, factor, 1.0), moves)
    return HalfSpacesResult(codes.nan(normals), codes.nan(scaled), ok, codes.code)


#: a scaling that is not a homothety: the factors scanned first (k/16), and then the bisection steps
#: between the largest that fits and the next one (1/16 · 2⁻⁴⁶ ≈ 1e-15)
SCAN_STEPS = 16
BISECTION_STEPS = 46

#: the measures a limit acts on, in the order of the ties (RF-5), with the power of s they scale with
_MEASURES = (("trace", ScaleParameter.TRACE_LENGTH, 1), ("persistence", ScaleParameter.PERSISTENCE, 1),
             ("volume", ScaleParameter.VOLUME, 3), ("weight", ScaleParameter.WEIGHT, 3),
             ("exposed_area", ScaleParameter.EXPOSED_AREA, 2), ("apex_height", ScaleParameter.APEX_HEIGHT, 1),
             ("extent", ScaleParameter.EXTENT, 1))


def _limit_codes(limits: list[np.ndarray], codes: _batch.Codes) -> None:
    """``SCALE_LIMIT_INVALID`` for a limit given (not NaN) that is not a positive finite number."""

    for limit in limits:
        with np.errstate(invalid="ignore"):
            bad = ~np.isnan(limit) & ~(np.isfinite(limit) & (limit > 0.0))
        codes.flag(bad if bad.ndim == 1 else bad.any(axis=1), Code.SCALE_LIMIT_INVALID)


def scale_block(normals, ds, centre, trace_limit=np.nan, persistence_limit=np.nan, volume_limit=np.nan,
                weight_limit=np.nan, area_limit=np.nan, apex_limit=np.nan, extent_limit=np.nan, unit_weight=np.nan,
                direction=np.nan, *, layout: BlockLayout | None = None, moves=None, trace: str = "longest",
                rel_tol: float = REL_TOL, angle_tol: float = DEFAULT_TOL_DEG) -> ScaleResult:
    """A block scaled to its limits (spec 013, RF-4–RF-8, RF-10): the largest factor s ∈ (0, 1] for
    which no limited measure of the block scaled by :func:`scaled_half_spaces` passes its limit.

    For each limit, the largest s for which its measure (:func:`block_measures`) does not pass it: 1
    if the block already complies, and 1 for a measure that is 0 in the block (it never governs).
    When the plane of every half-space that does not move, and that is a face or a partition of the
    block, goes through the centre (within ``rel_tol`` of the diagonal of the box of its vertices),
    the scaled block is the homothetic one and s = (limit / measure)^(1/k), with k = 1 for traces,
    persistences, the apex height and the extent, 2 for the exposed area and 3 for the volume and
    the weight: «the smallest ratio of scaled dimension / original dimension» of the wedge-size
    tutorial of the reference program for wedges in slopes. Otherwise the scaled blocks are nested
    (the centre inside), so the volume, the weight, the exposed area, the apex height, the extent and
    the measures of the still faces grow with s, but the trace and the persistence of a face that
    moves need not (a still face off the centre takes part of the free face): s is the largest that
    fits on a scan of ``SCAN_STEPS`` factors, refined by bisection (``BISECTION_STEPS``) towards the
    next one, keeping the side that complies. The block takes the smallest s of its
    limits, «the scaling parameter which gives the smallest wedge», as the helps of the three
    reference programs say; ``governing`` and ``face`` say which limit gave it, the first in the order
    of :class:`ScaleParameter` (traces and persistences by half-space) if several give the same s.

    ``normals``, ``ds``, ``centre``, ``layout`` and ``moves`` as :func:`scaled_half_spaces`;
    ``trace_limit`` and ``persistence_limit`` per half-space, (N, m) or (m,), the continuity of each
    joint; ``volume_limit``, ``weight_limit``, ``area_limit`` (exposed area), ``apex_limit`` and
    ``extent_limit`` per block; a limit NaN (the default) does not act. ``unit_weight`` (needed to
    limit the weight), ``direction`` (to limit the extent) and ``trace`` as :func:`block_measures`.
    Codes: those of :func:`scaled_half_spaces` and of the block of spec 004, ``SCALE_LIMIT_INVALID``
    (a limit that is not a positive finite number), ``UNIT_WEIGHT_INVALID`` (a weight limited without
    a finite positive unit weight), ``VECTOR_NOT_FINITE`` or ``VECTOR_ZERO`` (an extent limited without
    a direction). ``rel_tol`` as :func:`scaled_half_spaces` and :func:`~ogr_coreblock.geometry.block`;
    ``angle_tol`` as :func:`~ogr_coreblock.geometry.block`.

    Units: ``ds``, ``centre``, traces, persistences, the apex height, the extent and their limits in m;
    areas and the area limit in m²; the volume and its limit in m³; ``unit_weight`` in kN/m³; the
    weight and its limit in kN; the normals, ``direction`` and ``factor`` without unit."""

    trace = _check_trace(trace)
    (normals, ds, centre), m, n, codes = _check_half_spaces(normals, ds, centre)
    layout = BlockLayout.default(m) if layout is None else layout
    layout.check(m)
    moves = _moves(moves, layout, m)
    _centre_codes(normals, ds, centre, moves, codes, rel_tol)
    per_face = [np.array(_spread(limit, (m,), n), dtype=float) for limit in (trace_limit, persistence_limit)]
    per_block = [np.array(_spread(limit, (), n), dtype=float)
                 for limit in (volume_limit, weight_limit, area_limit, apex_limit, extent_limit)]
    _limit_codes(per_face + per_block, codes)
    unit_weight = np.array(_spread(unit_weight, (), n), dtype=float)
    direction = np.array(_spread(direction, (3,), n), dtype=float)
    with np.errstate(invalid="ignore"):
        codes.flag(~np.isnan(per_block[1]) & ~(np.isfinite(unit_weight) & (unit_weight > 0.0)),
                   Code.UNIT_WEIGHT_INVALID)
        limited = ~np.isnan(per_block[4])
        codes.flag(limited & ~np.isfinite(direction).all(axis=1), Code.VECTOR_NOT_FINITE)
        codes.flag(limited & (np.linalg.norm(direction, axis=1) == 0.0), Code.VECTOR_ZERO)

    # the block of factor 1, on placeholders where the data are already bad
    ok = codes.valid
    normals = np.where(ok[:, None, None], normals, np.eye(3)[np.arange(m) % 3])
    ds = np.where(ok[:, None], ds, 1.0)
    centre = np.where(ok[:, None], centre, 0.0)
    geometry = block(normals, ds, layout, rel_tol, angle_tol)
    first = ok & ~geometry.valid
    codes.code[first] = geometry.code[first]
    maximum = _measures(geometry, normals, ds, layout.kinds, unit_weight, direction, trace)

    # is the scaling a homothety? (every still face or partition through the centre)
    vertices = geometry.vertices.reshape(n, -1 if n else int(np.prod(geometry.vertices.shape[1:3])), 3)
    with np.errstate(invalid="ignore"):
        size = np.linalg.norm(np.nanmax(vertices, axis=1, initial=-np.inf) - np.nanmin(vertices, axis=1, initial=np.inf), axis=1)
    length = np.linalg.norm(normals, axis=2)
    off = np.abs(np.einsum("nkd,nd->nk", normals, centre) - ds) / length
    partition = np.array([kind == FaceKind.PARTITION for kind in layout.kinds])
    still = ~moves[None, :] & (~geometry.redundant | partition[None, :])
    homothetic = ~(still & (off > rel_tol * np.where(np.isfinite(size), size, 0.0)[:, None])).any(axis=1)

    # the candidates: (measure, parameter, face, current value (N,), limit (N,), power)
    candidates = []
    limits = {"trace": per_face[0], "persistence": per_face[1], "volume": per_block[0], "weight": per_block[1],
              "exposed_area": per_block[2], "apex_height": per_block[3], "extent": per_block[4]}
    for field, parameter, power in _MEASURES:
        current, limit = getattr(maximum, field), limits[field]
        if current.ndim == 2:
            candidates += [(field, parameter, i, current[:, i], limit[:, i], power) for i in range(m)]
        else:
            candidates.append((field, parameter, -1, current, limit, power))
    factors = np.ones((n, len(candidates)))
    pending = []
    for c, (field, parameter, face, current, limit, power) in enumerate(candidates):
        with np.errstate(invalid="ignore", divide="ignore"):
            acts = codes.valid & ~np.isnan(limit) & (current > limit) & (current > 0.0)
            factors[:, c] = np.where(acts & homothetic, (limit / np.where(acts, current, 1.0)) ** (1.0 / power), 1.0)
        pending += [(case, c) for case in np.nonzero(acts & ~homothetic)[0]]
    if pending:
        cases = np.array([case for case, _ in pending])
        which = [candidates[c] for _, c in pending]
        target = np.array([limit[case] for (case, _), (_, _, _, _, limit, _) in zip(pending, which)])

        def fits(factor):
            scaled = _scale(normals[cases], ds[cases], centre[cases], factor, moves)
            part = _measures(block(normals[cases], scaled, layout, rel_tol, angle_tol), normals[cases], scaled,
                             layout.kinds, unit_weight[cases], direction[cases], trace)
            value = np.array([getattr(part, field)[k] if face < 0 else getattr(part, field)[k, face]
                              for k, (field, _, face, _, _, _) in enumerate(which)])
            return ~(value > target)  # a degenerate block (NaN) fits

        # the trace or the persistence of a face that moves need not grow with s when a still face is off
        # the centre: the scan finds the largest factor that fits on a grid, the bisection refines it
        low, high = np.zeros(len(cases)), np.ones(len(cases))
        for k in range(SCAN_STEPS - 1, 0, -1):
            grid = k / SCAN_STEPS
            new = fits(np.full(len(cases), grid)) & (low == 0.0)
            low, high = np.where(new, grid, low), np.where(new, grid + 1.0 / SCAN_STEPS, high)
        high = np.where(low == 0.0, 1.0 / SCAN_STEPS, high)
        for _ in range(BISECTION_STEPS):
            middle = 0.5 * (low + high)
            ok_middle = fits(middle)
            low, high = np.where(ok_middle, middle, low), np.where(ok_middle, high, middle)
        for (case, c), value in zip(pending, low):
            factors[case, c] = value

    best = np.argmin(factors, axis=1) if len(candidates) else np.zeros(n, dtype=np.int64)
    factor = factors[np.arange(n), best] if len(candidates) else np.ones(n)
    governing = np.array([int(candidates[b][1]) for b in best], dtype=np.int64)
    face = np.array([candidates[b][2] for b in best], dtype=np.int64)
    not_scaled = factor >= 1.0
    governing[not_scaled] = int(ScaleParameter.NONE)
    face[not_scaled] = -1

    scaled_ds = _scale(normals, ds, centre, factor, moves)
    final = _measures(block(normals, scaled_ds, layout, rel_tol, angle_tol), normals, scaled_ds, layout.kinds,
                      unit_weight, direction, trace)
    good = codes.valid
    governing[~good] = -1
    face[~good] = -1
    return ScaleResult(codes.nan(factor), governing, face, codes.nan(scaled_ds), *(codes.nan(value) for value in
                       final[:7]), good, codes.code)


def _largest_factor(a: np.ndarray, b: np.ndarray, e: np.ndarray, tol: np.ndarray) -> np.ndarray:
    """The largest s of the polygons {(t, s) : a t + b s ≤ e} (N, K rows each), NaN where it is
    empty: the best of its vertices, the intersections of two of its lines that satisfy every row."""

    k = a.shape[1]
    i, j = np.triu_indices(k, 1)
    det = a[:, i] * b[:, j] - a[:, j] * b[:, i]
    with np.errstate(invalid="ignore", divide="ignore"):
        t = (e[:, i] * b[:, j] - e[:, j] * b[:, i]) / det
        s = (a[:, i] * e[:, j] - a[:, j] * e[:, i]) / det
        slack = a[:, None, :] * t[..., None] + b[:, None, :] * s[..., None] - e[:, None, :]
        feasible = (np.abs(det) > 1e-14) & (slack <= tol[:, None, None]).all(axis=2)
    return np.where(feasible, s, -np.inf).max(axis=1, initial=-np.inf)


def scale_to_line(normals, ds, centre, point, direction, *, layout: BlockLayout | None = None,
                  moves=None) -> LineScaleResult:
    """The largest factor s ∈ (0, 1] for which the block scaled by :func:`scaled_half_spaces` touches
    a line (spec 013, RF-9): to reduce a socket wedge, one that does not reach the crest, «until the
    wedge intersects the crest of the slope», as the theory manual of basal-joint wedges of the
    reference program for wedges in slopes says (§5).

    The line is p + t u. In each convex part, every half-space that moves gives (n · u) t − (d − n · c)
    s ≤ n · c − n · p and every other one (n · u) t ≤ d − n · p (turned round where the part uses it
    so): a polygon in (t, s), with 0 ≤ s ≤ 1 and |t| bounded far beyond the data; its largest s is at
    one of its vertices. The block touches the line for the s of some part; the result is the largest
    of them, and ``found`` is False (``factor`` NaN) when no s > 0 touches. With the centre inside
    every half-space that moves the scaled blocks are nested and never reach a line the block of
    factor 1 misses; nor with the centre on the line: the reduction needs a centre that the program
    chooses (spec 013, «Decisiones»).

    ``normals``, ``ds``, ``centre``, ``layout`` and ``moves`` as :func:`scaled_half_spaces` (here the
    centre may be anywhere); ``point`` (N, 3) and ``direction`` (N, 3, any length) of the line. Codes:
    those of the half-spaces of spec 004, ``POINT_NOT_FINITE`` (the centre or the point),
    ``VECTOR_NOT_FINITE`` and ``VECTOR_ZERO`` (the direction).

    Units: ``ds``, ``centre`` and ``point`` in m; the normals, ``direction`` and ``factor`` without
    unit."""

    (normals, ds, centre), m, n, codes = _check_half_spaces(normals, ds, centre)
    layout = BlockLayout.default(m) if layout is None else layout
    layout.check(m)
    moves = _moves(moves, layout, m)
    (point, direction), _ = _batch.to_batch((point, 1), (direction, 1))
    point, direction = np.broadcast_to(point, (n, 3)), np.broadcast_to(direction, (n, 3))
    codes.not_finite(centre, Code.POINT_NOT_FINITE)
    codes.not_finite(point, Code.POINT_NOT_FINITE)
    codes.not_finite(direction, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag(np.linalg.norm(direction, axis=1) == 0.0, Code.VECTOR_ZERO)
    ok = codes.valid
    normals = np.where(ok[:, None, None], normals, 1.0)
    ds = np.where(ok[:, None], ds, 1.0)
    centre, point = np.where(ok[:, None], centre, 0.0), np.where(ok[:, None], point, 0.0)
    u = np.where(ok[:, None], direction, 1.0)
    u = u / np.linalg.norm(u, axis=1)[:, None]

    length = np.linalg.norm(normals, axis=2)
    unit, d = normals / length[..., None], ds / length
    at_centre = np.einsum("nkd,nd->nk", unit, centre)
    at_point = np.einsum("nkd,nd->nk", unit, point)
    along = np.einsum("nkd,nd->nk", unit, u)
    size = 1.0 + np.abs(d).max(axis=1) + np.linalg.norm(centre, axis=1) + np.linalg.norm(point, axis=1)
    reach = 1e6 * size  # |t| bound: far beyond the block
    tol = 1e-9 * size
    best = np.full(n, -np.inf)
    for row in layout.parts:
        row = np.asarray(row, dtype=float)
        used = np.nonzero(row)[0]
        sign = row[used]
        a = along[:, used] * sign
        b = np.where(moves[used], -(d[:, used] - at_centre[:, used]), 0.0) * sign
        e = np.where(moves[used], at_centre[:, used], d[:, used]) * sign - at_point[:, used] * sign
        frame = np.array([[0.0, 1.0, 1.0], [0.0, -1.0, 0.0], [1.0, 0.0, np.nan], [-1.0, 0.0, np.nan]])
        a = np.concatenate([a, np.broadcast_to(frame[:, 0], (n, 4))], axis=1)
        b = np.concatenate([b, np.broadcast_to(frame[:, 1], (n, 4))], axis=1)
        e = np.concatenate([e, np.stack([np.ones(n), np.zeros(n), reach, reach], axis=1)], axis=1)
        best = np.maximum(best, _largest_factor(a, b, e, tol))
    found = ok & (best > 1e-12)
    factor = np.where(found, np.minimum(best, 1.0), np.nan)
    return LineScaleResult(codes.nan(factor), found, ok, codes.code)
