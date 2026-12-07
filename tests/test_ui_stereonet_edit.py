# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014: reading and editing on the canvas with the mouse and the keyboard, off screen.

RF-10 (the text for the status bar), RF-11 (dragging a pole or a great circle, by degrees or free
with Ctrl), RF-13 (Escape cancels the drag and only the drag), RF-14 (a click sends the key), RF-6
(the legend moves).
"""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout

from ogr_coreblock.orientation import line_vector, plane_normal, project


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _data():
    from ogr_coreblock.ui.stereonet import StereoIntersection, StereonetData, StereoPlane

    return StereonetData(planes=(StereoPlane("j1", "J1", 45.0, 125.0, "#2ca02c"),
                                 StereoPlane("j3", "J3", 30.0, 185.0, "#9467bd", editable=True)),
                         intersections=(StereoIntersection("i13", ("j1", "j3")),))


def _canvas(parent=None):
    from ogr_coreblock.ui.stereonet.canvas import StereonetCanvas

    _app()
    canvas = StereonetCanvas(parent)
    canvas.resize(1400, 700)
    canvas.set_data(_data())
    return canvas


def mouse(widget, kind, pos, button=Qt.LeftButton, modifiers=Qt.NoModifier):
    """Send one mouse event: ``kind`` is "press", "move" or "release"."""

    types = {"press": QEvent.MouseButtonPress, "move": QEvent.MouseMove, "release": QEvent.MouseButtonRelease}
    pos = QPointF(*pos)
    held = Qt.NoButton if kind == "release" else button
    event = QMouseEvent(types[kind], pos, QPointF(widget.mapToGlobal(pos.toPoint())),
                        Qt.NoButton if kind == "move" else button, held, modifiers)
    QApplication.sendEvent(widget, event)


def key(widget, which) -> bool:
    event = QKeyEvent(QEvent.KeyPress, which, Qt.NoModifier)
    QApplication.sendEvent(widget, event)
    return event.isAccepted()


def _pixel(canvas, disc_point):
    return tuple(canvas.to_pixels(np.asarray(disc_point), canvas.current_layout()))


def _pole(dip, dd):
    return project(plane_normal(dip, dd).vector).point[0]


def _record(canvas):
    got = {"moving": [], "edited": [], "clicked": [], "status": []}
    canvas.plane_moving.connect(lambda k, d, a: got["moving"].append((k, d, a)))
    canvas.plane_edited.connect(lambda k, d, a: got["edited"].append((k, d, a)))
    canvas.item_clicked.connect(lambda k: got["clicked"].append(k))
    canvas.status_text.connect(lambda t: got["status"].append(t))
    return got


def test_dragging_a_pole_moves_its_plane_and_its_intersections_by_degrees():
    canvas = _canvas()
    got = _record(canvas)
    before = canvas.scene().intersection_points.copy()
    start = _pixel(canvas, _pole(30.0, 185.0))
    target = _pole(52.3, 200.4)
    mouse(canvas, "press", start)
    for t in np.linspace(0.0, 1.0, 6)[1:]:
        mouse(canvas, "move", _pixel(canvas, (1 - t) * _pole(30.0, 185.0) + t * target))
    mouse(canvas, "release", _pixel(canvas, target))
    plane = canvas.data().plane("j3")
    assert (plane.dip, plane.dip_direction) == (52.0, 200.0), plane  # to the degree (RF-11)
    assert got["edited"] == [("j3", 52.0, 200.0)]
    assert got["moving"] and got["moving"][-1] == ("j3", 52.0, 200.0)
    assert got["status"][-1] == "J3 52/200"  # the orientation while it moves
    assert not np.allclose(canvas.scene().intersection_points, before)
    assert got["clicked"] == []


def test_with_ctrl_the_drag_has_no_step():
    canvas = _canvas()
    got = _record(canvas)
    start = _pixel(canvas, _pole(30.0, 185.0))
    target = _pole(52.3, 200.4)
    mouse(canvas, "press", start)
    mouse(canvas, "move", _pixel(canvas, target), modifiers=Qt.ControlModifier)
    mouse(canvas, "release", _pixel(canvas, target), modifiers=Qt.ControlModifier)
    plane = canvas.data().plane("j3")
    # the pixel the target falls on is within half a pixel: a fraction of a degree here
    assert abs(plane.dip - 52.3) < 0.3 and abs(plane.dip_direction - 200.4) < 0.3, plane
    assert plane.dip != round(plane.dip) and got["edited"][0][1] == plane.dip


def test_dragging_the_great_circle_puts_it_through_the_cursor():
    canvas = _canvas()
    _record(canvas)
    scene = canvas.scene()
    layout = canvas.current_layout()
    curve = canvas.to_pixels(scene.plane_curves[1], layout)
    curve = curve[np.isfinite(curve[:, 0])]
    start = curve[len(curve) // 2]
    end = (start[0] + 40.0, start[1] - 30.0)
    mouse(canvas, "press", start)
    mouse(canvas, "move", (start[0] + 20.0, start[1] - 15.0), modifiers=Qt.ControlModifier)
    mouse(canvas, "move", end, modifiers=Qt.ControlModifier)
    mouse(canvas, "release", end, modifiers=Qt.ControlModifier)
    plane = canvas.data().plane("j3")
    from ogr_coreblock.orientation import unproject

    line = unproject(canvas.to_disc(np.array(end), canvas.current_layout())).vector[0]
    assert abs(np.dot(plane_normal(plane.dip, plane.dip_direction).vector[0], line)) < 1e-9


def test_escape_puts_the_plane_back_and_leaves_the_dialog_open():
    _app()
    dialog = QDialog()
    QVBoxLayout(dialog)
    canvas = _canvas(dialog)
    dialog.layout().addWidget(canvas)
    dialog.resize(1400, 700)
    dialog.show()
    got = _record(canvas)
    start = _pixel(canvas, _pole(30.0, 185.0))
    mouse(canvas, "press", start)
    mouse(canvas, "move", _pixel(canvas, _pole(60.0, 150.0)))
    assert canvas.data().plane("j3").dip == 60.0
    assert key(canvas, Qt.Key_Escape)  # taken by the drag
    plane = canvas.data().plane("j3")
    assert (plane.dip, plane.dip_direction) == (30.0, 185.0)
    assert got["moving"][-1] == ("j3", 30.0, 185.0)
    assert dialog.isVisible()
    mouse(canvas, "release", _pixel(canvas, _pole(60.0, 150.0)))
    assert got["edited"] == [] and canvas.data().plane("j3").dip == 30.0
    # without a drag, Escape goes on to the dialog, which closes as always (B8)
    canvas.setFocus()
    QApplication.sendEvent(canvas, QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
    assert not dialog.isVisible()


def test_a_plane_that_is_not_editable_does_not_move_and_a_click_sends_the_key():
    canvas = _canvas()
    got = _record(canvas)
    start = _pixel(canvas, _pole(45.0, 125.0))
    mouse(canvas, "press", start)
    mouse(canvas, "move", (start[0] + 30.0, start[1] + 30.0))
    mouse(canvas, "release", (start[0] + 30.0, start[1] + 30.0))
    assert canvas.data().plane("j1").dip == 45.0 and got["edited"] == [] and got["moving"] == []
    mouse(canvas, "press", start)
    mouse(canvas, "release", start)
    assert got["clicked"] == ["j1"]
    crossing = _pixel(canvas, canvas.scene().intersection_points[0])
    mouse(canvas, "press", crossing)
    mouse(canvas, "release", crossing)
    editable = _pixel(canvas, _pole(30.0, 185.0))
    mouse(canvas, "press", editable)
    mouse(canvas, "move", (editable[0] + 1.0, editable[1]))  # within the slop: still a click
    mouse(canvas, "release", (editable[0] + 1.0, editable[1]))
    assert got["clicked"] == ["j1", "i13", "j3"] and got["edited"] == []


def test_the_status_text_follows_the_cursor_and_is_empty_outside():
    canvas = _canvas()
    got = _record(canvas)
    mouse(canvas, "move", _pixel(canvas, project(line_vector(250.0, 30.0).vector).point[0]))
    assert got["status"][-1] == "Plane (dip/dip direction): 60.0/70.0  ·  Line (trend/plunge): 250.0/30.0"
    mouse(canvas, "move", _pixel(canvas, _pole(45.0, 125.0)))
    assert got["status"][-1].startswith("J1 45/125  ·  Plane"), got["status"][-1]
    mouse(canvas, "move", _pixel(canvas, (0.0, 1.1)))
    assert got["status"][-1] == ""
    mouse(canvas, "move", _pixel(canvas, (0.1, 0.1)))
    QApplication.sendEvent(canvas, QEvent(QEvent.Leave))
    assert got["status"][-1] == ""


def test_the_legend_moves_when_dragged():
    canvas = _canvas()
    before = canvas.current_layout().legend_rect
    grab = (before.center().x(), before.center().y())
    mouse(canvas, "press", grab)
    mouse(canvas, "move", (grab[0] - 25.0, grab[1] + 40.0))
    mouse(canvas, "release", (grab[0] - 25.0, grab[1] + 40.0))
    after = canvas.current_layout().legend_rect
    assert abs(after.left() - (before.left() - 25.0)) < 1e-9 and abs(after.top() - (before.top() + 40.0)) < 1e-9
    assert canvas.data().plane("j3").dip == 30.0  # nothing else moved
