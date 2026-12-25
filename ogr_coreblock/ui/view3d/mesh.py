# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The blocks of the 3D view as one mesh, and what the view asks of it with numbers only (spec 015):
where each block is when separated (RF-8, RF-9), which block a line of sight meets (RF-10, RF-11),
what to frame (RF-6) and where the labels go (RF-2). No Qt and no VTK here.

All the drawable blocks make one mesh, with a colour per face, because a mesh per block is too slow
with thousands of them (spec 015, plan): separating is moving its points, each of which knows its
block.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from matplotlib.colors import to_rgb

from ..colours import block_colour
from .camera import Camera, project

#: spec 015, RF-9: below this many pixels per metre the separation direction is seen end on, and the
#: drag follows the vertical move of the cursor
END_ON = 2.0
#: spec 015, RF-2: the gap between a label and its vertex, in pixels
LABEL_GAP = 6.0


def rgb(colour: str) -> np.ndarray:
    """The 0–255 red, green and blue of a colour text (``"#e69f00"``, ``"red"``)."""

    return np.round(np.array(to_rgb(colour)) * 255.0).astype(np.uint8)


@dataclass
class BlockMesh:
    """The drawable blocks of a view in one mesh, in their places.

    ``keys`` (B); ``points`` (P, 3) and ``point_block`` (P); ``faces`` (polygons of point indices),
    ``face_block`` (F) and ``face_rgb`` (F, 3); ``triangles`` (T, 3) and ``triangle_block`` (T), the
    fans of the faces; ``edges`` (E, 2) and ``edge_block`` (E); ``directions`` (B, 3), zero for a
    block that does not move; ``vertex_ranges`` (B, 2), the points of each block; ``label_points`` (B, 3),
    where the program puts the label of each block, NaN where it does not say (RF-42)."""

    keys: tuple
    points: np.ndarray
    point_block: np.ndarray
    faces: tuple
    face_block: np.ndarray
    face_rgb: np.ndarray
    triangles: np.ndarray
    triangle_block: np.ndarray
    triangle_face: np.ndarray
    edges: np.ndarray
    edge_block: np.ndarray
    directions: np.ndarray
    vertex_ranges: np.ndarray
    label_points: np.ndarray

    @classmethod
    def build(cls, blocks) -> "BlockMesh":
        """The mesh of ``blocks`` (the :class:`~.model.Block3D` of the view, drawable or not, in their
        order: a block without colour takes the palette by that order)."""

        keys, points, point_block, faces, face_block, face_rgb = [], [], [], [], [], []
        triangles, triangle_block, triangle_face, edges, edge_block, directions, ranges = [], [], [], [], [], [], []
        label_points = []
        offset = 0
        for order, block in enumerate(blocks):
            if not block.drawable:
                continue
            b = len(keys)
            keys.append(block.key)
            n = len(block.vertices)
            points.append(block.vertices)
            point_block.append(np.full(n, b))
            ranges.append((offset, offset + n))
            colour = rgb(block.colour if block.colour is not None else block_colour(order))
            seen = set()
            for k, face in enumerate(block.faces):
                f = len(faces)
                faces.append(tuple(i + offset for i in face))
                face_block.append(b)
                face_rgb.append(rgb(block.face_colours[k]) if block.face_colours is not None else colour)
                for i in range(1, len(face) - 1):
                    triangles.append((face[0] + offset, face[i] + offset, face[i + 1] + offset))
                    triangle_block.append(b)
                    triangle_face.append(f)
                for i in range(len(face)):
                    a, c = face[i], face[(i + 1) % len(face)]
                    pair = (min(a, c), max(a, c))
                    if pair not in seen:
                        seen.add(pair)
                        edges.append((pair[0] + offset, pair[1] + offset))
                        edge_block.append(b)
            directions.append(block.direction if block.direction is not None else np.zeros(3))
            label_points.append(block.label_point if block.label_point is not None else np.full(3, np.nan))
            offset += n

        def array(values, shape, dtype=float):
            return np.array(values, dtype=dtype).reshape(shape)

        return cls(tuple(keys), np.vstack(points) if points else np.zeros((0, 3)),
                   np.concatenate(point_block) if point_block else np.zeros(0, int), tuple(faces),
                   array(face_block, (-1,), int), array(face_rgb, (-1, 3), np.uint8),
                   array(triangles, (-1, 3), int), array(triangle_block, (-1,), int),
                   array(triangle_face, (-1,), int), array(edges, (-1, 2), int), array(edge_block, (-1,), int),
                   array(directions, (-1, 3)), array(ranges, (-1, 2), int),
                   array(label_points, (-1, 3)))

    def face_cells(self, keep=None) -> np.ndarray:
        """VTK's flat cell array of the faces (all, or those of the mask ``keep``): [n, i0, …]."""

        if not hasattr(self, "_cells"):
            sizes = np.array([len(f) for f in self.faces], dtype=np.int64)
            cells = np.empty(int(sizes.sum() + len(sizes)), dtype=np.int64)
            heads = np.concatenate(([0], np.cumsum(sizes + 1)[:-1])).astype(np.int64)
            cells[heads] = sizes
            body = np.ones(len(cells), dtype=bool)
            body[heads] = False
            cells[body] = np.concatenate([np.asarray(f, dtype=np.int64) for f in self.faces]) if self.faces else []
            self._cells, self._cell_sizes = cells, sizes
        if keep is None:
            return self._cells
        return self._cells[np.repeat(np.asarray(keep, dtype=bool), self._cell_sizes + 1)]

    @property
    def count(self) -> int:
        return len(self.keys)

    def index(self, key: str) -> int:
        return self.keys.index(key)

    def diagonal(self) -> float:
        """The diagonal of the box of the blocks in their places: 100 % of the separation (RF-8)."""

        if len(self.points) == 0:
            return 0.0
        return float(np.linalg.norm(self.points.max(axis=0) - self.points.min(axis=0)))

    def offsets(self, separation: float, drags=None) -> np.ndarray:
        """(B, 3): where each block is moved (RF-8, RF-9): (separation · diagonal + its drag) along its
        direction; a block without direction stays."""

        amount = np.full(self.count, float(separation) * self.diagonal())
        if drags is not None:
            amount = amount + np.asarray(drags, dtype=float)
        return self.directions * amount[:, None]

    def moved(self, offsets) -> np.ndarray:
        """The points of the mesh with each block moved by its offset."""

        if self.count == 0:
            return self.points
        return self.points + np.asarray(offsets)[self.point_block]

    def centres(self, offsets) -> np.ndarray:
        """(B, 3): the centre of the vertices of each block, moved."""

        points = self.moved(offsets)
        return np.array([points[a:b].mean(axis=0) for a, b in self.vertex_ranges]).reshape(-1, 3)


#: two faces whose unit normals have a cross product shorter than this are in one plane (0.06°) [SIN FUENTE]
SAME_PLANE = 1e-3


def outline(vertices, faces) -> np.ndarray:
    """The edges (E, 2) of the outline of a surface (change of 2026-12-25, RF-45): those of its faces but
    the ones between two faces of the same plane, as the diagonals of a flat face given as triangles.
    Vertices at the same place count as one, so that faces that do not share their indices are joined."""

    vertices = np.asarray(vertices, dtype=float).reshape(-1, 3)
    if len(faces) == 0:
        return np.zeros((0, 2), dtype=int)
    _places, first, place = np.unique(vertices, axis=0, return_index=True, return_inverse=True)
    place = first[np.asarray(place).reshape(-1)]
    sizes = np.array([len(f) for f in faces])
    corner = place[np.concatenate([np.asarray(f, dtype=int) for f in faces])]
    owner = np.repeat(np.arange(len(faces)), sizes)
    following = np.arange(1, len(corner) + 1)
    ends = np.cumsum(sizes)
    following[ends - 1] = ends - sizes  # the last corner of a face goes with its first
    # the normal of a polygon, by the sum of the cross products of its corners (Newell's method; Sutherland,
    # Sproull and Schumacker 1974), from the middle of the surface so that far coordinates lose nothing
    points = vertices[corner] - vertices.mean(axis=0)
    normals = np.zeros((len(faces), 3))
    np.add.at(normals, owner, np.cross(points, points[following]))
    length = np.linalg.norm(normals, axis=1)
    normals /= np.where(length > 0.0, length, 1.0)[:, None]
    pairs = np.sort(np.stack([corner, corner[following]], axis=1), axis=1)
    real = pairs[:, 0] != pairs[:, 1]
    edges, index, counts = np.unique(pairs[real], axis=0, return_inverse=True, return_counts=True)
    order = np.argsort(np.asarray(index).reshape(-1), kind="stable")
    faces_of = owner[real][order]
    start = np.concatenate(([0], np.cumsum(counts)[:-1]))
    two = np.nonzero(counts == 2)[0]
    a, b = normals[faces_of[start[two]]], normals[faces_of[start[two] + 1]]
    known = (np.linalg.norm(a, axis=1) > 0.0) & (np.linalg.norm(b, axis=1) > 0.0)  # not a face with no area
    keep = np.ones(len(edges), dtype=bool)
    keep[two[known & (np.linalg.norm(np.cross(a, b), axis=1) < SAME_PLANE)]] = False
    return edges[keep]


def hit(origin, direction, points, triangles, triangle_owner, visible=None):
    """The nearest triangle a line of sight meets, as (owner, distance), or None (Möller and Trumbore
    1997, «Fast, minimum storage ray/triangle intersection», for all the triangles at once).
    ``visible`` (per owner) leaves out the hidden ones."""

    if len(triangles) == 0:
        return None
    a, b, c = points[triangles[:, 0]], points[triangles[:, 1]], points[triangles[:, 2]]
    e1, e2 = b - a, c - a
    p = np.cross(direction, e2)
    det = np.einsum("ij,ij->i", e1, p)
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = 1.0 / det
        s = origin - a
        u = np.einsum("ij,ij->i", s, p) * inv
        q = np.cross(s, e1)
        v = (q @ direction) * inv
        t = np.einsum("ij,ij->i", e2, q) * inv
        ok = (np.abs(det) > 1e-14) & (u >= 0.0) & (v >= 0.0) & (u + v <= 1.0) & (t > 0.0)
    if visible is not None:
        ok &= np.asarray(visible, dtype=bool)[triangle_owner]
    if not ok.any():
        return None
    k = int(np.argmin(np.where(ok, t, np.inf)))
    return int(triangle_owner[k]), float(t[k])


def drag_amount(camera: Camera, width: float, height: float, anchor, direction, dx: float, dy: float) -> float:
    """How many metres along ``direction`` the cursor's move (dx, dy) drags a block grabbed at
    ``anchor`` (RF-9): the move's share along the direction as seen on the screen; seen end on (less
    than :data:`END_ON` pixels per metre), moving the cursor down drags it out."""

    anchor = np.asarray(anchor, dtype=float)
    direction = np.asarray(direction, dtype=float)
    xy, _ = project(camera, np.stack([anchor, anchor + direction]), width, height)
    u = xy[1] - xy[0]
    length = float(np.hypot(*u))
    if length >= END_ON:
        return float((dx * u[0] + dy * u[1]) / (length * length))
    # pixels per metre at the depth of the anchor, along the screen
    side = np.stack([anchor, anchor + camera.up])
    per_metre = float(np.hypot(*np.diff(project(camera, side, width, height)[0], axis=0)[0]))
    return float(dy / per_metre) if per_metre > 0.0 else 0.0


def label_anchors(camera: Camera, width: float, height: float, mesh: BlockMesh, offsets, visible) -> list:
    """For each visible block in front of the eye (RF-2): (block, anchor pixel, outward unit) — the
    vertex of the block farthest on the screen from the centre of its vertices there, which is always
    a vertex of its outline; the label goes outside, along the outward unit. For all the blocks at
    once."""

    if mesh.count == 0:
        return []
    points = mesh.moved(offsets)
    xy, depth = project(camera, points, width, height)
    starts = mesh.vertex_ranges[:, 0]
    counts = mesh.vertex_ranges[:, 1] - starts
    centre = np.add.reduceat(xy, starts, axis=0) / counts[:, None]
    away = xy - centre[mesh.point_block]
    distance = np.hypot(away[:, 0], away[:, 1])
    farthest = np.maximum.reduceat(distance, starts)
    is_far = distance >= farthest[mesh.point_block]
    first = np.full(mesh.count, -1)
    candidates = np.nonzero(is_far)[0]
    owners = mesh.point_block[candidates]
    unique, where = np.unique(owners, return_index=True)
    first[unique] = candidates[where]
    in_front = np.minimum.reduceat(depth, starts) > 0.0
    out = []
    for b in np.nonzero(np.asarray(visible, dtype=bool) & in_front)[0]:
        k = first[b]
        norm = distance[k]
        out.append((int(b), xy[k].copy(), away[k] / norm if norm > 0.0 else np.array([1.0, 0.0])))
    return out


def label_box(anchor, outward, size) -> tuple:
    """The rectangle (x, y, w, h) of a label of ``size`` (w, h) placed :data:`LABEL_GAP` pixels outside
    its anchor along ``outward``, on the side it points to."""

    w, h = size
    x = anchor[0] + outward[0] * LABEL_GAP
    y = anchor[1] + outward[1] * LABEL_GAP
    x = x - w / 2.0 + outward[0] * w / 2.0
    y = y - h / 2.0 + outward[1] * h / 2.0
    return (float(x), float(y), float(w), float(h))


#: spec 015, change of 2026-12-23 (RF-42) [SIN FUENTE]: how near the point of a block the middle of its
#: label stays, px; the gaps between the point and the box of the label that are tried, px, and the turns
#: from the side away from the block, degrees
LABEL_REACH = 20.0
LABEL_GAPS = (3.0, 7.0)
LABEL_TURNS = (0.0, 45.0, -45.0, 90.0, -90.0, 135.0, -135.0, 180.0)


def _overlap(boxes, others) -> np.ndarray:
    """(n): how much of each of the ``boxes`` (n, 4) the ``others`` (m, 4) cover, px²; each (x, y, w, h)."""

    a, b = np.asarray(boxes, dtype=float)[:, None, :], np.asarray(others, dtype=float).reshape(-1, 4)[None, :, :]
    low = np.maximum(a[..., :2], b[..., :2])
    high = np.minimum(a[..., :2] + a[..., 2:], b[..., :2] + b[..., 2:])
    return np.maximum(high - low, 0.0).prod(axis=2).sum(axis=1)


def place_by_points(anchors, sizes, area, furniture=()) -> list:
    """The box (x, y, w, h) of each label of ``sizes`` ((w, h)) by the point of its block (RF-42).
    ``anchors``: (pixel, unit vector away from the block). It takes the first of the places round the
    point that is inside ``area`` and covers neither a label placed before nor the ``furniture`` (boxes:
    the cube, the North); with none free, the one that covers least of the labels, then of the rest. No
    label is left out."""

    turns = np.radians(LABEL_TURNS)
    gaps = np.repeat(LABEL_GAPS, len(turns))
    c, s = np.tile(np.cos(turns), len(LABEL_GAPS)), np.tile(np.sin(turns), len(LABEL_GAPS))
    placed = np.zeros((len(sizes), 4))
    for k, ((anchor, away), size) in enumerate(zip(anchors, sizes)):
        size = np.asarray(size, dtype=float)
        out = np.stack([c * away[0] - s * away[1], s * away[0] + c * away[1]], axis=1)
        middle = out * (gaps[:, None] + size / 2.0)  # from the point
        boxes = np.hstack([np.asarray(anchor, dtype=float) + middle - size / 2.0, np.tile(size, (len(c), 1))])
        outside = size.prod() - _overlap(boxes, [area])
        labels = np.round(_overlap(boxes, placed[:k]), 6)
        rest = np.round(outside + _overlap(boxes, furniture), 6)
        far = np.hypot(middle[:, 0], middle[:, 1]) >= LABEL_REACH
        placed[k] = boxes[np.lexsort((far, rest, labels))[0]]  # stable: of the equal ones, the first
    return [tuple(float(v) for v in box) for box in placed]


def hidden_points(mesh: BlockMesh, xy, depth, pixels, depths, own, visible, parallel: bool) -> np.ndarray:
    """Whether each point, drawn at ``pixels`` (n, 2) with its ``depths``, is behind a face of a visible
    block that is not its own (RF-42). ``xy`` and ``depth``: of every point of the mesh; ``own`` (n, B): the
    blocks of each point. On the screen the barycentric coordinates in a triangle interpolate the depth in
    a parallel view and its inverse in a perspective one."""

    pixels, depths = np.asarray(pixels, dtype=float), np.asarray(depths, dtype=float)
    out = np.zeros(len(pixels), dtype=bool)
    shown = np.nonzero(np.asarray(visible, dtype=bool)[mesh.triangle_block])[0]
    if len(shown) == 0:
        return out
    triangles, owner = mesh.triangles[shown], mesh.triangle_block[shown]
    corners = depth[triangles]
    a, b, c = (xy[triangles[:, k]] for k in range(3))
    ab, ac = b - a, c - a
    double = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    usable = np.abs(double) > 1e-9
    if not parallel:
        usable &= (corners > 0.0).all(axis=1)
    step = max(1, 500_000 // len(shown))  # so many points at once that the arrays stay small
    with np.errstate(divide="ignore", invalid="ignore"):
        values = corners if parallel else 1.0 / corners
        for first in range(0, len(pixels), step):
            part = slice(first, first + step)
            ap = pixels[part, None, :] - a[None, :, :]
            v = (ap[..., 0] * ac[:, 1] - ap[..., 1] * ac[:, 0]) / double
            w = (ab[:, 0] * ap[..., 1] - ab[:, 1] * ap[..., 0]) / double
            u = 1.0 - v - w
            there = u * values[:, 0] + v * values[:, 1] + w * values[:, 2]
            there = there if parallel else 1.0 / there
            reach = depths[part, None]
            nearer = (usable & (u >= 0.0) & (v >= 0.0) & (w >= 0.0)
                      & (there < reach - 1e-6 * np.maximum(1.0, np.abs(reach))))
            out[part] = (nearer & ~np.asarray(own, dtype=bool)[part][:, owner]).any(axis=1)
    return out


def point_anchors(camera: Camera, width: float, height: float, mesh: BlockMesh, offsets, visible, named,
                  opaque: bool = True) -> list:
    """(block, pixel, outward unit, behind) of each block of ``named`` (a mask) with a point for its label
    in a panel of ``width`` × ``height`` (RF-42): those visible, in front of the eye and with the point in
    the panel. The outward unit goes from the middle of the block to the point on the screen; seen along
    it, up. ``behind``: another block hides the point; none does if the blocks are not ``opaque``, as in
    wireframe (RF-45)."""

    given = np.isfinite(mesh.label_points).all(axis=1)
    wanted = np.nonzero(given & np.asarray(named, dtype=bool) & np.asarray(visible, dtype=bool))[0]
    if len(wanted) == 0:
        return []
    offsets = np.asarray(offsets, dtype=float)
    spots = mesh.label_points[wanted] + offsets[wanted]
    n = len(wanted)
    every, depth = project(camera, np.vstack([spots, mesh.moved(offsets)]), width, height)
    pixels, xy = every[:n], every[n:]
    inside = ((pixels >= 0.0) & (pixels <= [width, height])).all(axis=1)
    if not camera.parallel:
        inside &= depth[:n] > 0.0
    # blocks with the same point are pieces of one, as a wedge and its faces with contours
    own = (mesh.label_points[wanted][:, None, :] == mesh.label_points[None, :, :]).all(axis=2)
    own[np.arange(n), wanted] = True
    keep = np.nonzero(inside)[0]
    behind = hidden_points(mesh, xy, depth[n:], pixels[keep], depth[:n][keep], own[keep], visible,
                           camera.parallel) if opaque else np.zeros(len(keep), dtype=bool)
    out = []
    for k, hidden in zip(keep, behind):
        first, last = mesh.vertex_ranges[wanted[k]]
        away = pixels[k] - xy[first:last].mean(axis=0)
        length = float(np.hypot(*away))
        out.append((int(wanted[k]), pixels[k].copy(), away / length if length > 1.0 else np.array([0.0, -1.0]),
                    bool(hidden)))
    return out


def place_labels(boxes, taken=()) -> list:
    """Which labels to draw, in order: one that would touch one already placed, or one of ``taken``, is
    not (RF-2). With a grid of cells, so thousands of labels take milliseconds."""

    if not boxes:
        return []
    cell = max(max(b[2], b[3]) for b in boxes) or 1.0
    grid: dict = {}
    keep = []
    for box in taken:
        x, y, w, h = box
        for i in range(int(x // cell), int((x + w) // cell) + 1):
            for j in range(int(y // cell), int((y + h) // cell) + 1):
                grid.setdefault((i, j), []).append((x, y, w, h))
    for k, (x, y, w, h) in enumerate(boxes):
        cells = [(i, j) for i in range(int(x // cell), int((x + w) // cell) + 1)
                 for j in range(int(y // cell), int((y + h) // cell) + 1)]
        clash = False
        for c in cells:
            for (x2, y2, w2, h2) in grid.get(c, ()):
                if x < x2 + w2 and x2 < x + w and y < y2 + h2 and y2 < y + h:
                    clash = True
                    break
            if clash:
                break
        if clash:
            continue
        keep.append(k)
        for c in cells:
            grid.setdefault(c, []).append((x, y, w, h))
    return keep
