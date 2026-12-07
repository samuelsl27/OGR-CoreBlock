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
from .camera import History, fit, on_cube, orbit, pan, ray, standard, zoom
from .mesh import BlockMesh, drag_amount, hit
from .model import View3DData, View3DOptions
from .scene import Look, Scene, Viewport, rendering_available

#: how far the mouse moves before a press is a gesture and not a click, in px (as spec 014)
CLICK_SLOP = 3.0
#: the panels of the four views and where they go (RF-5): third-angle projection
QUAD = ("plan", "perspective", "front", "side")
WHEEL_STEP = 1.1

_LIVE: "weakref.WeakSet" = weakref.WeakSet()


class View3DCanvas(QWidget):
    """The panels of the view, painted by VTK and by Qt, and the mouse (spec 015).

    Signals: ``selection_changed(key)`` on a click, empty in the void (RF-10); ``status_text(text)``,
    the data tip of the block under the cursor, empty off it (RF-11); ``options_changed(options)``
    when the canvas changes them itself (a double click that maximizes a panel); ``view_changed()`` when
    a camera changes."""

    selection_changed = Signal(str)
    status_text = Signal(str)
    options_changed = Signal(object)
    #: a camera changed (a gesture ended, a view, a fit, back): the commands that depend on it update
    view_changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._data = View3DData()
        self._options = View3DOptions()
        self.mesh = BlockMesh.build(())
        self._names: tuple = ()
        self._drags = np.zeros(0)
        self._selection: Optional[str] = None
        self._cameras: dict = {}
        self._histories: dict = {}
        self._active = "single"
        self._scene = Scene()
        self._scene_stale = True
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

    def set_data(self, data: View3DData) -> None:
        """Draw ``data``; the panels are framed again, each looking where it looked (RF-6)."""

        old = dict(zip(self.mesh.keys, self._drags))
        self._data = data
        self.mesh = BlockMesh.build(data.blocks)
        self._names = tuple(data.block(key).name for key in self.mesh.keys)
        self._drags = np.array([old.get(key, 0.0) for key in self.mesh.keys], dtype=float)
        if self._selection is not None and self._selection not in self.mesh.keys:
            self._selection = None
        if not self._cameras:
            self._reset_cameras()
        else:
            for key, camera in self._cameras.items():
                w, h = self._panel_size(key)
                self._cameras[key] = fit(camera, self.frame_points(), w, h)
        self._stale()

    def options(self) -> View3DOptions:
        return self._options

    def set_options(self, options: View3DOptions) -> None:
        """Draw with ``options`` (the widget emits); a new view of the single layout sets its camera."""

        previous = self._options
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
        """Highlight ``key`` (or nothing) without emitting (RF-10: the program chooses it too)."""

        self._selection = key if key in self.mesh.keys else None
        self._stale()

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
        self._scene_stale = True
        self.update()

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

    def _panel_size(self, key: str) -> tuple:
        for k, _view, rect in self.panels():
            if k == key:
                return max(rect.width(), 1.0), max(rect.height(), 1.0)
        w, h = max(self.width(), 1), max(self.height(), 1)
        return (w, h) if key == "single" else (w / 2.0, h / 2.0)

    def camera(self, key: str = "single"):
        return self._cameras.get(key)

    def history(self, key: str = "single") -> History:
        return self._histories.setdefault(key, History())

    def frame_points(self) -> np.ndarray:
        """What a panel frames (RF-6): the visible blocks where they are, or the context."""

        visible = self.visible()
        if self.mesh.count and visible.any():
            points = self.mesh.moved(self.offsets())
            return points[visible[self.mesh.point_block]]
        surfaces = [s.vertices for s in self._data.surfaces]
        return np.vstack(surfaces) if surfaces else np.array([[-1.0, -1.0, -1.0], [1.0, 1.0, 1.0]])

    def _reset_cameras(self) -> None:
        trend = self._data.front_trend
        points = self.frame_points()
        w, h = self._panel_size("single")
        self._cameras = {"single": standard(self._options.view, trend, points, w, h)}
        for view in QUAD:
            pw, ph = self._panel_size(view)
            self._cameras[view] = standard(view, trend, points, pw, ph)

    def _set_view_camera(self, key: str, view: str) -> None:
        if key in self._cameras:
            self.history(key).push(self._cameras[key])
        w, h = self._panel_size(key)
        self._cameras[key] = standard(view, self._data.front_trend, self.frame_points(), w, h)
        self.update()
        self.view_changed.emit()

    def active_panel(self) -> str:
        keys = [k for k, _v, _r in self.panels()]
        return self._active if self._active in keys else keys[0]

    def show_view(self, view: str) -> None:
        """Go to a view (RF-5): in the four views, that view alone (maximized)."""

        if self._options.layout == "single" and self._options.view == view:
            self._set_view_camera("single", view)
            return
        if self._options.layout == "quad":
            self._cameras["single"] = self._cameras[view].copy()
            self._active = "single"
        self._change_options(replace(self._options, layout="single", view=view))

    def maximize(self, key: str) -> None:
        """A panel of the four alone (I-011 RF-7), with its camera as it is."""

        if self._options.layout != "quad" or key not in QUAD:
            return
        self._cameras["single"] = self._cameras[key].copy()
        self._active = "single"
        self._options = replace(self._options, layout="single", view=key)
        self._stale()
        self.options_changed.emit(self._options)

    def zoom_fit(self) -> None:
        """Frame what matters in every panel, each looking where it looks (RF-6)."""

        for key, _view, rect in self.panels():
            camera = self._cameras[key]
            self.history(key).push(camera)
            self._cameras[key] = fit(camera, self.frame_points(), rect.width(), rect.height())
        self.update()
        self.view_changed.emit()

    def previous_view(self) -> bool:
        """Back to the camera before the last change of the active panel (RF-7)."""

        key = self.active_panel()
        camera = self.history(key).pop()
        if camera is None:
            return False
        self._cameras[key] = camera
        self.update()
        self.view_changed.emit()
        return True

    def look_at_cube_face(self, key: str, face: str) -> None:
        w, h = self._panel_size(key)
        self.history(key).push(self._cameras[key])
        self._cameras[key] = on_cube(self._cameras[key], face, self.frame_points(), w, h)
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
            picked = None if gesture["face"] else self.block_at(pos)
            gesture["mode"] = "orbit"
            if picked is not None:
                b, point = picked
                gesture["block"] = b
                block = self._data.block(self.mesh.keys[b])
                if block.draggable and block.direction is not None:
                    gesture.update(mode="drag", anchor=point, drag=float(self._drags[b]))
        self._gesture = gesture
        event.accept()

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
            if g["mode"] != "drag":
                self.history(g["key"]).push(g["camera"])
        rect, key = g["rect"], g["key"]
        if g["mode"] == "orbit":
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
        if not g["moved"] and event.button() == Qt.LeftButton:
            if g["face"] is not None:
                self.look_at_cube_face(g["key"], g["face"])
            else:
                key = "" if g["block"] is None else self.mesh.keys[g["block"]]
                self._selection = key or None
                self._stale()
                self.selection_changed.emit(key)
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
        key = found[0]
        self._active = key
        self._cameras[key] = zoom(self._cameras[key], WHEEL_STEP ** steps)
        self.update()
        self.view_changed.emit()
        event.accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        g = self._gesture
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
                                          look)
                    self._scene_stale, self._scene_look = False, look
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
            overlay.draw_axes(painter, rect, camera, colours)
            overlay.draw_north(painter, rect, camera, colours)
            overlay.draw_cube(painter, rect, camera, colours)
            overlay.draw_panel_name(painter, rect, overlay.panel_name(view if key != "single" else camera.view),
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
        overlay.draw_labels(painter, local, camera, self.mesh, offsets, visible, names, colours)
        painter.translate(-rect.topLeft())

    def _camera_for(self, key: str, rect: QRectF):
        if key not in self._cameras:
            self._cameras[key] = standard(key if key != "single" else self._options.view, self._data.front_trend,
                                          self.frame_points(), rect.width(), rect.height())
        return self._cameras[key]

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt API)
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
