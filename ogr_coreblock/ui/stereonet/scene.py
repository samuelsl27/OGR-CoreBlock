# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The geometry the stereonet draws, on the unit disc, and the rules of its edits (spec 014). No Qt.

Every point and curve comes from the functions of spec 003 (``ogr_coreblock.orientation``), one batch
per kind of element: the great circles of all the planes in one call, all the poles in another...
(the requirement «Exactitud»: what is drawn is what spec 003 gives). The canvas turns the scene into
pixels; while a plane is dragged only the planes and the intersections are rebuilt.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
from ogr_ui.i18n import tr
from ogr_ui.numbers import format_number

from ogr_coreblock.orientation import (
    azimuth_line,
    great_circle,
    intersection_line,
    line_vector,
    net,
    plane_from_normal,
    plane_normal,
    project,
    small_circle,
    to_lower_hemisphere,
    unproject,
)

from .model import StereoLine, StereonetData, StereonetOptions, StereoPlane

#: the interval of the grids, in degrees (spec 003, RF-12: its default)
GRID_INTERVAL = 10.0
#: the step of an edit by dragging, in degrees (RF-11), without Ctrl
EDIT_STEP = 1.0
#: the axis (trend, plunge) of the polar and the equatorial nets (spec 003, RF-12)
GRID_AXES = {"polar": (0.0, 90.0), "equatorial": (0.0, 0.0)}


@dataclass
class Scene:
    """The elements of a net on the unit disc (x East, y North), with NaN where one is not drawn."""

    method: str
    hemisphere: str
    plane_keys: list
    plane_curves: np.ndarray        # (P, M, 2) the great circles (spec 003, RF-8)
    poles: np.ndarray               # (P, 2)
    anchors: np.ndarray             # (P, 2) the dip lines (α, δ): mark and label (spec 003, UX)
    ticks: np.ndarray               # (P, 2) the unit direction of the dip mark, to the centre
    pole_fills: list                # the colour of the family of each plane, or its own
    plane_failed: np.ndarray        # (P,)
    intersection_keys: list
    intersection_points: np.ndarray  # (I, 2)
    intersection_failed: np.ndarray  # (I,)
    line_keys: list
    line_points: np.ndarray         # (L, 2)
    line_traces: np.ndarray         # (L, 2, 2) start and end of the radial trace, NaN without one
    line_failed: np.ndarray         # (L,)
    cone_keys: list
    cone_curves: np.ndarray         # (C, M, 2)
    cloud_points: list              # one (n, 2) per cloud, its valid samples
    grid: Optional[np.ndarray]      # (K, M, 2) meridians then parallels, or None
    # what the parts were built from, to keep them when only a plane moves
    source: tuple = ()


def _empty_curves(n: int) -> np.ndarray:
    return np.full((n, 2, 2), np.nan)


def _planes_part(data: StereonetData, method: str, hemisphere: str) -> dict:
    o = dict(method=method, hemisphere=hemisphere)
    planes = data.planes
    if not planes:
        return dict(plane_keys=[], plane_curves=_empty_curves(0), poles=np.zeros((0, 2)), anchors=np.zeros((0, 2)),
                    ticks=np.zeros((0, 2)), pole_fills=[], plane_failed=np.zeros(0, dtype=bool),
                    intersection_keys=[], intersection_points=np.zeros((0, 2)),
                    intersection_failed=np.zeros(0, dtype=bool))
    dips = np.array([p.dip for p in planes])
    directions = np.array([p.dip_direction for p in planes])
    normals = plane_normal(dips, directions).vector
    # spec 003, UX: the mark and the label of a plane are at the projection of its dip line (α, δ)
    anchors = project(line_vector(directions, dips).vector, **o).point
    sign = -1.0 if hemisphere == "lower" else 1.0
    radians = np.radians(directions)
    ticks = sign * np.column_stack([np.sin(radians), np.cos(radians)])
    fills = []
    for p in planes:
        family = data.family(p.family)
        fills.append(family.colour if family is not None else p.colour)
    index = {p.key: k for k, p in enumerate(planes)}
    if data.intersections:
        first = normals[[index[i.planes[0]] for i in data.intersections]]
        second = normals[[index[i.planes[1]] for i in data.intersections]]
        # spec 002, RF-13: two parallel planes have no line (NaN, not drawn: RF-20)
        crossing = project(intersection_line(first, second).vector, **o).point
    else:
        crossing = np.zeros((0, 2))
    return dict(
        plane_keys=[p.key for p in planes],
        plane_curves=great_circle(normals, **o).curve,
        poles=project(normals, **o).point,
        anchors=anchors,
        ticks=ticks,
        pole_fills=fills,
        plane_failed=np.array([p.failed for p in planes], dtype=bool),
        intersection_keys=[i.key for i in data.intersections],
        intersection_points=crossing,
        intersection_failed=np.array([i.failed for i in data.intersections], dtype=bool),
    )


def _rest_part(data: StereonetData, options: StereonetOptions) -> dict:
    o = dict(method=options.method, hemisphere=options.hemisphere)
    lines = data.lines
    if lines:
        trends = np.array([ln.trend for ln in lines])
        plunges = np.array([ln.plunge for ln in lines])
        points = project(line_vector(trends, plunges).vector, **o).point
        # the trace goes through the point the line is drawn at: the azimuth of its lower form
        lower = to_lower_hemisphere(trends, plunges).trend
        traces = np.full((len(lines), 2, 2), np.nan)
        for want, diameter in (("radius", False), ("diameter", True)):
            chosen = np.array([ln.trace == want for ln in lines])
            if chosen.any():
                segment = azimuth_line(lower[chosen], hemisphere=options.hemisphere, diameter=diameter)
                traces[chosen] = np.stack([segment.start, segment.end], axis=1)
    else:
        points, traces = np.zeros((0, 2)), np.full((0, 2, 2), np.nan)
    if data.cones:
        axes = line_vector([c.trend for c in data.cones], [c.plunge for c in data.cones]).vector
        cones = small_circle(axes, [c.semi_angle for c in data.cones], **o).curve
    else:
        cones = _empty_curves(0)
    clouds = []
    for cloud in data.clouds:
        normal = plane_normal(cloud.dips, cloud.dip_directions)
        clouds.append(project(normal.vector[normal.valid], **o).point if normal.valid.any() else np.zeros((0, 2)))
    if options.grid == "none":
        grid = None
    else:
        axis = GRID_AXES.get(options.grid, (options.grid_trend, options.grid_plunge))
        nets = net(line_vector(*axis).vector, GRID_INTERVAL, **o)
        grid = np.concatenate([nets.meridians[0], nets.parallels[0]])
    return dict(line_keys=[ln.key for ln in lines], line_points=points, line_traces=traces,
                line_failed=np.array([ln.failed for ln in lines], dtype=bool),
                cone_keys=[c.key for c in data.cones], cone_curves=cones, cloud_points=clouds, grid=grid)


def build_scene(data: StereonetData, options: StereonetOptions, previous: Optional[Scene] = None) -> Scene:
    """The scene of ``data`` with ``options`` (RF-2 to RF-4, RF-7). With ``previous``, the lines,
    cones, clouds and grid are kept when they come from the same elements and the same options (a
    plane that moves changes only the planes and the intersections: «Rendimiento»)."""

    key = (data.lines, data.cones, data.clouds, options.method, options.hemisphere, options.grid,
           options.grid_trend, options.grid_plunge)
    if previous is not None and len(previous.source) == len(key) \
            and all(a is b or a == b for a, b in zip(previous.source, key)):
        rest = {name: getattr(previous, name) for name in
                ("line_keys", "line_points", "line_traces", "line_failed", "cone_keys", "cone_curves",
                 "cloud_points", "grid")}
    else:
        rest = _rest_part(data, options)
    planes = _planes_part(data, options.method, options.hemisphere)
    return Scene(method=options.method, hemisphere=options.hemisphere, source=key, **planes, **rest)


# ------------------------------------------------------------ labels (RF-2, RF-3)


def angle_text(value: float) -> str:
    """An angle as the labels write it: whole degrees without decimals, else one (a point always)."""

    rounded = round(float(value), 1)
    return str(int(round(rounded))) if rounded == round(rounded) else format_number(rounded, 1)


def _azimuth(value: float) -> float:
    rounded = round(float(value) % 360.0, 1)
    return 0.0 if rounded >= 360.0 else rounded


def plane_label(plane: StereoPlane) -> str:
    """«J1 45/125»: the name and the orientation dip/dip direction (RF-2)."""

    text = f"{angle_text(plane.dip)}/{angle_text(_azimuth(plane.dip_direction))}"
    return f"{plane.name} {text}" if plane.name else text


def line_label(line: StereoLine) -> str:
    """«Tunnel 45/0»: the name and the orientation trend/plunge; nothing without a name (RF-3)."""

    if not line.name:
        return ""
    return f"{line.name} {angle_text(_azimuth(line.trend))}/{angle_text(line.plunge)}"


def _overlaps(a, b) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _inside(rect, area) -> bool:
    return (rect[0] >= area[0] and rect[1] >= area[1] and rect[0] + rect[2] <= area[0] + area[2]
            and rect[1] + rect[3] <= area[1] + area[3])


def place_labels(anchors, sizes, short_sizes, centre, area, obstacles, gap: float = 4.0,
                 far_gap: float = 0.0) -> list:
    """Where each label goes, in pixels (RF-2, RF-3 and the edge cases): for each anchor in order,
    ``("full", (x, y, w, h))``, ``("short", rect)`` with the name only, or None if neither fits.

    Each label tries eight places around its anchor, ``gap`` px away, first towards ``centre`` (the
    side of the dip mark), inside ``area`` and touching neither the labels already placed nor the
    ``obstacles`` (the letters, the legend); then the short text the same way. With a ``far_gap`` beyond
    ``gap``, each text tries the eight places at that distance too, after the near ones: beside a symbol
    larger than the gap (change of 2026-12-25, RF-24). Greedy and deterministic: the program's order is
    the priority."""

    cx, cy = centre
    placed: list = []
    taken = [tuple(o) for o in obstacles]
    gaps = (gap, far_gap) if far_gap > gap else (gap,)
    offsets = [(sx, sy) for sx in (-1, 0, 1) for sy in (-1, 0, 1) if (sx, sy) != (0, 0)]
    for (ax, ay), size, short in zip(np.asarray(anchors, dtype=float), sizes, short_sizes):
        if not (np.isfinite(ax) and np.isfinite(ay)):
            placed.append(None)
            continue
        dx, dy = cx - ax, cy - ay
        length = np.hypot(dx, dy)
        dx, dy = (dx / length, dy / length) if length > 0.0 else (0.0, 1.0)
        order = sorted(offsets, key=lambda o: -(o[0] * dx + o[1] * dy) / np.hypot(*o))
        found = None
        for kind, (w, h) in (("full", size), ("short", short)):
            for away, (sx, sy) in ((g, o) for g in gaps for o in order):
                x = ax + away if sx > 0 else (ax - away - w if sx < 0 else ax - w / 2.0)
                y = ay + away if sy > 0 else (ay - away - h if sy < 0 else ay - h / 2.0)
                rect = (x, y, w, h)
                if _inside(rect, area) and not any(_overlaps(rect, t) for t in taken):
                    found = (kind, rect)
                    break
            if found:
                break
        placed.append(found)
        if found:
            taken.append(found[1])
    return placed


# ------------------------------------------------------------ edits (RF-11) and the status text (RF-10)


def snap(dip: float, dip_direction: float, free: bool) -> tuple:
    """The orientation of an edit: to the nearest degree unless ``free`` (Ctrl held, RF-11), and the
    dip direction in [0°, 360°) (360° is written 0°)."""

    if not free:
        dip, dip_direction = round(dip / EDIT_STEP) * EDIT_STEP, round(dip_direction / EDIT_STEP) * EDIT_STEP
    dip = min(max(float(dip), 0.0), 90.0)
    dip_direction = float(dip_direction) % 360.0
    return dip, (0.0 if dip_direction >= 360.0 else dip_direction)


def plane_from_pole_point(point, method: str, hemisphere: str) -> Optional[tuple]:
    """The plane whose pole projects at ``point`` of the disc (RF-11): past the border, the line of
    the other hemisphere (spec 003, RF-7), so the pole goes to the opposite side; None in equal area
    farther than √2 (``BEYOND_PROJECTION``)."""

    line = unproject(np.asarray(point, dtype=float), method=method, hemisphere=hemisphere)
    if not line.valid[0]:
        return None
    plane = plane_from_normal(line.vector)
    return float(plane.dip[0]), float(plane.dip_direction[0])


def plane_through_point(normal, point, method: str, hemisphere: str) -> Optional[tuple]:
    """The plane of the normal ``normal`` turned the least so that it holds the line under ``point``
    (RF-11, [SIN FUENTE]): n′ = n − (n · l) l, normalised; None when the cursor is on the pole (n ∥ l)
    or beyond the equal-area net."""

    line = unproject(np.asarray(point, dtype=float), method=method, hemisphere=hemisphere)
    if not line.valid[0]:
        return None
    n = np.asarray(normal, dtype=float)
    l = line.vector[0]
    turned = n - np.dot(n, l) * l
    if np.linalg.norm(turned) < 1e-9:
        return None
    plane = plane_from_normal(turned)
    return float(plane.dip[0]), float(plane.dip_direction[0])


def status_text(point, method: str, hemisphere: str, name: Optional[str] = None) -> str:
    """The text for the status bar of the program (RF-10): the orientation under ``point`` as the
    plane whose pole is there (dip/dip direction) and as a line (trend/plunge), after the name of the
    element under the cursor; empty outside the net."""

    point = np.asarray(point, dtype=float)
    if not np.all(np.isfinite(point)) or np.hypot(*point) > 1.0:
        return ""
    line = unproject(point, method=method, hemisphere=hemisphere)
    plane = plane_from_normal(line.vector)
    dip, dd = float(plane.dip[0]), _azimuth(float(plane.dip_direction[0]))
    trend, plunge = _azimuth(float(line.trend[0])), float(line.plunge[0])
    if hemisphere == "upper":  # the line of the upper net, as a line without sense: its lower form
        lower = to_lower_hemisphere(trend, plunge)
        trend, plunge = _azimuth(float(lower.trend[0])), float(lower.plunge[0])
    parts = [tr("Plane (dip/dip direction): %s/%s") % (format_number(dip, 1), format_number(dd, 1)),
             tr("Line (trend/plunge): %s/%s") % (format_number(trend, 1), format_number(plunge, 1))]
    if name:
        parts.insert(0, name)
    return "  ·  ".join(parts)
