# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the cursor finds among the segments and where a handle goes, with numbers only (spec 015,
change of 2026-12-11): the segment under the cursor (RF-24), the constraints of a handle (RF-27) and
its snapping to vertices (RF-28). No Qt and no VTK here.

Distances on the screen are in pixels of a panel, as ``camera.project`` gives them; points in metres in
the global axes (spec 002).
"""

from __future__ import annotations

import numpy as np

from .camera import Camera, project, ray
from .mesh import hit

#: spec 015, change of 2026-12-11 [SIN FUENTE]: how near the cursor a segment must be drawn (RF-24)
SEGMENT_REACH = 5.0
#: and how near a surface seen edge on, or a vertex, must be for a handle to go there (RF-27, RF-28)
HANDLE_REACH = 10.0
#: below this many pixels two candidates are as near the cursor (RF-27, RF-28)
TIE = 0.5


def nearest_on_segments(origin, direction, starts, ends) -> tuple[np.ndarray, np.ndarray]:
    """The nearest points of the line ``origin + t · direction`` (unit) and of each segment from
    ``starts`` to ``ends`` (n, 3): (s, t), the parameter in [0, 1] of the point of each segment and the
    parameter of the nearest point of the line to it (Lumelsky 1985, «On fast computation of distance
    between line segments», for a line and a segment; a segment parallel to the line, or of no length,
    is taken at its start)."""

    starts = np.asarray(starts, dtype=float).reshape(-1, 3)
    u = np.asarray(ends, dtype=float).reshape(-1, 3) - starts
    w = starts - np.asarray(origin, dtype=float)
    d = np.asarray(direction, dtype=float)
    a = np.einsum("ij,ij->i", u, u)
    b = u @ d
    c = float(d @ d)
    e = w @ d
    f = np.einsum("ij,ij->i", u, w)
    denominator = a * c - b * b
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(denominator > 1e-12 * np.maximum(a * c, 1e-300), (b * e - c * f) / denominator, 0.0)
    s = np.clip(s, 0.0, 1.0)
    t = (e + s * b) / c
    return s, t


def _screen_distances(xy0, xy1, x: float, y: float) -> np.ndarray:
    """The distance in pixels from (x, y) to each segment of the screen from ``xy0`` to ``xy1``."""

    v = xy1 - xy0
    p = np.array([x, y]) - xy0
    length2 = np.einsum("ij,ij->i", v, v)
    with np.errstate(divide="ignore", invalid="ignore"):
        k = np.where(length2 > 0.0, np.einsum("ij,ij->i", p, v) / length2, 0.0)
    k = np.clip(k, 0.0, 1.0)
    return np.linalg.norm(p - k[:, None] * v, axis=1)


def segment_under(camera: Camera, width: float, height: float, x: float, y: float, starts, ends,
                  reach: float = SEGMENT_REACH, blocker=None):
    """The segment drawn nearest the cursor at (x, y) and less than ``reach`` pixels from it, as
    (index, distance in pixels, its point nearest the line of sight), or None (RF-24). A segment with an
    end behind the eye is left out. ``blocker`` = (points, triangles, owner of each triangle, visible
    owners) of the opaque blocks: a segment whose point is behind the first of them the line of sight
    meets is hidden and does not count."""

    starts = np.asarray(starts, dtype=float).reshape(-1, 3)
    ends = np.asarray(ends, dtype=float).reshape(-1, 3)
    if len(starts) == 0:
        return None
    xy0, depth0 = project(camera, starts, width, height)
    xy1, depth1 = project(camera, ends, width, height)
    distance = _screen_distances(xy0, xy1, x, y)
    near = (distance < reach) & np.isfinite(distance)
    if not camera.parallel:
        near &= (depth0 > 0.0) & (depth1 > 0.0)
    if not near.any():
        return None
    origin, direction = ray(camera, x, y, width, height)
    wall = np.inf
    if blocker is not None:
        points, triangles, owner, visible = blocker
        found = hit(origin, direction, points, triangles, owner, visible)
        if found is not None:
            wall = found[1]
    s, t = nearest_on_segments(origin, direction, starts, ends)
    candidates = np.nonzero(near & (t <= wall + 1e-9 * max(1.0, abs(wall) if np.isfinite(wall) else 1.0)))[0]
    if len(candidates) == 0:
        return None
    best = int(candidates[np.argmin(distance[candidates])])
    point = starts[best] + s[best] * (ends[best] - starts[best])
    return best, float(distance[best]), point


# ------------------------------------------------------------ RF-27: where a handle moves


def _fans(faces) -> np.ndarray:
    """The triangles (T, 3) of polygons, as fans from their first vertex."""

    out = [(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)]
    return np.array(out, dtype=int).reshape(-1, 3)


def line_crossings(origin, direction, points, triangles, line: bool) -> np.ndarray:
    """Where the line ``origin + t · direction`` meets the triangles, as their parameters t (Möller and
    Trumbore 1997, all of them, not only the first): every t of the line if ``line``, only t > 0 (in
    front of the eye) if not."""

    triangles = np.asarray(triangles, dtype=int).reshape(-1, 3)
    if len(triangles) == 0:
        return np.zeros(0)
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
        ok = (np.abs(det) > 1e-14) & (u >= -1e-12) & (v >= -1e-12) & (u + v <= 1.0 + 1e-12)
    if not line:
        ok &= t > 0.0
    return t[ok]


def on_plane(camera: Camera, width: float, height: float, x: float, y: float, point, normal):
    """The point of the plane through ``point`` with ``normal`` under the cursor, or None if the line
    of sight runs along it or, in perspective, meets it behind the eye (RF-27)."""

    origin, direction = ray(camera, x, y, width, height)
    normal = np.asarray(normal, dtype=float)
    along = float(direction @ normal)
    if abs(along) < 1e-12:
        return None
    t = float((np.asarray(point, dtype=float) - origin) @ normal) / along
    if not camera.parallel and t <= 0.0:
        return None
    return origin + t * direction


def on_screen_plane(camera: Camera, width: float, height: float, x: float, y: float, through):
    """The point under the cursor on the plane of the screen through ``through`` (a free handle,
    RF-27)."""

    return on_plane(camera, width, height, x, y, through, camera.direction)


def on_surface(camera: Camera, width: float, height: float, x: float, y: float, vertices, faces, previous,
               reach: float = HANDLE_REACH):
    """The point of a surface (``vertices``, polygons ``faces``) a handle goes to (RF-27): of the points
    of the surface seen nearest the cursor (on it, if the line of sight meets it), the nearest in 3D to
    ``previous``, where the handle was; so it keeps to the wall it was taken on. None if no point of
    the surface is seen within ``reach`` pixels."""

    vertices = np.asarray(vertices, dtype=float).reshape(-1, 3)
    previous = np.asarray(previous, dtype=float)
    origin, direction = ray(camera, x, y, width, height)
    t = line_crossings(origin, direction, vertices, _fans(faces), line=camera.parallel)
    if len(t):
        points = origin + t[:, None] * direction
        return points[int(np.argmin(np.linalg.norm(points - previous, axis=1)))]
    distances, points = _seen_beside(camera, width, height, x, y, vertices, _fans(faces), previous)
    return _nearest_of_the_nearest(distances, points, previous, reach)


def _nearest_of_the_nearest(distances, points, previous, reach: float):
    """Of the candidates seen within ``reach`` pixels, those within ``TIE`` of the nearest one; of them,
    the nearest in 3D to ``previous``; None if there is none."""

    if len(distances) == 0:
        return None
    best = float(np.min(distances))
    if not best < reach:
        return None
    tied = np.nonzero(distances <= best + TIE)[0]
    k = tied[int(np.argmin(np.linalg.norm(points[tied] - previous, axis=1)))]
    return points[k].copy()


def _seen_beside(camera, width, height, x, y, vertices, triangles, previous):
    """The points of a surface the line of sight misses that are seen nearest the cursor, with their
    distance in pixels: on the edges of the triangles (the nearest point of each edge on the screen,
    taken back to 3D with the perspective), and on the triangles seen edge on, whose nearest points make
    a segment along the line of sight, the point of that segment nearest ``previous``."""

    if len(triangles) == 0:
        return np.zeros(0), np.zeros((0, 3))
    xy, depth = project(camera, vertices, width, height)
    cursor = np.array([x, y])
    a, b, c = (xy[triangles[:, k]] for k in range(3))
    area = np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]) / 2.0
    edge_on = area < 1e-6
    if not camera.parallel:
        ahead = (depth[triangles] > 0.0).all(axis=1)
    else:
        ahead = np.ones(len(triangles), dtype=bool)
    out_d, out_p = [], []
    # the edges of the triangles seen with an area
    seen = triangles[~edge_on & ahead]
    if len(seen):
        edges = np.concatenate([seen[:, [0, 1]], seen[:, [1, 2]], seen[:, [2, 0]]])
        p0, p1 = xy[edges[:, 0]], xy[edges[:, 1]]
        v, w = p1 - p0, cursor - p0
        length2 = np.einsum("ij,ij->i", v, v)
        with np.errstate(divide="ignore", invalid="ignore"):
            k = np.clip(np.where(length2 > 0.0, np.einsum("ij,ij->i", w, v) / length2, 0.0), 0.0, 1.0)
        distance = np.linalg.norm(w - k[:, None] * v, axis=1)
        if camera.parallel:
            s = k
        else:  # the depth is linear in 3D and its inverse on the screen
            z0, z1 = depth[edges[:, 0]], depth[edges[:, 1]]
            s = k * z0 / ((1.0 - k) * z1 + k * z0)
        q0, q1 = vertices[edges[:, 0]], vertices[edges[:, 1]]
        out_d.append(distance)
        out_p.append(q0 + s[:, None] * (q1 - q0))
    # the triangles seen edge on: their nearest points on the screen are a segment along the line of sight
    for tri in triangles[edge_on & ahead]:
        corners, flat = vertices[tri], xy[tri]
        best, q = np.inf, None
        for i, j in ((0, 1), (1, 2), (2, 0)):
            v, w = flat[j] - flat[i], cursor - flat[i]
            k = min(1.0, max(0.0, float(w @ v) / float(v @ v))) if float(v @ v) > 0.0 else 0.0
            d = float(np.linalg.norm(w - k * v))
            if d < best:
                best, q = d, flat[i] + k * v
        if not best < HANDLE_REACH:
            continue
        origin, direction = ray(camera, q[0], q[1], width, height)
        starts = corners
        ends = corners[[1, 2, 0]]
        s, t = nearest_on_segments(origin, direction, starts, ends)
        on_line = starts + s[:, None] * (ends - starts)
        gap = np.linalg.norm(on_line - (origin + t[:, None] * direction), axis=1)
        size = float(np.max(np.linalg.norm(ends - starts, axis=1)))
        t = t[gap <= 1e-9 * max(size, 1.0)]
        if len(t) == 0:
            continue
        along = float((previous - origin) @ direction)
        out_d.append(np.array([best]))
        out_p.append((origin + min(max(along, float(t.min())), float(t.max())) * direction)[None, :])
    if not out_d:
        return np.zeros(0), np.zeros((0, 3))
    return np.concatenate(out_d), np.concatenate(out_p)


# ------------------------------------------------------------ RF-28: snapping


def snap_candidates(data, mesh, options, offsets, visible, handle, points_of=None) -> np.ndarray:
    """The vertices (n, 3) ``handle`` may snap to (RF-28): of the classes it asks for, only what is drawn
    and in its place — the blocks shown with no offset, the context surfaces while the context is shown
    and not wholly transparent, the ends of the segments shown that are not tied to a block hidden or
    out of place — and never the segments the handle moves. ``points_of``: (starts, ends) of a layer by
    its key where they are drawn now (moved by other handles); by default, those of the data."""

    out = [np.zeros((0, 3))]
    offsets = np.asarray(offsets, dtype=float).reshape(-1, 3)
    in_place = np.linalg.norm(offsets, axis=1) == 0.0 if len(offsets) else np.zeros(0, dtype=bool)
    shown = np.asarray(visible, dtype=bool) & in_place
    if "blocks" in handle.snap and mesh.count:
        out.append(mesh.points[shown[mesh.point_block]])
    if "surfaces" in handle.snap and options.show_context:
        for surface in data.surfaces:
            opacity = surface.opacity if surface.opacity is not None else options.opacity
            if opacity > 0.0:
                out.append(surface.vertices)
    if "segments" in handle.snap and options.show_segments:
        moved = {(layer, index) for layer, index, _end in handle.ends}
        for layer in data.segments:
            if layer.block is not None:
                if layer.block not in mesh.keys or not shown[mesh.index(layer.block)]:
                    continue
            keep = np.array([(layer.key, k) not in moved for k in range(len(layer.starts))], dtype=bool)
            starts, ends = (points_of or {}).get(layer.key, (layer.starts, layer.ends))
            out.append(np.asarray(starts)[keep])
            out.append(np.asarray(ends)[keep])
    return np.vstack(out)


def snap_to_vertex(camera: Camera, width: float, height: float, x: float, y: float, candidates, previous,
                   reach: float = HANDLE_REACH):
    """The vertex of ``candidates`` seen nearest the cursor within ``reach`` pixels and, of those as
    near (``TIE``), the nearest in 3D to ``previous``; None if there is none (RF-28)."""

    candidates = np.asarray(candidates, dtype=float).reshape(-1, 3)
    if len(candidates) == 0:
        return None
    xy, depth = project(camera, candidates, width, height)
    distance = np.linalg.norm(xy - np.array([x, y]), axis=1)
    keep = np.isfinite(distance) & (depth > 0.0 if not camera.parallel else True)
    return _nearest_of_the_nearest(distance[keep], candidates[keep], np.asarray(previous, dtype=float), reach)


def handle_target(camera: Camera, width: float, height: float, x: float, y: float, handle, data, candidates,
                  start, previous):
    """Where ``handle`` goes with the cursor at (x, y): (point, snapped), or None if it does not move
    (RF-27, RF-28). ``start`` is where the drag started (a free handle keeps to the plane of the screen
    through it) and ``previous`` where the handle was; ``candidates``, its vertices to snap to."""

    previous = np.asarray(previous, dtype=float)
    if handle.snap:
        point = snap_to_vertex(camera, width, height, x, y, candidates, previous)
        if point is not None:
            return point, True
    if handle.constraint == "plane":
        point = on_plane(camera, width, height, x, y, handle.plane_point, handle.plane_normal)
    elif handle.constraint == "surface":
        surface = next(s for s in data.surfaces if s.key == handle.surface)
        point = on_surface(camera, width, height, x, y, surface.vertices, surface.faces, previous)
    else:
        point = on_screen_plane(camera, width, height, x, y, start)
    return None if point is None else (point, False)
