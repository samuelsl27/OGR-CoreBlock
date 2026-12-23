# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""One convex part of a block, in batches: vertices, faces, edges and measures (spec 004, plan).

Not public: :func:`~ogr_coreblock.geometry.block` checks the data, calls this for its convex parts
(those with the same number of half-spaces together, as one batch of blocks × parts) and puts the
parts together (RF-19).

The method (plan 004, «Decisiones»):

1. The set nᵢ · x ≤ dᵢ is unbounded when the cone {v : nᵢ · v ≤ 0} is not only the origin
   (:func:`~ogr_coreblock.geometry.blocktheory._cone`, with the angular tolerance of spec 002, or the
   ``angle_tol`` the program gives: change of 2026-12-20, RF-17).
2. The calculation is made about a reference point of the block, the least-squares point of its
   planes (min Σ (nᵢ · x − dᵢ)²), so that a block far from the origin (UTM coordinates) keeps its
   precision.
3. Every three planes give a candidate vertex (spec 002, RF-15: Goldman 1990). The size L of the
   block is the diameter of the candidates that satisfy every half-space loosely; the tolerance is
   ``rel_tol`` × L (RF-15): a length, so every decision below compares a length with it. A candidate
   within it of every half-space is a vertex; the planes
   within it of a vertex are its planes, and candidates with the same planes are one vertex (a
   vertex where more than three planes meet, or two vertices closer than the tolerance).
4. The vertices on a plane, ordered by their angle about their mean seen from outside, are its
   face; a face no wider than the tolerance (2A/P ≤ tol, A its area and P its perimeter: its inradius
   when it has one), or the same face given twice, is redundant (RF-4). Two faces meet on an edge
   when they share two vertices at more than the tolerance (RF-2). A bounded set with fewer than four
   faces is flat (RF-16).
5. The area of a face is its vector area, ½ Σ pₖ × pₖ₊₁ · n (Goldman 1991, «Area of planar
   polygons and volume of polyhedra», Graphics Gems II); the volume, by the divergence theorem,
   V = ⅓ Σ A_f (n_f · g_f) (Goldman 1991); the centroids, by the triangles of each face fanned
   from its mean point g_f and the tetrahedra they make with the reference point (Mirtich 1996,
   «Fast and accurate computation of polyhedral mass properties», J. Graphics Tools 1(2)). A
   bounded block no thicker than the tolerance (3V/S ≤ tol, S the sum of the areas of its faces: its
   inradius when it has one) is flat (RF-16). Change of 2026-12-20: the faces and the volume were null
   below ``rel_tol`` × L² and × L³, which only measure a width for a face or a block as long as L;
   a needle 1 mm across and 300 m long was flat, and the tail of a tunnel wedge 718 m long was lost.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import combinations
from typing import NamedTuple

import numpy as np

from ..orientation._degrees import NUMERIC_ZERO
from ..orientation.codes import Code
from ..orientation.planes import DEFAULT_TOL_DEG, _sin_tol
from ._small import cross, pairs
from .blocktheory import _cone

#: The default relative tolerance of the geometric decisions of a block (spec 004, RF-15): a point
#: is on a plane, two vertices coincide, a face or a volume are null, within REL_TOL times the size
#: of the block.
REL_TOL = 1e-9

#: How loosely a candidate must satisfy the half-spaces to count in the size of the block, as a
#: fraction of the largest distance of a plane from the reference point.
_LOOSE = 1e-6

#: A key larger than that of any set of planes (at most 62 of them): the candidates that are not
#: vertices.
_NO_KEY = np.iinfo(np.int64).max


@lru_cache(maxsize=64)
def _triples(m: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Every three of m planes, in order, as three read-only arrays of indices (kept for each m:
    change of 2026-12-23, RF-25)."""

    out = tuple(np.array(column, dtype=np.intp) for column in zip(*combinations(range(m), 3)))
    for column in out:
        column.setflags(write=False)
    return out


class Part(NamedTuple):
    """One convex part of N blocks (fields as in :class:`~ogr_coreblock.geometry.BlockResult`).

    ``code``: 0, ``UNBOUNDED_BLOCK``, ``EMPTY_BLOCK`` or ``FLAT_BLOCK``. ``vertex_planes``
    (N, V, m): the planes of each vertex. ``size`` (N,): the size L of the block."""

    vertices: np.ndarray
    vertex_planes: np.ndarray
    faces: np.ndarray
    edges: np.ndarray
    edge_faces: np.ndarray
    face_area: np.ndarray
    face_centroid: np.ndarray
    face_normal: np.ndarray
    redundant: np.ndarray
    edge_length: np.ndarray
    volume: np.ndarray
    centroid: np.ndarray
    unbounded_direction: np.ndarray
    size: np.ndarray
    code: np.ndarray


def _face_axes(u: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two unit vectors a, b in each plane with a × b = u: an angle measured from a towards b turns
    anticlockwise seen from outside, from where u points."""

    helper = np.where((np.abs(u[..., 2]) < 0.9)[..., None], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0])
    a = cross(helper, u)
    a = a / np.linalg.norm(a, axis=-1)[..., None]
    return a, cross(u, a)


def _faces(u, points, planes, size, rel_tol):
    """The faces, their vector areas and the redundant half-spaces of N parts (step 4).

    ``points`` (N, V, 3): the vertices about the reference point (NaN after the last); ``planes``
    (N, V, m). Returns the faces (N, m, K) as indices anticlockwise seen from outside, the areas
    (N, m), the redundant flags (N, m), the centroids of the faces (N, m, 3), the volumes (N,) and
    the centroids (N, 3), all about the reference point (step 5)."""

    n, capacity, m = planes.shape
    on = np.swapaxes(planes, 1, 2)  # (N, m, V)
    count = on.sum(axis=2)
    zeroed = np.where(np.isnan(points), 0.0, points)
    mean = np.einsum("nfv,nvd->nfd", on, zeroed) / np.maximum(count, 1)[..., None]
    a, b = _face_axes(u)
    offsets = zeroed[:, None, :, :] - mean[:, :, None, :]  # (N, m, V, 3)
    angle = np.arctan2(np.einsum("nfvd,nfd->nfv", offsets, b), np.einsum("nfvd,nfd->nfv", offsets, a))
    angle = np.where(on, angle, np.inf)
    width = max(m - 1, 3, int(count.max(initial=0)))
    order = np.argsort(angle, axis=2, kind="stable")[:, :, :width]
    used = np.take_along_axis(on, order, axis=2)
    faces = np.where(used, order, -1)
    # the vector area about the mean: ½ Σ (pₖ − g) × (pₖ₊₁ − g) · u (Goldman 1991)
    polygon = np.take_along_axis(offsets, order[..., None], axis=2)
    k = np.arange(width)
    following = np.where(k[None, None, :] + 1 < count[..., None], k[None, None, :] + 1, 0)
    after = np.take_along_axis(polygon, following[..., None], axis=2)
    twice_area = np.where(used[..., None], cross(polygon, after), 0.0)
    area = 0.5 * np.einsum("nfkd,nfd->nf", twice_area, u)
    perimeter = np.where(used, np.linalg.norm(after - polygon, axis=3), 0.0).sum(axis=2)
    # no wider than the tolerance (change of 2026-12-20): 2A/P ≤ rel_tol·L, without dividing
    redundant = area <= 0.5 * rel_tol * size[:, None] * perimeter
    # the same face given twice: the later one is redundant
    if m >= 2:
        i, j = pairs(m)
        same = (on[:, i] == on[:, j]).all(axis=2) & (np.einsum("nqd,nqd->nq", u[:, i], u[:, j]) > 0.0)
        twice = np.zeros_like(redundant)
        np.logical_or.at(twice, (slice(None), j), same & ~redundant[:, i])
        redundant |= twice
    faces = np.where(redundant[..., None], -1, faces)
    area = np.where(redundant, 0.0, area)
    # the triangles (g, pₖ, pₖ₊₁) of each face and the tetrahedra (0, g, pₖ, pₖ₊₁)
    keep = ~redundant[..., None]
    triangle = np.where(keep, 0.5 * np.einsum("nfkd,nfd->nfk", twice_area, u), 0.0)
    triangle_centre = mean[:, :, None, :] + (polygon + after) / 3.0
    weighted = np.einsum("nfk,nfkd->nfd", triangle, np.where(used[..., None], triangle_centre, 0.0))
    with np.errstate(invalid="ignore", divide="ignore"):
        face_centroid = np.where(redundant[..., None], np.nan, weighted / area[..., None])
    tetra = np.where(keep, np.einsum("nfd,nfkd->nfk", mean, twice_area) / 6.0, 0.0)
    volume = tetra.sum(axis=(1, 2))
    tetra_centre = (3.0 * mean[:, :, None, :] + polygon + after) / 4.0
    moment = np.einsum("nfk,nfkd->nd", tetra, np.where(used[..., None], tetra_centre, 0.0))
    with np.errstate(invalid="ignore", divide="ignore"):
        centroid = moment / volume[:, None]
    return faces, area, redundant, face_centroid, volume, centroid


def _edges(u, points, planes, redundant, size, rel_tol):
    """The edges of N parts: the two vertices and the two faces of each, and the length of the edge
    of each pair of faces (N, m, m), 0 where they share none (RF-2, RF-6)."""

    n, capacity, m = planes.shape
    i, j = pairs(m)
    shared = planes[:, :, i] & planes[:, :, j]  # (N, V, Q)
    along = cross(u[:, i], u[:, j])  # (N, Q, 3)
    zeroed = np.where(np.isnan(points), 0.0, points)
    t = np.einsum("nvd,nqd->nvq", zeroed, along)
    low = np.argmin(np.where(shared, t, np.inf), axis=1)  # (N, Q)
    high = np.argmax(np.where(shared, t, -np.inf), axis=1)
    rows = np.arange(n)[:, None]
    length = np.linalg.norm(zeroed[rows, high] - zeroed[rows, low], axis=2)
    real = (~redundant[:, i]) & (~redundant[:, j]) & (shared.sum(axis=1) >= 2) & (length > rel_tol * size[:, None])
    length = np.where(real, length, 0.0)
    edge_length = np.zeros((n, m, m))
    edge_length[:, i, j] = length
    edge_length[:, j, i] = length
    slots_needed = max(3 * m - 6, 6, int(real.sum(axis=1).max(initial=0)))
    edges = np.full((n, slots_needed, 2), -1, dtype=np.int64)
    edge_faces = np.full((n, slots_needed, 2), -1, dtype=np.int64)
    r, q = np.nonzero(real)
    slots = (np.cumsum(real, axis=1) - 1)[r, q]
    edges[r, slots, 0], edges[r, slots, 1] = low[r, q], high[r, q]
    edge_faces[r, slots, 0], edge_faces[r, slots, 1] = i[q], j[q]
    return edges, edge_faces, edge_length


def _units(normals: np.ndarray, ds: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    length = np.linalg.norm(normals, axis=2)
    return normals / length[..., None], ds / length


def convex_part(normals: np.ndarray, ds: np.ndarray, rel_tol: float = REL_TOL,
                angle_tol: float = DEFAULT_TOL_DEG) -> Part:
    """The convex part nᵢ · x ≤ dᵢ of N blocks: ``normals`` (N, m, 3), finite and not null, of any
    length, and ``ds`` (N, m), finite; ``angle_tol`` in degrees, of the test of unbounded. The caller
    has checked them."""

    u, e = _units(np.asarray(normals, dtype=float), np.asarray(ds, dtype=float))
    n, m, _ = u.shape
    code = np.zeros(n, dtype=np.int64)
    capacity = max(2 * m - 4, 4)

    # 1. unbounded
    bounded, direction = _cone(u, _sin_tol(angle_tol))
    unbounded = ~bounded
    code[unbounded] = Code.UNBOUNDED_BLOCK

    # 2. the reference point and the planes about it
    gram = np.einsum("nki,nkj->nij", u, u)
    reference = np.einsum("nij,nj->ni", np.linalg.pinv(gram), np.einsum("nki,nk->ni", u, e))
    e = e - np.einsum("nki,ni->nk", u, reference)

    # 3. candidates: every three planes
    vertices = np.full((n, capacity, 3), np.nan)
    planes = np.zeros((n, capacity, m), dtype=bool)
    size = np.full(n, np.nan)
    if m >= 3:
        first_plane, second_plane, third_plane = _triples(m)
        a, b, c = u[:, first_plane], u[:, second_plane], u[:, third_plane]
        ea, eb, ec = e[:, first_plane], e[:, second_plane], e[:, third_plane]
        bc, ca, ab = cross(b, c), cross(c, a), cross(a, b)
        det = np.einsum("ntk,ntk->nt", a, bc)
        regular = np.abs(det) > NUMERIC_ZERO
        safe = np.where(regular, det, 1.0)
        points = (ea[..., None] * bc + eb[..., None] * ca + ec[..., None] * ab) / safe[..., None]
        points = np.where(regular[..., None], points, 0.0)
        slack = np.einsum("nkd,ntd->ntk", u, points) - e[:, None, :]
        scale = np.abs(e).max(axis=1)
        loose = regular & (slack <= _LOOSE * scale[:, None, None]).all(axis=2)
        radius = np.where(loose, np.linalg.norm(points, axis=2), 0.0).max(axis=1)
        size = 2.0 * radius
        tol = rel_tol * size
        inside = regular & (slack <= tol[:, None, None]).all(axis=2) & loose.any(axis=1)[:, None]
        on = inside[..., None] & (np.abs(slack) <= tol[:, None, None])
        weights = np.left_shift(np.int64(1), np.arange(m, dtype=np.int64))
        keys = np.where(inside, (on * weights).sum(axis=2), _NO_KEY)
        order = np.argsort(keys, axis=1, kind="stable")
        sorted_keys = np.take_along_axis(keys, order, axis=1)
        first = np.ones_like(sorted_keys, dtype=bool)
        first[:, 1:] = sorted_keys[:, 1:] != sorted_keys[:, :-1]
        first &= sorted_keys != _NO_KEY
        count = first.sum(axis=1)
        if count.max(initial=0) > capacity:  # only with a tolerance that splits a vertex (plan 004, «Riesgos»)
            capacity = int(count.max())
            vertices = np.full((n, capacity, 3), np.nan)
            planes = np.zeros((n, capacity, m), dtype=bool)
        rows, columns = np.nonzero(first)
        slots = (np.cumsum(first, axis=1) - 1)[rows, columns]
        chosen = order[rows, columns]
        vertices[rows, slots] = points[rows, chosen] + reference[rows]
        planes[rows, slots] = on[rows, chosen]
        empty = bounded & (count == 0)
        code[empty] = Code.EMPTY_BLOCK
    else:
        code[bounded] = Code.EMPTY_BLOCK  # cannot happen: fewer than three planes never bound a block

    # 4. faces and edges, about the reference point
    points = vertices - reference[:, None, :]
    safe_size = np.where(np.isfinite(size) & (size > 0.0), size, 1.0)
    faces, area, redundant, face_centroid, volume, centroid = _faces(u, points, planes, safe_size, rel_tol)
    edges, edge_faces, edge_length = _edges(u, points, planes, redundant, safe_size, rel_tol)
    # no thicker than the tolerance (change of 2026-12-20): 3V/S ≤ rel_tol·L, without dividing
    surface = np.where(redundant, 0.0, area).sum(axis=1)
    flat = (code == 0) & (((~redundant).sum(axis=1) < 4) | (3.0 * volume <= rel_tol * safe_size * surface))
    code[flat] = Code.FLAT_BLOCK
    face_centroid = face_centroid + reference[:, None, :]
    centroid = centroid + reference
    face_normal = np.where(redundant[..., None], np.nan, u)

    dead = code != 0
    vertices[dead] = np.nan
    planes[dead] = False
    faces[dead] = -1
    edges[dead] = -1
    edge_faces[dead] = -1
    # an empty or flat block has no volume, areas or edges (RF-16); an unbounded one, none defined
    nothing = np.where(code == Code.UNBOUNDED_BLOCK, np.nan, 0.0)
    area = np.where(dead[:, None], nothing[:, None], area)
    edge_length = np.where(dead[:, None, None], nothing[:, None, None], edge_length)
    volume = np.where(dead, nothing, volume)
    centroid[dead] = np.nan
    face_centroid[dead] = np.nan
    face_normal[dead] = np.nan
    redundant[dead] = (code[dead] != Code.UNBOUNDED_BLOCK)[:, None]
    return Part(vertices, planes, faces, edges, edge_faces, area, face_centroid, face_normal, redundant,
                edge_length, volume, centroid, np.where(unbounded[:, None], direction, np.nan), size, code)
