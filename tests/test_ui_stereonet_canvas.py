# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014: the canvas of the stereonet, painted off screen.

RF-1 to RF-6 and RF-21: what is painted (read back from an SVG, whose texts are text, and from the
pixels of a PNG); RF-16: the colours of each theme of OGR-GUI; the requirement «Exactitud»: the
transform from the disc of spec 003 to the pixels and back.
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

import numpy as np
from ogr_ui import i18n
from ogr_ui.themes import apply_theme, current_theme, theme_color
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _data(failures_computed=True, **kw):
    from ogr_coreblock.ui.stereonet import (
        StereoFamily,
        StereoIntersection,
        StereoLine,
        StereonetData,
        StereoPlane,
    )

    planes = kw.get("planes", (
        StereoPlane("j1", "J1", 45.0, 125.0, "#2ca02c", family="s1", failed=True, failures=("Wedge - Failed",)),
        StereoPlane("j2", "J2", 70.0, 225.0, "#1f77b4"),
        StereoPlane("j3", "J3", 30.0, 185.0, "#9467bd", editable=True),
    ))
    return StereonetData(
        planes=planes,
        intersections=kw.get("intersections", (StereoIntersection("i12", ("j1", "j2")),)),
        lines=kw.get("lines", (StereoLine("t", "Tunnel", 45.0, 0.0, "#444444", trace="radius"),)),
        families=kw.get("families", (StereoFamily("s1", "Set 1", "#ff7f0e"),)),
        failures_computed=failures_computed,
    )


def _canvas(data=None, options=None, size=(1400, 700)):
    from ogr_coreblock.ui.stereonet.canvas import StereonetCanvas

    _app()
    canvas = StereonetCanvas()
    canvas.resize(*size)
    canvas.set_data(_data() if data is None else data)
    if options is not None:
        canvas.set_options(options)
    return canvas


def svg_texts(canvas, width=1400, height=700) -> list:
    """The texts the canvas paints, read from the SVG it writes (RF-15 gives the SVG)."""

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "net.svg"
        canvas.save_image(path, width, height)
        body = path.read_text(encoding="utf-8")
    return [re.sub(r"\s+", " ", t).strip() for t in re.findall(r"<text[^>]*>(.*?)</text>", body, flags=re.S)]


def _near(image, x, y, colour: str, radius=9, tol=60) -> bool:
    target = QColor(colour)
    for i in range(int(x) - radius, int(x) + radius + 1):
        for j in range(int(y) - radius, int(y) + radius + 1):
            if 0 <= i < image.width() and 0 <= j < image.height():
                c = QColor(image.pixel(i, j))
                if abs(c.red() - target.red()) + abs(c.green() - target.green()) + abs(c.blue() - target.blue()) < tol:
                    return True
    return False


# ------------------------------------------------------------ T6: layout, transform, painting


def test_pixels_and_disc_go_and_come_back():
    canvas = _canvas()
    layout = canvas.current_layout()
    rng = np.random.default_rng(1)
    disc = rng.uniform(-1.2, 1.2, (100, 2))
    pixels = canvas.to_pixels(disc, layout)
    back = canvas.to_disc(pixels, layout)
    assert np.allclose(back, disc, atol=1e-12)
    # North up, East right: (0, 1) is straight above the centre, (1, 0) to its right
    top = canvas.to_pixels([0.0, 1.0], layout)
    right = canvas.to_pixels([1.0, 0.0], layout)
    assert abs(top[0] - layout.centre.x()) < 1e-9 and abs(layout.centre.y() - top[1] - layout.radius) < 1e-9
    assert abs(right[0] - layout.centre.x() - layout.radius) < 1e-9


def test_what_is_hit_is_where_spec_003_puts_it():
    """«Exactitud»: the pixel of an element is the projection of spec 003 through the transform, so
    the element is found exactly there and not 7 px away."""

    from ogr_coreblock.orientation import plane_normal, project

    canvas = _canvas()
    layout = canvas.current_layout()
    pole = canvas.to_pixels(project(plane_normal(30.0, 185.0).vector).point[0], layout)
    assert canvas.hit(QPointF(*pole)) == ("pole", "j3")
    assert canvas.hit(QPointF(pole[0] + 7.5, pole[1])) != ("pole", "j3")
    scene = canvas.scene()
    point = canvas.to_pixels(scene.intersection_points[0], layout)
    assert canvas.hit(QPointF(*point)) == ("intersection", "i12")
    curve = canvas.to_pixels(scene.plane_curves[1], layout)
    middle = curve[np.isfinite(curve[:, 0])][40]
    assert canvas.hit(QPointF(*middle)) == ("plane", "j2")
    assert canvas.hit(QPointF(layout.centre.x(), layout.centre.y() - 0.98 * layout.radius)) is None


def test_the_net_has_its_border_letters_and_caption():
    canvas = _canvas()
    texts = svg_texts(canvas)
    for letter in ("N", "E", "S", "W"):
        assert letter in texts, texts
    assert "Equal angle · Lower hemisphere" in texts, texts
    from ogr_coreblock.ui.stereonet import StereonetOptions

    canvas.set_options(StereonetOptions(method="equal_area", hemisphere="upper"))
    assert "Equal area · Upper hemisphere" in svg_texts(canvas)


def test_in_spanish_west_is_o():
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        texts = svg_texts(_canvas())
        assert "O" in texts and "W" not in texts, texts
        assert "Igual ángulo · Hemisferio inferior" in texts, texts
        assert "Planos" in texts and "Buzamiento (°)" in texts, texts
    finally:
        i18n.set_language(previous)


def test_planes_and_named_lines_have_their_labels():
    texts = svg_texts(_canvas())
    for label in ("J1 45/125", "J2 70/225", "J3 30/185", "Tunnel 45/0"):
        assert label in texts, texts


def test_an_empty_net_says_what_to_do():
    from ogr_coreblock.ui.stereonet import StereonetData

    canvas = _canvas(StereonetData())
    texts = svg_texts(canvas)
    assert "Add joints to see them here" in texts, texts
    assert "Planes" not in texts  # no legend without data
    assert "Add joints to see them here" not in svg_texts(_canvas())


def test_the_background_and_the_failures_take_the_colours_of_the_theme():
    from ogr_coreblock.orientation import plane_normal, project
    from ogr_coreblock.ui.colours import state_colour
    from ogr_coreblock.ui.stereonet import StereonetOptions

    app = _app()
    previous = current_theme(app)
    try:
        for theme in ("light", "dark"):
            apply_theme(app, theme)
            canvas = _canvas(size=(600, 600))
            image = canvas.render_image(600, 600)
            assert QColor(image.pixel(3, 3)) == QColor(theme_color("canvas_bg", theme))
            layout = canvas.layout_in(QRectF(0, 0, 600, 600), image)
            pole = canvas.to_pixels(project(plane_normal(45.0, 125.0).vector).point[0], layout)
            assert _near(image, *pole, state_colour("failure", theme))  # J1 failed: its ring
            canvas.set_options(StereonetOptions(show_failures=False))
            assert not _near(canvas.render_image(600, 600), *pole, state_colour("failure", theme))
            uncomputed = _canvas(_data(failures_computed=False), size=(600, 600))
            assert not _near(uncomputed.render_image(600, 600), *pole, state_colour("failure", theme))
    finally:
        apply_theme(app, previous)


def test_a_pole_is_filled_with_the_colour_of_its_set():
    from ogr_coreblock.orientation import plane_normal, project
    from ogr_coreblock.ui.stereonet import StereonetOptions

    canvas = _canvas(options=StereonetOptions(show_failures=False), size=(600, 600))
    image = canvas.render_image(600, 600)
    layout = canvas.layout_in(QRectF(0, 0, 600, 600), image)
    pole = canvas.to_pixels(project(plane_normal(45.0, 125.0).vector).point[0], layout)
    assert QColor(image.pixel(int(round(pole[0])), int(round(pole[1])))) == QColor("#ff7f0e")


# ------------------------------------------------------------ T7: the legend (RF-6)


def test_the_legend_opens_beside_the_net_without_covering_it():
    # wide enough for the legend whatever the fonts of the machine (without fonts, Qt off screen
    # draws boxes 12 px wide)
    canvas = _canvas(size=(1400, 600))
    layout = canvas.current_layout()
    assert layout.legend_rect is not None
    assert not layout.legend_rect.intersects(layout.net_rect)
    assert layout.legend_rect.left() >= layout.net_rect.right()
    tall = _canvas(size=(800, 1400)).current_layout()
    assert tall.legend_rect is not None and tall.legend_rect.top() >= tall.net_rect.bottom()
    assert not tall.legend_rect.intersects(tall.net_rect)


def test_in_a_small_net_the_legend_is_not_drawn():
    small = _canvas(size=(200, 200))
    layout = small.current_layout()
    assert layout.legend_rect is None and not layout.legend_fits
    texts = svg_texts(small, 200, 200)
    assert "Planes" not in texts


def test_the_legend_says_the_planes_their_failures_sets_and_symbols():
    canvas = _canvas()
    rows = canvas.legend_rows()
    assert [p[0] for p in rows["planes"]] == ["J1", "J2", "J3"]
    assert rows["planes"][0][3] == ["Wedge - Failed"]
    assert rows["families"] == [("Set 1", "#ff7f0e")]
    assert [s[1] for s in rows["symbols"]] == ["Pole", "Intersection", "Line", "Failure"]
    texts = svg_texts(canvas)
    for text in ("Planes", "Name", "Colour", "Failures", "Dip (°)", "Dip direction (°)", "Wedge - Failed",
                 "Joint sets", "Set 1", "Symbols", "Failure"):
        assert text in texts, (text, texts)
    plain = _canvas(_data(failures_computed=False))
    assert "Failure" not in [s[1] for s in plain.legend_rows()["symbols"]]
    from ogr_coreblock.ui.stereonet import StereonetOptions

    canvas.set_options(StereonetOptions(legend=False))
    assert canvas.current_layout().legend_rect is None
    assert "Planes" not in svg_texts(canvas)


def test_each_option_and_field_that_is_drawn_changes_the_picture():
    """Rule 7: an option or a field of the data that only changes the drawing changes the image."""

    from dataclasses import replace

    from ogr_coreblock.ui.stereonet import StereonetOptions

    def picture(canvas):
        image = canvas.render_image(1400, 700)
        return bytes(image.constBits())

    base = picture(_canvas())
    for options in (StereonetOptions(show_planes=False), StereonetOptions(show_poles=False),
                    StereonetOptions(show_intersections=False), StereonetOptions(show_failures=False),
                    StereonetOptions(legend=False)):
        assert picture(_canvas(options=options)) != base, options
    data = _data()
    j2 = data.planes[1]
    for changed in (replace(j2, style="dash"), replace(j2, show_pole=False), replace(j2, colour="#000000"),
                    replace(j2, name="Other")):
        planes = (data.planes[0], changed, data.planes[2])
        assert picture(_canvas(_data(planes=planes))) != base, changed
    from ogr_coreblock.ui.stereonet import StereoIntersection, StereoLine

    for intersection in (StereoIntersection("i12", ("j1", "j2"), symbol="circle"),
                         StereoIntersection("i12", ("j1", "j2"), colour="#ff0000"),
                         StereoIntersection("i12", ("j1", "j2"), failed=True)):
        assert picture(_canvas(_data(intersections=(intersection,)))) != base, intersection
    for line in (StereoLine("t", "Tunnel", 45.0, 0.0, "#444444", trace="none"),
                 StereoLine("t", "Tunnel", 45.0, 0.0, "#444444", trace="radius", symbol="plus"),
                 StereoLine("t", "Tunnel", 45.0, 0.0, "#444444", trace="radius", failed=True)):
        assert picture(_canvas(_data(lines=(line,)))) != base, line


def test_in_a_small_net_the_caption_has_its_own_strip_below_the_net():
    """Found in the captures of the validation: at 220 px the caption of the projection covered the
    letter S and the border."""

    canvas = _canvas(size=(220, 220))
    layout = canvas.current_layout()
    _font, _bold, fm, _bm = canvas._fonts(canvas)
    assert layout.net_rect.bottom() <= 220.0 - fm.height() - 6.0 + 1e-9
    assert layout.centre.y() + layout.radius + 6.0 + fm.height() <= 220.0 - fm.height() - 6.0 + 1e-9
