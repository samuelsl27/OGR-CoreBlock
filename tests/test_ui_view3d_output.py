# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 015: the 3D view as an image (RF-13) and how fast it paints («Rendimiento»). Skipped where VTK
cannot paint off screen (spec 001, RF-16)."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import numpy as np
from _view3d import cutting, require_graphics_card, require_opengl
from PySide6.QtCore import QPoint
from PySide6.QtGui import QColor, QGuiApplication, QImage
from PySide6.QtWidgets import QApplication

TIMED = ("test_the_first_picture_in_less_than_a_second",
         "test_turning_two_hundred_blocks_runs_at_thirty_images_a_second_or_more",
         "test_turning_two_thousand_blocks_runs_at_fifteen_images_a_second_or_more",
         "test_separating_two_hundred_blocks_takes_less_than_a_tenth_of_a_second",
         # change of 2026-12-11
         "test_dragging_a_handle_with_snapping_runs_at_thirty_images_a_second_or_more",
         "test_the_segment_under_the_cursor_among_two_thousand_in_less_than_five_milliseconds",
         # change of 2026-12-29: cut to the view, as on a Mac
         "test_turning_two_hundred_blocks_cut_to_the_view_runs_at_thirty_images_a_second_or_more",
         "test_turning_two_thousand_blocks_cut_to_the_view_runs_at_fifteen_images_a_second_or_more")

CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
SIZE = (1366, 768)


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _widget(data, size=(600, 400)):
    from ogr_coreblock.ui.view3d import View3DOptions, View3DWidget

    _app()
    widget = View3DWidget(data=data, options=View3DOptions(view="front"))
    widget.resize(*size)
    return widget


def _one_block():
    from ogr_coreblock.ui.view3d import Block3D, View3DData

    return View3DData(blocks=(Block3D("b", "1", CUBE, CUBE_FACES, colour="#ff0000"),), title="FS: 0.99")


def _many(n, seed=15):
    """n blocks of 12 faces (dodecahedra) in a box, and a context surface of about 5000 triangles."""

    import pyvista as pv

    from ogr_coreblock.ui.view3d import Block3D, Surface3D, View3DData

    rng = np.random.default_rng(seed)
    dodecahedron = pv.Dodecahedron()
    faces, k = [], 0
    raw = dodecahedron.faces
    while k < len(raw):
        faces.append(tuple(int(i) for i in raw[k + 1:k + 1 + raw[k]]))
        k += raw[k] + 1
    side = int(np.ceil(n ** (1.0 / 3.0)))
    blocks = []
    for b in range(n):
        centre = np.array([b % side, (b // side) % side, b // (side * side)], float) * 3.0
        blocks.append(Block3D(f"b{b}", str(b + 1), dodecahedron.points * rng.uniform(0.6, 1.2) + centre,
                              tuple(faces), direction=(0.0, -1.0, -1.0), tip=f"FS: {rng.uniform(0.5, 3):.2f}"))
    sphere = pv.Sphere(radius=3.0 * side, center=(1.5 * side,) * 3, theta_resolution=71, phi_resolution=37)
    tris = sphere.faces.reshape(-1, 4)[:, 1:]
    surface = Surface3D("rock", "Rock", np.asarray(sphere.points), tuple(map(tuple, tris)), "#d8c8a8")
    return View3DData(blocks=tuple(blocks), surfaces=(surface,), front_trend=30.0)


def test_the_png_has_the_size_asked_and_what_is_drawn_over_the_picture():
    require_opengl()
    widget = _widget(_one_block())
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "view.png"
        widget.save_image(path, 900, 500)
        image = QImage(str(path))
    assert (image.width(), image.height()) == (900, 500)
    centre = QColor(image.pixel(450, 250))
    assert centre.red() > 220 and centre.green() < 40 and centre.blue() < 40  # the block
    background = QColor(image.pixel(450, 490))
    # the view cube in the top right corner is there
    cube = [QColor(image.pixel(900 - 48 + dx, 48 + dy)) for dx in range(-10, 11, 5) for dy in range(-10, 11, 5)]
    assert any(c != background for c in cube)


def test_a_transparent_png_has_no_background_but_keeps_the_block_and_the_cube():
    require_opengl()
    widget = _widget(_one_block())
    image = widget.render_image(600, 400, transparent=True)
    assert image.hasAlphaChannel()
    assert QColor.fromRgba(image.pixel(300, 395)).alpha() == 0
    assert QColor.fromRgba(image.pixel(300, 200)).alpha() == 255
    cube = [QColor.fromRgba(image.pixel(600 - 48 + dx, 48 + dy)).alpha() for dx in range(-10, 11, 5)
            for dy in range(-10, 11, 5)]
    assert max(cube) == 255
    assert QColor.fromRgba(widget.render_image(600, 400).pixel(300, 395)).alpha() == 255


def test_another_extension_is_a_value_error():
    widget = _widget(_one_block())
    for name in ("view.jpg", "view.svg", "view"):
        try:
            widget.save_image(Path(tempfile.gettempdir()) / name, 100, 100)
        except ValueError:
            continue
        raise AssertionError(f"{name} must be a ValueError")


def test_copy_puts_the_view_on_the_clipboard():
    widget = _widget(_one_block())
    clipboard = QGuiApplication.clipboard()
    previous = QImage(clipboard.image())
    try:
        widget.copy_to_clipboard()
        image = clipboard.image()
        assert (image.width(), image.height()) == (widget.canvas.width(), widget.canvas.height())
    finally:
        clipboard.setImage(previous) if not previous.isNull() else clipboard.clear()


# ------------------------------------------------------------ «Rendimiento» (the best of three, at 1366 × 768)


def _best(fn, runs=3) -> float:
    best = float("inf")
    for _ in range(runs):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best


def test_the_first_picture_in_less_than_a_second():
    require_graphics_card()
    data = _many(200)

    def first():
        widget = _widget(data, SIZE)
        widget.show()
        QApplication.processEvents()  # the first paint of a window shown
        assert widget.canvas.paints >= 1 and not widget.canvas.rendering_failed()
        widget.hide()
        widget.deleteLater()

    assert _best(first) < 1.0


def _turning(data, layout="single", closer=1.0) -> float:
    """The median time of a step of turning the view, of 30, with its picture; ``closer`` times nearer than framed."""

    from dataclasses import replace

    from ogr_coreblock.ui.view3d.camera import zoom

    widget = _widget(data, SIZE)
    widget.set_options(replace(widget.options(), layout=layout))
    widget.show()
    QApplication.processEvents()
    canvas = widget.canvas
    if closer != 1.0:
        for key, _, _ in canvas.panels():
            canvas.set_camera(key, zoom(canvas.camera(key), closer))
        canvas.repaint()
    assert canvas.paints >= 1
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    def send(kind, x):
        pos = QPointF(x, 700.0)
        event = QMouseEvent(kind, pos, QPointF(canvas.mapToGlobal(QPoint(int(x), 700))),
                            Qt.LeftButton if kind != QEvent.MouseMove else Qt.NoButton,
                            Qt.LeftButton, Qt.NoModifier)
        QApplication.sendEvent(canvas, event)

    send(QEvent.MouseButtonPress, 10.0)
    steps = []
    for k in range(30):
        start = time.perf_counter()
        send(QEvent.MouseMove, 20.0 + 4 * k)
        canvas.repaint()
        steps.append(time.perf_counter() - start)
    send(QEvent.MouseButtonRelease, 140.0)
    assert canvas.paints >= 31
    return float(np.median(steps))


def test_turning_two_hundred_blocks_runs_at_thirty_images_a_second_or_more():
    require_graphics_card()
    assert min(_turning(_many(200)) for _ in range(3)) < 1.0 / 30.0


def test_turning_two_thousand_blocks_runs_at_fifteen_images_a_second_or_more():
    require_graphics_card()
    assert min(_turning(_many(2000)) for _ in range(3)) < 1.0 / 15.0


def test_turning_two_hundred_blocks_cut_to_the_view_runs_at_thirty_images_a_second_or_more():
    require_graphics_card()  # RF-50: what a Mac does, timed here
    with cutting():
        for closer in (1.0, 1.5):  # framed, and with the blocks leaving the view: more to cut
            assert min(_turning(_many(200), closer=closer) for _ in range(3)) < 1.0 / 30.0, closer


def test_turning_two_thousand_blocks_cut_to_the_view_runs_at_fifteen_images_a_second_or_more():
    require_graphics_card()
    with cutting():
        assert min(_turning(_many(2000)) for _ in range(3)) < 1.0 / 15.0


def test_separating_two_hundred_blocks_takes_less_than_a_tenth_of_a_second():
    require_graphics_card()
    widget = _widget(_many(200), SIZE)
    widget.show()
    QApplication.processEvents()
    values = iter(range(5, 100, 5))

    def step():
        paints = widget.canvas.paints
        widget.controls.slider.setValue(next(values))
        widget.canvas.repaint()
        assert widget.canvas.paints == paints + 1

    assert _best(step) < 0.1


# ------------------------------------------------------------ change of 2026-12-11: «Rendimiento»


def _many_with_bolts(n_blocks=200, n_bolts=2000):
    """``_many`` with 2000 bolts that can be chosen, a data tip each, and a handle at the head of the first
    that slides on the rock and snaps to the three classes of vertices."""

    from dataclasses import replace

    from ogr_coreblock.ui.view3d import Handle3D, Segments3D

    data = _many(n_blocks)
    rng = np.random.default_rng(7)
    starts = rng.uniform(0.0, 15.0, (n_bolts, 3))
    starts[0] = (7.5, 7.5, 7.5)
    bolts = Segments3D("bolts", "Bolts", starts, starts + [0.0, 0.0, 1.5], "#008800", pickable=True,
                       tips=tuple(f"Bolt {k + 1}" for k in range(n_bolts)))
    handle = Handle3D("head", [("bolts", 0, "start"), ("bolts", 0, "end")], constraint="surface", surface="rock",
                      snap=("blocks", "surfaces", "segments"))
    return replace(data, segments=(bolts,), handles=(handle,))


def test_dragging_a_handle_with_snapping_runs_at_thirty_images_a_second_or_more():
    require_graphics_card()
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    from ogr_coreblock.ui.view3d.camera import project

    widget = _widget(_many_with_bolts(), SIZE)
    widget.show()
    QApplication.processEvents()
    canvas = widget.canvas
    rect = canvas.panels()[0][2]
    (x, y), = project(canvas.camera(), canvas.handle_point(canvas.data().handles[0])[None], rect.width(),
                      rect.height())[0]

    def send(kind, px, py):
        pos = QPointF(px, py)
        QApplication.sendEvent(canvas, QMouseEvent(kind, pos, QPointF(canvas.mapToGlobal(pos.toPoint())),
                                                   Qt.LeftButton if kind != QEvent.MouseMove else Qt.NoButton,
                                                   Qt.LeftButton, Qt.NoModifier))

    def drag() -> float:
        send(QEvent.MouseButtonPress, x, y)
        steps = []
        for k in range(1, 31):
            start = time.perf_counter()
            send(QEvent.MouseMove, x + 3.0 * k, y + 1.0 * k)
            canvas.repaint()
            steps.append(time.perf_counter() - start)
        send(QEvent.MouseButtonRelease, x + 90.0, y + 30.0)
        return float(np.median(steps))

    moved = []
    canvas.handle_moved.connect(lambda key, point: moved.append(key))
    assert min(drag() for _ in range(3)) < 1.0 / 30.0
    assert moved  # the handle did move


def test_the_segment_under_the_cursor_among_two_thousand_in_less_than_five_milliseconds():
    from PySide6.QtCore import QPointF

    from ogr_coreblock.ui.view3d import set_rendering_allowed
    from ogr_coreblock.ui.view3d.camera import project

    allowed = set_rendering_allowed(False)
    try:
        widget = _widget(_many_with_bolts(), SIZE)
        canvas = widget.canvas
        rect = canvas.panels()[0][2]
        bolts = canvas.data().segments[0]
        (x, y), = project(canvas.camera(), ((bolts.starts[0] + bolts.ends[0]) / 2.0)[None], rect.width(),
                          rect.height())[0]
        assert _best(lambda: canvas.segment_at(QPointF(x, y)), runs=5) < 0.005
    finally:
        set_rendering_allowed(allowed)
