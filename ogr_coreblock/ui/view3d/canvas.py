# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The canvas of the 3D view: its panels, the picture VTK paints and what Qt paints over it, the mouse
and the keyboard (spec 015).

One function, :meth:`View3DCanvas.paint_into`, paints the screen, the PNG and the clipboard (RF-13).
Each panel has its camera (:mod:`.camera`) and its history; the blocks are one mesh (:mod:`.mesh`)
painted by :class:`.scene.Scene`. Colours are read from the theme of OGR-GUI when painting (RF-14);
texts go through ``tr()`` (RF-16).
"""

from __future__ import annotations

import weakref
from dataclasses import replace
from typing import Optional

import numpy as np
import shiboken6
from ogr_ui.i18n import tr
from ogr_ui.themes import current_theme, theme_color
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
from PySide6.QtWidgets import QToolTip, QWidget

from ..colours import state_colour
from . import overlay
from .camera import (History, checked_camera, fit, kept, matches_view, on_cube, orbit, pan, project, ray, standard,
                     zoom)
from .handles import handle_target, segment_under, snap_candidates
from .mesh import BlockMesh, drag_amount, hit
from .model import FRAMES, View3DData, View3DOptions
from .scene import Look, Scene, Viewport, rendering_available

#: how far the mouse moves before a press is a gesture and not a click, in px (as spec 014)
CLICK_SLOP = 3.0
#: the panels of the four views and where they go (RF-5): third-angle projection
QUAD = ("plan", "perspective", "front", "side")
WHEEL_STEP = 1.1
#: spec 015, change of 2026-12-11 [SIN FUENTE]: how near a handle the cursor takes it (RF-26)
HANDLE_GRIP = 6.0

_LIVE: "weakref.WeakSet" = weakref.WeakSet()


class View3DCanvas(QWidget):
    """The panels of the view, painted by VTK and by Qt, and the mouse (spec 015).

    Signals: ``selection_changed(key)`` on a click, empty in the void (RF-10); ``status_text(text)``,
    the data tip of the block under the cursor, empty off it (RF-11); ``options_changed(options)``
    when the canvas changes them itself (a double click that maximizes a panel); ``view_changed()`` when
    a camera changes.

    Change of 2026-12-11: ``segment_selection_changed(layer, index)`` on a click on a segment of a layer
    that can be chosen, ``("", -1)`` when it is let go (RF-23) — the block and the segment are one
    selection: choosing one lets the other go, and the empty selection of the one let go is emitted
    first; ``handle_moved(key, point)`` while a handle is dragged, ``handle_released(key, point)`` when it
    is let go and ``handle_cancelled(key)`` when the drag is undone (RF-29, RF-30)."""

    selection_changed = Signal(str)
    status_text = Signal(str)
    options_changed = Signal(object)
    #: a camera changed (a gesture ended, a view, a fit, back): the commands that depend on it update
    view_changed = Signal()
    segment_selection_changed = Signal(str, int)
    handle_moved = Signal(str, object)
    handle_released = Signal(str, object)
    handle_cancelled = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._data = View3DData()
        self._options = View3DOptions()
        self.mesh = BlockMesh.build(())
        self._names: tuple = ()
        self._drags = np.zeros(0)
        self._selection: Optional[str] = None
        self._segment: Optional[tuple] = None  # (layer, index) chosen (RF-23)
        self._shifts: dict = {}  # (layer, index, end) -> how far a handle moved it (RF-29)
        self._snapped: Optional[str] = None  # the handle snapped to a vertex now (RF-28)
        self._cameras: dict = {}
        self._histories: dict = {}
        # change of 2026-12-16 (RF-40): the camera each framing left in its panel, with its target, and the size
        # of the canvas each camera is for
        self._framed: dict = {}
        self._sizes: dict = {}
        self._active = "single"
        self._scene = Scene()
        self._scene_stale = True
        self._segments_stale = False
        self._scene_look = None
        self._gesture: Optional[dict] = None
        self._tip = ""
        self._failed = False
        self.theme_repaints = 0
        self.paints = 0
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setMinimumSize(160, 120)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        _LIVE.add(self)
        scene = self._scene
        self.destroyed.connect(lambda *_: scene.close())  # the OpenGL context goes with the widget

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        return QSize(640, 480)

    # ------------------------------------------------------------ data and options

    def data(self) -> View3DData:
        return self._data

    def set_data(self, data: View3DData, keep_cameras: bool = False) -> None:
        """Draw ``data``; the panels are framed again, each looking where it looked (RF-6), unless
        ``keep_cameras``: then no camera changes (RF-37, for what is edited in the view, as a bolt moved
        by its handles). With another ``front_trend``, each panel is put in its view for the new trend,
        its old camera kept in its history (RF-6, change of 2026-12-15 (2)). A handle being dragged is
        let go as with Escape (RF-30)."""

        self._cancel_handle()
        self._sync_size()
        old_trend = self._data.front_trend
        old = dict(zip(self.mesh.keys, self._drags))
        self._data = data
        self.mesh = BlockMesh.build(data.blocks)
        self._names = tuple(data.block(key).name for key in self.mesh.keys)
        self._drags = np.array([old.get(key, 0.0) for key in self.mesh.keys], dtype=float)
        self._shifts = {}
        self._snapped = None
        if self._selection is not None and self._selection not in self.mesh.keys:
            self._selection = None
        if self._segment is not None and not self._can_choose(*self._segment):
            self._segment = None  # as a block that is gone: let go without a word (RF-23)
        if not self._cameras:
            self._reset_cameras()
        elif keep_cameras:
            pass
        elif data.front_trend != old_trend:
            # the old cameras look at a front that is no longer there: the standard views of the new one,
            # each old camera in its history, as a change of view (RF-5)
            for key, camera in self._cameras.items():
                self.history(key).push(camera)
            self._reset_cameras()
            self.view_changed.emit()
        else:
            points = self.frame_points()
            for key, camera in list(self._cameras.items()):
                w, h = self._panel_size(key)
                self._set_framed(key, fit(camera, points, w, h))
        self._stale()

    def options(self) -> View3DOptions:
        return self._options

    def set_options(self, options: View3DOptions) -> None:
        """Draw with ``options`` (the widget emits); a new view of the single layout sets its camera."""

        previous = self._options
        if options.layout != previous.layout:
            self._cancel_handle()
        self._options = options
        if options.view != previous.view and options.layout == "single" and self._cameras:
            self._set_view_camera("single", options.view)
        self._stale()

    def _change_options(self, options: View3DOptions) -> None:
        if options != self._options:
            self.set_options(options)
            self.options_changed.emit(options)

    def selection(self) -> Optional[str]:
        return self._selection

    def set_selection(self, key: Optional[str]) -> None:
        """Highlight ``key`` (or nothing) without emitting (RF-10: the program chooses it too); a block
        chosen lets the chosen segment go (RF-23)."""

        self._selection = key if key in self.mesh.keys else None
        if self._selection is not None:
            self._segment = None
        self._stale()

    def segment_selection(self) -> Optional[tuple]:
        """The segment chosen, (layer, index), or None (RF-23)."""

        return self._segment

    def set_segment_selection(self, layer: Optional[str], index: int = -1) -> None:
        """Highlight a segment of a layer that can be chosen (or nothing) without emitting; it lets the
        chosen block go (RF-23)."""

        self._segment = (layer, int(index)) if layer and self._can_choose(layer, int(index)) else None
        if self._segment is not None:
            self._selection = None
        self._stale()

    def _can_choose(self, layer: str, index: int) -> bool:
        found = self._layer(layer)
        return found is not None and found.pickable and 0 <= index < len(found.starts)

    def _layer(self, key: str):
        return next((s for s in self._data.segments if s.key == key), None)

    def _choose_block(self, key: str) -> None:
        """A click on a block or in the void (RF-10), letting the chosen segment go first (RF-23)."""

        if self._segment is not None:
            self._segment = None
            self.segment_selection_changed.emit("", -1)
            if not key:
                self._stale()
                return  # in the void, only the empty selection of what was chosen
        self._selection = key or None
        self._stale()
        self.selection_changed.emit(key)

    def _choose_segment(self, layer: str, index: int) -> None:
        if self._selection is not None:
            self._selection = None
            self.selection_changed.emit("")
        self._segment = (layer, index)
        self._stale()
        self.segment_selection_changed.emit(layer, index)

    # ------------------------------------------------------------ segments and handles (change of 2026-12-11)

    def segment_points(self, layer) -> tuple:
        """(starts, ends) of a layer of segments where they are drawn: moved by the handles dragged
        since the last data (RF-29) and with the block they are tied to (RF-3)."""

        starts, ends = np.array(layer.starts, dtype=float), np.array(layer.ends, dtype=float)
        for (key, index, which), shift in self._shifts.items():
            if key == layer.key:
                (starts if which == "start" else ends)[index] += shift
        shift = self._offset_of(layer.block)
        return starts + shift, ends + shift

    def _offset_of(self, block: Optional[str]) -> np.ndarray:
        if block is None or block not in self.mesh.keys:
            return np.zeros(3)
        return self.offsets()[self.mesh.index(block)]

    def _layer_drawn(self, layer) -> bool:
        if not self._options.show_segments:
            return False
        if layer.block is None:
            return True
        return layer.block in self.mesh.keys and bool(self.visible()[self.mesh.index(layer.block)])

    def handle_point(self, handle) -> np.ndarray:
        """Where ``handle`` is: at the first of its ends, as drawn (RF-26)."""

        layer, index, which = handle.ends[0]
        starts, ends = self.segment_points(self._layer(layer))
        return (starts if which == "start" else ends)[index]

    def handle_blocked(self, handle) -> bool:
        """Whether a segment ``handle`` moves is tied to a block out of its place (RF-31)."""

        for layer, _index, _which in handle.ends:
            block = self._layer(layer).block
            if block is not None and float(np.linalg.norm(self._offset_of(block))) > 0.0:
                return True
        return False

    def handle_shown(self, handle) -> bool:
        """Whether ``handle`` is drawn: the segments it moves are drawn and none is out of place."""

        return all(self._layer_drawn(self._layer(layer)) for layer, _i, _w in handle.ends) \
            and not self.handle_blocked(handle)

    def handle_snapped(self) -> Optional[str]:
        """The key of the handle snapped to a vertex now, if any (RF-28: drawn larger and filled)."""

        return self._snapped

    def _blocker(self):
        if self.mesh.count == 0 or self._options.wireframe:
            return None  # RF-45: without faces, what is behind a block is seen and can be chosen
        return self.mesh.moved(self.offsets()), self.mesh.triangles, self.mesh.triangle_block, self.visible()

    def segment_at(self, pos: QPointF, purpose: str = "pick") -> Optional[tuple]:
        """The segment under ``pos``, (layer, index), or None (RF-24): for a click (``"pick"``), of the
        layers that can be chosen; for the data tip (``"tip"``), of those with texts."""

        found = self._panel_at(pos)
        if found is None:
            return None
        key, _view, rect = found
        camera, x, y = self._cameras[key], pos.x() - rect.left(), pos.y() - rect.top()
        blocker, best = self._blocker(), None
        for layer in self._data.segments:
            wanted = layer.pickable if purpose == "pick" else layer.tips is not None
            if not wanted or not self._layer_drawn(layer):
                continue
            starts, ends = self.segment_points(layer)
            near = segment_under(camera, rect.width(), rect.height(), x, y, starts, ends, blocker=blocker)
            if near is not None and (best is None or near[1] < best[0]):
                best = (near[1], layer.key, near[0])
        return None if best is None else (best[1], best[2])

    def handle_at(self, pos: QPointF, blocked: bool = False):
        """The key of the handle drawn within ``HANDLE_GRIP`` pixels of ``pos`` (the nearest), or None;
        with ``blocked``, of the handles not drawn because their block is out of place (RF-31)."""

        found = self._panel_at(pos)
        if found is None or not self._data.handles:
            return None
        key, _view, rect = found
        best = None
        for handle in self._data.handles:
            if blocked != self.handle_blocked(handle):
                continue
            if not blocked and not self.handle_shown(handle):
                continue
            (x, y), = project(self._cameras[key], self.handle_point(handle)[None], rect.width(), rect.height())[0]
            d = float(np.hypot(x + rect.left() - pos.x(), y + rect.top() - pos.y()))
            if d < HANDLE_GRIP and (best is None or d < best[0]):
                best = (d, handle.key)
        return None if best is None else best[1]

    def _handle(self, key: str):
        return next(h for h in self._data.handles if h.key == key)

    def _cancel_handle(self) -> None:
        """Undo the drag of a handle in progress (RF-30): its ends back where they were."""

        g = self._gesture
        if g is None or g.get("mode") != "handle":
            return
        self._gesture = None
        self._shifts = g["shifts"]
        self._snapped = None
        self._segments_changed()
        self.update()
        self.handle_cancelled.emit(g["handle"])

    def drags(self) -> np.ndarray:
        return self._drags.copy()

    def reset_drags(self) -> None:
        self._drags = np.zeros(self.mesh.count)
        self._stale()

    def offsets(self) -> np.ndarray:
        return self.mesh.offsets(self._options.separation, self._drags)

    def visible(self) -> np.ndarray:
        hidden = set(self._options.hidden)
        return np.array([key not in hidden for key in self.mesh.keys], dtype=bool)

    def _stale(self) -> None:
        """The scene changed: it is built again and painted at the next turn of the event loop (Qt joins
        the requests of one turn into one paint, and a hidden canvas paints whole when shown)."""

        self._scene_stale = True
        self.update()

    def _segments_changed(self) -> None:
        self._segments_stale = True

    def _segment_points_map(self) -> dict:
        return {layer.key: self.segment_points(layer) for layer in self._data.segments}

    # ------------------------------------------------------------ panels and cameras

    def panels(self, width: Optional[float] = None, height: Optional[float] = None) -> list:
        """(key, view, rect) of each panel: one, or the four views (RF-5)."""

        w = float(self.width() if width is None else width)
        h = float(self.height() if height is None else height)
        if self._options.layout == "single":
            return [("single", self._cameras.get("single").view if "single" in self._cameras else
                     self._options.view, QRectF(0, 0, w, h))]
        hw, hh = w / 2.0, h / 2.0
        rects = (QRectF(0, 0, hw, hh), QRectF(hw, 0, w - hw, hh), QRectF(0, hh, hw, h - hh),
                 QRectF(hw, hh, w - hw, h - hh))
        return [(view, view, rect) for view, rect in zip(QUAD, rects)]

    def _panel_size(self, key: str, size: Optional[tuple] = None) -> tuple:
        """The size of the panel ``key`` in a canvas of ``size`` (now, if None), shown or not."""

        w, h = (self.width(), self.height()) if size is None else size
        for k, _view, rect in self.panels(w, h):
            if k == key:
                return max(rect.width(), 1.0), max(rect.height(), 1.0)
        w, h = max(w, 1), max(h, 1)
        return (float(w), float(h)) if key == "single" else (w / 2.0, h / 2.0)

    def camera(self, key: str = "single"):
        """The camera of a panel as it is: brought to a new size of the canvas at its resize, or before the
        next framing, gesture or paint if the size changed while hidden (RF-40)."""

        return self._cameras.get(key)

    def _canvas_size(self) -> tuple:
        return max(self.width(), 1), max(self.height(), 1)

    def _put(self, key: str, camera) -> None:
        """Make ``camera``, made for the canvas as it is now, the camera of ``key`` (RF-40)."""

        self._cameras[key] = camera
        self._sizes[key] = self._canvas_size()

    def _set_framed(self, key: str, camera, target: Optional[str] = None) -> None:
        """Make ``camera``, just framed, the camera of ``key``, and remember it as the framing left it (RF-40)."""

        self._put(key, camera)
        self._framed[key] = (camera.copy(), target or self._options.frame)

    def _sync_size(self) -> None:
        """Bring each camera made for another size of the canvas to the size it has now (change of
        2026-12-16, RF-40): one as a framing left it is framed again, with the same target; another (turned,
        panned, zoomed, set by the program, back with «Previous view») keeps its focal point and what fits
        in the short side of its panel (:func:`.camera.kept`). The history and ``view_changed`` are left
        alone: it is the same view at another size. Called on a resize and before anything that frames or
        paints, because Qt says nothing of a size changed while the canvas is hidden. Each camera knows the
        size it is for, so one the program set for the new size (a program that still adapts the cameras
        itself, in a filter of the resize) is not brought to it twice."""

        size = self._canvas_size()
        points = {}
        for key, camera in list(self._cameras.items()):
            old = self._sizes.get(key, size)
            if old == size:
                continue
            w0, h0 = self._panel_size(key, old)
            w1, h1 = self._panel_size(key, size)
            framed = self._framed.get(key)
            if framed is not None and camera.same(framed[0]):
                target = framed[1]
                if target not in points:
                    points[target] = self.frame_points(target)
                self._set_framed(key, fit(camera, points[target], w1, h1), target)
            else:
                self._put(key, kept(camera, w0, h0, w1, h1))

    def set_camera(self, key: str, camera, remember: bool = True) -> None:
        """Make ``camera`` (a copy, checked: RF-36) the camera of the panel ``key`` (``"single"`` or one of
        the four), keeping the one before for «Previous view» if ``remember`` (RF-35). It counts as the view
        it says only if it looks like it (an orthogonal view or a face of the cube, RF-33) or, a perspective,
        if it is one; if not, as turned."""

        if key not in ("single",) + QUAD:
            raise ValueError(f"there is no panel {key!r}: one of {('single',) + QUAD}")
        camera = checked_camera(camera)
        if camera.view == "perspective":
            camera.view = "free" if camera.parallel else "perspective"
        elif not matches_view(camera, self._data.front_trend):
            camera.view = "free"
        if remember and key in self._cameras:
            self.history(key).push(self._cameras[key])
        self._put(key, camera)
        self.update()
        self.view_changed.emit()

    def history(self, key: str = "single") -> History:
        return self._histories.setdefault(key, History())

    def frame_points(self, target: Optional[str] = None) -> np.ndarray:
        """What a panel frames (RF-6, change of 2026-12-16, RF-39), for ``target`` (that of the options if
        None): ``"blocks"``, the visible blocks where they are; ``"all"``, those and the surroundings if
        they are shown and the segments drawn; with none of that, the surroundings."""

        target = self._options.frame if target is None else target
        if target not in FRAMES:
            raise ValueError(f"the view frames one of {FRAMES}, not {target!r}")
        parts = []
        visible = self.visible()
        if self.mesh.count and visible.any():
            points = self.mesh.moved(self.offsets())
            parts.append(points[visible[self.mesh.point_block]])
        if target == "all":
            if self._options.show_context:
                parts.extend(s.vertices for s in self._data.surfaces)
            for layer in self._data.segments:
                if len(layer.starts) and self._layer_drawn(layer):
                    parts.extend(self.segment_points(layer))
        if parts:
            return np.vstack(parts)
        surfaces = [s.vertices for s in self._data.surfaces]
        return np.vstack(surfaces) if surfaces else np.array([[-1.0, -1.0, -1.0], [1.0, 1.0, 1.0]])

    def _reset_cameras(self) -> None:
        trend = self._data.front_trend
        points = self.frame_points()
        self._cameras, self._framed, self._sizes = {}, {}, {}
        w, h = self._panel_size("single")
        self._set_framed("single", standard(self._options.view, trend, points, w, h))
        for view in QUAD:
            pw, ph = self._panel_size(view)
            self._set_framed(view, standard(view, trend, points, pw, ph))

    def _set_view_camera(self, key: str, view: str) -> None:
        self._sync_size()
        if key in self._cameras:
            self.history(key).push(self._cameras[key])
        w, h = self._panel_size(key)
        self._set_framed(key, standard(view, self._data.front_trend, self.frame_points(), w, h))
        self.update()
        self.view_changed.emit()

    def active_panel(self) -> str:
        keys = [k for k, _v, _r in self.panels()]
        return self._active if self._active in keys else keys[0]

    def show_view(self, view: str) -> None:
        """Go to a view (RF-5): in the four views, that view alone (maximized)."""

        self._sync_size()
        if self._options.layout == "single" and self._options.view == view:
            self._set_view_camera("single", view)
            return
        if self._options.layout == "quad":
            self._put("single", self._cameras[view].copy())
            self._active = "single"
        self._change_options(replace(self._options, layout="single", view=view))

    def maximize(self, key: str) -> None:
        """A panel of the four alone (I-011 RF-7), with its camera as it is."""

        if self._options.layout != "quad" or key not in QUAD:
            return
        self._cancel_handle()
        self._sync_size()
        self._put("single", self._cameras[key].copy())
        self._active = "single"
        self._options = replace(self._options, layout="single", view=key)
        self._stale()
        self.options_changed.emit(self._options)

    def zoom_fit(self, target: Optional[str] = None) -> None:
        """Frame what matters in every panel, each looking where it looks (RF-6). With ``target``
        (``"blocks"`` or ``"all"``, change of 2026-12-16, RF-39, RF-19) it becomes the target of the
        options first, which are emitted if it changes; without it, the target of the options."""

        if target is not None and target not in FRAMES:
            raise ValueError(f"the view frames one of {FRAMES}, not {target!r}")
        self._sync_size()
        if target is not None:
            self._change_options(replace(self._options, frame=target))
        points = self.frame_points()
        for key, _view, rect in self.panels():
            camera = self._cameras[key]
            self.history(key).push(camera)
            self._set_framed(key, fit(camera, points, rect.width(), rect.height()))
        self.update()
        self.view_changed.emit()

    def previous_view(self) -> bool:
        """Back to the camera before the last change of the active panel (RF-7)."""

        self._sync_size()
        key = self.active_panel()
        camera = self.history(key).pop()
        if camera is None:
            return False
        self._put(key, camera)
        self.update()
        self.view_changed.emit()
        return True

    def look_at_cube_face(self, key: str, face: str) -> None:
        self._sync_size()
        w, h = self._panel_size(key)
        self.history(key).push(self._cameras[key])
        self._set_framed(key, on_cube(self._cameras[key], face, self.frame_points(), w, h))
        self.update()
        self.view_changed.emit()

    # ------------------------------------------------------------ what is under the cursor

    def _panel_at(self, pos: QPointF):
        for key, view, rect in self.panels():
            if rect.contains(pos):
                return key, view, rect
        return None

    def block_at(self, pos: QPointF):
        """(index, point) of the visible block under ``pos``, or None (RF-10, RF-11)."""

        found = self._panel_at(pos)
        if found is None or self.mesh.count == 0:
            return None
        key, _view, rect = found
        origin, direction = ray(self._cameras[key], pos.x() - rect.left(), pos.y() - rect.top(), rect.width(),
                                rect.height())
        points = self.mesh.moved(self.offsets())
        picked = hit(origin, direction, points, self.mesh.triangles, self.mesh.triangle_block, self.visible())
        if picked is None:
            return None
        b, t = picked
        return b, origin + t * direction

    def key_at(self, pos: QPointF) -> Optional[str]:
        found = self.block_at(pos)
        return None if found is None else self.mesh.keys[found[0]]

    # ------------------------------------------------------------ mouse and keyboard

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self._sync_size()
        pos = event.position()
        found = self._panel_at(pos)
        if found is None or event.button() not in (Qt.LeftButton, Qt.MiddleButton):
            super().mousePressEvent(event)
            return
        key, _view, rect = found
        self._active = key
        gesture = {"key": key, "rect": rect, "start": QPointF(pos), "camera": self._cameras[key].copy(),
                   "moved": False, "face": None, "block": None}
        shift = bool(event.modifiers() & Qt.ShiftModifier)
        if event.button() == Qt.MiddleButton or shift:
            gesture["mode"] = "pan"
        else:
            gesture["face"] = overlay.cube_face_at(rect, self._cameras[key], pos)
            # the order of RF-24: the cube, a handle, a segment that can be chosen, a block, turning
            handle = None if gesture["face"] else self.handle_at(pos)
            segment = None if gesture["face"] or handle else self.segment_at(pos)
            picked = None if gesture["face"] or handle or segment else self.block_at(pos)
            gesture["mode"] = "orbit"
            gesture["segment"] = segment
            if handle is not None:
                self._start_handle(gesture, self._handle(handle))
            elif picked is not None:
                b, point = picked
                gesture["block"] = b
                block = self._data.block(self.mesh.keys[b])
                if block.draggable and block.direction is not None:
                    gesture.update(mode="drag", anchor=point, drag=float(self._drags[b]))
        self._gesture = gesture
        event.accept()

    def _start_handle(self, gesture: dict, handle) -> None:
        """The drag of a handle starts (RF-26): where it is, the shifts to undo, its snapping targets."""

        point = self.handle_point(handle).copy()
        moved = {(layer, index) for layer, index, _w in handle.ends}
        points_of = {layer.key: self.segment_points(layer) for layer in self._data.segments
                     if any((layer.key, k) not in moved for k in range(len(layer.starts)))}
        candidates = snap_candidates(self._data, self.mesh, self._options, self.offsets(), self.visible(), handle,
                                     points_of) if handle.snap else np.zeros((0, 3))
        gesture.update(mode="handle", handle=handle.key, origin=point, previous=point, last=point,
                       shifts=dict(self._shifts), candidates=candidates)

    def _move_handle(self, g: dict, pos: QPointF) -> None:
        handle, rect = self._handle(g["handle"]), g["rect"]
        found = handle_target(self._cameras[g["key"]], rect.width(), rect.height(), pos.x() - rect.left(),
                              pos.y() - rect.top(), handle, self._data, g["candidates"], g["origin"], g["previous"])
        if found is None:
            return  # nothing under the cursor to move along: it stays (RF-27)
        point, snapped = found
        shift = point - g["origin"]
        self._shifts = dict(g["shifts"])
        for end in handle.ends:
            self._shifts[end] = g["shifts"].get(end, np.zeros(3)) + shift
        g["previous"] = g["last"] = point
        self._snapped = handle.key if snapped else None
        self._segments_changed()
        self.update()
        self.handle_moved.emit(handle.key, point.copy())

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (Qt API)
        pos = event.position()
        g = self._gesture
        if g is None:
            self._hover(pos, event.globalPosition().toPoint())
            return
        dx, dy = pos.x() - g["start"].x(), pos.y() - g["start"].y()
        if not g["moved"]:
            if np.hypot(dx, dy) <= CLICK_SLOP:
                return
            g["moved"] = True
            if g["mode"] not in ("drag", "handle"):
                self.history(g["key"]).push(g["camera"])
        rect, key = g["rect"], g["key"]
        if g["mode"] == "handle":
            self._move_handle(g, pos)
        elif g["mode"] == "orbit":
            self._cameras[key] = orbit(g["camera"], dx, dy)
            self.update()
        elif g["mode"] == "pan":
            self._cameras[key] = pan(g["camera"], dx, dy, rect.width(), rect.height())
            self.update()
        elif g["mode"] == "drag":
            b = g["block"]
            amount = drag_amount(g["camera"], rect.width(), rect.height(), g["anchor"], self.mesh.directions[b], dx, dy)
            self._drags[b] = max(0.0, g["drag"] + amount)  # only outwards (RF-9)
            self._stale()
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt API)
        g = self._gesture
        self._gesture = None
        if g is None:
            super().mouseReleaseEvent(event)
            return
        if g["mode"] == "handle":
            self._snapped = None
            self._segments_changed()
            self.update()
            if g["moved"]:
                self.handle_released.emit(g["handle"], np.array(g["last"], dtype=float))
        elif not g["moved"] and event.button() == Qt.LeftButton:
            if g["face"] is not None:
                self.look_at_cube_face(g["key"], g["face"])
            elif g.get("segment") is not None:
                self._choose_segment(*g["segment"])
            else:
                self._choose_block("" if g["block"] is None else self.mesh.keys[g["block"]])
        elif g["moved"]:
            self.view_changed.emit()
        event.accept()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt API)
        found = self._panel_at(event.position())
        if found is not None and self._options.layout == "quad":
            self.maximize(found[0])
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802 (Qt API)
        found = self._panel_at(event.position())
        steps = event.angleDelta().y() / 120.0
        if found is None or steps == 0:
            event.ignore()
            return
        self._sync_size()
        key = found[0]
        self._active = key
        self._cameras[key] = zoom(self._cameras[key], WHEEL_STEP ** steps)
        self.update()
        self.view_changed.emit()
        event.accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        g = self._gesture
        if event.key() == Qt.Key_Escape and g is not None and g["mode"] == "handle":
            self._cancel_handle()  # RF-30, as RF-20
            event.accept()
            return
        if event.key() == Qt.Key_Escape and g is not None:
            # RF-20: the gesture is undone and the dialog round the view stays open
            self._cameras[g["key"]] = g["camera"]
            if g["mode"] == "drag":
                self._drags[g["block"]] = g["drag"]
            if g["moved"] and g["mode"] != "drag":
                self.history(g["key"]).pop()
            self._gesture = None
            self._stale()
            self.view_changed.emit()
            event.accept()
            return
        event.ignore()  # nothing to cancel: the dialog around takes it (B8)

    def leaveEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self._tip:
            self._tip = ""
            self.status_text.emit("")
        super().leaveEvent(event)

    def _hover(self, pos: QPointF, global_pos) -> None:
        if self.handle_at(pos) is not None:
            self.setCursor(Qt.SizeAllCursor)  # the cursor of moving in four directions (RF-26)
        else:
            self.unsetCursor()
        tip = ""
        if self.handle_at(pos, blocked=True) is not None:
            tip = tr("Put the blocks back in place to move the ends")  # RF-31
        else:
            segment = self.segment_at(pos, "tip")
            if segment is not None:
                tip = self._layer(segment[0]).tips[segment[1]]  # RF-25
            else:
                key = self.key_at(pos)
                tip = self._data.block(key).tip if key is not None else ""
        if tip != self._tip:
            self._tip = tip
            self.status_text.emit(tip)
            if tip:
                QToolTip.showText(global_pos, tip, self)
            else:
                QToolTip.hideText()

    def hover_text(self) -> str:
        """The data tip shown now (RF-11)."""

        return self._tip

    # ------------------------------------------------------------ painting

    def colours(self) -> dict:
        theme = current_theme()
        return {"background": theme_color("canvas_bg", theme), "ink": theme_color("ink", theme),
                "muted": theme_color("muted", theme), "cube": theme_color("canvas_bg_gray", theme),
                "selection": state_colour("selection", theme), "dark": theme == "dark"}

    def rendering_failed(self) -> bool:
        """Whether the 3D picture cannot be painted here (RF-15)."""

        return self._failed or not rendering_available()

    def paint_into(self, painter: QPainter, width: float, height: float, scale: float = 1.0,
                   transparent: bool = False) -> None:
        """Paint the panels into ``painter`` at ``width`` × ``height`` logical pixels, VTK's picture at
        ``scale`` physical pixels each (RF-13)."""

        colours = self.colours()
        panels = self.panels(width, height)
        if not transparent:
            painter.fillRect(QRectF(0, 0, width, height), QColor(colours["background"]))
        cameras = {key: self._camera_for(key, rect) for key, _view, rect in panels}
        if not self.rendering_failed():
            try:
                look = Look(colours["background"], colours["ink"], colours["selection"])
                if self._scene_stale or look != self._scene_look:
                    # the actors are built again only when something but a camera changed
                    self._scene.set_state(self._data, self.mesh, self._options, self.offsets(), self._selection,
                                          look, self._segment_points_map(), self._segment)
                    self._scene_stale, self._scene_look, self._segments_stale = False, look, False
                elif self._segments_stale:
                    # a handle moves: only the segments are built again (RF-29)
                    self._scene.set_segments(self._segment_points_map(), self._segment)
                    self._segments_stale = False
                viewports = [Viewport(cameras[key], (rect.left() * scale, rect.top() * scale, rect.width() * scale,
                                                     rect.height() * scale)) for key, _view, rect in panels]
                pixels = self._scene.render(round(width * scale), round(height * scale), viewports, transparent)
                image = QImage(pixels.data, pixels.shape[1], pixels.shape[0], pixels.shape[1] * 4,
                               QImage.Format_RGBA8888).copy()
                image.setDevicePixelRatio(scale)
                painter.drawImage(QPointF(0, 0), image)
            except Exception:  # noqa: BLE001  (RF-15: a driver that fails says so in the view)
                self._failed = True
        names = self._names
        offsets, visible = self.offsets(), self.visible()
        for key, view, rect in panels:
            camera = cameras[key]
            painter.save()
            painter.setClipRect(rect)
            if self._options.show_labels and self.mesh.count:
                self._labels(painter, rect, camera, names, offsets, visible, colours)
            inner = rect
            if self.has_rulers(camera):
                factor, symbol = self._data.ruler_unit
                inner = overlay.draw_rulers(painter, rect, camera, self._data.ruler_origin, factor,
                                            symbol or tr("m"), colours, self._data.ruler_axes)
            overlay.draw_axes(painter, inner, camera, colours)
            overlay.draw_north(painter, inner, camera, colours)
            overlay.draw_cube(painter, rect, camera, colours)
            overlay.draw_legend(painter, inner, self._legend_in(rect), colours)
            overlay.draw_handles(painter, self._handle_marks(camera, rect), colours)
            overlay.draw_panel_name(painter, inner, self.panel_title(view if key != "single" else camera.view),
                                    colours)
            if len(panels) > 1:
                painter.setPen(QColor(colours["muted"]))
                painter.drawRect(rect.adjusted(0, 0, -1, -1))
            painter.restore()
        whole = QRectF(0, 0, width, height)
        overlay.draw_title(painter, whole, self._data.title, colours)
        if self.message():
            overlay.draw_message(painter, whole, self.message(), colours)
        if self.footnote():
            overlay.draw_message(painter, whole, self.footnote(), colours, Qt.AlignBottom | Qt.AlignHCenter)

    def has_rulers(self, camera) -> bool:
        """Whether a panel with ``camera`` has rulers (RF-33): with the option on, in parallel projection
        looking like its orthogonal view or a face of the view cube."""

        return self._options.show_rulers and matches_view(camera, self._data.front_trend)

    def panel_title(self, view: str) -> str:
        """The name of a panel: the program's for its view, if it gave one (RF-34), or the view's own."""

        return self._data.panel_names.get(view) or overlay.panel_name(view)

    def _handle_marks(self, camera, rect: QRectF) -> list:
        """(point in the canvas, colour, snapped) of the handles drawn in a panel (RF-26, RF-28, RF-31)."""

        shown = [h for h in self._data.handles if self.handle_shown(h)]
        if not shown:
            return []
        points = np.array([self.handle_point(h) for h in shown])
        xy, depth = project(camera, points, rect.width(), rect.height())
        marks = []
        for handle, (x, y), z in zip(shown, xy, depth):
            if camera.parallel or z > 0.0:
                marks.append((QPointF(x + rect.left(), y + rect.top()), handle.colour, self._snapped == handle.key))
        return marks

    def message(self) -> str:
        """The text in the middle of the view: no 3D here (RF-15), or nothing to show (RF-18)."""

        if self.rendering_failed():
            return tr("The 3D view cannot start: this computer gives no OpenGL 3.2 graphics to draw it. Update "
                      "the graphics driver, or use a computer with 3D graphics; everything else keeps working.")
        if not (self.mesh.count and self.visible().any()):
            return tr("No blocks to show")
        return ""

    def footnote(self) -> str:
        """The text at the foot of the view: how many blocks cannot be drawn (RF-18)."""

        undrawn = self._data.undrawn()
        return tr("Blocks not drawn (empty or unbounded): %d") % undrawn if undrawn else ""

    def _labels(self, painter, rect, camera, names, offsets, visible, colours) -> None:
        painter.translate(rect.topLeft())
        local = QRectF(0, 0, rect.width(), rect.height())
        overlay.draw_labels(painter, local, camera, self.mesh, offsets, visible, names, colours,
                            self.has_rulers(camera), self._legend_in(rect), not self._options.wireframe)
        painter.translate(-rect.topLeft())

    def _legend_in(self, rect: QRectF) -> tuple:
        """The legend of the segments when the panel ``rect`` is the one that has it, the first (RF-44)."""

        first = rect.left() == 0.0 and rect.top() == 0.0
        return self._data.segment_legend if first and self._options.show_segments else ()

    def point_labels(self, panel: str = "single") -> list:
        """The labels by the points of the program drawn now in ``panel`` (RF-42): each its ``key``, ``text``,
        ``box`` in the panel and ``behind``, whether another block hides its point."""

        rect = next(r for key, _view, r in self.panels() if key == panel)
        camera = self.camera(panel)
        return overlay.point_labels(self.font(), QRectF(0.0, 0.0, rect.width(), rect.height()), camera, self.mesh,
                                    self.offsets(), self.visible(), self._names, self.has_rulers(camera),
                                    self._legend_in(rect), not self._options.wireframe)

    def _camera_for(self, key: str, rect: QRectF):
        if key not in self._cameras:
            self._set_framed(key, standard(key if key != "single" else self._options.view, self._data.front_trend,
                                           self.frame_points(), rect.width(), rect.height()))
        return self._cameras[key]

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self._sync_size()  # change of 2026-12-16, RF-40
        super().resizeEvent(event)

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt API)
        self._sync_size()
        self.paints += 1
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        self.paint_into(painter, self.width(), self.height(), self.devicePixelRatioF())
        painter.end()

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.type() in (QEvent.PaletteChange, QEvent.StyleChange, QEvent.ApplicationPaletteChange):
            self.theme_repaints += 1  # RF-14: the colours are read when painting
            self._stale()
        super().changeEvent(event)

    # ------------------------------------------------------------ output (RF-13)

    def render_image(self, width: int, height: int, transparent: bool = False) -> QImage:
        """The view as an image of ``width`` × ``height`` px, with what is drawn over the picture; with
        ``transparent``, no background."""

        image = QImage(int(width), int(height), QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.setFont(self.font())
        self.paint_into(painter, float(width), float(height), 1.0, transparent)
        painter.end()
        self.update()  # the scene painted at another size: the screen paints again
        return image

    def save_image(self, path, width: int, height: int, transparent: bool = False) -> None:
        """Save the view as PNG (RF-13); another extension is a ``ValueError``."""

        path = str(path)
        if not path.lower().endswith(".png"):
            raise ValueError(f"the 3D view saves PNG images, not {path!r}")
        if not self.render_image(width, height, transparent).save(path, "PNG"):
            raise OSError(f"the image could not be written to {path!r}")

    def copy_to_clipboard(self) -> QImage:
        """The view, as it is on the screen, to the clipboard (RF-13)."""

        image = self.render_image(max(self.width(), 1), max(self.height(), 1))
        QGuiApplication.clipboard().setImage(image)
        return image


def live_canvases() -> list:
    return [c for c in list(_LIVE) if shiboken6.isValid(c)]
