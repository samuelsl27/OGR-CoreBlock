# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What a program gives the 3D view and the options of the view (spec 015). No Qt and no VTK here.

Coordinates in metres in the global axes x East, y North, z up (spec 002); azimuths in degrees,
clockwise from North. Each element has a ``key``, the identifier the view sends back (a click), and a
``name``, the text it shows. Colours are any text ``QColor`` reads (``"#1f77b4"``, ``"red"``). A face
is a polygon given by the indices of its vertices, anticlockwise seen from outside. Everything is
checked when it is built: a value out of range is a ``ValueError`` naming the field (RF-17), a mistake
of the program and not of the user, as in spec 014 (RF-20).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, fields
from typing import Optional

import numpy as np
from ogr_ui.contours import ContourSettings

LAYOUTS = ("single", "quad")
VIEWS = ("perspective", "plan", "front", "side")
#: what a framing frames (change of 2026-12-16, RF-39): the visible blocks, or with the surroundings shown
FRAMES = ("blocks", "all")
FIELD_AT = ("face", "vertex")
#: the ends of a segment a handle moves, and what a handle moves along (change of 2026-12-11, RF-26, RF-27)
SEGMENT_ENDS = ("start", "end")
CONSTRAINTS = ("free", "plane", "surface")
#: the classes of vertices a handle snaps to (RF-28)
SNAP_CLASSES = ("blocks", "surfaces", "segments")
#: the thinnest and the thickest edges, px (change of 2026-12-25, RF-46) [SIN FUENTE]
EDGE_WIDTHS = (1.0, 10.0)


def _text(name: str, value) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty text, not {value!r}")


def _finite(name: str, value, low: float = -math.inf, high: float = math.inf) -> float:
    value = float(value)
    if not (math.isfinite(value) and low <= value <= high):
        raise ValueError(f"{name} must be a finite number in [{low:g}, {high:g}], not {value!r}")
    return value


def _points(name: str, value) -> np.ndarray:
    """A read-only (n, 3) array of finite coordinates; n may be 0."""

    array = np.array(value, dtype=float)
    if array.size == 0:
        array = array.reshape(0, 3)
    if array.ndim != 2 or array.shape[1] != 3:
        raise ValueError(f"{name} must be an (n, 3) array of coordinates, not of shape {array.shape}")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite coordinates")
    array.setflags(write=False)
    return array


def _faces(name: str, faces, n: int) -> tuple:
    """Polygons of at least three indices of the n vertices."""

    out = []
    for k, face in enumerate(faces):
        polygon = tuple(int(i) for i in face)
        if len(polygon) < 3:
            raise ValueError(f"{name}[{k}] must have at least three vertices, not {polygon}")
        if min(polygon) < 0 or max(polygon) >= n:
            raise ValueError(f"{name}[{k}] has an index outside the {n} vertices: {polygon}")
        out.append(polygon)
    return tuple(out)


def _colours(name: str, value, count: int) -> tuple:
    """One colour for every item, or a single colour for all of them."""

    colours = (value,) * count if isinstance(value, str) else tuple(value)
    if len(colours) != count:
        raise ValueError(f"{name} must be one colour or {count} colours, not {len(colours)}")
    for colour in colours:
        _text(name, colour)
    return colours


def _direction(name: str, value) -> Optional[np.ndarray]:
    if value is None:
        return None
    vector = np.array(value, dtype=float).reshape(-1)
    if vector.shape != (3,) or not np.isfinite(vector).all() or not np.linalg.norm(vector) > 0.0:
        raise ValueError(f"{name} must be a finite, non-zero vector of three components, not {value!r}")
    vector = vector / np.linalg.norm(vector)
    vector.setflags(write=False)
    return vector


@dataclass(frozen=True, eq=False)
class Block3D:
    """A block drawn opaque with its colour, its edges and its label (RF-2).

    ``vertices`` (V, 3) and ``faces`` (polygons of their indices); a block with no vertices cannot be
    drawn (an empty, flat or unbounded block of spec 004) and is counted (RF-18). ``colour`` None takes
    the palette of :mod:`ogr_coreblock.ui.colours` by its order; ``face_colours``, one per face, wins
    over it (I-011 RF-9). ``direction`` is where the block moves when blocks are separated (RF-8): the
    sliding or falling direction the program knows; None, it does not move. ``tip`` is the data tip,
    already translated and with its units (RF-11). ``draggable`` lets the user drag it out (RF-9).
    ``label_point`` (change of 2026-12-23, RF-42), in metres in the global axes: the point its label goes
    by, as the apex of a wedge, instead of the vertex the view picks; it moves with the block, and the
    label is never left out. Blocks with the same point are pieces of one (a wedge and its faces with
    contours): none of them hides the point of the other."""

    key: str
    name: str
    vertices: np.ndarray
    faces: tuple
    colour: Optional[str] = None
    face_colours: Optional[tuple] = None
    direction: Optional[np.ndarray] = None
    tip: str = ""
    draggable: bool = False
    label_point: Optional[np.ndarray] = None

    def __post_init__(self):
        _text("key", self.key)
        object.__setattr__(self, "name", str(self.name))
        if self.label_point is not None:
            point = _points("label_point", [self.label_point])
            object.__setattr__(self, "label_point", point[0])
        vertices = _points("vertices", self.vertices)
        object.__setattr__(self, "vertices", vertices)
        object.__setattr__(self, "faces", _faces("faces", self.faces, len(vertices)))
        if self.colour is not None:
            _text("colour", self.colour)
        if self.face_colours is not None:
            object.__setattr__(self, "face_colours", _colours("face_colours", self.face_colours, len(self.faces)))
        object.__setattr__(self, "direction", _direction("direction", self.direction))
        object.__setattr__(self, "tip", str(self.tip))
        object.__setattr__(self, "draggable", bool(self.draggable))

    @property
    def drawable(self) -> bool:
        return len(self.vertices) > 0 and len(self.faces) > 0

    @classmethod
    def from_result(cls, result, index: int = 0, *, key: str, name: str,
                    half_space_colours: Optional[tuple] = None, **kwargs) -> "Block3D":
        """The case ``index`` of a ``BlockResult`` of spec 004 (``ogr_coreblock.geometry.block``) with
        all its convex parts (RF-21): their vertices one after the other and their faces, without the
        partitions. A case that is not valid (empty, flat or unbounded) gives a block with no geometry.
        ``half_space_colours`` (one per half-space) colours each face as its half-space (the joint
        that makes it, I-011 RF-9). The rest goes to the constructor (colour, direction, tip...)."""

        index = int(index)
        if not bool(np.asarray(result.valid)[index]):
            return cls(key, name, np.zeros((0, 3)), (), **kwargs)
        points, faces, face_colours = [], [], []
        offset = 0
        for part_vertices, part_faces in zip(result.vertices[index], result.faces[index]):
            alive = np.isfinite(part_vertices).all(axis=1)
            count = int(np.count_nonzero(alive))
            if count == 0:
                continue  # an empty part
            points.append(part_vertices[:count])
            for half_space, row in enumerate(part_faces):
                polygon = [int(i) for i in row if i >= 0]
                if len(polygon) >= 3:
                    faces.append(tuple(i + offset for i in polygon))
                    if half_space_colours is not None:
                        face_colours.append(half_space_colours[half_space])
            offset += count
        vertices = np.vstack(points) if points else np.zeros((0, 3))
        if half_space_colours is not None:
            kwargs["face_colours"] = tuple(face_colours)
        return cls(key, name, vertices, tuple(faces), **kwargs)


@dataclass(frozen=True, eq=False)
class Surface3D:
    """A context surface, drawn translucent: the rock mass, the slope, the excavation (RF-1).
    ``opacity`` None takes that of the options."""

    key: str
    name: str
    vertices: np.ndarray
    faces: tuple
    colour: str
    opacity: Optional[float] = None

    def __post_init__(self):
        _text("key", self.key)
        _text("colour", self.colour)
        vertices = _points("vertices", self.vertices)
        object.__setattr__(self, "vertices", vertices)
        object.__setattr__(self, "faces", _faces("faces", self.faces, len(vertices)))
        if self.opacity is not None:
            object.__setattr__(self, "opacity", _finite("opacity", self.opacity, 0.0, 1.0))


@dataclass(frozen=True, eq=False)
class Segments3D:
    """Straight segments with a colour each, as bolts coloured by their mode of failure (RF-3), drawn
    ``width`` pixels wide. ``block``: the key of the block they move with when it is separated.
    ``pickable``: a click chooses one of them (change of 2026-12-11, RF-23); ``tips``: a data tip for
    each, already translated and with its units (RF-25), or None."""

    key: str
    name: str
    starts: np.ndarray
    ends: np.ndarray
    colours: tuple
    width: float = 3.0
    block: Optional[str] = None
    pickable: bool = False
    tips: Optional[tuple] = None

    def __post_init__(self):
        _text("key", self.key)
        starts = _points("starts", self.starts)
        ends = _points("ends", self.ends)
        if ends.shape != starts.shape:
            raise ValueError(f"ends must be as many as starts ({len(starts)}), not {len(ends)}")
        object.__setattr__(self, "starts", starts)
        object.__setattr__(self, "ends", ends)
        object.__setattr__(self, "colours", _colours("colours", self.colours, len(starts)))
        object.__setattr__(self, "width", _finite("width", self.width, 0.0))
        if self.width <= 0.0:
            raise ValueError("width must be positive")
        object.__setattr__(self, "pickable", bool(self.pickable))
        if self.tips is not None:
            tips = tuple(str(t) for t in self.tips)
            if len(tips) != len(starts):
                raise ValueError(f"tips must be one text for each of the {len(starts)} segments, not {len(tips)}")
            object.__setattr__(self, "tips", tips)


@dataclass(frozen=True, eq=False)
class Handle3D:
    """A handle the user drags (change of 2026-12-11, RF-26 to RF-29): it is at the first of its
    ``ends`` and moves all of them by its own displacement. ``ends`` are (key of a layer of segments,
    index of the segment, ``"start"`` or ``"end"``): both ends of a bolt translate it, one end turns
    and stretches it, the end of one segment and the start of the next move their shared vertex.

    ``constraint`` is where it moves (RF-27): ``"free"``, in the plane of the screen through where the
    drag starts; ``"plane"``, on the plane through ``plane_point`` with normal ``plane_normal``;
    ``"surface"``, on the context surface whose key is ``surface``. ``snap``: the classes of vertices
    it goes to, of ``SNAP_CLASSES`` (RF-28). ``colour`` None takes the ink of the theme."""

    key: str
    ends: tuple
    constraint: str = "free"
    surface: Optional[str] = None
    plane_point: Optional[np.ndarray] = None
    plane_normal: Optional[np.ndarray] = None
    snap: tuple = ()
    colour: Optional[str] = None

    def __post_init__(self):
        _text("key", self.key)
        ends = []
        for end in self.ends:
            try:
                layer, index, which = end
            except (TypeError, ValueError):
                raise ValueError(f"ends must be (layer, index, 'start' or 'end'), not {end!r}") from None
            whole = isinstance(index, (int, np.integer)) and not isinstance(index, bool)
            if not isinstance(layer, str) or not layer or not whole or index < 0 or which not in SEGMENT_ENDS:
                raise ValueError(f"ends must be (layer, index, 'start' or 'end'), not {end!r}")
            ends.append((layer, int(index), which))
        if not ends:
            raise ValueError("ends must name at least one end of a segment")
        object.__setattr__(self, "ends", tuple(ends))
        if self.constraint not in CONSTRAINTS:
            raise ValueError(f"constraint must be one of {CONSTRAINTS}, not {self.constraint!r}")
        if self.constraint == "surface":
            _text("surface", self.surface)
        if self.constraint == "plane":
            normal = _direction("plane_normal", self.plane_normal)  # finite and not null, made unit
            if normal is None:
                raise ValueError("plane_normal must be given for a handle on a plane")
            object.__setattr__(self, "plane_normal", normal)
            origin = _points("plane_point", [self.plane_point] if self.plane_point is not None else [])
            if len(origin) != 1:
                raise ValueError("plane_point must be given for a handle on a plane")
            object.__setattr__(self, "plane_point", origin[0])
        snap = []
        for name in self.snap:
            if name not in SNAP_CLASSES:
                raise ValueError(f"snap must name classes of {SNAP_CLASSES}, not {name!r}")
            if name not in snap:
                snap.append(name)
        object.__setattr__(self, "snap", tuple(snap))
        if self.colour is not None:
            _text("colour", self.colour)


@dataclass(frozen=True, eq=False)
class Arrows3D:
    """Arrows from ``origins`` along ``vectors`` (in metres of the scene: the program scales a force
    to a length), as forces or the sliding direction (RF-3). ``block``: as in :class:`Segments3D`."""

    key: str
    name: str
    origins: np.ndarray
    vectors: np.ndarray
    colour: str
    block: Optional[str] = None

    def __post_init__(self):
        _text("key", self.key)
        _text("colour", self.colour)
        origins = _points("origins", self.origins)
        vectors = _points("vectors", self.vectors)
        if vectors.shape != origins.shape:
            raise ValueError(f"vectors must be as many as origins ({len(origins)}), not {len(vectors)}")
        object.__setattr__(self, "origins", origins)
        object.__setattr__(self, "vectors", vectors)


@dataclass(frozen=True, eq=False)
class ScalarField3D:
    """Values on the faces (``at="face"``) or the vertices (``at="vertex"``) of a block or a surface,
    the ``target``, drawn with the contour settings of OGR-GUI (palette, range, bands) and their colour
    legend, titled ``title`` with its unit (RF-3). ``settings`` None: eight bands of the palette for
    fields, fitted to the values (``ContourSettings.automatic``)."""

    key: str
    name: str
    target: str
    values: np.ndarray
    at: str = "face"
    settings: Optional[ContourSettings] = None
    title: str = ""

    def __post_init__(self):
        _text("key", self.key)
        _text("target", self.target)
        if self.at not in FIELD_AT:
            raise ValueError(f"at must be one of {FIELD_AT}, not {self.at!r}")
        values = np.array(self.values, dtype=float).reshape(-1)
        if not np.isfinite(values).all():
            raise ValueError("values must be finite")
        values.setflags(write=False)
        object.__setattr__(self, "values", values)
        if self.settings is None:
            settings = ContourSettings.automatic(self.key)
            settings.fit_to(values.tolist(), percentile=1.0)
            object.__setattr__(self, "settings", settings)
        object.__setattr__(self, "title", str(self.title))


@dataclass(frozen=True, eq=False)
class View3DData:
    """Everything the view draws (RF-1 to RF-3, RF-5): blocks, context surfaces, segments, arrows and
    scalar fields; ``front_trend``, the azimuth the front elevation looks towards (RF-5); ``title``,
    the program's text at the top of the view (B5: the critical block and its factor of safety).

    Change of 2026-12-11: ``handles`` the user drags (RF-26); ``panel_names``, the program's name of a
    view (``"plan"``, ``"front"``, ``"side"``, ``"perspective"``), already translated, instead of the
    view's own (RF-34; empty, the view's own); the rulers measure from ``ruler_origin`` in the unit
    ``ruler_unit`` = (metres to the unit, symbol; an empty symbol is metres) (RF-32). Change of 2026-12-11
    (2): ``ruler_axes``, the program's axes as three (name, unit vector in the global axes), square to one
    another, or None; each ruler then takes the sign and the name of the one most aligned with its edge
    (RF-38). Change of 2026-12-23: ``segment_legend``, what the colours of the segments mean, as (name already
    translated, colour), drawn over the first panel while the segments are shown (RF-44)."""

    blocks: tuple = ()
    surfaces: tuple = ()
    segments: tuple = ()
    arrows: tuple = ()
    fields: tuple = ()
    front_trend: float = 0.0
    title: str = ""
    handles: tuple = ()
    panel_names: dict = field(default_factory=dict)
    ruler_origin: np.ndarray = (0.0, 0.0, 0.0)
    ruler_unit: tuple = (1.0, "")
    ruler_axes: Optional[tuple] = None
    segment_legend: tuple = ()

    def __post_init__(self):
        for name in ("blocks", "surfaces", "segments", "arrows", "fields", "handles"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        object.__setattr__(self, "front_trend", _finite("front_trend", self.front_trend))
        object.__setattr__(self, "title", str(self.title))
        seen = set()
        for item in self.blocks + self.surfaces + self.segments + self.arrows + self.fields:
            if item.key in seen:
                raise ValueError(f"the key {item.key!r} is used twice")
            seen.add(item.key)
        blocks = {b.key: b for b in self.blocks}
        surfaces = {s.key: s for s in self.surfaces}
        for layer in self.segments + self.arrows:
            if layer.block is not None and layer.block not in blocks:
                raise ValueError(f"{layer.key!r} is tied to the block {layer.block!r}, which is not in the view")
        for item in self.fields:
            target = blocks.get(item.target) or surfaces.get(item.target)
            if target is None:
                raise ValueError(f"the field {item.key!r} is on {item.target!r}, which is not in the view")
            count = len(target.faces) if item.at == "face" else len(target.vertices)
            if len(item.values) != count:
                raise ValueError(f"the field {item.key!r} has {len(item.values)} values for the {count} "
                                 f"{item.at}s of {item.target!r}")
        self._check_handles(surfaces)
        names = dict(self.panel_names)
        for view, text in names.items():
            if view not in VIEWS:
                raise ValueError(f"panel_names must name views of {VIEWS}, not {view!r}")
            names[view] = str(text)
        object.__setattr__(self, "panel_names", names)
        origin = _points("ruler_origin", [self.ruler_origin])
        object.__setattr__(self, "ruler_origin", origin[0])
        try:
            factor, symbol = self.ruler_unit
            factor = float(factor)
        except (TypeError, ValueError):
            raise ValueError(f"ruler_unit must be (factor, symbol), not {self.ruler_unit!r}") from None
        if not (math.isfinite(factor) and factor > 0.0):
            raise ValueError(f"ruler_unit must have a finite, positive factor, not {factor!r}")
        object.__setattr__(self, "ruler_unit", (factor, str(symbol)))
        legend = []
        for item in self.segment_legend:
            try:
                name, colour = item
            except (TypeError, ValueError):
                raise ValueError(f"segment_legend must be (name, colour), not {item!r}") from None
            _text("segment_legend name", name)
            _text("segment_legend colour", colour)
            legend.append((name, colour))
        object.__setattr__(self, "segment_legend", tuple(legend))
        if self.ruler_axes is not None:
            object.__setattr__(self, "ruler_axes", self._checked_axes(self.ruler_axes))

    @staticmethod
    def _checked_axes(value) -> tuple:
        """RF-38, RF-36: three (name, unit vector), square to one another, at 1e-9."""

        try:
            items = [(name, np.array(vector, dtype=float).reshape(-1)) for name, vector in value]
        except (TypeError, ValueError):
            raise ValueError(f"ruler_axes must be three (name, vector), not {value!r}") from None
        if len(items) != 3:
            raise ValueError(f"ruler_axes must be three (name, vector), not {len(items)}")
        out = []
        for name, vector in items:
            if not isinstance(name, str) or not name:
                raise ValueError(f"ruler_axes must name each axis, not {name!r}")
            if vector.shape != (3,) or not np.isfinite(vector).all() or abs(np.linalg.norm(vector) - 1.0) > 1e-9:
                raise ValueError(f"ruler_axes must give unit vectors of three finite numbers, not {vector!r}")
            vector.setflags(write=False)
            out.append((name, vector))
        for i in range(3):
            for j in range(i + 1, 3):
                if abs(float(out[i][1] @ out[j][1])) > 1e-9:
                    raise ValueError("ruler_axes must be square to one another")
        return tuple(out)

    def _check_handles(self, surfaces: dict) -> None:
        """RF-36: each handle moves ends that exist and slides on a surface that exists."""

        layers = {s.key: s for s in self.segments}
        seen = set()
        for handle in self.handles:
            if handle.key in seen:
                raise ValueError(f"the handle key {handle.key!r} is used twice")
            seen.add(handle.key)
            for layer, index, which in handle.ends:
                if layer not in layers:
                    raise ValueError(f"the handle {handle.key!r} moves the layer {layer!r}, which is not in the view")
                if index >= len(layers[layer].starts):
                    raise ValueError(f"the handle {handle.key!r} moves the segment {index} of {layer!r}, which has "
                                     f"{len(layers[layer].starts)}")
            if handle.constraint == "surface" and handle.surface not in surfaces:
                raise ValueError(f"the handle {handle.key!r} slides on {handle.surface!r}, which is not in the view")

    def block(self, key: str) -> Block3D:
        if "_by_key" not in self.__dict__:
            object.__setattr__(self, "_by_key", {b.key: b for b in self.blocks})
        return self.__dict__["_by_key"][key]

    def drawable_blocks(self) -> tuple:
        return tuple(b for b in self.blocks if b.drawable)

    def undrawn(self) -> int:
        """How many blocks cannot be drawn: empty, flat or unbounded (RF-18)."""

        return sum(1 for b in self.blocks if not b.drawable)


@dataclass(frozen=True)
class View3DOptions:
    """The options of the view (RF-22): the layout of one view or four (RF-5), the view of the single
    layout, the opacity of the context (RF-1), the separation of the blocks in [−1, 1] of the diagonal
    of their box (RF-8), the layers shown and the blocks hidden (RF-12); ``frame``, what a framing frames
    (change of 2026-12-16, RF-39): ``"blocks"``, the visible blocks, or ``"all"``, with the surroundings
    shown and the segments drawn. ``flat_fields`` (change of 2026-12-23, RF-43): with values in view the
    faces have no light and the surroundings without values are lines, so that a face has exactly the
    colour of its value in the legend; off, as before.

    Change of 2026-12-25: ``wireframe`` (RF-45), only the outlines of the model, without faces: the edges
    of the blocks, whatever ``show_edges`` says, and those of the surroundings; no values are painted, as
    they need a face. ``edge_width`` (RF-46), how wide the edges are, in px in ``EDGE_WIDTHS``."""

    layout: str = "single"
    view: str = "perspective"
    opacity: float = 0.3
    separation: float = 0.0
    show_context: bool = True
    show_edges: bool = True
    show_labels: bool = True
    show_segments: bool = True
    show_arrows: bool = True
    show_fields: bool = True
    hidden: tuple = field(default=())
    show_rulers: bool = False  # change of 2026-12-11 (RF-33): off, the view is as before
    frame: str = "blocks"  # change of 2026-12-16 (RF-39): the block, as before
    flat_fields: bool = False  # change of 2026-12-23 (RF-43): off, lit and translucent as before
    wireframe: bool = False  # change of 2026-12-25 (RF-45): off, with faces as before
    edge_width: float = 1.5  # change of 2026-12-25 (RF-46): as before

    def __post_init__(self):
        if self.layout not in LAYOUTS:
            raise ValueError(f"layout must be one of {LAYOUTS}, not {self.layout!r}")
        if self.view not in VIEWS:
            raise ValueError(f"view must be one of {VIEWS}, not {self.view!r}")
        if self.frame not in FRAMES:
            raise ValueError(f"frame must be one of {FRAMES}, not {self.frame!r}")
        object.__setattr__(self, "opacity", _finite("opacity", self.opacity, 0.0, 1.0))
        object.__setattr__(self, "separation", _finite("separation", self.separation, -1.0, 1.0))
        for f in fields(self):
            if f.name.startswith("show_"):
                object.__setattr__(self, f.name, bool(getattr(self, f.name)))
        object.__setattr__(self, "flat_fields", bool(self.flat_fields))
        object.__setattr__(self, "wireframe", bool(self.wireframe))
        object.__setattr__(self, "edge_width", _finite("edge_width", self.edge_width, *EDGE_WIDTHS))
        object.__setattr__(self, "hidden", tuple(sorted({str(k) for k in self.hidden})))

    @property
    def fields_shown(self) -> bool:
        """Whether the values are painted, with their legend: shown, and with faces to paint (RF-45)."""

        return self.show_fields and not self.wireframe

    def to_dict(self) -> dict:
        data = asdict(self)
        data["hidden"] = list(self.hidden)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "View3DOptions":
        """The options of a dictionary; a key it lacks takes its value by default, and one it does
        not know is ignored (an older or newer program)."""

        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in dict(data).items() if k in names})
