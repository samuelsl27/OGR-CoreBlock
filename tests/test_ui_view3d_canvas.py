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
        # down the screen: the eye rises (RF-7, change of 2026-12-25 (2))
        before = canvas.camera().copy()
        mouse(canvas, "press", (20, 340))
        mouse(canvas, "move", (20, 380))
        assert canvas.camera().position[2] > before.position[2]
        mouse(canvas, "release", (20, 380))
        assert canvas.previous_view() and canvas.camera().same(before)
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


# ------------------------------------------------------------ change of 2026-12-11: segments (RF-23 to RF-25)


def _segment_data(**kwargs):
    """The two blocks with: bolts that can be chosen, one in front of the second block and one in the
    gap between the blocks; rods in front of the second block that cannot; labelled rods with tips."""

    from ogr_coreblock.ui.view3d import Segments3D

    bolts = Segments3D("bolts", "Bolts", [[3.3, -0.5, 0.2], [2.0, 0.0, 0.2]], [[3.3, -0.5, 0.8], [2.0, 0.0, 0.8]],
                       "red", pickable=kwargs.pop("pickable", True), tips=kwargs.pop("bolt_tips", None))
    rods = Segments3D("rods", "Rods", [[3.7, -0.5, 0.2]], [[3.7, -0.5, 0.8]], "blue")
    labelled = Segments3D("labelled", "Labelled", [[1.5, 0.0, 0.2]], [[1.5, 0.0, 0.8]], "green",
                          tips=("Bolt L1: 12 m",))
    return _data(segments=(bolts, rods, labelled) + tuple(kwargs.pop("more", ())), **kwargs)


def _record_selection(canvas):
    got = []
    canvas.selection_changed.connect(lambda key: got.append(("block", key)))
    canvas.segment_selection_changed.connect(lambda layer, index: got.append(("segment", layer, index)))
    return got


def _click(canvas, at):
    mouse(canvas, "press", at)
    mouse(canvas, "release", at)


def test_a_block_or_a_segment_is_chosen_and_the_one_let_go_says_so_first():
    with _no_vtk():
        canvas = _canvas(data=_segment_data())
        got = _record_selection(canvas)
        _click(canvas, _pixel(canvas, [3.3, -0.5, 0.5]))  # the bolt in front of the block: the bolt
        assert got == [("segment", "bolts", 0)] and canvas.segment_selection() == ("bolts", 0)
        assert canvas.selection() is None
        _click(canvas, _pixel(canvas, [3.5, 0.0, 0.5]))  # the block: the bolt is let go first
        assert got[1:] == [("segment", "", -1), ("block", "b2")] and canvas.segment_selection() is None
        _click(canvas, _pixel(canvas, [2.0, 0.0, 0.5]))  # the bolt in the gap: the block is let go first
        assert got[3:] == [("block", ""), ("segment", "bolts", 1)] and canvas.selection() is None
        _click(canvas, (5, 5))  # the void: only the empty selection of what was chosen
        assert got[5:] == [("segment", "", -1)]
        _click(canvas, (5, 5))  # the void with nothing chosen: as before the change
        assert got[6:] == [("block", "")]
        _click(canvas, _pixel(canvas, [3.7, -0.5, 0.5]))  # rods that cannot be chosen do not hide the block
        assert got[7:] == [("block", "b2")]
        # the program chooses without anything emitted, and one choice lets the other go
        canvas.set_segment_selection("bolts", 1)
        assert canvas.segment_selection() == ("bolts", 1) and canvas.selection() is None
        canvas.set_selection("b1")
        assert canvas.selection() == "b1" and canvas.segment_selection() is None
        canvas.set_segment_selection("rods", 0)  # not a layer that can be chosen: nothing
        assert canvas.segment_selection() is None and canvas.selection() == "b1"
        assert len(got) == 8
        assert canvas.segment_at(QPointF(*_pixel(canvas, [3.3, -0.5, 0.5]))) == ("bolts", 0)
        assert canvas.segment_at(QPointF(*_pixel(canvas, [3.7, -0.5, 0.5]))) is None


def test_new_data_without_the_chosen_segment_lets_it_go_without_a_word():
    with _no_vtk():
        canvas = _canvas(data=_segment_data())
        got = _record_selection(canvas)
        canvas.set_segment_selection("bolts", 1)
        canvas.set_data(_segment_data())
        assert canvas.segment_selection() == ("bolts", 1)  # still there
        canvas.set_data(_segment_data(pickable=False))
        assert canvas.segment_selection() is None and got == []


def test_the_data_tip_of_a_segment_and_of_the_block_behind_one_without_text():
    with _no_vtk():
        canvas = _canvas(data=_segment_data())
        got = _record(canvas)
        mouse(canvas, "move", _pixel(canvas, [1.5, 0.0, 0.5]), Qt.NoButton)  # labelled, not pickable
        assert canvas.hover_text() == "Bolt L1: 12 m"
        mouse(canvas, "move", _pixel(canvas, [3.3, -0.5, 0.5]), Qt.NoButton)  # a bolt with no text: the block
        assert canvas.hover_text() == "FS: 0.80"
        mouse(canvas, "move", (5, 5), Qt.NoButton)
        assert got["status"] == ["Bolt L1: 12 m", "FS: 0.80", ""]
        canvas.set_data(_segment_data(bolt_tips=("Bolt 1: 6 m", "Bolt 2: 6 m")))
        mouse(canvas, "move", _pixel(canvas, [3.3, -0.5, 0.5]), Qt.NoButton)
        assert canvas.hover_text() == "Bolt 1: 6 m"


# ------------------------------------------------------------ change of 2026-12-11: handles (RF-26, RF-29 to RF-31)


def _handle_data(tied=None, **handle_kwargs):
    """In the plan: a bolt between the blocks with a handle at its head that moves it whole and one at
    its tip; and a measure of two segments A-B, B-C with a handle at the shared B."""

    from ogr_coreblock.ui.view3d import Handle3D, Segments3D

    bolt = Segments3D("bolt", "Bolt", [[1.5, 0.2, 0.5]], [[2.5, 0.2, 0.5]], "red", pickable=True, block=tied)
    ab = Segments3D("ab", "AB", [[0.2, 0.8, 1.0]], [[1.5, 0.8, 1.0]], "black")
    bc = Segments3D("bc", "BC", [[1.5, 0.8, 1.0]], [[2.8, 0.8, 1.0]], "black")
    handles = (Handle3D("head", [("bolt", 0, "start"), ("bolt", 0, "end")], **handle_kwargs),
               Handle3D("tip", [("bolt", 0, "end")]),
               Handle3D("B", [("ab", 0, "end"), ("bc", 0, "start")]))
    return _data(segments=(bolt, ab, bc), handles=handles)


def _record_handles(canvas):
    got = []
    canvas.handle_moved.connect(lambda key, p: got.append(("moved", key, tuple(np.round(p, 9)))))
    canvas.handle_released.connect(lambda key, p: got.append(("released", key, tuple(np.round(p, 9)))))
    canvas.handle_cancelled.connect(lambda key: got.append(("cancelled", key)))
    return got


def _plan_canvas(data, parent=None):
    canvas = _canvas(parent, data=data)
    canvas.show_view("plan")
    return canvas


def _metres_a_pixel(canvas):
    return canvas.camera().scale / (canvas.panels()[0][2].height() / 2.0)


def test_a_handle_is_taken_before_a_segment_and_after_the_cube_and_the_cursor_says_so():
    from ogr_coreblock.ui.view3d.overlay import cube_centre

    with _no_vtk():
        canvas = _plan_canvas(_handle_data())
        got = _record_selection(canvas)
        head = _pixel(canvas, [1.5, 0.2, 0.5])
        assert canvas.handle_at(QPointF(head[0] + 5.0, head[1])) == "head"
        assert canvas.handle_at(QPointF(head[0] + 7.0, head[1])) is None
        _click(canvas, head)  # on the handle at the start of a bolt that can be chosen: the handle, no choice
        assert got == [] and canvas.segment_selection() is None
        _click(canvas, _pixel(canvas, [2.0, 0.2, 0.5]))  # on the bolt away from its ends: the bolt
        assert got == [("segment", "bolt", 0)]
        mouse(canvas, "move", head, Qt.NoButton)
        assert canvas.cursor().shape() == Qt.SizeAllCursor
        mouse(canvas, "move", _pixel(canvas, [2.0, 0.2, 0.5]), Qt.NoButton)
        assert canvas.cursor().shape() == Qt.ArrowCursor
        # the cube is before everything: a click on it looks at its face
        rect = canvas.panels()[0][2]
        centre = cube_centre(rect)
        _click(canvas, (centre.x(), centre.y()))
        assert canvas.camera().view == "top"


def test_dragging_a_handle_moves_its_ends_by_its_displacement_and_says_where_it_is():
    with _no_vtk():
        canvas = _plan_canvas(_handle_data())
        got = _record_handles(canvas)
        k = _metres_a_pixel(canvas)
        head = _pixel(canvas, [1.5, 0.2, 0.5])
        mouse(canvas, "press", head)
        mouse(canvas, "move", (head[0] + 30.0, head[1]))
        mouse(canvas, "move", (head[0] + 30.0, head[1] - 20.0))
        mouse(canvas, "release", (head[0] + 30.0, head[1] - 20.0))
        moved = np.array([1.5 + 30.0 * k, 0.2 + 20.0 * k, 0.5])  # free: on the screen's plane, its height kept
        bolt = canvas.data().segments[0]
        starts, ends = canvas.segment_points(bolt)
        assert np.allclose(starts[0], moved, atol=1e-9) and np.allclose(ends[0], moved + [1.0, 0.0, 0.0], atol=1e-9)
        assert [g[0] for g in got] == ["moved", "moved", "released"]
        assert np.allclose(got[-1][2], moved, atol=1e-8) and got[-1][1] == "head"
        # the tip moves only the end: the bolt turns and stretches
        tip = _pixel(canvas, ends[0])
        mouse(canvas, "press", tip)
        mouse(canvas, "move", (tip[0], tip[1] + 40.0))
        mouse(canvas, "release", (tip[0], tip[1] + 40.0))
        starts2, ends2 = canvas.segment_points(bolt)
        assert np.allclose(starts2[0], moved, atol=1e-9)
        assert np.allclose(ends2[0], ends[0] - [0.0, 40.0 * k, 0.0], atol=1e-9)
        # the shared vertex of a measure moves both segments
        b = _pixel(canvas, [1.5, 0.8, 1.0])
        mouse(canvas, "press", b)
        mouse(canvas, "move", (b[0] - 25.0, b[1]))
        mouse(canvas, "release", (b[0] - 25.0, b[1]))
        ab, bc = canvas.data().segments[1], canvas.data().segments[2]
        new_b = np.array([1.5 - 25.0 * k, 0.8, 1.0])
        assert np.allclose(canvas.segment_points(ab)[1][0], new_b, atol=1e-9)
        assert np.allclose(canvas.segment_points(bc)[0][0], new_b, atol=1e-9)
        assert np.allclose(canvas.segment_points(ab)[0][0], [0.2, 0.8, 1.0])  # A stays


def test_escape_puts_the_ends_back_and_leaves_the_dialog_open():
    _app()
    with _no_vtk():
        dialog = QDialog()
        QVBoxLayout(dialog)
        canvas = _plan_canvas(_handle_data(), dialog)
        dialog.layout().addWidget(canvas)
        dialog.resize(600, 400)
        dialog.show()
        canvas.show_view("plan")
        got = _record_handles(canvas)
        head = _pixel(canvas, [1.5, 0.2, 0.5])
        mouse(canvas, "press", head)
        mouse(canvas, "move", (head[0] + 30.0, head[1]))
        assert key(canvas, Qt.Key_Escape)
        assert np.allclose(canvas.segment_points(canvas.data().segments[0])[0][0], [1.5, 0.2, 0.5])
        assert got[-1] == ("cancelled", "head") and dialog.isVisible()
        mouse(canvas, "release", (head[0] + 30.0, head[1]))
        assert got[-1] == ("cancelled", "head")  # nothing after the release
        dialog.close()


def test_new_data_a_new_layout_or_a_maximized_panel_let_a_handle_go():
    from dataclasses import replace

    from ogr_coreblock.ui.view3d import View3DOptions

    with _no_vtk():
        for how in ("data", "layout", "maximize"):
            canvas = _plan_canvas(_handle_data())
            if how == "maximize":
                canvas.set_options(View3DOptions(layout="quad"))
                rect = [r for k, _v, r in canvas.panels() if k == "plan"][0]
                head = _pixel(canvas, [1.5, 0.2, 0.5], "plan")
            else:
                head = _pixel(canvas, [1.5, 0.2, 0.5])
            got = _record_handles(canvas)
            mouse(canvas, "press", head)
            mouse(canvas, "move", (head[0] + 15.0, head[1]))
            if how == "data":
                canvas.set_data(_handle_data())
            elif how == "layout":
                canvas.set_options(replace(canvas.options(), layout="quad"))
            else:
                canvas.maximize("plan")
            assert got[-1] == ("cancelled", "head"), how
            assert np.allclose(canvas.segment_points(canvas.data().segments[0])[0][0], [1.5, 0.2, 0.5])
            mouse(canvas, "release", (head[0] + 15.0, head[1]))
            assert rect is not None if how == "maximize" else True


def test_a_handle_of_a_bolt_tied_to_a_block_out_of_place_is_not_taken_and_says_why():
    from dataclasses import replace

    with _no_vtk():
        canvas = _plan_canvas(_handle_data(tied="b1"))
        head = _pixel(canvas, [1.5, 0.2, 0.5])
        assert canvas.handle_at(QPointF(*head)) == "head"
        # out of place a little, so that the handle stays in the panel
        for separate in (lambda c: c.set_options(replace(c.options(), separation=0.05)),
                         lambda c: c.set_options(replace(c.options(), separation=-0.05)),
                         lambda c: c._drags.__setitem__(0, 0.2)):
            separate(canvas)
            point = _pixel(canvas, canvas.handle_point(canvas.data().handles[0]))
            assert canvas.handle_at(QPointF(*point)) is None and canvas.handle_at(QPointF(*point), blocked=True) == "head"
            assert not canvas.handle_shown(canvas.data().handles[0])
            mouse(canvas, "move", point, Qt.NoButton)
            assert canvas.hover_text() == "Put the blocks back in place to move the ends"
            canvas.set_options(replace(canvas.options(), separation=0.0))
            canvas.reset_drags()
            assert canvas.handle_at(QPointF(*head)) == "head"
            mouse(canvas, "move", (5, 5), Qt.NoButton)


def _green_pixels(image, x, y, half=9):
    count = 0
    for i in range(int(x) - half, int(x) + half + 1):
        for j in range(int(y) - half, int(y) + half + 1):
            c = image.pixelColor(i, j)
            count += c.green() > 200 and c.red() < 60 and c.blue() < 60
    return count


def test_the_handles_are_drawn_where_they_are_larger_and_filled_when_snapped():
    from dataclasses import replace

    from ogr_coreblock.ui.view3d import Handle3D

    with _no_vtk():
        data = _handle_data()
        green = Handle3D("head", data.handles[0].ends, colour="#00ff00")
        data = replace(data, handles=(green,) + data.handles[1:])
        canvas = _plan_canvas(data)
        x, y = _pixel(canvas, [1.5, 0.2, 0.5])
        plain = _green_pixels(canvas.render_image(600, 400), x, y)
        assert 30 < plain < 100  # the outline of a square of 9 px, 2 px wide
        canvas._snapped = "head"
        snapped = _green_pixels(canvas.render_image(600, 400), x, y)
        assert snapped > 100 and snapped > plain  # 13 px, filled
        canvas._snapped = None
        tied = _handle_data(tied="b1")
        tied = replace(tied, handles=(Handle3D("head", tied.handles[0].ends, colour="#00ff00"),) + tied.handles[1:])
        canvas.set_data(tied)
        canvas.set_options(replace(canvas.options(), separation=0.05))
        x, y = _pixel(canvas, canvas.handle_point(canvas.data().handles[0]))
        assert _green_pixels(canvas.render_image(600, 400), x, y) == 0  # out of place: not drawn (RF-31)
        canvas.set_options(replace(canvas.options(), show_segments=False, separation=0.0))
        x, y = _pixel(canvas, [1.5, 0.2, 0.5])
        assert _green_pixels(canvas.render_image(600, 400), x, y) == 0  # its bolt is not drawn


def test_the_program_names_the_panels_and_an_empty_name_is_the_view_s_own():
    from ogr_coreblock.ui.view3d import View3DOptions

    with _no_vtk():
        canvas = _canvas(options=View3DOptions(layout="quad"), size=(800, 600))
        own = canvas.render_image(800, 600)
        canvas.set_data(_data(panel_names={"front": "Top", "plan": "", "side": "Side"}))
        assert [canvas.panel_title(v) for v in ("plan", "perspective", "front", "side")] == \
            ["Plan", "Perspective", "Top", "Side"]
        named = canvas.render_image(800, 600)
        corner = [(x, y) for x in range(300, 400) for y in range(570, 600)]  # the name of the front panel
        assert any(own.pixelColor(x, y) != named.pixelColor(x, y) for x, y in corner)
        canvas.set_options(View3DOptions(layout="single", view="front"))
        assert canvas.panel_title(canvas.camera().view) == "Top"


# ------------------------------------------------------------ change of 2026-12-11: rulers (RF-32, RF-33)


def _band(image, rect):
    """The pixels of the bands of the rulers of a panel: its bottom and its left, 22 px."""

    out = []
    for x in range(int(rect.left()), int(rect.right()), 3):
        for y in range(int(rect.bottom()) - 21, int(rect.bottom()), 3):
            out.append(image.pixelColor(x, y).rgb())
    for y in range(int(rect.top()), int(rect.bottom()), 3):
        for x in range(int(rect.left()), int(rect.left()) + 21, 3):
            out.append(image.pixelColor(x, y).rgb())
    return out


def test_the_rulers_are_in_the_orthogonal_panels_and_not_in_the_perspective():
    from dataclasses import replace

    from ogr_coreblock.ui.view3d import View3DOptions

    with _no_vtk():
        canvas = _canvas(options=View3DOptions(layout="quad"), size=(800, 600))
        rects = {k: r for k, _v, r in canvas.panels()}
        off = canvas.render_image(800, 600)
        canvas.set_options(replace(canvas.options(), show_rulers=True))
        on = canvas.render_image(800, 600)
        for key in ("plan", "front", "side"):
            assert canvas.has_rulers(canvas.camera(key))
            assert _band(on, rects[key]) != _band(off, rects[key]), key
        assert not canvas.has_rulers(canvas.camera("perspective"))
        assert _band(on, rects["perspective"]) == _band(off, rects["perspective"])


def test_turning_a_panel_takes_its_rulers_away_and_choosing_its_view_gives_them_back():
    from ogr_coreblock.ui.view3d import View3DOptions

    with _no_vtk():
        canvas = _canvas(options=View3DOptions(view="plan", show_rulers=True))
        canvas.show_view("plan")
        assert canvas.has_rulers(canvas.camera())
        mouse(canvas, "press", (300, 150), Qt.MiddleButton)  # pan
        mouse(canvas, "move", (330, 170), Qt.MiddleButton)
        mouse(canvas, "release", (330, 170), Qt.MiddleButton)
        QApplication.sendEvent(canvas, QWheelEvent(QPointF(300, 200), QPointF(300, 200), QPoint(0, 0), QPoint(0, 240),
                                                   Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
        assert canvas.has_rulers(canvas.camera())  # panning and zooming keep them
        mouse(canvas, "press", (300, 150))  # turn
        mouse(canvas, "move", (330, 170))
        mouse(canvas, "release", (330, 170))
        assert not canvas.has_rulers(canvas.camera())
        canvas.show_view("plan")
        assert canvas.has_rulers(canvas.camera())


def test_the_marks_of_the_rulers_fall_on_the_coordinate_they_say():
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.camera import project
    from ogr_coreblock.ui.view3d.overlay import ruler_ticks
    from PySide6.QtGui import QImage, QPainter

    with _no_vtk():
        canvas = _canvas(data=_data(front_trend=30.0, ruler_origin=(1.0, 2.0, 0.0), ruler_unit=(3.28084, "ft")),
                         options=View3DOptions(view="plan", show_rulers=True))
        canvas.show_view("plan")
        rect, camera = canvas.panels()[0][2], canvas.camera()
        image = QImage(10, 10, QImage.Format_ARGB32)
        painter = QPainter(image)
        bottom, left = ruler_ticks(painter, rect, camera, canvas.data().ruler_origin, 3.28084)
        painter.end()
        assert len(bottom) >= 2 and len(left) >= 2
        t = np.radians(30.0)
        right, ahead = np.array([np.cos(t), -np.sin(t), 0.0]), np.array([np.sin(t), np.cos(t), 0.0])
        origin = np.array([1.0, 2.0, 0.0])
        for x, value, _text in bottom[:3]:
            point = origin + right * value / 3.28084  # the point with that coordinate, on the ruler's line
            (px, _py), = project(camera, point[None], rect.width(), rect.height())[0]
            assert abs(px + rect.left() - x) < 1e-6
        for y, value, _text in left[:3]:
            point = origin + ahead * value / 3.28084
            (_px, py), = project(camera, point[None], rect.width(), rect.height())[0]
            assert abs(py + rect.top() - y) < 1e-6
        # the axes, the north and the name of the panel are drawn beside the bands, not under them
        on = canvas.render_image(600, 400)
        canvas.set_options(View3DOptions(view="plan", show_rulers=False))
        canvas.show_view("plan")
        off = canvas.render_image(600, 400)
        moved = [(x, y) for x in range(22, 120) for y in range(260, 378) if on.pixelColor(x, y) != off.pixelColor(x, y)]
        assert moved  # the axes moved inside


# ------------------------------------------------------------ change of 2026-12-11: the program's camera (RF-35, RF-37)


def test_the_program_sets_the_camera_of_a_panel_with_or_without_the_history():
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.camera import Camera, standard

    with _no_vtk():
        canvas = _canvas(options=View3DOptions(view="perspective", show_rulers=True))
        changed = []
        canvas.view_changed.connect(lambda: changed.append(1))
        mine = standard("plan", 0.0, CUBE * 3, 600, 400)
        mine.up = np.array([0.0, 2.0, 0.0])  # north up, not unit: it is put square
        canvas.set_camera("single", mine)
        used = canvas.camera()
        assert used is not mine and np.allclose(used.up, [0, 1, 0]) and used.view == "plan"
        assert canvas.has_rulers(used) and canvas.panel_title(used.view) == "Plan" and changed == [1]
        assert len(canvas.history()) == 1
        mine.focal[0] = 99.0  # the program's object is not the one the view uses
        assert canvas.camera().focal[0] != 99.0
        canvas.set_camera("single", standard("front", 0.0, CUBE, 600, 400), remember=False)
        assert len(canvas.history()) == 1 and canvas.camera().view == "front"
        assert canvas.previous_view() and canvas.camera().view == "perspective"
        # one that says it is the plan and does not look like it counts as turned: no rulers, no name
        liar = standard("front", 0.0, CUBE, 600, 400)
        liar.view = "plan"
        canvas.set_camera("single", liar)
        assert canvas.camera().view == "free" and not canvas.has_rulers(canvas.camera())
        assert canvas.panel_title(canvas.camera().view) == ""
        # a perspective of the program, north up, is a perspective
        north = Camera(np.zeros(3), np.array([0.0, np.cos(0.5), -np.sin(0.5)]), np.array([0.0, np.sin(0.5), np.cos(0.5)]),
                       distance=12.0, view="perspective")
        canvas.set_camera("plan", north)
        assert canvas.camera("plan").view == "perspective"
        for bad, word in (("corner", "panel"), ("single", "direction")):
            try:
                canvas.set_camera(bad, Camera(np.zeros(3), np.zeros(3) if word == "direction" else
                                              np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])))
            except ValueError as exc:
                assert word in str(exc)
            else:
                raise AssertionError(word)


def test_new_data_keeping_the_cameras_does_not_frame_again():
    with _no_vtk():
        canvas = _canvas()
        mouse(canvas, "press", (300, 200), Qt.MiddleButton)
        mouse(canvas, "move", (340, 220), Qt.MiddleButton)
        mouse(canvas, "release", (340, 220), Qt.MiddleButton)
        panned = canvas.camera().copy()
        canvas.set_data(_segment_data(), keep_cameras=True)
        assert canvas.camera().same(panned)
        canvas.set_data(_segment_data())  # without it, framed again as always (RF-6)
        assert not canvas.camera().same(panned)


# ------------------------------------------------------------ change of 2026-12-11 (2): the program's axes (RF-38)


def test_with_the_program_s_axes_each_ruler_has_the_name_of_its_axis_at_the_end_its_numbers_grow_to():
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.overlay import RULER_BAND, ruler_marks
    from PySide6.QtGui import QImage, QPainter

    axes = (("X", (1, 0, 0)), ("Y", (0, 0, 1)), ("Z", (0, -1, 0)))  # a tunnel of trend 0
    with _no_vtk():
        canvas = _canvas(data=_data(ruler_axes=axes), options=View3DOptions(view="plan", show_rulers=True))
        canvas.show_view("plan")
        rect, camera = canvas.panels()[0][2], canvas.camera()
        image = QImage(10, 10, QImage.Format_ARGB32)
        painter = QPainter(image)
        bottom, left, names = ruler_marks(painter, rect, camera, canvas.data().ruler_origin, 1.0, "m", axes)
        plain = ruler_marks(painter, rect, camera, canvas.data().ruler_origin, 1.0, "m")
        painter.end()
        assert [t for t, _b, _v in names] == ["X (m)", "Z (m)"] and plain[2] == []
        (x_text, x_box, _), (z_text, z_box, vertical) = names
        assert x_box.right() > rect.center().x()  # X grows to the right: its name at the right end
        assert vertical and z_box.top() > rect.center().y()  # Z grows down the plan: its name at the bottom
        assert z_box.bottom() <= rect.bottom() - RULER_BAND + 1e-9
        assert not [m for m in bottom if x_box.left() <= m[0] <= x_box.right()]  # no number under the names
        assert not [m for m in left if z_box.top() <= m[0] <= z_box.bottom()]
        assert left[1][1] > left[0][1]  # down the ruler, Z grows
        with_axes = canvas.render_image(600, 400)
        canvas.set_data(_data())
        without = canvas.render_image(600, 400)
        assert any(with_axes.pixelColor(x, y) != without.pixelColor(x, y)
                   for x in range(int(x_box.left()), int(x_box.right())) for y in range(int(x_box.top()),
                                                                                         int(x_box.bottom())))


# ------------------------------------------------------------ change of 2026-12-15 (2): RF-26 and RF-6


def test_a_handle_without_a_colour_is_drawn_in_the_ink_of_the_theme_not_the_selection():
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QImage, QPainter

    from ogr_coreblock.ui.view3d.overlay import HANDLE_SIDE, draw_handles

    _app()
    colours = {"ink": "#202020", "selection": "#0063b1", "background": "#ffffff"}
    image = QImage(60, 60, QImage.Format_RGB32)
    for given, expected in ((None, "#202020"), ("#d62728", "#d62728")):
        image.fill(0xFFFFFF)
        painter = QPainter(image)
        draw_handles(painter, [(QPointF(30, 30), given, False)], colours)
        painter.end()
        edge = image.pixelColor(int(30 - HANDLE_SIDE / 2.0), 30).name()  # the outline of the square
        assert edge == expected, (given, edge)


def test_new_data_with_another_front_put_each_panel_in_its_view_for_it():
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.camera import view_direction

    def looks(canvas, key, view, trend):
        return np.allclose(canvas.camera(key).direction, view_direction(view, trend)[0], atol=1e-9)

    with _no_vtk():
        canvas = _canvas(options=View3DOptions(layout="quad"))
        assert looks(canvas, "front", "front", 0.0)
        heard = []
        canvas.view_changed.connect(lambda: heard.append("view"))
        # the same front: framed again, looking where it looked (RF-6 as it was)
        canvas.set_data(_data(front_trend=0.0))
        assert looks(canvas, "front", "front", 0.0) and heard == [] and len(canvas.history("front")) == 0
        # another front: each panel in its view for it, the old camera in its history
        canvas.set_data(_data(front_trend=60.0))
        for view in ("front", "side", "plan", "perspective"):
            assert looks(canvas, view, view, 60.0), view
            assert len(canvas.history(view)) == 1
        assert heard == ["view"]
        # keeping the cameras (RF-37), another front changes nothing
        canvas.set_data(_data(front_trend=120.0), keep_cameras=True)
        assert looks(canvas, "front", "front", 60.0)


# ------------------------------------------------------------ change of 2026-12-16: what is framed and the size

#: a slope far larger than the blocks, as the context of a slope or a tunnel (RF-39)
SLOPE = CUBE * [40.0, 30.0, 20.0] - [18.0, 14.0, 9.0]


def _context_data(**kwargs):
    from ogr_coreblock.ui.view3d import Surface3D

    return _data(surfaces=(Surface3D("slope", "Slope", SLOPE, CUBE_FACES, "#d8c8a8"),), **kwargs)


def _outside(canvas, points, key="single") -> int:
    """How many of ``points`` fall out of the panel ``key`` (by more than half a pixel)."""

    from ogr_coreblock.ui.view3d.camera import project

    rect = [r for k, _v, r in canvas.panels() if k == key][0]
    xy, _depth = project(canvas.camera(key), np.asarray(points, float), rect.width(), rect.height())
    out = (xy[:, 0] < -0.5) | (xy[:, 0] > rect.width() + 0.5) | (xy[:, 1] < -0.5) | (xy[:, 1] > rect.height() + 0.5)
    return int(out.sum())


def test_all_frames_the_blocks_with_the_surroundings_shown_and_the_block_only_the_blocks():
    from ogr_coreblock.ui.view3d import Segments3D, View3DOptions

    with _no_vtk():
        for frame, outside in (("blocks", True), ("all", False)):
            canvas = _canvas(data=_context_data(), options=View3DOptions(view="front", frame=frame))
            assert bool(_outside(canvas, SLOPE)) == outside, frame  # new data (RF-6)
            canvas.show_view("plan")
            assert bool(_outside(canvas, SLOPE)) == outside, frame  # a view (RF-5)
            canvas.look_at_cube_face("single", "east")
            assert bool(_outside(canvas, SLOPE)) == outside, frame  # a face of the cube (RF-4)
            assert _outside(canvas, CUBE) == 0 and _outside(canvas, CUBE + [3.0, 0.0, 0.0]) == 0
        # the surroundings hidden: all is the blocks
        canvas = _canvas(data=_context_data(), options=View3DOptions(view="front", frame="all", show_context=False))
        assert _outside(canvas, SLOPE)
        # the segments drawn are in all, and not those hidden
        bolt = Segments3D("bolts", "Bolts", [[0.5, 0.0, 0.5]], [[0.5, -25.0, 30.0]], "#00aa00")
        tip = [[0.5, -25.0, 30.0]]
        canvas = _canvas(data=_data(segments=(bolt,)), options=View3DOptions(view="side", frame="all"))
        assert _outside(canvas, tip) == 0
        canvas.set_options(View3DOptions(view="side", frame="blocks"))
        canvas.zoom_fit()
        assert _outside(canvas, tip) == 1
        canvas.set_options(View3DOptions(view="side", frame="all", show_segments=False))
        canvas.zoom_fit()
        assert _outside(canvas, tip) == 1


def test_changing_the_target_alone_moves_no_camera_and_each_fit_says_its_target():
    from ogr_coreblock.ui.view3d import View3DOptions

    with _no_vtk():
        canvas = _canvas(data=_context_data(), options=View3DOptions(view="front"))
        before = canvas.camera().copy()
        canvas.set_options(View3DOptions(view="front", frame="all"))
        assert canvas.camera().same(before)
        heard = []
        canvas.options_changed.connect(heard.append)
        canvas.zoom_fit("all")
        assert _outside(canvas, SLOPE) == 0 and heard == []  # already its target: no new options
        canvas.zoom_fit("blocks")
        assert _outside(canvas, SLOPE) and canvas.options().frame == "blocks"
        assert [o.frame for o in heard] == ["blocks"]
        canvas.zoom_fit()  # the target of the option
        assert _outside(canvas, SLOPE) and len(heard) == 1


def _all_out(canvas, points) -> int:
    return sum(_outside(canvas, points, key) for key, _v, _r in canvas.panels())


def test_a_new_size_frames_again_a_camera_as_the_framing_left_it():
    # the case measured by OGR SupraBlock: 1400 × 900, then 700 × 1000
    from ogr_coreblock.ui.view3d import View3DOptions

    blocks = np.vstack([CUBE, CUBE + [3.0, 0.0, 0.0]])
    with _no_vtk():
        for layout in ("single", "quad"):
            for frame, points in (("blocks", blocks), ("all", SLOPE)):
                canvas = _canvas(data=_context_data(), options=View3DOptions(layout=layout, view="front", frame=frame),
                                 size=(1400, 900))
                canvas.show()
                QApplication.processEvents()
                assert _all_out(canvas, points) == 0
                histories = {k: len(canvas.history(k)) for k in canvas._cameras}
                heard = []
                canvas.view_changed.connect(lambda: heard.append("view"))
                canvas.resize(700, 1000)
                QApplication.processEvents()
                assert _all_out(canvas, points) == 0, (layout, frame)
                assert {k: len(canvas.history(k)) for k in canvas._cameras} == histories and heard == []
                canvas.close()


def test_a_new_size_keeps_the_focal_point_and_the_short_side_of_a_camera_moved_by_hand():
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.camera import kept

    with _no_vtk():
        for view in ("front", "perspective"):
            canvas = _canvas(data=_context_data(), options=View3DOptions(view=view), size=(1400, 900))
            canvas.show()
            QApplication.processEvents()
            # turned by hand
            mouse(canvas, "press", (20, 880))
            mouse(canvas, "move", (60, 870))
            mouse(canvas, "release", (60, 870))
            moved = canvas.camera().copy()
            canvas.resize(700, 1000)
            QApplication.processEvents()
            assert canvas.camera().same(kept(moved, 1400, 900, 700, 1000)), view
            assert np.allclose(canvas.camera().focal, moved.focal)
            # set by the program (RF-35)
            fixed = canvas.camera().copy()
            fixed.focal = fixed.focal + [1.0, 2.0, 0.5]
            canvas.set_camera("single", fixed, remember=False)
            fixed = canvas.camera().copy()
            canvas.resize(1200, 800)
            QApplication.processEvents()
            assert canvas.camera().same(kept(fixed, 700, 1000, 1200, 800)), view
            canvas.close()


def test_a_size_changed_while_hidden_is_taken_before_a_fit_and_before_painting():
    from ogr_coreblock.ui.view3d import View3DOptions

    blocks = np.vstack([CUBE, CUBE + [3.0, 0.0, 0.0]])
    with _no_vtk():
        canvas = _canvas(options=View3DOptions(layout="quad"), size=(1400, 900))
        canvas.resize(700, 1000)  # hidden: Qt says nothing until it is shown
        canvas.look_at_cube_face("plan", "top")  # one panel framed: the others take the new size too
        assert _all_out(canvas, blocks) == 0
        canvas = _canvas(options=View3DOptions(view="front"), size=(1400, 900))
        canvas.resize(700, 1000)
        canvas.show()
        QApplication.processEvents()
        assert _outside(canvas, blocks) == 0
        canvas.close()


def test_a_program_that_brings_its_cameras_to_the_new_size_itself_is_not_brought_twice():
    # change of 2026-12-16 (RF-40): a program that still adapts the cameras in a filter of the canvas's resize
    # (before the canvas, as OGR SupraBlock did before this change) sees them as they were and sets them for
    # the new size; the canvas leaves those alone
    from PySide6.QtCore import QObject

    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.camera import kept

    class Program(QObject):
        def __init__(self, canvas):
            super().__init__()
            self.canvas, self.size, self.seen = canvas, (canvas.width(), canvas.height()), {}
            canvas.installEventFilter(self)

        def eventFilter(self, watched, event):  # noqa: N802 (Qt API)
            if watched is self.canvas and event.type() == QEvent.Resize and event.oldSize().isValid():
                new = (event.size().width(), event.size().height())
                for key in ("single",):
                    camera = self.canvas.camera(key).copy()
                    self.seen[key] = camera
                    self.canvas.set_camera(key, kept(camera, *self.size, *new), remember=False)
                self.size = new
            return False

    with _no_vtk():
        canvas = _canvas(data=_context_data(), options=View3DOptions(view="perspective"), size=(1400, 900))
        canvas.show()
        QApplication.processEvents()
        mouse(canvas, "press", (20, 880))
        mouse(canvas, "move", (60, 870))
        mouse(canvas, "release", (60, 870))
        before = canvas.camera().copy()
        program = Program(canvas)
        canvas.resize(700, 1000)
        QApplication.processEvents()
        assert program.seen["single"].same(before)  # as it was, not already brought to the new size
        assert canvas.camera().same(kept(before, 1400, 900, 700, 1000))  # once, not twice
        canvas.close()


# ------------------------------------------------------------ the legend of the segments (RF-44)


def test_the_legend_of_the_segments_says_each_colour_while_they_are_shown():
    from dataclasses import replace

    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor

    from ogr_coreblock.ui.view3d import View3DData, overlay

    legend = (("Pullout", "#00a000"), ("Tensile", "#e00000"))
    with _no_vtk():
        plain, canvas = _canvas(), _canvas(data=_data(segment_legend=legend))
        rows = overlay.legend_boxes(canvas.font(), QRectF(0.0, 0.0, 600.0, 400.0), legend)
        assert [r[:2] for r in rows] == list(legend) and not rows[0][2].intersects(rows[1][2].adjusted(0, 1, 0, 0))
        image, without = canvas.render_image(600, 400), plain.render_image(600, 400)
        assert image != without

        def has(picture, colour):
            return any(picture.pixelColor(x, y) == QColor(colour) for x in range(0, 40) for y in range(50, 200))

        assert has(image, "#00a000") and has(image, "#e00000") and not has(without, "#e00000")
        canvas.set_options(replace(canvas.options(), show_segments=False))  # nothing to explain
        assert canvas.render_image(600, 400) == without
        # many rows: other columns, all inside the panel and apart from one another
        many = overlay.legend_boxes(canvas.font(), QRectF(0.0, 0.0, 600.0, 200.0), [("Name", "red")] * 12)
        boxes = [box.adjusted(0.5, 0.5, -0.5, -0.5) for _n, _c, box in many]
        assert len(boxes) == 12 and all(QRectF(0.0, 0.0, 600.0, 200.0).contains(b) for b in boxes)
        assert not any(a.intersects(b) for i, a in enumerate(boxes) for b in boxes[:i])
    for bad in ((("Pullout",),), (("", "red"),), (("Pullout", ""),)):
        try:
            View3DData(segment_legend=bad)
        except ValueError:
            continue
        raise AssertionError(f"the legend {bad!r} was accepted")
