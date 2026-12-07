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
    block that does not move; ``vertex_ranges`` (B, 2), the points of each block."""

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

    @classmethod
    def build(cls, blocks) -> "BlockMesh":
        """The mesh of ``blocks`` (the :class:`~.model.Block3D` of the view, drawable or not, in their
        order: a block without colour takes the palette by that order)."""

        keys, points, point_block, faces, face_block, face_rgb = [], [], [], [], [], []
        triangles, triangle_block, triangle_face, edges, edge_block, directions, ranges = [], [], [], [], [], [], []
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
            offset += n

        def array(values, shape, dtype=float):
            return np.array(values, dtype=dtype).reshape(shape)

        return cls(tuple(keys), np.vstack(points) if points else np.zeros((0, 3)),
                   np.concatenate(point_block) if point_block else np.zeros(0, int), tuple(faces),
                   array(face_block, (-1,), int), array(face_rgb, (-1, 3), np.uint8),
                   array(triangles, (-1, 3), int), array(triangle_block, (-1,), int),
                   array(triangle_face, (-1,), int), array(edges, (-1, 2), int), array(edge_block, (-1,), int),
                   array(directions, (-1, 3)), array(ranges, (-1, 2), int))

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


def place_labels(boxes) -> list:
    """Which labels to draw, in order: one that would touch one already placed is not (RF-2). With a
    grid of cells, so thousands of labels take milliseconds."""

    if not boxes:
        return []
    cell = max(max(b[2], b[3]) for b in boxes) or 1.0
    grid: dict = {}
    keep = []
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
