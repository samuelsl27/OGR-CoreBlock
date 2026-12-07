# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015: the canvas of the 3D view — its panels and what is drawn over the picture (RF-2, RF-4,
RF-5, RF-15, RF-18) and the mouse and the keyboard (RF-4, RF-7, RF-9 to RF-11, RF-20).

VTK is not allowed to paint here (``set_rendering_allowed(False)``, put back after each test): what is
tested is Qt's side, which runs everywhere; what VTK paints is ``test_ui_view3d_scene.py``'s."""

from __future__ import annotations

from contextlib import contextmanager

import numpy as np
from ogr_ui import i18n
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent, QWheelEvent
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout

CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


@contextmanager
def _no_vtk():
    from ogr_coreblock.ui.view3d.scene import set_rendering_allowed

    previous = set_rendering_allowed(False)
    try:
        yield
    finally:
        set_rendering_allowed(previous)


def _data(**kwargs):
    from ogr_coreblock.ui.view3d import Block3D, View3DData

    blocks = (Block3D("b1", "1", CUBE, CUBE_FACES, direction=(0, -1, 0), draggable=True, tip="FS: 1.20"),
              Block3D("b2", "2", CUBE + [3.0, 0.0, 0.0], CUBE_FACES, tip="FS: 0.80"))
    return View3DData(blocks=blocks, **kwargs)


def _canvas(parent=None, data=None, options=None, size=(600, 400)):
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.canvas import View3DCanvas

    _app()
    canvas = View3DCanvas(parent)
    canvas.resize(*size)
    canvas.set_options(options or View3DOptions(view="front"))
    canvas.set_data(data or _data())
    return canvas


def mouse(widget, kind, pos, button=Qt.LeftButton, modifiers=Qt.NoModifier):
    types = {"press": QEvent.MouseButtonPress, "move": QEvent.MouseMove, "release": QEvent.MouseButtonRelease,
             "double": QEvent.MouseButtonDblClick}
    pos = QPointF(*pos)
    held = Qt.NoButton if kind == "release" else button
    event = QMouseEvent(types[kind], pos, QPointF(widget.mapToGlobal(pos.toPoint())),
                        Qt.NoButton if kind == "move" else button, held, modifiers)
    QApplication.sendEvent(widget, event)


def key(widget, which) -> bool:
    event = QKeyEvent(QEvent.KeyPress, which, Qt.NoModifier)
    QApplication.sendEvent(widget, event)
    return event.isAccepted()


def _pixel(canvas, point, key="single"):
    from ogr_coreblock.ui.view3d.camera import project

    rect = [r for k, _v, r in canvas.panels() if k == key][0]
    (x, y), = project(canvas.camera(key), np.asarray(point, float)[None], rect.width(), rect.height())[0]
    return x + rect.left(), y + rect.top()


def _record(canvas):
    got = {"selection": [], "status": [], "options": []}
    canvas.selection_changed.connect(got["selection"].append)
    canvas.status_text.connect(got["status"].append)
    canvas.options_changed.connect(got["options"].append)
    return got


# ------------------------------------------------------------ panels and what is drawn over them


def test_the_four_views_are_in_their_places_with_their_names():
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.overlay import panel_name

    with _no_vtk():
        canvas = _canvas(options=View3DOptions(layout="quad"), size=(800, 600))
        panels = {key: rect for key, _view, rect in canvas.panels()}
        assert list(panels) == ["plan", "perspective", "front", "side"]
        assert (panels["plan"].left(), panels["plan"].top()) == (0, 0)
        assert (panels["perspective"].left(), panels["perspective"].top()) == (400, 0)
        assert (panels["front"].left(), panels["front"].top()) == (0, 300)
        assert (panels["side"].left(), panels["side"].top()) == (400, 300)
        assert canvas.camera("plan").direction[2] == -1.0 and not canvas.camera("perspective").parallel
        previous = i18n.current_language()
        try:
            i18n.set_language("es")
            assert [panel_name(v) for v in panels] == ["Planta", "Perspectiva", "Alzado", "Perfil"]
            i18n.set_language("en")
            assert [panel_name(v) for v in panels] == ["Plan", "Perspective", "Front", "Side"]
        finally:
            i18n.set_language(previous)
        image = canvas.render_image(800, 600)
        assert (image.width(), image.height()) == (800, 600)


def test_the_cube_says_its_faces_and_takes_the_view_of_the_face_clicked():
    from ogr_coreblock.ui.view3d.overlay import cube_centre, cube_face_at, cube_face_text

    with _no_vtk():
        canvas = _canvas()
        rect = canvas.panels()[0][2]
        centre = cube_centre(rect)
        assert cube_face_at(rect, canvas.camera(), centre) == "south"  # the front looks north
        previous = i18n.current_language()
        try:
            i18n.set_language("es")
            assert [cube_face_text(f) for f in ("top", "bottom", "north", "south", "east", "west")] == \
                ["Arriba", "Abajo", "N", "S", "E", "O"]
        finally:
            i18n.set_language(previous)
        canvas.set_options(canvas.options().__class__(view="perspective"))
        face = cube_face_at(rect, canvas.camera(), centre)
        mouse(canvas, "press", (centre.x(), centre.y()))
        mouse(canvas, "release", (centre.x(), centre.y()))
        assert canvas.camera().parallel and canvas.camera().view == face
        assert len(canvas.history()) >= 1


def test_without_opengl_the_view_says_so_and_the_rest_works():
    with _no_vtk():
        canvas = _canvas()
        assert canvas.rendering_failed()
        assert "OpenGL" in canvas.message()
        image = canvas.render_image(300, 200)
        assert image.width() == 300
        canvas.zoom_fit()  # the commands keep working
        assert canvas.key_at(QPointF(*_pixel(canvas, [0.5, 0.0, 0.5]))) == "b1"


def test_with_no_blocks_the_view_says_so_and_counts_those_it_cannot_draw():
    from ogr_coreblock.ui.view3d import Block3D, Surface3D, View3DData, View3DOptions

    from ogr_coreblock.ui.view3d.scene import set_rendering_allowed

    previous = set_rendering_allowed(True)
    try:
        sheet = Surface3D("rock", "Rock", CUBE * 10, CUBE_FACES, "#d8c8a8")
        canvas = _canvas(data=View3DData(surfaces=(sheet,), blocks=(Block3D("x", "X", np.zeros((0, 3)), ()),
                                                                    Block3D("y", "Y", np.zeros((0, 3)), ()))))
        if canvas.rendering_failed():
            assert "OpenGL" in canvas.message()
        else:
            assert canvas.message() == "No blocks to show"
        assert canvas.footnote() == "Blocks not drawn (empty or unbounded): 2"
        # framed on the context when there are no blocks (RF-6)
        assert np.allclose(canvas.camera().focal, [5.0, 5.0, 5.0])
        lang = i18n.current_language()
        try:
            i18n.set_language("es")
            assert canvas.footnote() == "Bloques sin dibujar (vacíos o no acotados): 2"
        finally:
            i18n.set_language(lang)
        hidden = _canvas(options=View3DOptions(hidden=("b1", "b2")))
        assert hidden.message() in ("No blocks to show",) or "OpenGL" in hidden.message()
    finally:
        set_rendering_allowed(previous)


def test_the_labels_are_drawn_beside_their_blocks_without_covering_each_other():
    from PySide6.QtGui import QImage, QPainter

    from ogr_coreblock.ui.view3d.overlay import label_boxes

    with _no_vtk():
        canvas = _canvas()
        image = QImage(600, 400, QImage.Format_ARGB32)
        painter = QPainter(image)
        rect = canvas.panels()[0][2]
        placed = label_boxes(painter, rect, canvas.camera(), canvas.mesh, canvas.offsets(), canvas.visible(), ("1", "2"))
        painter.end()
        assert [text for text, _ in placed] == ["1", "2"]
        for _, box in placed:
            assert rect.contains(box.center())
        assert not placed[0][1].intersects(placed[1][1])


# ------------------------------------------------------------ the mouse and the keyboard


def test_dragging_off_a_block_turns_the_view_and_the_middle_button_pans():
    from ogr_coreblock.ui.view3d.camera import orbit, pan

    with _no_vtk():
        canvas = _canvas()
        before = canvas.camera().copy()
        mouse(canvas, "press", (20, 380))
        mouse(canvas, "move", (70, 380))
        mouse(canvas, "release", (70, 380))
        assert canvas.camera().same(orbit(before, 50, 0)) and len(canvas.history()) == 1
        before = canvas.camera().copy()
        mouse(canvas, "press", (20, 380), Qt.MiddleButton)
        mouse(canvas, "move", (40, 370), Qt.MiddleButton)
        mouse(canvas, "release", (40, 370), Qt.MiddleButton)
        assert canvas.camera().same(pan(before, 20, -10, 600, 400))
        before = canvas.camera().copy()
        mouse(canvas, "press", (20, 380), Qt.LeftButton, Qt.ShiftModifier)
        mouse(canvas, "move", (30, 380), Qt.LeftButton, Qt.ShiftModifier)
        mouse(canvas, "release", (30, 380), Qt.LeftButton, Qt.ShiftModifier)
        assert canvas.camera().same(pan(before, 10, 0, 600, 400))
        assert canvas.previous_view() and canvas.previous_view() and canvas.previous_view()
        assert not canvas.previous_view()


def test_the_wheel_zooms():
    with _no_vtk():
        canvas = _canvas()
        scale = canvas.camera().scale
        event = QWheelEvent(QPointF(300, 200), QPointF(canvas.mapToGlobal(QPoint(300, 200))), QPoint(0, 0),
                            QPoint(0, 120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
        QApplication.sendEvent(canvas, event)
        assert abs(canvas.camera().scale - scale / 1.1) < 1e-12


def test_a_click_chooses_a_block_and_a_click_in_the_void_lets_it_go():
    with _no_vtk():
        canvas = _canvas()
        got = _record(canvas)
        at = _pixel(canvas, [3.5, 0.0, 0.5])
        mouse(canvas, "press", at)
        mouse(canvas, "release", at)
        assert got["selection"] == ["b2"] and canvas.selection() == "b2"
        mouse(canvas, "press", (5, 5))
        mouse(canvas, "release", (5, 5))
        assert got["selection"] == ["b2", ""] and canvas.selection() is None
        canvas.set_selection("b1")  # the program chooses: nothing is emitted
        assert canvas.selection() == "b1" and got["selection"] == ["b2", ""]


def test_the_data_tip_follows_the_cursor():
    with _no_vtk():
        canvas = _canvas()
        got = _record(canvas)
        mouse(canvas, "move", _pixel(canvas, [0.5, 0.0, 0.5]), Qt.NoButton)
        assert canvas.hover_text() == "FS: 1.20" and got["status"] == ["FS: 1.20"]
        mouse(canvas, "move", _pixel(canvas, [3.5, 0.0, 0.5]), Qt.NoButton)
        mouse(canvas, "move", (5, 5), Qt.NoButton)
        assert got["status"] == ["FS: 1.20", "FS: 0.80", ""] and canvas.hover_text() == ""


def test_a_block_is_dragged_out_along_its_direction_and_never_in():
    with _no_vtk():
        canvas = _canvas(size=(600, 400))
        canvas.show_view("plan")  # its direction, south, is down on the screen
        start = _pixel(canvas, [0.5, 0.5, 1.0])
        south = _pixel(canvas, [0.5, -0.5, 1.0])
        mouse(canvas, "press", start)
        mouse(canvas, "move", south)
        assert abs(canvas.drags()[0] - 1.0) < 1e-9 and canvas.drags()[1] == 0.0
        mouse(canvas, "move", (start[0], start[1] - 80))  # back and beyond: it stays in its place
        assert canvas.drags()[0] == 0.0
        mouse(canvas, "move", south)
        mouse(canvas, "release", south)
        assert canvas.selection() is None  # a drag is not a click
        canvas.reset_drags()
        assert canvas.drags()[0] == 0.0
        # a block that is not draggable turns the view instead
        before = canvas.camera().copy()
        at = _pixel(canvas, [3.5, 0.5, 1.0])
        mouse(canvas, "press", at)
        mouse(canvas, "move", (at[0] + 30, at[1]))
        mouse(canvas, "release", (at[0] + 30, at[1]))
        assert not canvas.camera().same(before) and canvas.drags()[1] == 0.0


def test_escape_undoes_the_gesture_and_leaves_the_dialog_open():
    _app()
    with _no_vtk():
        dialog = QDialog()
        QVBoxLayout(dialog)
        canvas = _canvas(dialog)
        dialog.layout().addWidget(canvas)
        dialog.resize(600, 400)
        dialog.show()
        before = canvas.camera().copy()
        mouse(canvas, "press", (20, 20))
        mouse(canvas, "move", (90, 60))
        assert not canvas.camera().same(before)
        assert key(canvas, Qt.Key_Escape)  # taken by the gesture
        assert canvas.camera().same(before) and len(canvas.history()) == 0
        assert dialog.isVisible()
        mouse(canvas, "release", (90, 60))
        assert canvas.camera().same(before)
        # a drag of a block is undone too
        start = _pixel(canvas, [0.5, 0.0, 0.5])
        canvas.show_view("plan")
        start = _pixel(canvas, [0.5, 0.5, 1.0])
        mouse(canvas, "press", start)
        mouse(canvas, "move", (start[0], start[1] + 40))
        assert canvas.drags()[0] > 0.0
        assert key(canvas, Qt.Key_Escape)
        assert canvas.drags()[0] == 0.0
        mouse(canvas, "release", (start[0], start[1] + 40))
        # without a gesture, Escape goes on to the dialog, which closes as always (B8)
        canvas.setFocus()
        QApplication.sendEvent(canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
        assert not dialog.isVisible()


def test_a_double_click_on_a_panel_of_four_leaves_it_alone():
    from ogr_coreblock.ui.view3d import View3DOptions

    with _no_vtk():
        canvas = _canvas(options=View3DOptions(layout="quad"), size=(800, 600))
        got = _record(canvas)
        side = canvas.camera("side").copy()
        mouse(canvas, "double", (600, 450))
        options = canvas.options()
        assert (options.layout, options.view) == ("single", "side") and got["options"] == [options]
        assert canvas.camera().same(side)
        assert [k for k, _v, _r in canvas.panels()] == ["single"]
