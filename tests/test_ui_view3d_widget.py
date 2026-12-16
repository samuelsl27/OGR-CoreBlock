# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015: the 3D view widget — its commands as actions in the program's menu and in its context
menu (RF-19), what they change (RF-5, RF-6, RF-8, RF-12, RF-22), its controls (RF-1, RF-8) and the
colour legend of a field (RF-3). VTK is not allowed to paint here (put back after each test)."""

from __future__ import annotations

from contextlib import contextmanager

import numpy as np
from ogr_ui.testing import menus
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication, QMainWindow, QMenu

CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


@contextmanager
def _no_vtk():
    from ogr_coreblock.ui.view3d import set_rendering_allowed

    previous = set_rendering_allowed(False)
    try:
        yield
    finally:
        set_rendering_allowed(previous)


def _data(layers=True):
    from ogr_coreblock.ui.view3d import Arrows3D, Block3D, ScalarField3D, Segments3D, Surface3D, View3DData

    blocks = (Block3D("b1", "1", CUBE, CUBE_FACES, direction=(0, -1, 0), draggable=True),
              Block3D("b2", "2", CUBE + [3.0, 0.0, 0.0], CUBE_FACES))
    if not layers:
        return View3DData(blocks=blocks)
    return View3DData(blocks=blocks, surfaces=(Surface3D("rock", "Rock", CUBE * 10 - 5, CUBE_FACES, "#d8c8a8"),),
                      segments=(Segments3D("bolts", "Bolts", [[0, 0, 0]], [[0, 0, 2]], "#00aa00"),),
                      arrows=(Arrows3D("w", "Weight", [[0.5, 0.5, 0.5]], [[0, 0, -1]], "#444444", block="b1"),),
                      fields=(ScalarField3D("u", "Water", "b1", np.arange(6.0), title="Pressure (kPa)"),))


def _widget(data=None, options=None):
    from ogr_coreblock.ui.view3d import View3DWidget

    _app()
    widget = View3DWidget(data=data if data is not None else _data(), options=options)
    widget.resize(700, 500)
    return widget


def _record(widget):
    got = {"options": [], "selection": [], "status": []}
    widget.options_changed.connect(got["options"].append)
    widget.selection_changed.connect(got["selection"].append)
    widget.status_text.connect(got["status"].append)
    return got


def test_every_command_can_be_put_in_the_menu_bar_of_the_program_and_none_is_grey_without_why():
    with _no_vtk():
        for data in (_data(), _data(layers=False)):
            widget = _widget(data)
            window = QMainWindow()
            window.setCentralWidget(widget)
            widget.fill_menu(window.menuBar().addMenu("3D"))
            assert not menus.unreachable(window, widget.actions())
            assert not menus.silent_disabled(window, widget.actions())
        # without layers, their commands are grey and say why (B6)
        actions = widget.actions()
        assert not actions["show_segments"].isEnabled() and actions["show_segments"].statusTip()
        assert not actions["previous_view"].isEnabled() and not actions["hide_block"].isEnabled()


def test_the_context_menu_has_the_same_commands_and_does_not_wait():
    with _no_vtk():
        widget = _widget()
        menu = widget.context_menu()
        assert [a for a in menu.actions() if not a.isSeparator()] == \
            [widget.actions()[k] for group in __import__("ogr_coreblock.ui.view3d.widget", fromlist=["x"]).MENU_GROUPS
             for k in group]
        # right click on a block: it is chosen, so «Hide block» is about it; the menu pops up
        canvas = widget.canvas
        from ogr_coreblock.ui.view3d.camera import project

        rect = canvas.panels()[0][2]
        (x, y), = project(canvas.camera(), np.array([[3.5, 0.5, 0.5]]), rect.width(), rect.height())[0]
        got = _record(widget)
        widget._context_menu(QPointF(x, y).toPoint())
        assert got["selection"] == ["b2"] and widget.actions()["hide_block"].isEnabled()
        popups = [m for m in QApplication.topLevelWidgets() if isinstance(m, QMenu) and m.isVisible()]
        assert popups
        for m in popups:
            m.close()
        widget.actions()["hide_block"].trigger()
        assert widget.options().hidden == ("b2",) and got["options"][-1].hidden == ("b2",)
        assert widget.actions()["show_all_blocks"].isEnabled()
        widget.actions()["show_all_blocks"].trigger()
        assert widget.options().hidden == ()


def test_each_layer_command_changes_its_option_and_says_so():
    with _no_vtk():
        widget = _widget()
        got = _record(widget)
        for key in ("show_context", "show_edges", "show_labels", "show_segments", "show_arrows", "show_fields"):
            action = widget.actions()[key]
            assert action.isChecked()
            action.trigger()
            assert getattr(widget.options(), key) is False and not action.isChecked()
            assert got["options"][-1] == widget.options()
        assert len(got["options"]) == 6
        widget.set_options(widget.options())  # the same options: nothing is emitted
        assert len(got["options"]) == 6


def test_the_view_commands_and_the_four_views():
    with _no_vtk():
        widget = _widget()
        got = _record(widget)
        widget.actions()["view_plan"].trigger()
        assert widget.options().view == "plan" and widget.canvas.camera().direction[2] == -1.0
        assert widget.actions()["previous_view"].isEnabled()
        widget.actions()["previous_view"].trigger()
        assert widget.canvas.camera().view == "perspective"
        widget.actions()["four_views"].trigger()
        assert widget.options().layout == "quad" and widget.actions()["four_views"].isChecked()
        assert len(widget.canvas.panels()) == 4
        widget.actions()["view_side"].trigger()  # from the four: the side alone
        assert (widget.options().layout, widget.options().view) == ("single", "side")
        assert not widget.actions()["four_views"].isChecked()
        camera = widget.canvas.camera()
        camera.scale *= 10.0
        widget.actions()["zoom_fit"].trigger()
        assert widget.canvas.camera().scale < camera.scale / 5.0
        assert [o.layout for o in got["options"]] == ["single", "quad", "single"]


def test_the_slider_separates_the_blocks_and_reset_puts_them_back():
    with _no_vtk():
        widget = _widget()
        got = _record(widget)
        assert not widget.actions()["reset_separation"].isEnabled()
        widget.controls.slider.setValue(40)
        assert widget.options().separation == 0.4 and got["options"][-1].separation == 0.4
        assert widget.controls.separation.value() == 40.0
        offsets = widget.canvas.offsets()
        assert offsets[0][1] < 0.0 and np.allclose(offsets[1], 0.0)  # b2 has no direction
        widget.controls.separation.setValue(-20.0)
        assert widget.options().separation == -0.2 and widget.controls.slider.value() == -20
        assert widget.actions()["reset_separation"].isEnabled()
        widget.actions()["reset_separation"].trigger()
        assert widget.options().separation == 0.0 and widget.controls.slider.value() == 0
        assert not widget.actions()["reset_separation"].isEnabled()
        widget.controls.opacity.setValue(55.0)
        assert widget.options().opacity == 0.55
        # no block that can move: the slider is grey and says why
        still = _widget(_data(layers=False).__class__(blocks=(_data().blocks[1],)))
        assert not still.controls.slider.isEnabled() and still.controls.slider.toolTip()


def test_the_legend_of_a_field_beside_the_view():
    with _no_vtk():
        widget = _widget()
        widget.show()
        assert widget.legend.isVisible() and widget.legend._title == "Pressure (kPa)"
        assert widget.legend.value_range() == (0.0, 5.0)
        widget.actions()["show_fields"].trigger()
        assert not widget.legend.isVisible()
        plain = _widget(_data(layers=False))
        plain.show()
        assert not plain.legend.isVisible()


def test_a_click_and_the_data_tip_reach_the_program():
    from ogr_coreblock.ui.view3d.camera import project

    with _no_vtk():
        widget = _widget()
        got = _record(widget)
        canvas = widget.canvas
        rect = canvas.panels()[0][2]
        (x, y), = project(canvas.camera(), np.array([[3.5, 0.5, 0.5]]), rect.width(), rect.height())[0]
        canvas.selection_changed.emit("b2")
        assert got["selection"] == ["b2"]
        canvas.status_text.emit("FS: 2.00")
        assert got["status"] == ["FS: 2.00"]
        widget.set_selection("b1")
        assert widget.selection() == "b1" and got["selection"] == ["b2"]
        widget.set_block_visible("b1", False)
        assert widget.options().hidden == ("b1",)
        widget.set_block_visible("b1", True)
        assert widget.options().hidden == ()
        widget.set_controls_visible(False)
        assert widget.controls.isHidden()


def test_the_options_go_round_as_a_dictionary():
    from ogr_coreblock.ui.view3d import View3DOptions

    with _no_vtk():
        widget = _widget(options=View3DOptions(layout="quad", opacity=0.6))
        assert widget.options().layout == "quad" and widget.controls.opacity.value() == 60.0
        saved = widget.options().to_dict()
        other = _widget()
        other.set_options(View3DOptions.from_dict(saved))
        assert other.options() == widget.options()


# ------------------------------------------------------------ change of 2026-12-11 (RF-19, RF-23, RF-29, RF-30, RF-33, RF-35)


def test_the_command_of_the_rulers_is_in_the_menus_never_grey_and_says_where_they_are():
    with _no_vtk():
        for data in (_data(), _data(layers=False)):
            widget = _widget(data)
            window = QMainWindow()
            window.setCentralWidget(widget)
            widget.fill_menu(window.menuBar().addMenu("3D"))
            action = widget.actions()["show_rulers"]
            assert action in window.menuBar().actions()[0].menu().actions()
            assert action in widget.context_menu().actions()
            assert not menus.unreachable(window, widget.actions())
            assert action.isEnabled() and action.isCheckable() and not action.isChecked()
            assert "plan" in action.toolTip() and action.statusTip() == action.toolTip()
            got = _record(widget)
            action.trigger()
            assert widget.options().show_rulers and got["options"][-1].show_rulers and action.isChecked()


def test_the_new_signals_and_commands_reach_the_program():
    from ogr_coreblock.ui.view3d import Handle3D, Segments3D, View3DData
    from ogr_coreblock.ui.view3d.camera import standard

    with _no_vtk():
        bolts = Segments3D("bolts", "Bolts", [[1.5, 0.2, 0.5]], [[2.5, 0.2, 0.5]], "red", pickable=True)
        data = View3DData(blocks=_data().blocks, segments=(bolts,), handles=(Handle3D("h", [("bolts", 0, "end")]),))
        widget = _widget(data)
        got = []
        widget.segment_selection_changed.connect(lambda layer, index: got.append(("segment", layer, index)))
        for name in ("handle_moved", "handle_released"):
            getattr(widget, name).connect(lambda key, point, name=name: got.append((name, key)))
        widget.handle_cancelled.connect(lambda key: got.append(("handle_cancelled", key)))
        canvas = widget.canvas
        canvas.segment_selection_changed.emit("bolts", 0)
        canvas.handle_moved.emit("h", np.zeros(3))
        canvas.handle_released.emit("h", np.zeros(3))
        canvas.handle_cancelled.emit("h")
        assert got == [("segment", "bolts", 0), ("handle_moved", "h"), ("handle_released", "h"),
                       ("handle_cancelled", "h")]
        widget.set_segment_selection("bolts", 0)
        assert widget.segment_selection() == ("bolts", 0) and len(got) == 4
        camera = standard("plan", 0.0, CUBE, 700, 500)
        widget.set_camera("single", camera, remember=False)
        assert widget.canvas.camera().view == "plan"
        before = widget.canvas.camera().copy()
        widget.set_data(data, keep_cameras=True)
        assert widget.canvas.camera().same(before)
        assert widget.segment_at(QPointF(-50, -50)) is None


# ------------------------------------------------------------ change of 2026-12-15: every change paints


def _paints(widget, change) -> int:
    """How many times the canvas paints for ``change``, after the events of its turn."""

    QApplication.processEvents()
    before = widget.canvas.paints
    change()
    QApplication.processEvents()
    return widget.canvas.paints - before


def test_every_change_of_the_scene_paints_the_view_once_and_a_hidden_view_does_not_paint():
    """Spec 015, change of 2026-12-15 (request of OGR SupraBlock, its R01-06; OGR InfraBlock, its R01-26):
    after the data, the options, the selection, the chosen segment, the drags put back, a panel
    maximized, a click that chooses a block, a block dragged and Escape in a gesture, the view paints
    again; several changes in a row paint once; a hidden view does not paint."""

    from dataclasses import replace

    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    from ogr_coreblock.ui.view3d import Segments3D, View3DData, View3DOptions
    from ogr_coreblock.ui.view3d.camera import project

    with _no_vtk():
        bolts = Segments3D("bolts", "Bolts", [[1.5, 0.2, 0.5]], [[2.5, 0.2, 0.5]], "red", pickable=True)
        data = View3DData(blocks=_data().blocks, segments=(bolts,))
        widget = _widget(data)
        widget.show()
        QTest.qWaitForWindowExposed(widget)
        canvas = widget.canvas
        options = widget.options()
        assert _paints(widget, lambda: widget.set_data(_data(layers=False))) == 1
        assert _paints(widget, lambda: widget.set_data(data)) == 1
        assert _paints(widget, lambda: widget.set_options(replace(options, opacity=0.6))) == 1
        assert _paints(widget, lambda: widget.set_options(replace(options, show_edges=not options.show_edges))) == 1
        assert _paints(widget, lambda: widget.set_selection("b2")) == 1
        assert _paints(widget, lambda: widget.set_segment_selection("bolts", 0)) == 1
        assert _paints(widget, lambda: widget.set_selection(None)) == 1
        assert _paints(widget, canvas.reset_drags) == 1
        widget.set_options(replace(options, layout="quad"))
        assert _paints(widget, lambda: canvas.maximize("plan")) == 1
        widget.set_options(options)

        def several():
            widget.set_selection("b1")
            widget.set_options(replace(options, opacity=0.5, separation=0.4))
            widget.set_data(data)

        assert _paints(widget, several) == 1  # Qt joins the requests of one turn

        def point_of(centre):
            rect = canvas.panels()[0][2]
            (x, y), = project(canvas.camera(), np.array([centre]), rect.width(), rect.height())[0]
            return QPoint(round(rect.left() + x), round(rect.top() + y))

        b1, b2 = point_of([0.5, 0.0, 0.5]), point_of([3.5, 0.5, 0.5])
        widget.set_selection(None)
        assert canvas.block_at(QPointF(b2)) is not None
        assert _paints(widget, lambda: QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, b2)) == 1
        assert widget.selection() == "b2"

        assert canvas.block_at(QPointF(b1)) is not None
        QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, b1)
        drags = canvas.offsets().copy()
        moved = _paints(widget, lambda: QTest.mouseMove(canvas, b1 + QPoint(0, 40)))
        assert canvas._gesture is not None and canvas._gesture["mode"] == "drag"
        assert moved == 1 and not np.array_equal(canvas.offsets(), drags)  # the block moves on the screen
        assert _paints(widget, lambda: QTest.keyClick(canvas, Qt.Key_Escape)) == 1  # put back (RF-20)
        assert np.array_equal(canvas.offsets(), drags)
        QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, b1)

        widget.hide()
        assert _paints(widget, lambda: widget.set_options(replace(options, opacity=0.8))) == 0
        assert _paints(widget, lambda: widget.set_selection("b1")) == 0
        widget.close()


def test_zoom_to_fit_frames_the_block_and_zoom_to_fit_all_the_surroundings_too():
    # change of 2026-12-16 (RF-19, RF-39)
    from ogr_ui import i18n

    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.camera import project
    from ogr_coreblock.ui.view3d.widget import MENU_GROUPS

    def rock_out(widget):
        canvas = widget.canvas
        rect = canvas.panels()[0][2]
        rock = widget.data().surfaces[0].vertices
        xy, _ = project(canvas.camera(), rock, rect.width(), rect.height())
        return bool(((xy[:, 0] < -0.5) | (xy[:, 0] > rect.width() + 0.5) | (xy[:, 1] < -0.5)
                     | (xy[:, 1] > rect.height() + 0.5)).any())

    with _no_vtk():
        widget = _widget(options=View3DOptions(view="front"))
        actions = widget.actions()
        assert ("zoom_fit", "zoom_fit_all") == next(g for g in MENU_GROUPS if "zoom_fit" in g)[:2]
        assert actions["zoom_fit_all"] in widget.context_menu().actions()
        got = _record(widget)
        assert rock_out(widget)
        actions["zoom_fit_all"].trigger()
        assert not rock_out(widget) and widget.options().frame == "all" and got["options"][-1].frame == "all"
        actions["zoom_fit"].trigger()
        assert rock_out(widget) and widget.options().frame == "blocks" and got["options"][-1].frame == "blocks"
        # grey with the reason: the surroundings hidden, or none in the view (B6)
        assert actions["zoom_fit_all"].isEnabled()
        widget.set_options(replace_options(widget.options(), show_context=False))
        assert not actions["zoom_fit_all"].isEnabled() and actions["zoom_fit_all"].statusTip()
        widget = _widget(_data(layers=False))
        assert not widget.actions()["zoom_fit_all"].isEnabled() and widget.actions()["zoom_fit_all"].statusTip()
        # its text in the language chosen
        previous = i18n.current_language()
        try:
            i18n.set_language("es")
            assert widget.actions()["zoom_fit_all"].text() == "Encuadrar todo"
            assert widget.actions()["zoom_fit"].text() == "Encuadrar"
        finally:
            i18n.set_language(previous)


def replace_options(options, **changes):
    from dataclasses import replace

    return replace(options, **changes)
