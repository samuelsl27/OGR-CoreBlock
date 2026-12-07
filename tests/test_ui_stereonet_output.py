# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014: the stereonet as an image (RF-15) and how fast it paints and drags («Rendimiento»)."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

TIMED = ("test_twenty_planes_fifty_intersections_and_ten_thousand_poles_in_less_than_a_tenth_of_a_second",
         "test_a_drag_with_twenty_planes_runs_at_thirty_images_a_second_or_more")


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _data(planes=3, intersections=1, poles=0):
    from ogr_coreblock.ui.stereonet import StereoCloud, StereoIntersection, StereonetData, StereoPlane

    rng = np.random.default_rng(14)
    items = tuple(StereoPlane(f"j{k}", f"J{k}", float(rng.uniform(10, 85)), float(rng.uniform(0, 360)),
                              "#1f77b4", editable=(k == 0), failed=(k == 1)) for k in range(planes))
    pairs = [(a, b) for a in range(planes) for b in range(a + 1, planes)][:intersections]
    crossing = tuple(StereoIntersection(f"i{a}_{b}", (f"j{a}", f"j{b}"), failed=(a == 0)) for a, b in pairs)
    clouds = (StereoCloud("cloud", "Samples", rng.uniform(0, 90, poles), rng.uniform(0, 360, poles), "#888888"),) \
        if poles else ()
    return StereonetData(planes=items, intersections=crossing, clouds=clouds, failures_computed=True)


def _canvas(data):
    from ogr_coreblock.ui.stereonet.canvas import StereonetCanvas

    _app()
    canvas = StereonetCanvas()
    canvas.resize(800, 800)
    canvas.set_data(data)
    return canvas


def test_the_png_has_the_size_and_the_resolution_asked_and_the_legend():
    canvas = _canvas(_data())
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "net.png"
        canvas.save_image(path, 1500, 900, dpi=300)
        image = QImage(str(path))
    assert (image.width(), image.height()) == (1500, 900)
    assert abs(image.dotsPerMeterX() * 0.0254 - 300.0) < 0.5 and abs(image.dotsPerMeterY() * 0.0254 - 300.0) < 0.5
    small = canvas.render_image(640, 400)
    assert (small.width(), small.height()) == (640, 400)
    # with the legend and without it the pictures differ: the legend is in the image
    from ogr_coreblock.ui.stereonet import StereonetOptions

    wide = canvas.render_image(1600, 700)
    canvas.set_options(StereonetOptions(legend=False))
    plain = canvas.render_image(1600, 700)  # held: its bits are read in place
    assert bytes(plain.constBits()) != bytes(wide.constBits())


def test_the_svg_is_an_svg_of_the_size_asked_with_the_texts():
    canvas = _canvas(_data())
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "net.svg"
        canvas.save_image(path, 1600, 700)
        body = path.read_text(encoding="utf-8")
    assert body.lstrip().startswith("<?xml") and "<svg" in body
    assert 'width="' in body and "viewBox=\"0 0 1600 700\"" in body
    assert "<title>Stereonet</title>" in body and ">Planes<" in body


def test_another_extension_is_a_value_error():
    canvas = _canvas(_data())
    for name in ("net.jpg", "net"):
        try:
            canvas.save_image(Path(tempfile.gettempdir()) / name, 100, 100)
        except ValueError as exc:
            assert ".png or .svg" in str(exc)
        else:
            raise AssertionError(f"{name}: ValueError expected")


def _best_of_three(work) -> float:
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best


def test_twenty_planes_fifty_intersections_and_ten_thousand_poles_in_less_than_a_tenth_of_a_second():
    """«Rendimiento»: from new data to the painted net, 800 × 800 px."""

    data = _data(planes=20, intersections=50, poles=10 ** 4)
    canvas = _canvas(data)
    canvas.render_image(800, 800)  # the first paint loads the fonts

    def paint():
        canvas.set_data(data)
        canvas.render_image(800, 800)

    took = _best_of_three(paint)
    assert took < 0.1, f"{took * 1000:.0f} ms"


def test_a_drag_with_twenty_planes_runs_at_thirty_images_a_second_or_more():
    """«Rendimiento»: 30 steps of a drag of a pole, each with its painting, in less than a second."""

    from ogr_coreblock.orientation import plane_normal, project

    data = _data(planes=20, intersections=50, poles=10 ** 4)
    canvas = _canvas(data)
    canvas.render_image(800, 800)
    layout = canvas.current_layout()
    plane = data.planes[0]
    start = project(plane_normal(plane.dip, plane.dip_direction).vector).point[0]
    path = [canvas.to_pixels(start + np.array([0.01 * k, -0.005 * k]), layout) for k in range(1, 31)]

    def drag():
        canvas.set_data(data)
        canvas._drag = dict(key=plane.key, part="pole", original=(plane.dip, plane.dip_direction),
                            normal=plane_normal(plane.dip, plane.dip_direction).vector[0], moved=True)
        for x, y in path:
            canvas.drag_to(QPointF(x, y))
            canvas.render_image(800, 800)
        canvas._drag = None

    took = _best_of_three(drag)
    assert took < 1.0, f"{took * 1000:.0f} ms for 30 steps"
