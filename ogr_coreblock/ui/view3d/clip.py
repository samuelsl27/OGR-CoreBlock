# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""What is left of the scene when it is cut to what a camera sees (spec 015, RF-49), with numbers only:
no Qt and no VTK here.

On macOS, OpenGL loses faces and lines that cross the side of the view or go on behind the eye (measured on
Apple's software renderer, spec 015, T57 and T63): the scene hands it only their visible part. VTK's own
clipping filters are too slow for an image with thousands of blocks (plan of the change of 2026-12-29).

A face that is all in the view is left as it is; one that is out of it goes away; one that crosses it is
cut by its triangles, the ones it is painted with, so that a face with a notch keeps its shape and a
field keeps its value at the cut. A line gives a shorter one, or none.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from .camera import Camera

#: how far outside the view the faces are cut, px: a quarter of a pixel inside it. Exactly at its side a
#: picture changed from one time to the next on macOS (T57); half a pixel would leave the last row unpainted
FACES_OUTWARDS = -0.25
#: how far beyond the near plane of the picture the scene is cut, as a share of its distance: what is cut
#: right at it could still fall behind it by rounding [SIN FUENTE]; so was it measured on macOS (T57)
NEAR_MARGIN = 1e-3


def view_planes(camera: Camera, width: float, height: float, near: float,
                outwards: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """The five planes round what ``camera`` shows in a panel of ``width`` × ``height`` pixels: its sides,
    each moved ``outwards`` pixels, and the plane at the distance ``near`` of the eye (m). (normals (5, 3),
    unit, towards the inside; distances (5)): inside is where normal · point ≥ distance. The far plane
    is left out: nothing of the scene is behind it."""

    d, right, up, eye = camera.direction, camera.right, camera.up, camera.position
    wide, high = 1.0 + 2.0 * outwards / width, 1.0 + 2.0 * outwards / height
    if camera.parallel:
        x, y = camera.scale * width / height * wide, camera.scale * high
        normals = [right, -right, up, -up]
        points = [eye - x * right, eye + x * right, eye - y * up, eye + y * up]
    else:
        # through the eye, from the vertical view angle and the shape of the panel, as in ``camera.project``
        t = np.tan(np.radians(camera.angle) / 2.0)
        x, y = t * width / height * wide, t * high
        normals = [x * d + right, x * d - right, y * d + up, y * d - up]
        points = [eye] * 4
    normals = np.array([*normals, d], dtype=float)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    points = np.array([*points, eye + (near + NEAR_MARGIN * abs(near)) * d], dtype=float)
    return normals, np.einsum("ij,ij->i", normals, points)


@dataclass
class Pieces:
    """What is left of some faces. ``points`` (P, 3): the ones they had and then the new ones; the face k
    has the corners ``corners[offsets[k]:offsets[k + 1]]`` and is a piece of the face ``source[k]``;
    ``values``: those of the points, if they were given."""

    points: np.ndarray
    offsets: np.ndarray
    corners: np.ndarray
    source: np.ndarray
    values: Optional[np.ndarray]


class Faces:
    """Some faces made ready to be cut for any camera: once for a scene, and :meth:`cut` for each picture.

    ``points`` (P, 3); the face f has the corners ``corners[offsets[f]:offsets[f + 1]]``; ``triangles``
    (T, 3), of point indices, and ``triangle_face`` (T): the triangles each face is painted with."""

    def __init__(self, points, offsets, corners, triangles, triangle_face) -> None:
        self.points = np.asarray(points, dtype=float).reshape(-1, 3)
        self.offsets = np.asarray(offsets, dtype=np.int64)
        self.corners = np.asarray(corners, dtype=np.int64)
        self.sizes = np.diff(self.offsets)
        self.triangles = np.asarray(triangles, dtype=np.int64).reshape(-1, 3)
        self.triangle_face = np.asarray(triangle_face, dtype=np.int64)

    def cut(self, planes: tuple, values=None) -> Optional[Pieces]:
        """The part of the faces inside ``planes`` (:func:`view_planes`), or None if they all are whole: then
        there is nothing to change. ``values`` (P) or (P, k): fields on the points, interpolated in the
        triangles. First the faces left whole, in their order, and then the pieces of the others."""

        normals, distances = planes
        code = _out_of(self.points @ normals.T < distances)
        if len(self.sizes) == 0 or not code.any():
            return None
        # with all its corners out of the same plane, the face is out of the view
        out = code[self.corners]
        gone = np.bitwise_and.reduceat(out, self.offsets[:-1]) != 0
        whole = np.bitwise_or.reduceat(out, self.offsets[:-1]) == 0
        crossing = ~gone & ~whole
        if whole.all():
            return None
        some = crossing[self.triangle_face]
        # the coordinates and the values go together: both are linear in a triangle
        table = self.points
        if values is not None:
            values = np.asarray(values, dtype=float)
            table = np.column_stack([table, values.reshape(len(table), -1)])
        rows, counts, source = _cut_triangles(table[self.triangles[some]], self.triangle_face[some], normals, distances)

        table = np.vstack([table, rows])
        first = len(self.points)
        sizes = np.concatenate([self.sizes[whole], counts])
        if values is not None:
            values = table[:, 3:].reshape(-1, *values.shape[1:])
        return Pieces(points=table[:, :3], offsets=np.concatenate([[0], np.cumsum(sizes)]),
                      corners=np.concatenate([self.corners[np.repeat(whole, self.sizes)],
                                              np.arange(first, first + len(rows))]),
                      source=np.concatenate([np.nonzero(whole)[0], source]), values=values)


def _out_of(outside) -> np.ndarray:
    """(P) which planes each point is out of, a bit for each, from (P, 5) whether it is."""

    return (outside * (1 << np.arange(outside.shape[1]))).sum(axis=1).astype(np.uint8)


def _cut_triangles(polygons, source, normals, distances) -> tuple:
    """Cut the triangles ``polygons`` (T, 3, 3 + k), whose first columns are their coordinates, by one plane
    after another (Sutherland and Hodgman 1974), all of them at once. (corners (C, 3 + k) one polygon after
    another, how many each has, the ``source`` of each)."""

    count = np.full(len(polygons), 3)
    for normal, distance in zip(normals, distances):
        here = polygons[..., :3] @ normal - distance
        # the polygons have room for the one with most corners
        inside = (np.arange(polygons.shape[1]) < count[:, None]) & (here >= 0.0)
        kept = inside.sum(axis=1)
        # most are whole on one side of the plane: only the others are worth the work (RF-50, its times)
        crossing = (kept > 0) & (kept < count)
        if crossing.any():
            cut, corners = _cut_by_plane(polygons[crossing], count[crossing], here[crossing], inside[crossing])
            room = max(polygons.shape[1], cut.shape[1])
            wider = np.zeros((len(polygons), room, polygons.shape[2]))
            wider[:, :polygons.shape[1]] = polygons
            wider[crossing, :cut.shape[1]] = cut
            polygons, count[crossing] = wider, corners
        left = (kept > 0) & (count >= 3)
        polygons, count, source = polygons[left], count[left], source[left]
    return polygons[np.arange(polygons.shape[1]) < count[:, None]], count, source


def _cut_by_plane(polygons, count, here, inside) -> tuple:
    """What is left of some ``polygons`` of ``count`` corners cut by a plane, and how many corners each has then.
    ``here``: how far each corner is inside the plane; ``inside``: whether it is a corner and is inside."""

    size = polygons.shape[1]
    index = np.arange(size)
    following = np.where(index + 1 < count[:, None], index + 1, 0)
    there = np.take_along_axis(here, following, axis=1)
    across = (index < count[:, None]) & ((here >= 0.0) != (there >= 0.0))
    share = np.divide(here, here - there, out=np.zeros_like(here), where=across)
    step = np.take_along_axis(polygons, following[..., None], axis=1) - polygons
    # after each corner, the point where the side that leaves it crosses the plane; then those that stay
    both = np.stack([polygons, polygons + share[..., None] * step], axis=2).reshape(len(polygons), 2 * size, -1)
    stay = np.stack([inside, across], axis=2).reshape(len(polygons), 2 * size)
    left = stay.sum(axis=1)
    order = np.argsort(~stay, axis=1, kind="stable")[:, :int(left.max())]
    return np.take_along_axis(both, order[..., None], axis=1), left


def lines_outwards(widest: float) -> float:
    """How far outside the view all the lines of a scene are cut, px, from the width of the ``widest`` of them:
    half of it, so that the end of none is seen, and one more pixel. The same for all: an edge and the
    outline of the chosen block painted over it, cut apart, would be mixed (plan, extension to the lines)."""

    return widest / 2.0 + 1.0


def cut_lines(points, lines, planes: tuple) -> Optional[tuple]:
    """The part of some straight lines inside ``planes`` (:func:`view_planes`), or None if they all are whole:
    then there is nothing to change. ``points`` (P, 3); ``lines`` (L, 2), of point indices.

    (ends (2K, 3), the two of each line one after the other; source (K), the line each is a part of). They
    keep their order, as the one painted last is seen where two are at the same depth, and their way."""

    points, lines = np.asarray(points, dtype=float).reshape(-1, 3), np.asarray(lines, dtype=np.int64).reshape(-1, 2)
    normals, distances = planes
    side = points @ normals.T - distances
    code = _out_of(side < 0.0)
    out = code[lines]
    if not out.any():
        return None
    # both ends out of the same plane, and the line is out of the view; the others may be too, by a corner
    source = np.nonzero((out[:, 0] & out[:, 1]) == 0)[0]
    ends = points[lines[source]]
    crossing = np.nonzero(out[source].any(axis=1))[0]
    start, end = side[lines[source[crossing], 0]], side[lines[source[crossing], 1]]
    enters, leaves = (start < 0.0) & (end >= 0.0), (start >= 0.0) & (end < 0.0)
    # where the line crosses each plane, as a share of it: it is inside from its last way in to its first way out
    share = np.divide(start, start - end, out=np.zeros_like(start), where=enters | leaves)
    first = np.where(enters, share, 0.0).max(axis=1)[:, None]
    last = np.where(leaves, share, 1.0).min(axis=1)[:, None]
    a, b = ends[crossing, 0], ends[crossing, 1]
    # an end that is not cut stays to the last bit: the lines that share it go on meeting there
    ends[crossing] = np.stack([np.where(first > 0.0, a + first * (b - a), a),
                               np.where(last < 1.0, a + last * (b - a), b)], axis=1)
    seen = np.ones(len(source), dtype=bool)
    seen[crossing] = (first < last)[:, 0]
    return ends[seen].reshape(-1, 3), source[seen]


def face_edges(offsets, corners) -> np.ndarray:
    """(E, 2) the edges of some faces, each once, in the order in which the faces have them: what is seen of
    the faces painted as lines (RF-43). The face f has the corners ``corners[offsets[f]:offsets[f + 1]]``."""

    offsets, corners = np.asarray(offsets, dtype=np.int64), np.asarray(corners, dtype=np.int64)
    following = np.arange(1, len(corners) + 1)
    following[offsets[1:] - 1] = offsets[:-1]  # the last corner of a face goes back to its first
    edges = np.column_stack([corners, corners[following]]) if len(corners) else np.zeros((0, 2), dtype=np.int64)
    _, first = np.unique(np.sort(edges, axis=1), axis=0, return_index=True)
    return edges[np.sort(first)]


def paint_triangles(points, offsets, corners) -> tuple:
    """((T, 3) point indices, (T) the face of each) of the triangles VTK paints some faces with, for
    :class:`Faces`: with others, a field that is not linear on a face would show other colours in it.

    A face is a fan from its first corner; with five corners or more and one of them reflex or in line with
    its neighbours, its ears are taken off one after another from its second corner on. So does VTK 9.7
    (``vtkOpenGLIndexBufferObject`` and ``vtkPolygon::EarClipPolygon3D``); ``vtkTriangleFilter`` does not."""

    points = np.asarray(points, dtype=float).reshape(-1, 3)
    offsets, corners = np.asarray(offsets, dtype=np.int64), np.asarray(corners, dtype=np.int64)
    sizes = np.diff(offsets)
    face = np.repeat(np.arange(len(sizes)), sizes - 2)
    if len(face) == 0:
        return np.zeros((0, 3), dtype=np.int64), face
    first = np.concatenate([[0], np.cumsum(sizes - 2)])
    k = offsets[face] + 1 + np.arange(len(face)) - first[face]
    triangles = np.column_stack([corners[offsets[face]], corners[k], corners[k + 1]])

    # which faces have a corner that does not turn the way of the face
    after = np.arange(1, len(corners) + 1)
    after[offsets[1:] - 1] = offsets[:-1]
    side = points[corners[after]] - points[corners]
    normal = np.add.reduceat(np.cross(points[corners], points[corners[after]]), offsets[:-1], axis=0)
    turn = np.zeros(len(corners))
    turn[after] = np.einsum("ij,ij->i", np.cross(side, side[after]), np.repeat(normal, sizes, axis=0))
    notched = np.nonzero((np.minimum.reduceat(turn, offsets[:-1]) <= 0.0) & (sizes >= 5))[0]
    if len(notched) == 0:
        return triangles, face
    keep = ~np.isin(face, notched)
    parts, owners = [triangles[keep]], [face[keep]]
    for f in notched:
        own = corners[offsets[f]:offsets[f + 1]]
        ears = _ears(points[own])
        parts.append(own[ears])
        owners.append(np.full(len(ears), f))
    return np.concatenate(parts), np.concatenate(owners)


def _ears(polygon) -> np.ndarray:
    """(T, 3) the triangles of one polygon (N, 3) that may have notches, by its ears."""

    left = [k for k in range(len(polygon)) if not np.array_equal(polygon[k], polygon[k - 1])]
    if len(left) < 3:
        return np.zeros((0, 3), dtype=np.int64)
    ring = polygon[left]
    normal = np.cross(ring, np.roll(ring, -1, axis=0)).sum(axis=0)

    def turns(a, b, c):  # to which side of a-b is c
        return np.cross(polygon[b] - polygon[a], polygon[c] - polygon[a]) @ normal

    out, at, misses = [], 1, 0
    while len(left) > 3 and misses < 2 * len(polygon):
        a, b, c = left[at - 1], left[at], left[(at + 1) % len(left)]
        if turns(a, b, c) > 0.0 and not any(turns(a, b, q) > 0.0 and turns(b, c, q) > 0.0 and turns(c, a, q) > 0.0
                                            for q in left if q not in (a, b, c)):
            out.append((a, b, c))
            del left[at]
            misses = 0
        else:
            at += 1
            misses += 1
        at %= len(left)
    # what is left: its last triangle or, of a polygon that is no polygon, a fan that at least paints it
    out += [(left[at - 1], left[(at + k) % len(left)], left[(at + k + 1) % len(left)]) for k in range(len(left) - 2)]
    return np.array(out, dtype=np.int64)
