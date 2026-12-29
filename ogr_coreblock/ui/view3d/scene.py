# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The VTK side of the 3D view (spec 015): the actors of a view's data, painted off screen into an
array of pixels that Qt paints (plan: «VTK pinta fuera de pantalla y Qt pinta la imagen»). No Qt here.

Translucency is VTK's order-independent one, its default: depth peeling, off screen, never returned
from its first ``Render()`` on the development PC (plan). The blocks are one mesh with a colour per
face (:class:`~.mesh.BlockMesh`); the context surfaces, the segments and the arrows are an actor per
layer; a field on the vertices is an actor with a table of the bands of its contour settings.

On macOS each view paints copies of those actors cut to what it sees (change of 2026-12-29, RF-49): OpenGL
loses there what leaves the view. In the other systems the views paint the actors themselves.
"""

from __future__ import annotations

import math
import weakref
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pyvista as pv
from ogr_ui.contours import ContourMode
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from vtkmodules.vtkCommonCore import vtkLookupTable, vtkOutputWindow
from vtkmodules.vtkCommonDataModel import vtkBoundingBox, vtkCellArray, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkTriangleFilter
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkPolyDataMapper,
    vtkRenderer,
    vtkRenderWindow,
    vtkWindowToImageFilter,
)
from vtkmodules.vtkRenderingOpenGL2 import vtkOpenGLRenderWindow

from ..colours import readable_colour
from .camera import Camera
from .clip import FACES_OUTWARDS, Faces, cut_lines, face_edges, lines_outwards, view_planes
from .mesh import BlockMesh, outline, rgb
from .model import View3DData, View3DOptions

# VTK's messages go to the error stream, never to a window of their own that waits for the user
vtkOutputWindow.GetInstance().SetDisplayModeToAlwaysStdErr()

_ALLOWED = True
_AVAILABLE: Optional[bool] = None


def set_rendering_allowed(allowed: bool) -> bool:
    """Allow VTK to paint or not (RF-15): a program that starts without 3D, or a test on a machine
    without OpenGL. Returns the previous value, to put it back."""

    global _ALLOWED
    previous = _ALLOWED
    _ALLOWED = bool(allowed)
    return previous


def rendering_allowed() -> bool:
    return _ALLOWED


#: what the child process runs to see whether VTK paints off screen here (RF-15), set up as the view
#: paints: an opaque red square, read back; then a translucent blue one before it, with VTK's
#: order-independent translucency and with plain blending, to see which one blends here (the first drew
#: nothing with Apple's software renderer, 2026-12-07); it prints «ok», 1 (order-independent) or 0
#: (plain) and the OpenGL renderer
PROBE = r"""
import vtkmodules.vtkRenderingOpenGL2
from vtkmodules.vtkCommonCore import vtkOutputWindow
from vtkmodules.vtkFiltersSources import vtkPlaneSource
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper, vtkRenderWindow, vtkRenderer, vtkWindowToImageFilter
vtkOutputWindow.GetInstance().SetDisplayModeToAlwaysStdErr()
window = vtkRenderWindow()
window.SetOffScreenRendering(1)
if not window.SupportsOpenGL():
    raise SystemExit("VTK has no OpenGL 3.2 off screen here")
# as the view paints (Scene): alpha planes, no multisampling, FXAA
window.SetAlphaBitPlanes(1)
window.SetMultiSamples(0)
renderer = vtkRenderer()
renderer.SetUseFXAA(True)
renderer.SetBackground(1.0, 1.0, 1.0)
window.AddRenderer(renderer)
window.SetSize(16, 16)
grab = vtkWindowToImageFilter()
grab.SetInput(window)
grab.SetInputBufferTypeToRGBA()
grab.ReadFrontBufferOff()


def square(z, colour, opacity):
    source = vtkPlaneSource()
    source.SetOrigin(-2.0, -2.0, z)
    source.SetPoint1(2.0, -2.0, z)
    source.SetPoint2(-2.0, 2.0, z)
    mapper = vtkPolyDataMapper()
    mapper.SetInputConnection(source.GetOutputPort())
    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*colour)
    actor.GetProperty().SetOpacity(opacity)
    actor.GetProperty().LightingOff()
    renderer.AddActor(actor)


def centre():
    window.Render()
    grab.Modified()
    grab.Update()
    return [grab.GetOutput().GetScalarComponentAsDouble(8, 8, 0, c) for c in range(3)]


square(0.0, (1.0, 0.0, 0.0), 1.0)
camera = renderer.GetActiveCamera()
camera.SetPosition(0.0, 0.0, 10.0)
camera.SetFocalPoint(0.0, 0.0, 0.0)
renderer.ResetCameraClippingRange()
red = centre()
if red[0] < 250 or red[2] > 5:
    raise SystemExit("VTK painted nothing off screen here")
square(1.0, (0.0, 0.0, 1.0), 0.5)
renderer.ResetCameraClippingRange()
modes = []
for oit in (1, 0):
    renderer.SetUseOIT(bool(oit))
    r, g, b = centre()
    if r < 200 and b > 60:
        modes.append(oit)
blend = modes[0] if modes else 1
name = ""
for line in window.ReportCapabilities().splitlines():
    if "renderer string" in line:
        name = line.split(":", 1)[1].strip()
window.Finalize()
print("ok", blend, name)
"""
_RENDERER = ""
_REASON = ""
_OIT = True

#: the option with which a frozen program runs itself as the child of :func:`_probe` (change of 2026-12-20
#: (2), RF-15): ``program --opengl-probe REPORT``; the program hands it to :func:`probe_main` before anything else
PROBE_OPTION = "--opengl-probe"
#: how long the child may take (s): VTK starts in it
PROBE_TIMEOUT = 120.0


def probe_main(report_path: str) -> int:
    """The child of a frozen program (RF-15, change of 2026-12-20 (2)): run :data:`PROBE` and write what it
    prints, or why it stopped, to ``report_path``; 0 if VTK painted, 1 if not.

    A program calls it from its ``__main__`` when its arguments are ``[PROBE_OPTION, report_path]``, before
    anything else (its single instance, its window), and ends with what it returns. The text goes to a file
    because a frozen program without a console has no standard output."""

    from contextlib import redirect_stdout

    with open(report_path, "w", encoding="utf-8") as out, redirect_stdout(out):
        try:
            exec(compile(PROBE, "<the OpenGL test of the 3D view>", "exec"), {"__name__": "__probe__"})
        except SystemExit as stop:  # the test says why VTK cannot paint
            print(stop.code if isinstance(stop.code, str) else f"the test stopped ({stop.code})")
            return 1
        except Exception as exc:  # noqa: BLE001 - whatever stops it is the reason, for the parent
            print(repr(exc))
            return 1
    return 0


def _answer(returncode: int, lines: list, errors: str) -> None:
    """Read what the child said: its last line «ok BLEND RENDERER», or else why not."""

    global _AVAILABLE, _RENDERER, _REASON, _OIT
    if returncode == 0 and lines and lines[-1].startswith("ok"):
        words = lines[-1].split(" ", 2)
        _AVAILABLE, _OIT = True, len(words) < 2 or words[1] != "0"
        _RENDERER, _REASON = (words[2].strip() if len(words) > 2 else ""), ""
        return
    last = lines[-1] if lines else (errors.strip().splitlines() or [""])[-1]
    # without a word, its exit code in both forms (0xc0000005: an access violation on Windows), for the logs
    _AVAILABLE, _REASON = False, last or repr((returncode, hex(returncode & 0xFFFFFFFF)))


def _probe(frozen: Optional[bool] = None, command: Optional[list] = None) -> None:
    """Ask a child process whether VTK paints off screen (RF-15). In this process it cannot be asked:
    on a computer without OpenGL 3.2 VTK may say it has it and then end the process when it paints
    (found on the integration machines of Windows, 2026-12-07), and the program would close.

    A frozen program has no interpreter to run :data:`PROBE`: it is asked as itself with
    :data:`PROBE_OPTION` and a report file (change of 2026-12-20 (2)); asking in this process closed OGR
    SupraBlock's executable at once on a Windows without OpenGL 3.2. ``frozen`` and ``command`` (the child,
    without the report) are for the tests."""

    global _AVAILABLE, _REASON
    import os
    import subprocess
    import sys
    import tempfile

    frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    if frozen:
        folder = tempfile.mkdtemp(prefix="ogr-coreblock-opengl-")
        report = os.path.join(folder, "probe.txt")
        try:
            done = subprocess.run([*(command or [sys.executable, PROBE_OPTION]), report], capture_output=True,
                                  text=True, timeout=PROBE_TIMEOUT, env=dict(os.environ),
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            lines = []
            if os.path.isfile(report):
                with open(report, encoding="utf-8") as said:
                    lines = said.read().strip().splitlines()
        except (OSError, subprocess.TimeoutExpired) as exc:
            _AVAILABLE, _REASON = False, repr(exc)
            return
        finally:
            if os.path.isfile(report):
                os.remove(report)
            os.rmdir(folder)
        _answer(done.returncode, lines, done.stderr or "")
        return
    try:
        done = subprocess.run(command or [sys.executable, "-c", PROBE], capture_output=True, text=True,
                              timeout=PROBE_TIMEOUT, env=dict(os.environ))
    except (OSError, subprocess.TimeoutExpired) as exc:
        _AVAILABLE, _REASON = False, repr(exc)
        return
    lines = done.stdout.strip().splitlines()
    if not (done.returncode == 0 and lines and lines[-1].startswith("ok")):
        # as before: the reason is the last line of the errors, else of the output
        lines = (done.stderr.strip() or done.stdout.strip()).splitlines()
    _answer(done.returncode, lines, "")


def rendering_available() -> bool:
    """Whether VTK can paint here (RF-15): allowed, and a child process painted off screen with it.
    Asked once per process, the first time (about a second)."""

    if not _ALLOWED:
        return False
    if _AVAILABLE is None:
        _probe()
    return bool(_AVAILABLE)


def rendering_reason() -> str:
    """Why VTK cannot paint here, as the child process said it, for the logs and the tests (empty if it
    can; not for the user, who reads the message of the view)."""

    if not _ALLOWED:
        return repr("not allowed")
    rendering_available()
    return "" if _AVAILABLE else (_REASON or repr(_AVAILABLE))


def renderer_name() -> str:
    """The OpenGL renderer VTK paints with here (empty if it cannot paint)."""

    return _RENDERER if rendering_available() else ""


def _unit_rgb(colour: str) -> tuple:
    return tuple(float(c) / 255.0 for c in rgb(colour))


def _flat_cells(polygons) -> np.ndarray:
    """VTK's flat cell array: [n, i0, …, in−1, n, …]."""

    if len(polygons) == 0:
        return np.zeros(0, dtype=np.int64)
    if isinstance(polygons, np.ndarray) and polygons.ndim == 2:  # cells of one size: lines, triangles
        return np.column_stack([np.full(len(polygons), polygons.shape[1]), polygons]).astype(np.int64).ravel()
    return np.concatenate([np.concatenate(([len(p)], p)) for p in polygons]).astype(np.int64)


#: (factor, units) of the polygon offset of each context surface, on top of VTK's common one: behind a
#: block face in the same plane (spec 015, change of 2026-12-20, RF-41); the value OGR SupraBlock measured
CONTEXT_OFFSET = (2.0, 2.0)
#: the same for the lines of the context where the views cut (change of 2026-12-29, RF-50): behind the edge of a
#: block in the same place, that would otherwise change its colour in stretches, cut apart from it. The value
#: tried on Windows and macOS (T63)
CONTEXT_LINE_OFFSET = (0.0, 4.0)


#: ``VTK_WIREFRAME`` of VTK, that its Python modules do not have by its name: the faces, painted as lines
VTK_WIREFRAME = 1

#: the width of the edges of the chosen block, px (RF-10), and how much wider than the others they are at least
#: (change of 2026-12-25, RF-46) [SIN FUENTE]
SELECTION_WIDTH = 4.0
SELECTION_EXTRA = 2.5


def _actor(mesh: pv.PolyData) -> tuple:
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(mesh)
    actor = vtkActor()
    actor.SetMapper(mapper)
    return actor, mapper


def _cell_colours(mapper, actor) -> None:
    mapper.SetScalarModeToUseCellFieldData()
    mapper.SelectColorArray("rgb")
    mapper.SetColorModeToDirectScalars()
    mapper.ScalarVisibilityOn()


def lookup_table(settings) -> vtkLookupTable:
    """The colours of a field on the vertices (RF-3): the bands of its contour settings, so that VTK,
    interpolating the values before the colours, paints the same bands as the legend; in the smooth
    mode, 256 samples of its palette."""

    n = 256 if settings.mode == ContourMode.SMOOTH else max(1, settings.intervals)
    table = vtkLookupTable()
    table.SetNumberOfTableValues(n)
    table.SetRange(settings.vmin, settings.vmax)
    for i in range(n):
        value = settings.vmin + settings.span * (i + 0.5) / n
        r, g, b = _unit_rgb(settings.colour_for(value))
        table.SetTableValue(i, r, g, b, 1.0)
    table.Build()
    return table


@dataclass
class Look:
    """The colours of the theme the scene paints with (RF-14)."""

    background: str = "#fafafa"
    ink: str = "#202020"
    selection: str = "#0063b1"


@dataclass
class Viewport:
    """A panel of the picture: its camera and its rectangle (x, y, width, height) in pixels from the
    top left corner of the picture."""

    camera: Camera
    rect: tuple


def paint_window(window: vtkRenderWindow) -> None:
    """Paint ``window`` without attending any event of the system (RF-48).

    On macOS ``vtkCocoaRenderWindow.Render`` paints with its parent class and then, after the first picture
    of each window, runs the event loop of the program once, so that a VTK program without a loop shows its
    window. Here Qt has the loop and calls from inside ``paintEvent``: Qt began to paint the view again with
    the first painting unfinished and the program ended (SIGSEGV). There the parent class paints alone. The
    windows of the other systems attend nothing, and keep their own ``Render``."""

    if window.IsA("vtkCocoaRenderWindow"):
        vtkOpenGLRenderWindow.Render(window)  # called through the class: not the one of Cocoa
    else:
        window.Render()


def cuts_to_view(window: vtkRenderWindow) -> bool:
    """Whether the views painted in ``window`` cut the scene to what they see (RF-49): in the windows of macOS,
    whose OpenGL loses the faces and the lines that leave the view. The tests replace it to try the cut in
    any system."""

    return bool(window.IsA("vtkCocoaRenderWindow"))


def _cells(offsets, corners) -> vtkCellArray:
    cells = vtkCellArray()
    cells.SetData(numpy_to_vtkIdTypeArray(np.asarray(offsets, dtype=np.int64), deep=1),
                  numpy_to_vtkIdTypeArray(np.asarray(corners, dtype=np.int64), deep=1))
    return cells


def _arrays_of(cells: vtkCellArray) -> tuple:
    """(offsets, corners) of some cells."""

    return tuple(vtk_to_numpy(a).astype(np.int64) for a in (cells.GetOffsetsArray(), cells.GetConnectivityArray()))


class _Whole:
    """An actor of the scene made ready to be cut for any view (RF-49): once, when the actor is built."""

    def __init__(self, actor: vtkActor, context: bool) -> None:
        mesh = pv.wrap(actor.GetMapper().GetInput())
        self.context = context
        self._points = np.asarray(mesh.points)
        self._colours = np.asarray(mesh.cell_data["rgb"]) if "rgb" in mesh.cell_data else None
        self._values = np.asarray(mesh.point_data["value"]) if "value" in mesh.point_data else None
        self._lines = self._faces = None
        look = actor.GetProperty()
        self.width = 0.0  # of its lines, px
        if mesh.GetNumberOfLines():
            self._lines = _arrays_of(mesh.GetLines())[1].reshape(-1, 2)  # every line of the scene has two points
        elif look.GetRepresentation() == VTK_WIREFRAME:
            # RF-43: of these faces only the edges are seen. Cut as faces they would show the line of the cut
            self._lines = face_edges(*_arrays_of(mesh.GetPolys()))
            cells = _cells(2 * np.arange(len(self._lines) + 1), self._lines.ravel())
            mesh = self._mesh(self._points, cells, lines=True)
        else:
            self._faces = Faces(self._points, *_arrays_of(mesh.GetPolys()), *_triangles(mesh))
        if self._lines is not None:
            self.width = look.GetLineWidth()
        self.mesh = mesh  # what a view that holds it all paints

    def _mesh(self, points, cells, lines=False, colours=None, values=None) -> vtkPolyData:
        mesh = pv.PolyData()
        mesh.points = np.asarray(points, dtype=self._points.dtype)  # as the actor: VTK rounds them the same
        (mesh.SetLines if lines else mesh.SetPolys)(cells)
        if colours is not None:
            mesh.cell_data["rgb"] = colours
        if values is not None:
            mesh.point_data["value"] = values
        return mesh

    def cut(self, faces: tuple, lines: tuple) -> vtkPolyData:
        """Its part inside the planes ``faces`` or ``lines``, whichever it is made of."""

        colours = self._colours
        if self._lines is not None:
            part = cut_lines(self._points, self._lines, lines)
            if part is None:
                return self.mesh
            ends, source = part
            return self._mesh(ends, _cells(np.arange(0, len(ends) + 1, 2), np.arange(len(ends))), lines=True,
                              colours=None if colours is None else colours[source])
        part = self._faces.cut(faces, self._values)
        if part is None:
            return self.mesh
        return self._mesh(part.points, _cells(part.offsets, part.corners), values=part.values,
                          colours=None if colours is None else colours[part.source])


def _triangles(mesh: vtkPolyData) -> tuple:
    """((T, 3) point indices, (T) the face of each) of the triangles VTK paints the faces with."""

    bare = vtkPolyData()
    bare.SetPoints(mesh.GetPoints())
    bare.SetPolys(mesh.GetPolys())
    number = numpy_to_vtk(np.arange(mesh.GetNumberOfPolys()), deep=1)
    number.SetName("face")
    bare.GetCellData().AddArray(number)
    cut = vtkTriangleFilter()
    cut.SetInputData(bare)
    cut.Update()
    out = cut.GetOutput()
    return (vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1, 3).copy(),
            vtk_to_numpy(out.GetCellData().GetArray("face")).copy())


class Scene:
    """The actors of a view and the window off screen they are painted in."""

    def __init__(self) -> None:
        self._window: Optional[vtkRenderWindow] = None
        self._renderers: list = []
        self._capture: Optional[vtkWindowToImageFilter] = None
        self.data = View3DData()
        self.mesh = BlockMesh.build(())
        self.options = View3DOptions()
        self._offsets = np.zeros((0, 3))
        self._selection: Optional[str] = None
        self._look = Look()
        self._actors: list = []  # (actor, translucent)
        self._blocks_mesh: Optional[pv.PolyData] = None
        self._dirty = True
        # change of 2026-12-11: the segments are actors of their own, built again alone while a handle
        # moves (RF-29), and the chosen one is drawn thicker in the colour of the selection (RF-23)
        self._segment_points: Optional[dict] = None
        self._segment_selection: Optional[tuple] = None
        self._segment_actors: list = []
        self._segments_dirty = True
        self._segment_actors_in: list = []  # the segment actors the renderers hold
        # change of 2026-12-29 (RF-49), only where the views cut: each actor made ready to be cut, and what each
        # renderer paints of it, an actor of its own with the look of the first
        self._cuts = False
        self._context_lines: list = []  # the actors of the lines of the context
        self._wholes: dict = {}
        self._parts: dict = {}
        # change of 2026-12-25 (RF-45): the outline of each surface, kept while the program keeps the surface
        self._outlines: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()
        self.builds = 0  # how many times every actor was built (the tests see a handle does not)

    # ------------------------------------------------------------ state

    def set_state(self, data: View3DData, mesh: BlockMesh, options: View3DOptions, offsets,
                  selection: Optional[str], look: Look, segment_points: Optional[dict] = None,
                  segment_selection: Optional[tuple] = None) -> None:
        """What to paint: the actors are built again when anything but the cameras changes.
        ``segment_points``: (starts, ends) of each layer of segments by its key where they are drawn (moved
        by handles and with their block); by default, the data's moved with their block.
        ``segment_selection``: the chosen segment, (layer, index)."""

        self.data, self.mesh, self.options = data, mesh, options
        self._offsets = np.asarray(offsets, dtype=float).reshape(-1, 3)
        self._selection, self._look = selection, look
        self._segment_points, self._segment_selection = segment_points, segment_selection
        self._dirty = True
        self._segments_dirty = True

    def set_segments(self, segment_points: Optional[dict], segment_selection: Optional[tuple]) -> None:
        """Only the segments changed (a handle moves, a segment is chosen): only their actors are built
        again (RF-29)."""

        self._segment_points, self._segment_selection = segment_points, segment_selection
        self._segments_dirty = True

    def _visible(self) -> np.ndarray:
        hidden = set(self.options.hidden)
        return np.array([key not in hidden for key in self.mesh.keys], dtype=bool)

    def _offset_of(self, key: Optional[str]) -> np.ndarray:
        if key is None or key not in self.mesh.keys:
            return np.zeros(3)
        return self._offsets[self.mesh.index(key)]

    def _build(self) -> None:
        self._actors = []
        self._context_lines = []
        options, data, mesh = self.options, self.data, self.mesh
        visible = self._visible()
        points = mesh.moved(self._offsets) if mesh.count else np.zeros((0, 3))
        fields = data.fields if options.fields_shown else ()
        flat = options.flat_fields and bool(fields)  # RF-43
        vertex_fields = {f.target: f for f in fields if f.at == "vertex"}
        face_fields = {f.target: f for f in fields if f.at == "face"}
        # static in VTK: the same offset for every mapper, so it alone breaks no tie between a block and the
        # context; each context surface adds its own (below, change of 2026-12-20, RF-41)
        vtkPolyDataMapper.SetResolveCoincidentTopologyToPolygonOffset()

        # the blocks (RF-2): one mesh of the visible faces, a colour each (a field on the faces paints
        # them; a field on the vertices is an actor of its own)
        face_rgb = mesh.face_rgb.copy()
        drawn = visible.copy()
        for key in vertex_fields:
            if key in mesh.keys:
                drawn[mesh.index(key)] = False
        keep = drawn[mesh.face_block] if mesh.count else np.zeros(0, dtype=bool)
        for key, item in face_fields.items():
            if key in mesh.keys:
                b = mesh.index(key)
                faces = np.nonzero(mesh.face_block == b)[0]
                for f, value in zip(faces, item.values):
                    face_rgb[f] = rgb(item.settings.colour_for(float(value)))
        if keep.any() and not options.wireframe:  # RF-45: only the edges below
            polys = pv.PolyData(points, faces=mesh.face_cells(keep))
            polys.cell_data["rgb"] = face_rgb[keep]
            actor, mapper = _actor(polys)
            _cell_colours(mapper, actor)
            self._actors.append((actor, False))
        for key, item in vertex_fields.items():
            if key in mesh.keys and visible[mesh.index(key)]:
                b = mesh.index(key)
                a, z = mesh.vertex_ranges[b]
                own = [tuple(i - a for i in mesh.faces[f]) for f in np.nonzero(mesh.face_block == b)[0]]
                self._actors.append((self._field_actor(points[a:z], own, item), False))

        # the edges (RF-2) and the selected block's, thick (RF-10)
        if (options.show_edges or options.wireframe) and len(mesh.edges):
            shown = visible[mesh.edge_block]
            if shown.any():
                lines = pv.PolyData(points, lines=_flat_cells(mesh.edges[shown]))
                actor, _ = _actor(lines)
                actor.GetProperty().SetColor(*_unit_rgb(self._look.ink))
                actor.GetProperty().SetLineWidth(options.edge_width)
                actor.GetProperty().LightingOff()
                self._actors.append((actor, False))
        if self._selection in mesh.keys and visible[mesh.index(self._selection)]:
            b = mesh.index(self._selection)
            lines = pv.PolyData(points, lines=_flat_cells(mesh.edges[mesh.edge_block == b]))
            actor, _ = _actor(lines)
            actor.GetProperty().SetColor(*_unit_rgb(self._look.selection))
            actor.GetProperty().SetLineWidth(max(SELECTION_WIDTH, options.edge_width + SELECTION_EXTRA))
            actor.GetProperty().LightingOff()
            self._actors.append((actor, False))

        # the context (RF-1), translucent
        if options.show_context:
            for surface in data.surfaces:
                item = vertex_fields.get(surface.key)
                opacity = surface.opacity if surface.opacity is not None else options.opacity
                if options.wireframe:
                    if opacity > 0.0:
                        self._add_outline(surface)
                    continue
                if item is not None:
                    actor = self._field_actor(surface.vertices, surface.faces, item)
                else:
                    polys = pv.PolyData(surface.vertices, faces=_flat_cells(surface.faces))
                    actor, mapper = _actor(polys)
                    face_item = face_fields.get(surface.key)
                    if face_item is not None:
                        polys.cell_data["rgb"] = np.array([rgb(face_item.settings.colour_for(float(v)))
                                                           for v in face_item.values], dtype=np.uint8)
                        _cell_colours(mapper, actor)
                    else:
                        mapper.ScalarVisibilityOff()
                        actor.GetProperty().SetColor(*_unit_rgb(surface.colour))
                actor.GetProperty().SetOpacity(opacity)
                # spec 015, change of 2026-12-20 (RF-41): where a face of a block lies in the plane of a
                # surface, the surface goes behind it, or the depth ties and each pixel picks its own winner
                actor.GetMapper().SetRelativeCoincidentTopologyPolygonOffsetParameters(*CONTEXT_OFFSET)
                if flat and surface.key not in vertex_fields and surface.key not in face_fields:
                    # RF-43: a translucent surface over a face changes its colour; its lines do not
                    look = actor.GetProperty()
                    look.SetRepresentationToWireframe()
                    look.SetLineWidth(1.0)
                    look.SetColor(*_unit_rgb(readable_colour(surface.colour, self._look.background)))
                    if opacity > 0.0:
                        look.SetOpacity(1.0)
                        self._actors.append((actor, False))
                        self._context_lines.append(actor)
                elif opacity > 0.0:
                    self._actors.append((actor, opacity < 1.0))
        if flat:
            for actor, _translucent in self._actors:
                actor.GetProperty().LightingOff()

        # arrows (RF-3), with their block when they are tied to one; the segments are apart
        if options.show_arrows:
            for layer in data.arrows:
                if layer.block is not None and not self._shown(layer.block, visible):
                    continue
                shift = self._offset_of(layer.block)
                parts = []
                for origin, vector in zip(layer.origins + shift, layer.vectors):
                    length = float(np.linalg.norm(vector))
                    if length > 0.0:
                        parts.append(pv.Arrow(start=origin, direction=vector, scale=length,
                                              tip_length=0.25, tip_radius=0.08, shaft_radius=0.025))
                if parts:
                    actor, _ = _actor(pv.merge(parts) if len(parts) > 1 else parts[0])
                    actor.GetProperty().SetColor(*_unit_rgb(layer.colour))
                    self._actors.append((actor, False))
        self._dirty = False
        self.builds += 1

    def _add_outline(self, surface) -> None:
        """The outline of a context surface in wireframe (RF-45): opaque lines of its colour, as RF-43's."""

        edges = self._outlines.get(surface)
        if edges is None:
            edges = self._outlines[surface] = outline(surface.vertices, surface.faces)
        if len(edges) == 0:
            return
        actor, mapper = _actor(pv.PolyData(np.asarray(surface.vertices), lines=_flat_cells(edges)))
        mapper.ScalarVisibilityOff()
        look = actor.GetProperty()
        look.SetColor(*_unit_rgb(readable_colour(surface.colour, self._look.background)))
        look.SetLineWidth(self.options.edge_width)
        look.LightingOff()
        self._actors.append((actor, False))
        self._context_lines.append(actor)

    def _build_segments(self) -> None:
        """The segments (RF-3) where they are drawn, with their block when they are tied to one, and the
        chosen one thicker in the colour of the selection (RF-23)."""

        self._segment_actors = []
        if self.options.show_segments:
            visible = self._visible()
            points_of = self._segment_points or {}
            for layer in self.data.segments:
                if layer.block is not None and not self._shown(layer.block, visible):
                    continue
                if layer.key in points_of:
                    starts, ends = (np.asarray(a, dtype=float) for a in points_of[layer.key])
                else:
                    shift = self._offset_of(layer.block)
                    starts, ends = layer.starts + shift, layer.ends + shift
                n = len(starts)
                if n == 0:
                    continue
                both = np.empty((2 * n, 3))
                both[0::2], both[1::2] = starts, ends
                lines = pv.PolyData(both, lines=_flat_cells([(2 * k, 2 * k + 1) for k in range(n)]))
                lines.cell_data["rgb"] = np.array([rgb(c) for c in layer.colours], dtype=np.uint8)
                actor, mapper = _actor(lines)
                _cell_colours(mapper, actor)
                actor.GetProperty().SetLineWidth(layer.width)
                actor.GetProperty().LightingOff()
                self._segment_actors.append(actor)
                chosen = self._segment_selection
                if chosen is not None and chosen[0] == layer.key and 0 <= chosen[1] < n:
                    k = chosen[1]
                    line = pv.PolyData(np.array([starts[k], ends[k]]), lines=_flat_cells([(0, 1)]))
                    actor, _ = _actor(line)
                    actor.GetProperty().SetColor(*_unit_rgb(self._look.selection))
                    actor.GetProperty().SetLineWidth(layer.width + 3.0)
                    actor.GetProperty().LightingOff()
                    self._segment_actors.append(actor)
        self._segments_dirty = False

    def _shown(self, key: str, visible) -> bool:
        return key in self.mesh.keys and bool(visible[self.mesh.index(key)])

    def _field_actor(self, points, faces, item):
        polys = pv.PolyData(np.asarray(points), faces=_flat_cells(faces))
        polys.point_data["value"] = np.asarray(item.values, dtype=float)
        actor, mapper = _actor(polys)
        mapper.SetScalarModeToUsePointFieldData()
        mapper.SelectColorArray("value")
        mapper.SetLookupTable(lookup_table(item.settings))
        mapper.SetScalarRange(item.settings.vmin, item.settings.vmax)
        mapper.UseLookupTableScalarRangeOn()
        mapper.InterpolateScalarsBeforeMappingOn()
        mapper.ScalarVisibilityOn()
        return actor

    # ------------------------------------------------------------ painting

    def _ensure_window(self) -> vtkRenderWindow:
        if self._window is None:
            window = vtkRenderWindow()
            window.SetOffScreenRendering(1)
            window.SetAlphaBitPlanes(1)
            # no multisampling: with it the translucent context was not drawn on macOS; FXAA smooths
            window.SetMultiSamples(0)
            self._window = window
            capture = vtkWindowToImageFilter()
            capture.SetInput(window)
            capture.SetInputBufferTypeToRGBA()
            capture.ReadFrontBufferOff()
            capture.ShouldRerenderOff()
            self._capture = capture
            self._cuts = cuts_to_view(window)
        return self._window

    def _show(self, renderer, actors) -> None:
        """Hand ``actors`` to ``renderer``: themselves or, where the views cut, a copy of each for it."""

        for actor in actors:
            if self._cuts:
                if actor not in self._wholes:
                    self._wholes[actor] = _Whole(actor, actor in self._context_lines)
                part, mapper = vtkActor(), vtkPolyDataMapper()
                mapper.ShallowCopy(actor.GetMapper())
                if self._wholes[actor].context:
                    mapper.SetRelativeCoincidentTopologyLineOffsetParameters(*CONTEXT_LINE_OFFSET)
                part.SetMapper(mapper)
                part.SetProperty(actor.GetProperty())
                self._parts.setdefault(renderer, {})[actor] = part
                actor = part
            renderer.AddActor(actor)

    def _cut(self, renderer, camera: Camera, width: float, height: float) -> None:
        """Leave in ``renderer`` what ``camera`` sees of the scene in its panel (RF-49)."""

        near = renderer.GetActiveCamera().GetClippingRange()[0]
        parts = self._parts.get(renderer, {})
        widest = max((self._wholes[actor].width for actor in parts), default=0.0)
        faces = view_planes(camera, width, height, near, FACES_OUTWARDS)
        lines = view_planes(camera, width, height, near, lines_outwards(widest))
        for actor, part in parts.items():
            mesh = self._wholes[actor].cut(faces, lines)
            part.GetMapper().SetInputData(mesh)
            part.SetVisibility(mesh.GetNumberOfCells() > 0)

    def _bounds(self) -> tuple:
        """The box of the whole scene, that the views do not have where they cut."""

        box = vtkBoundingBox()
        for actor in self._wholes:
            box.AddBounds(actor.GetBounds())
        bounds = [0.0] * 6
        box.GetBounds(bounds)
        return tuple(bounds)

    def render(self, width: int, height: int, viewports, transparent: bool = False) -> np.ndarray:
        """The picture (height, width, 4) RGBA, top row first, with one renderer per viewport."""

        width, height = max(int(width), 1), max(int(height), 1)
        window = self._ensure_window()
        if self._dirty:
            self._build()
            self._wholes, self._parts = {}, {}
            for renderer in self._renderers:
                renderer.RemoveAllViewProps()
                self._show(renderer, [actor for actor, _ in self._actors])
            self._segment_actors_in = []  # gone with the rest: built again below
            self._segments_dirty = True
        if self._segments_dirty:
            self._build_segments()
            for renderer in self._renderers:
                parts = self._parts.get(renderer, {})
                for actor in self._segment_actors_in:
                    renderer.RemoveActor(parts.pop(actor, actor))
                self._show(renderer, self._segment_actors)
            for actor in self._segment_actors_in:
                self._wholes.pop(actor, None)
            self._segment_actors_in = list(self._segment_actors)
        while len(self._renderers) < len(viewports):
            renderer = vtkRenderer()
            renderer.SetUseFXAA(True)
            # VTK's order-independent translucency where it blends here; plain blending where not
            renderer.SetUseOIT(_OIT)
            self._show(renderer, [actor for actor, _ in self._actors] + self._segment_actors_in)
            window.AddRenderer(renderer)
            self._renderers.append(renderer)
        while len(self._renderers) > len(viewports):
            renderer = self._renderers.pop()
            window.RemoveRenderer(renderer)
            self._parts.pop(renderer, None)
        window.SetSize(width, height)
        background = _unit_rgb(self._look.background)
        for renderer, viewport in zip(self._renderers, viewports):
            x, y, w, h = viewport.rect
            renderer.SetViewport(x / width, 1.0 - (y + h) / height, (x + w) / width, 1.0 - y / height)
            renderer.SetBackground(*background)
            renderer.SetBackgroundAlpha(0.0 if transparent else 1.0)
            if self._cuts:
                # the depth of the whole scene: with that of what is left the pictures were others (plan)
                copy_camera(viewport.camera, renderer, self._bounds())
                self._cut(renderer, viewport.camera, w, h)
            else:
                copy_camera(viewport.camera, renderer)
        paint_window(window)
        self._capture.Modified()
        self._capture.Update()
        image = self._capture.GetOutput()
        w, h, _ = image.GetDimensions()
        pixels = vtk_to_numpy(image.GetPointData().GetScalars()).reshape(h, w, -1)
        return np.ascontiguousarray(pixels[::-1])

    def renderer(self, index: int) -> vtkRenderer:
        return self._renderers[index]

    def close(self) -> None:
        """Let the window off screen and its OpenGL context go."""

        for renderer in self._renderers:
            renderer.RemoveAllViewProps()
        self._renderers = []
        self._parts = {}
        if self._window is not None:
            self._window.Finalize()
            self._window = None
            self._capture = None


def copy_camera(camera: Camera, renderer: vtkRenderer, bounds: Optional[tuple] = None) -> None:
    """Our camera into the renderer's ``vtkCamera``; the clipping range from what it holds, or from
    ``bounds``."""

    target = renderer.GetActiveCamera()
    target.SetFocalPoint(*camera.focal)
    target.SetPosition(*camera.position)
    target.SetViewUp(*camera.up)
    target.SetParallelProjection(bool(camera.parallel))
    target.SetParallelScale(camera.scale)
    target.SetViewAngle(camera.angle)
    if bounds is None:
        renderer.ResetCameraClippingRange()
    else:
        renderer.ResetCameraClippingRange(bounds)
    near, far = target.GetClippingRange()
    # a little room beyond the props, so a block dragged right to the edge is not cut
    target.SetClippingRange(max(near * 0.5, 1e-6 * max(far, 1.0)), far * 1.5 + 1.0)
