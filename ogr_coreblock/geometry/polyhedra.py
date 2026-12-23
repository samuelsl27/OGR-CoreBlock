# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Blocks as convex polyhedra, or unions of convex parts, and their measures (spec 004, RF-1 to
RF-9, RF-15 to RF-21).

A block is the intersection of the half-spaces nᵢ · x ≤ dᵢ: ``normals`` (N, m, 3), the outward
normals, of any non-zero length, and ``ds`` (N, m), in metres, in the global axes x East, y North,
z up. Its :class:`~ogr_coreblock.geometry.BlockLayout` says what each half-space is and which
convex parts use it (RF-1, RF-19); it is the same for the whole batch (RF-18). How a part is
computed, and the tolerance ``rel_tol`` (RF-15), are explained in :mod:`._hull`.
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ..orientation._degrees import NUMERIC_ZERO, atan2d
from ..orientation._vectors import unit
from ..orientation.codes import Code
from ..orientation.planes import DEFAULT_TOL_DEG, _sin_tol
from ..orientation.results import AngleResult
from ._hull import REL_TOL, convex_part
from .layout import BlockLayout, FaceKind
from .results import BlockResult, CrossingResult, HalfSpacesResult, HeightResult, LengthResult, TraceResult

#: The most cases (blocks × parts) of one call to :func:`convex_part`: the parts of a block with the
#: same number of half-spaces are computed together, in pieces of at most this many cases, so that
#: a large batch of many parts does not multiply the memory of one call (spec 004, change of
#: 2026-12-08). Every case is computed on its own, so the pieces change no number but, at most, by
#: the rounding of its sums (RF-23, change of 2026-12-23).
_PIECE = 100_000


def _check_rel_tol(rel_tol) -> float:
    rel_tol = float(rel_tol)
    if not 0.0 < rel_tol <= 1e-3:
        raise ValueError(f"rel_tol must be in (0, 1e-3], not {rel_tol!r}")
    return rel_tol


def _half_spaces(normals, ds) -> tuple[np.ndarray, np.ndarray, int, int, _batch.Codes]:
    """Batches of half-spaces (N, m, 3) and (N, m), m, N and their codes: a NaN or a null normal,
    or a NaN d, gives its case a code (the first in the order of the arguments)."""

    normals = np.asarray(normals, dtype=float)
    m = normals.shape[-2] if normals.ndim >= 2 else 0
    if m < 1:
        raise ValueError(f"a block needs at least one half-space; normals of shape {normals.shape}")
    (normals, ds), n = _batch.to_batch((normals, (m, 3)), (ds, (m,)))
    codes = _batch.Codes(n)
    codes.not_finite(normals, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        length = np.linalg.norm(normals, axis=2)
    codes.flag((length == 0.0).any(axis=1), Code.VECTOR_ZERO)
    codes.not_finite(ds, Code.DISTANCE_NOT_FINITE)
    return normals, ds, m, n, codes


#: The most pairs of points measured at once by :func:`_persistence` (about 50 MB of differences).
_PAIRS = 2_000_000


def _persistence(case: np.ndarray, face: np.ndarray, points: np.ndarray, n: int, m: int) -> np.ndarray:
    """The largest distance between two of the points of each face (N, m) (RF-7): ``points`` (K, 3)
    are the real points of the faces, each with its ``case`` and its ``face`` (K,); a face without
    points has 0. The faces are measured in groups of about the same number of points (the next
    power of 2), padded with NaN only to the size of their group, so that the work is Σ c² over the
    faces and not the square of every padding slot of every part (spec 004, change of 2026-12-08);
    the pairs and the formula of each distance are those of every point against every point."""

    result = np.zeros(n * m)
    if not len(points):
        return result.reshape(n, m)
    key = case * m + face
    order = np.argsort(key, kind="stable")
    key, points = key[order], points[order]
    count = np.bincount(key, minlength=n * m)
    start = np.concatenate([[0], np.cumsum(count)[:-1]])
    rank = np.arange(len(key)) - start[key]  # the place of each point in its face
    faces = np.flatnonzero(count >= 2)
    size = 1 << np.ceil(np.log2(count[faces])).astype(np.int64)
    for width in np.unique(size):
        group = faces[size == width]
        rows = max(1, _PAIRS // int(width) ** 2)
        for first in range(0, len(group), rows):
            some = group[first:first + rows]
            slot = np.full(n * m, -1)
            slot[some] = np.arange(len(some))
            mine = slot[key] >= 0
            padded = np.full((1, len(some), int(width), 3), np.nan)
            padded[0, slot[key[mine]], rank[mine]] = points[mine]
            gap = padded[:, :, :, None, :] - padded[:, :, None, :, :]
            distance = np.sqrt(np.einsum("nfabd,nfabd->nfab", gap, gap))
            result[some] = np.where(np.isnan(distance), 0.0, distance).max(axis=(2, 3), initial=0.0)[0]
    return result.reshape(n, m)


def _no_nan(values: np.ndarray) -> np.ndarray:
    """``values`` with 0 for NaN: ``np.nan_to_num`` without what it does for the infinities, which a
    centroid never has (spec 004, RF-25)."""

    return np.where(np.isnan(values), 0.0, values)


def _pad(arrays: list[np.ndarray]) -> np.ndarray:
    """The pieces of one field of :class:`~._hull.Part` joined along the cases, each padded to the
    largest of their shapes with what pads that field (NaN, −1 or False)."""

    if len(arrays) == 1:
        return arrays[0]
    shape = tuple(max(sizes) for sizes in zip(*(array.shape[1:] for array in arrays)))
    padded = []
    for array in arrays:
        if array.shape[1:] != shape:
            fill = np.nan if array.dtype.kind == "f" else (False if array.dtype.kind == "b" else -1)
            wider = np.full((array.shape[0],) + shape, fill, dtype=array.dtype)
            wider[tuple(slice(0, size) for size in array.shape)] = array
            array = wider
        padded.append(array)
    return np.concatenate(padded)


def _parts(normals: np.ndarray, ds: np.ndarray, layout: BlockLayout, rel_tol: float, angle_tol: float) -> list:
    """(index, Part) of each convex part of the layout, in its order. The parts with the same number
    k of half-spaces go as one batch of N·G cases (N blocks × G parts) to :func:`convex_part`, in
    pieces of at most ``_PIECE`` cases; each case is computed on its own, so this gives the numbers of
    one call per part, but for the last figure of some areas and centroids (NumPy adds in another order
    in another size of batch: RF-23, change of 2026-12-23), without the fixed cost of each call (RF-24)."""

    n = normals.shape[0]
    rows = [np.asarray(row) for row in layout.parts]
    index = [np.nonzero(row)[0] for row in rows]
    groups: dict[int, list[int]] = {}
    for k, used in enumerate(index):
        groups.setdefault(len(used), []).append(k)
    parts: list = [None] * len(rows)
    for members in groups.values():
        used = np.stack([index[k] for k in members])  # (G, k)
        sign = np.stack([rows[k][index[k]] for k in members]).astype(float)
        g = len(members)
        group_normals = (normals[:, used] * sign[None, :, :, None]).reshape(n * g, used.shape[1], 3)
        group_ds = (ds[:, used] * sign[None]).reshape(n * g, used.shape[1])
        step = max(1, int(_PIECE))
        pieces = [convex_part(group_normals[start:start + step], group_ds[start:start + step], rel_tol, angle_tol)
                  for start in range(0, max(n * g, 1), step)]  # an empty batch is one empty piece
        fields = [_pad([piece[f] for piece in pieces]) for f in range(len(pieces[0]))]
        for position, k in enumerate(members):
            parts[k] = (index[k], type(pieces[0])(*(field.reshape((n, g) + field.shape[1:])[:, position]
                                                    for field in fields)))
    return parts


def block(normals, ds, layout: BlockLayout | None = None, rel_tol: float = REL_TOL,
          angle_tol: float = DEFAULT_TOL_DEG) -> BlockResult:
    """The block nᵢ · x ≤ dᵢ: vertices, edges, faces and measures (spec 004, RF-1 to RF-7, RF-15 to
    RF-19).

    ``normals`` (N, m, 3): outward normals of any non-zero length; ``ds`` (N, m) in metres.
    ``layout``: the kinds and the convex parts of the half-spaces (by default, m joints in one
    convex part). Each part is computed as in :mod:`._hull` (vertices by triples of planes, areas
    and volume by Goldman 1991, centroids by Mirtich 1996), the parts with the same number of
    half-spaces together as one batch, and the parts are put together (RF-19, RF-23): volumes summed,
    centroid weighted, areas, edge lengths and face centroids summed per half-space without the
    partitions, persistence over the points of every part. A block of 60 parts of 6 half-spaces takes
    some 10 ms (RF-24). The block is unbounded if a
    part is, and empty or flat only if every part is. See :class:`BlockResult` for the fields.

    The parts must be disjoint and meet only on partitions, each partition being the whole face
    the two parts share: a face of a part that is partly free and partly against another part must
    be split by the program. An edge of a re-entrant corner, which lies between two parts, is not
    an edge of either: it is not in ``edge_length`` (it only joins two free faces).

    ``rel_tol``: the relative tolerance of RF-15 (1e-9 by default), in (0, 1e-3]: a point within
    ``rel_tol`` × L of a plane is on it, L the size of the part; a face no wider than that (2A/P, A its
    area and P its perimeter) is null, and a part no thicker (3V/S, S the area of its faces) is flat
    (change of 2026-12-20). ``angle_tol``: the angular tolerance of the test of unbounded (RF-17), in
    degrees in [0, 90), 1e-4° by default as the decisions «parallel» of spec 002: a part is unbounded
    when no plane closes some direction by more than it. A program with parts thinner than their
    length times that angle (a sliver of its own geometry) can give a finer one (change of
    2026-12-20).

    Units: ``ds``, vertices, centroids, edge lengths and persistence in m; face areas in m²; the volume in m³;
    the normals and ``unbounded_direction`` without unit; ``rel_tol`` without unit; ``angle_tol`` in degrees."""

    rel_tol = _check_rel_tol(rel_tol)
    _sin_tol(angle_tol)  # a tolerance outside [0°, 90°) is the caller's mistake (ValueError)
    normals, ds, m, n, codes = _half_spaces(normals, ds)
    layout = BlockLayout.default(m) if layout is None else layout
    layout.check(m)
    ok = codes.valid
    # the bad cases go through as a unit cube-like set of planes and are blanked at the end
    placeholder_normals = np.zeros((m, 3))
    placeholder_normals[:, 2] = 1.0
    normals = np.where(ok[:, None, None], normals, placeholder_normals)
    ds = np.where(ok[:, None], ds, 1.0)
    unit = normals / np.linalg.norm(normals, axis=2)[..., None]

    partition = np.array([kind == FaceKind.PARTITION for kind in layout.kinds])
    parts = _parts(normals, ds, layout, rel_tol, float(angle_tol))

    p = len(parts)
    capacity = max(part.vertices.shape[1] for _, part in parts)
    width = max(max(m - 1, 3), max(part.faces.shape[2] for _, part in parts))
    edge_slots = max(part.edges.shape[1] for _, part in parts)
    vertices = np.full((n, p, capacity, 3), np.nan)
    faces = np.full((n, p, m, width), -1, dtype=np.int64)
    edges = np.full((n, p, edge_slots, 2), -1, dtype=np.int64)
    edge_faces = np.full((n, p, edge_slots, 2), -1, dtype=np.int64)
    face_area = np.zeros((n, m))
    face_moment = np.zeros((n, m, 3))
    edge_length = np.zeros((n, m, m))
    volume = np.zeros(n)
    moment = np.zeros((n, 3))
    gives_face = np.zeros((n, m), dtype=bool)
    point_case, point_face, point_xyz = [], [], []
    status = []
    for k, (index, part) in enumerate(parts):
        alive = part.code == 0
        keep = ~partition[index]  # the partitions are not faces of the block
        vertices[:, k, : part.vertices.shape[1]] = part.vertices
        local_faces = np.where(keep[None, :, None], part.faces, -1)
        faces[:, k, index, : local_faces.shape[2]] = local_faces
        real_edge = (part.edge_faces >= 0).all(axis=2)
        real_edge &= keep[np.where(part.edge_faces >= 0, part.edge_faces, 0)].all(axis=2)
        edges[:, k, : part.edges.shape[1]] = np.where(real_edge[..., None], part.edges, -1)
        global_faces = index[np.where(part.edge_faces >= 0, part.edge_faces, 0)]
        edge_faces[:, k, : part.edges.shape[1]] = np.where(real_edge[..., None], global_faces, -1)
        area = np.where(alive[:, None] & keep[None, :], part.face_area, 0.0)
        face_area[:, index] += area
        face_moment[:, index] += area[..., None] * _no_nan(part.face_centroid)
        gives_face[:, index] |= alive[:, None] & keep[None, :] & ~part.redundant
        both = keep[:, None] & keep[None, :]
        edge_length[:, index[:, None], index[None, :]] += np.where(
            alive[:, None, None] & both[None], part.edge_length, 0.0)
        volume += np.where(alive, part.volume, 0.0)
        moment += np.where(alive[:, None], part.volume[:, None] * _no_nan(part.centroid), 0.0)
        # the real points of each face of this part, in the global numbering of the half-spaces
        rows, local, corner = np.nonzero(local_faces >= 0)
        point_case.append(rows)
        point_face.append(index[local])
        point_xyz.append(part.vertices[rows, local_faces[rows, local, corner]])
        status.append(part)

    persistence = _persistence(np.concatenate(point_case), np.concatenate(point_face),
                               np.concatenate(point_xyz), n, m)
    part_codes = np.stack([part.code for part in status])  # (P, N)
    unbounded = (part_codes == Code.UNBOUNDED_BLOCK).any(axis=0)
    degenerate = ~unbounded & np.isin(part_codes, [Code.EMPTY_BLOCK, Code.FLAT_BLOCK]).all(axis=0)
    flat = degenerate & (part_codes == Code.FLAT_BLOCK).any(axis=0)
    codes.flag(unbounded, Code.UNBOUNDED_BLOCK)
    codes.flag(flat, Code.FLAT_BLOCK)
    codes.flag(degenerate, Code.EMPTY_BLOCK)
    first_unbounded = np.argmax(part_codes == Code.UNBOUNDED_BLOCK, axis=0)
    directions = np.stack([part.unbounded_direction for part in status])  # (P, N, 3)
    unbounded_direction = np.where((ok & unbounded)[:, None], directions[first_unbounded, np.arange(n)], np.nan)

    with np.errstate(invalid="ignore", divide="ignore"):
        centroid = moment / volume[:, None]
        face_centroid = np.where(gives_face[..., None], face_moment / face_area[..., None], np.nan)
    face_normal = np.where(gives_face[..., None], unit, np.nan)
    redundant = ~gives_face

    # what each kind of case shows (RF-16, RF-17 and the contract of the batches)
    good = codes.valid
    zero = ok & degenerate
    nothing = np.where(zero, 0.0, np.nan)
    volume = np.where(good, volume, nothing)
    face_area = np.where(good[:, None], face_area, nothing[:, None])
    edge_length = np.where(good[:, None, None], edge_length, nothing[:, None, None])
    persistence = np.where(good[:, None], persistence, nothing[:, None])
    centroid[~good] = np.nan
    face_centroid[~good] = np.nan
    face_normal[~good] = np.nan
    vertices[~good] = np.nan
    faces[~good] = -1
    edges[~good] = -1
    edge_faces[~good] = -1
    redundant = np.where(good[:, None], redundant, zero[:, None])
    return BlockResult(volume, centroid, vertices, faces, edges, edge_faces, face_area, face_centroid,
                       face_normal, redundant, edge_length, persistence, unbounded_direction, good,
                       codes.code)


def cut(normals, ds, cut_normals, cut_ds) -> HalfSpacesResult:
    """The half-spaces of a block cut by a plane (spec 004, RF-3): those of the block and, at the
    end, n · x ≤ d, the side of the plane that is kept (n its outward normal, of any length; to
    keep the side of a point, :func:`~ogr_coreblock.orientation.normal_towards`). The layout of the
    result is ``layout.cut()`` (a «clip» unless another kind is given).

    Units: ``ds`` and ``cut_ds`` in m; the normals without unit."""

    normals = np.asarray(normals, dtype=float)
    m = normals.shape[-2] if normals.ndim >= 2 else 0
    if m < 1:
        raise ValueError(f"a block needs at least one half-space; normals of shape {normals.shape}")
    (normals, ds, cut_normals, cut_ds), n = _batch.to_batch((normals, (m, 3)), (ds, (m,)), (cut_normals, 1),
                                                            (cut_ds, 0))
    codes = _batch.Codes(n)
    for vectors in (normals, cut_normals[:, None, :]):
        codes.not_finite(vectors, Code.VECTOR_NOT_FINITE)
        with np.errstate(invalid="ignore"):
            codes.flag((np.linalg.norm(vectors, axis=2) == 0.0).any(axis=1), Code.VECTOR_ZERO)
    codes.not_finite(ds, Code.DISTANCE_NOT_FINITE)
    codes.not_finite(cut_ds, Code.DISTANCE_NOT_FINITE)
    all_normals = np.concatenate([normals, cut_normals[:, None, :]], axis=1)
    all_ds = np.concatenate([ds, cut_ds[:, None]], axis=1)
    return HalfSpacesResult(codes.nan(all_normals), codes.nan(all_ds), codes.valid, codes.code)



# ------------------------------------------------------------ measures over a set (RF-6, RF-8, RF-9)


def trace_lengths(edge_length, over=None) -> TraceResult:
    """The traces of each face on a set of faces (spec 004, RF-6).

    ``edge_length`` (N, m, m): the lengths of the edges common to each pair of faces
    (:class:`BlockResult`). ``over``: the faces of the set, as m booleans (by default, all). For
    each face i, ``total`` is Σ_{j in the set} edge_length[i, j], the trace along the excavation of
    the tunnel program, and ``longest`` the largest of them, the trace of the slope program (the
    larger on the slope face and on the upper face).

    Units: edge lengths and traces in m."""

    edge_length = np.asarray(edge_length, dtype=float)
    m = edge_length.shape[-1] if edge_length.ndim >= 2 else 0
    if m < 1 or edge_length.shape[-2] != m:
        raise ValueError(f"edge lengths must be (N, m, m), not {edge_length.shape}")
    over = np.ones(m, dtype=bool) if over is None else np.asarray(over, dtype=bool)
    if over.shape != (m,):
        raise ValueError(f"over must be {m} booleans, not of shape {over.shape}")
    (edge_length,), n = _batch.to_batch((edge_length, (m, m)))
    codes = _batch.Codes(n)
    codes.not_finite(edge_length, Code.LENGTH_NOT_FINITE)
    chosen = np.where(over[None, None, :], np.nan_to_num(edge_length), 0.0)
    return TraceResult(codes.nan(chosen.sum(axis=2)), codes.nan(chosen.max(axis=2)), codes.valid, codes.code)


def _points(points, codes: _batch.Codes) -> tuple[np.ndarray, np.ndarray]:
    """Points (N, K, 3) and which are there: a point with a NaN is padding; a case with none gets
    ``POINT_NOT_FINITE``."""

    there = np.isfinite(points).all(axis=2)
    codes.flag(~there.any(axis=1), Code.POINT_NOT_FINITE)
    return np.where(there[..., None], points, 0.0), there


def apex_height(vertices, plane_normals, plane_ds) -> HeightResult:
    """The apex height of a block over a set of planes (spec 004, RF-8).

    ``vertices`` (N, K, 3): the vertices of the block (``BlockResult.vertices[:, 0]``, or of every
    part as ``vertices.reshape(N, -1, 3)``); the points with a NaN are padding. ``plane_normals``
    (N, k, 3) and ``plane_ds`` (N, k): the planes n · x = d of the chosen faces (the free faces).
    H = max over the vertices v of (min over the planes j of |n̂ⱼ · v − d̂ⱼ|): the height of the
    vertex farthest from the free surface; on one flat free face, the height of the pyramid. Also
    the index of that vertex in ``vertices`` and the vertex itself. The apex height of the tunnel
    program, measured in the plane of the section to the whole contour, is computed by OGR
    InfraBlock (I-005, RF-12).

    Units: vertices, ``plane_ds``, the height, the vertex and the point in m; the normals without unit; the
    index without unit."""

    vertices = np.asarray(vertices, dtype=float)
    plane_normals = np.asarray(plane_normals, dtype=float)
    count = vertices.shape[-2] if vertices.ndim >= 2 else 0
    k = plane_normals.shape[-2] if plane_normals.ndim >= 2 else 0
    if count < 1 or k < 1:
        raise ValueError(f"apex_height needs points and planes, not shapes {vertices.shape} and {plane_normals.shape}")
    (vertices, plane_normals, plane_ds), n = _batch.to_batch((vertices, (count, 3)), (plane_normals, (k, 3)),
                                                             (plane_ds, (k,)))
    codes = _batch.Codes(n)
    points, there = _points(vertices, codes)
    codes.not_finite(plane_normals, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        length = np.linalg.norm(plane_normals, axis=2)
    codes.flag((length == 0.0).any(axis=1), Code.VECTOR_ZERO)
    codes.not_finite(plane_ds, Code.DISTANCE_NOT_FINITE)
    safe = np.where(codes.valid[:, None] & (length > 0.0), length, 1.0)
    u = np.nan_to_num(plane_normals) / safe[..., None]
    e = np.nan_to_num(plane_ds) / safe
    distance = np.abs(np.einsum("nkd,nvd->nvk", u, points) - e[:, None, :]).min(axis=2)
    distance = np.where(there, distance, -np.inf)
    vertex = np.argmax(distance, axis=1)
    height = distance[np.arange(n), vertex]
    point = vertices[np.arange(n), vertex]
    return HeightResult(codes.nan(height), np.where(codes.valid, vertex, -1), codes.nan(point), codes.valid,
                        codes.code)


def extent(points, direction) -> LengthResult:
    """The extent of a set of points in a direction (spec 004, RF-9): max − min of their projection
    on it. ``points`` (N, K, 3), with NaN as padding (the vertices of a block, or those of the faces
    the program chooses: the «z length» and the «out-of-plane length» of a tunnel wedge);
    ``direction`` (N, 3), of any non-zero length.

    Units: points and the length in m; the direction without unit."""

    points = np.asarray(points, dtype=float)
    count = points.shape[-2] if points.ndim >= 2 else 0
    if count < 1:
        raise ValueError(f"extent needs points, not shape {points.shape}")
    (points, direction), n = _batch.to_batch((points, (count, 3)), (direction, 1))
    codes = _batch.Codes(n)
    zeroed, there = _points(points, codes)
    codes.not_finite(direction, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        length = np.linalg.norm(direction, axis=1)
    codes.flag(length == 0.0, Code.VECTOR_ZERO)
    unit = np.nan_to_num(direction) / np.where(codes.valid & (length > 0.0), length, 1.0)[:, None]
    t = np.einsum("nvd,nd->nv", zeroed, unit)
    span = np.where(there, t, -np.inf).max(axis=1) - np.where(there, t, np.inf).min(axis=1)
    return LengthResult(codes.nan(span), codes.valid, codes.code)


# ------------------------------------------------------------ angles between traces (RF-20)


def face_angle(face_normals, normals_g, normals_h, tol: float = DEFAULT_TOL_DEG) -> AngleResult:
    """The interior angle of a face f between its traces with the faces g and h, at the vertex
    where they meet (spec 004, RF-20): the «intersection angles» of a slope wedge (J1/J2 on the
    slope face, J1/crest on the upper face).

    All three as outward normals (N, 3), of any length. The trace of f on g runs along n_f × n_g;
    the sense that goes into the face f from the vertex is the one that leaves h behind
    (n_h · u <= 0), and likewise for the trace on h (n_g · w <= 0). The angle between those two
    directions, atan2(|u × w|, u · w), is in [0°, 180°]: it needs no vertex, so it does not depend
    on the tolerance of the block. Two parallel planes, or two parallel traces, have no vertex in
    common: ``PARALLEL`` (with the angular tolerance ``tol`` of spec 002, 1e-4° by default).

    Units: the angle and ``tol`` in degrees; the normals without unit."""

    sin_tol = _sin_tol(tol)
    (face_normals, normals_g, normals_h), n = _batch.to_batch((face_normals, 1), (normals_g, 1), (normals_h, 1))
    codes = _batch.Codes(n)
    f, g, h = unit(face_normals, codes), unit(normals_g, codes), unit(normals_h, codes)
    u, w = np.cross(f, g), np.cross(f, h)
    size_u, size_w = np.linalg.norm(u, axis=1), np.linalg.norm(w, axis=1)
    meet = np.linalg.norm(np.cross(u, w), axis=1)
    codes.flag((size_u <= sin_tol) | (size_w <= sin_tol) | (meet <= sin_tol * np.maximum(size_u * size_w, 1e-300)),
               Code.PARALLEL)
    u = np.where((np.einsum("nd,nd->n", h, u) > 0.0)[:, None], -u, u)
    w = np.where((np.einsum("nd,nd->n", g, w) > 0.0)[:, None], -w, w)
    angle = atan2d(np.linalg.norm(np.cross(u, w), axis=1), np.einsum("nd,nd->n", u, w))
    return AngleResult(codes.nan(angle), codes.valid, codes.code)


# ------------------------------------------------------------ a segment through a block (RF-21)


def _clip(u, e, start, step, rel_tol):
    """The piece [t_in, t_out] of the segments start + t · step, t in [0, 1], inside the convex
    sets u · x <= e (Cyrus and Beck 1978), with the local index of the plane that gives each end
    (−1 when the end is the start or the end of the segment) and whether some piece is inside."""

    n = len(start)
    across = np.einsum("nkd,nd->nk", u, step)
    room = e - np.einsum("nkd,nd->nk", u, start)
    length = np.linalg.norm(step, axis=1)
    parallel = np.abs(across) <= NUMERIC_ZERO * length[:, None]
    outside = (parallel & (room < -rel_tol * length[:, None])).any(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = room / np.where(parallel, 1.0, across)
    entering = np.where(~parallel & (across < 0.0), t, -np.inf)
    leaving = np.where(~parallel & (across > 0.0), t, np.inf)
    first, last = np.argmax(entering, axis=1), np.argmin(leaving, axis=1)
    t_enter, t_leave = entering[np.arange(n), first], leaving[np.arange(n), last]
    t_in, t_out = np.maximum(t_enter, 0.0), np.minimum(t_leave, 1.0)
    hits = ~outside & (t_out - t_in > rel_tol)
    face_in = np.where(t_enter > 0.0, first, -1)
    face_out = np.where(t_leave < 1.0, last, -1)
    return hits, t_in, t_out, face_in, face_out


def segment_crossing(normals, ds, starts, ends, layout: BlockLayout | None = None,
                     rel_tol: float = REL_TOL) -> CrossingResult:
    """How the segments A → B cross a block (spec 004, RF-21): for the length of a bolt inside and
    outside a block (spec 008).

    ``normals`` (N, m, 3) and ``ds`` (N, m): the block, with its ``layout`` (also a block of convex
    parts); ``starts`` and ``ends`` (N, 3). N blocks and M bolts are given as N · M cases (a single
    block spreads over a batch of segments). Each convex part clips the segment by Cyrus and Beck
    (1978, «Generalized two- and three-dimensional clipping», Computers & Graphics 3(1)): along
    A + t (B − A), a plane whose normal faces the segment bounds t from below and one that faces
    away from above. The pieces of the parts are put together: the entry is the first, the exit the
    last, the length their sum, and a partition is never a face of entry or exit. A segment that
    starts (ends) inside has ``face_in`` (``face_out``) −1; one that misses has ``hits`` False,
    length 0 and NaN parameters. ``rel_tol`` (RF-15) is a fraction of the length of the segment.

    Units: ``ds``, ``starts``, ``ends``, the points of entry and exit and the length in m; the normals, the
    parameters ``t_in`` and ``t_out`` (fractions of the segment) and ``rel_tol`` without unit."""

    rel_tol = _check_rel_tol(rel_tol)
    normals = np.asarray(normals, dtype=float)
    m = normals.shape[-2] if normals.ndim >= 2 else 0
    if m < 1:
        raise ValueError(f"a block needs at least one half-space; normals of shape {normals.shape}")
    (normals, ds, starts, ends), n = _batch.to_batch((normals, (m, 3)), (ds, (m,)), (starts, 1), (ends, 1))
    layout = BlockLayout.default(m) if layout is None else layout
    layout.check(m)
    codes = _batch.Codes(n)
    codes.not_finite(normals, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        lengths = np.linalg.norm(normals, axis=2)
    codes.flag((lengths == 0.0).any(axis=1), Code.VECTOR_ZERO)
    codes.not_finite(ds, Code.DISTANCE_NOT_FINITE)
    codes.not_finite(starts, Code.POINT_NOT_FINITE)
    codes.not_finite(ends, Code.POINT_NOT_FINITE)
    step = ends - starts
    with np.errstate(invalid="ignore"):
        codes.flag(np.linalg.norm(step, axis=1) == 0.0, Code.VECTOR_ZERO)
    ok = codes.valid
    safe = np.where(ok[:, None] & (lengths > 0.0), lengths, 1.0)
    u = np.where(ok[:, None, None], normals / safe[..., None], [0.0, 0.0, 1.0])
    e = np.where(ok[:, None], ds / safe, 1.0)
    start = np.where(ok[:, None], starts, 0.0)
    step = np.where(ok[:, None], step, [1.0, 0.0, 0.0])

    partition = np.array([kind == FaceKind.PARTITION for kind in layout.kinds])
    best_in, best_out = np.full(n, np.inf), np.full(n, -np.inf)
    face_in, face_out = np.full(n, -1), np.full(n, -1)
    inside = np.zeros(n)
    for row in layout.parts:
        row = np.asarray(row)
        index = np.nonzero(row)[0]
        sign = row[index].astype(float)
        hits, t_in, t_out, local_in, local_out = _clip(u[:, index] * sign[:, None], e[:, index] * sign, start,
                                                       step, rel_tol)
        enter = np.where(local_in >= 0, index[np.maximum(local_in, 0)], -1)
        leave = np.where(local_out >= 0, index[np.maximum(local_out, 0)], -1)
        # an end on a partition is inside the block: it never wins over a real face at the same t
        key_in = np.where(hits, t_in + np.where((enter >= 0) & partition[np.maximum(enter, 0)], rel_tol, 0.0), np.inf)
        key_out = np.where(hits, t_out - np.where((leave >= 0) & partition[np.maximum(leave, 0)], rel_tol, 0.0), -np.inf)
        better_in, better_out = key_in < best_in, key_out > best_out
        best_in, best_out = np.where(better_in, key_in, best_in), np.where(better_out, key_out, best_out)
        face_in, face_out = np.where(better_in, enter, face_in), np.where(better_out, leave, face_out)
        inside += np.where(hits, t_out - t_in, 0.0)
    hits = ok & (inside > 0.0)
    t_in = np.where(hits, np.clip(best_in, 0.0, 1.0), np.nan)
    t_out = np.where(hits, np.clip(best_out, 0.0, 1.0), np.nan)
    # a partition left as an end means the segment starts or ends inside the block
    face_in = np.where(hits & (face_in >= 0) & ~partition[np.maximum(face_in, 0)], face_in, -1)
    face_out = np.where(hits & (face_out >= 0) & ~partition[np.maximum(face_out, 0)], face_out, -1)
    length = np.where(hits, inside * np.linalg.norm(step, axis=1), 0.0)
    return CrossingResult(hits, codes.nan(t_in), codes.nan(t_out), codes.nan(start + t_in[:, None] * step),
                          codes.nan(start + t_out[:, None] * step), np.where(ok, face_in, -1),
                          np.where(ok, face_out, -1), codes.nan(length), ok, codes.code)
