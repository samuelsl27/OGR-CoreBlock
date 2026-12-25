# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, change of 2026-12-25: the shape and the size of the symbols of the poles and the
intersections (RF-23 to RF-25). The painted area of a symbol is checked against its closed form."""

from __future__ import annotations

import math

import numpy as np
from ogr_ui import i18n
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QFontMetricsF, QImage
from PySide6.QtWidgets import QApplication, QDialogButtonBox

POLE, CROSSING = "#ff0000", "#0000ff"
W, H = 1400, 700


def _canvas(options=None, failed=False, symbol="triangle", legend=False, family=None, size=(W, H)):
    """A net with two planes, the pole of the first in red, and their intersection in blue; without the
    circles, so that nothing else has those colours. Without ``legend``, the legend is off."""

    from dataclasses import replace

    from ogr_coreblock.ui.stereonet import (
        StereoFamily,
        StereoIntersection,
        StereonetData,
        StereonetOptions,
        StereoPlane,
    )
    from ogr_coreblock.ui.stereonet.canvas import StereonetCanvas

    QApplication.instance() or QApplication([])
    canvas = StereonetCanvas()
    canvas.resize(*size)
    planes = (StereoPlane("a", "A", 45.0, 125.0, POLE, failed=failed, family="s" if family else None),
              StereoPlane("b", "B", 70.0, 225.0, "#00aa00", show_pole=False))
    canvas.set_data(StereonetData(planes, (StereoIntersection("i", ("a", "b"), colour=CROSSING, symbol=symbol,
                                                              failed=failed),),
                                  families=(StereoFamily("s", "Set", family),) if family else (),
                                  failures_computed=True))
    canvas.set_options(replace(options or StereonetOptions(), show_planes=False, legend=legend))
    return canvas


def _pixels(canvas) -> np.ndarray:
    image = canvas.render_image(canvas.width(), canvas.height()).convertToFormat(QImage.Format_RGB32)
    return np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.width(), 4)[:, :, 2::-1].copy()


def _count(pixels, colour) -> int:
    """How many pixels are just ``colour`` (R, G, B)."""

    c = QColor(colour)
    return int((pixels == (c.red(), c.green(), c.blue())).all(axis=2).sum())


def _place(canvas, name) -> tuple:
    return tuple(canvas.to_pixels(getattr(canvas.scene(), name), canvas.current_layout())[0])


def test_the_symbols_by_default_are_those_of_before_and_older_options_are_read():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    o = StereonetOptions()
    assert (o.pole_symbol, o.pole_size, o.intersection_symbol, o.intersection_size) == ("square", 7.0, None, 7.0)
    new = ("pole_symbol", "pole_size", "intersection_symbol", "intersection_size")
    older = {k: v for k, v in StereonetOptions(method="equal_area").to_dict().items() if k not in new}
    assert len(older) == 10 and StereonetOptions.from_dict(older) == StereonetOptions(method="equal_area")
    chosen = StereonetOptions(pole_symbol="circle", pole_size=12, intersection_symbol="plus", intersection_size=3)
    assert StereonetOptions.from_dict(chosen.to_dict()) == chosen
    assert [chosen.to_dict()[k] for k in new] == ["circle", 12.0, "plus", 3.0]


def test_a_symbol_or_a_size_that_is_not_one_is_a_value_error_that_names_it():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    for name, bad in (("pole_symbol", "star"), ("pole_symbol", None), ("intersection_symbol", "star"),
                      ("pole_size", 2.9), ("pole_size", 20.1), ("intersection_size", math.nan),
                      ("intersection_size", 0.0)):
        try:
            StereonetOptions(**{name: bad})
        except ValueError as exc:
            assert name in str(exc), exc
        else:
            raise AssertionError((name, bad))


def test_the_painted_area_is_that_of_the_shape_and_the_size_chosen():
    """RF-23: a square of side l and a circle of diameter d, with their border of 1.5 px outside and inside:
    (l + 1.5)² and π (d + 1.5)²/4 pixels, less those of the smoothed border (its perimeter)."""

    from ogr_coreblock.ui.stereonet import StereonetOptions

    for size in (7.0, 14.0, 20.0):
        out = size + 1.5
        for kind, area, border in (("square", out**2, 4 * out), ("circle", math.pi * out**2 / 4, math.pi * out)):
            pixels = _pixels(_canvas(StereonetOptions(pole_symbol=kind, pole_size=size, intersection_symbol=kind,
                                                      intersection_size=size)))
            for colour in (POLE, CROSSING):
                assert area - 1.5 * border <= _count(pixels, colour) <= area, (kind, size, _count(pixels, colour), area)


def test_each_symbol_and_size_changes_the_net_and_the_legend():
    """Rule 7: each value of each option gives a picture of its own, in the net and in the legend apart."""

    from ogr_coreblock.ui.stereonet import StereonetOptions
    from ogr_coreblock.ui.stereonet.model import SYMBOLS

    canvas = _canvas(legend=True)
    legend = canvas.current_layout().legend_rect.toRect()
    for part, sizes in (("pole", (3.0, 7.0, 20.0)), ("intersection", (3.0, 7.0, 20.0))):
        for values in ([{f"{part}_symbol": k, f"{part}_size": 11.0} for k in SYMBOLS],
                       [{f"{part}_size": s} for s in sizes]):
            nets, legends = set(), set()
            for value in values:
                nets.add(_pixels(_canvas(StereonetOptions(**value))).tobytes())
                pixels = _pixels(_canvas(StereonetOptions(**value), legend=True))
                legends.add(pixels[legend.top():legend.bottom(), legend.left():legend.right()].tobytes())
            assert len(nets) == len(legends) == len(values), (part, values, len(nets), len(legends))


def test_the_symbol_chosen_wins_over_that_of_each_intersection_and_automatic_leaves_it():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    auto = {kind: _pixels(_canvas(symbol=kind)).tobytes() for kind in ("triangle", "circle")}
    assert auto["triangle"] != auto["circle"]  # None: each its own
    for kind in auto:  # chosen: the same whatever the intersection says
        assert _pixels(_canvas(StereonetOptions(intersection_symbol="circle"), symbol=kind)).tobytes() == auto["circle"]
        rows = _canvas(StereonetOptions(intersection_symbol="circle", intersection_size=9.0), symbol=kind).legend_rows()
        assert ("circle", "Intersection", 9.0) in rows["symbols"]
    assert ("triangle", "Intersection", 7.0) in _canvas().legend_rows()["symbols"]
    assert ("diamond", "Pole", 15.0) in _canvas(StereonetOptions(pole_symbol="diamond",
                                                               pole_size=15.0)).legend_rows()["symbols"]


def test_a_pole_without_inside_takes_the_colour_of_its_set():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    for kind in ("square", "cross", "plus"):
        canvas = _canvas(StereonetOptions(pole_symbol=kind, pole_size=20.0), family="#ff7f0e")
        # near it, not just it: the strokes of a plus are smoothed on their two sides
        away = np.abs(_pixels(canvas).astype(int) - (0xFF, 0x7F, 0x0E)).sum(axis=2)
        assert (away < 90).sum() > 10, (kind, int((away < 90).sum()))
        red = np.abs(_pixels(canvas).astype(int) - (0xFF, 0, 0)).sum(axis=2)
        assert (red < 90).any() == (kind == "square"), kind  # the colour of the plane, only in the border


def test_the_ring_of_a_failure_goes_round_the_whole_symbol():
    from ogr_coreblock.ui.stereonet.canvas import ring_radius

    assert ring_radius(7.0) == 6.5  # as before
    for size in (3.0, 7.0, 12.0, 20.0):
        assert ring_radius(size) - 1.0 > size / math.sqrt(2.0), size  # its line, 2 px wide, clears the corners


def test_a_click_anywhere_on_a_large_symbol_finds_it():
    """RF-24: up to its corner and not 1 px beyond; at the size of before, 6 px from its centre as before."""

    from ogr_coreblock.ui.stereonet import StereonetOptions

    large = _canvas(StereonetOptions(pole_size=20.0, intersection_size=16.0))
    for name, hit, half in (("poles", ("pole", "a"), 10.0), ("intersection_points", ("intersection", "i"), 8.0)):
        x, y = _place(large, name)
        for sx, sy in ((1, 1), (-1, 1), (1, 0), (0, -1)):
            near, far = half - 0.1, half + 1.0
            assert large.hit(QPointF(x + sx * near, y + sy * near)) == hit
            assert large.hit(QPointF(x + sx * far, y + sy * far)) is None
        for canvas in (_canvas(), _canvas(StereonetOptions(pole_size=3.0, intersection_size=3.0))):
            x, y = _place(canvas, name)
            assert canvas.hit(QPointF(x + 5.9, y)) == hit and canvas.hit(QPointF(x + 6.1, y)) is None


def test_no_label_covers_a_large_symbol_nor_is_lost_because_of_it():
    """RF-24: an intersection of 20 px just on the anchors of the labels of its two planes (two planes of the
    same dip line there: a plane and the vertical one through its dip line)."""

    from ogr_coreblock.ui.stereonet import StereoIntersection, StereonetData, StereonetOptions, StereoPlane

    canvas = _canvas(size=(800, 800))
    canvas.set_data(StereonetData((StereoPlane("a", "A", 40.0, 90.0, POLE), StereoPlane("b", "B", 90.0, 0.0, POLE)),
                                  (StereoIntersection("i", ("a", "b")),)))
    seen = []
    original = canvas.label_places
    canvas.label_places = lambda *a: seen.append(original(*a)) or seen[-1]
    counts = []
    for size in (7.0, 20.0):
        canvas.set_options(StereonetOptions(intersection_size=size, pole_size=size, legend=False))
        canvas.render_image(800, 800)
        counts.append(len(seen[-1]))
        layout = canvas.layout_in(QRectF(0.0, 0.0, 800.0, 800.0))
        x, y = canvas.to_pixels(canvas.scene().intersection_points, layout)[0]
        ax, ay = canvas.to_pixels(canvas.scene().anchors, layout)[0]
        assert math.hypot(x - ax, y - ay) < 1e-6  # the symbol is on the anchor of A
        symbol = QRectF(x - size / 2, y - size / 2, size, size)
        assert not any(box.intersects(symbol) for _text, _colour, box in seen[-1])
    assert counts == [2, 2], counts


def test_the_legend_makes_room_for_a_large_symbol():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    small, large = _canvas(legend=True), _canvas(StereonetOptions(pole_size=20.0), legend=True)
    line = QFontMetricsF(small.font(), small).height() + 4.0
    assert large.legend_size()[1] - small.legend_size()[1] == max(line, 24.0) - line
    assert _canvas(StereonetOptions(pole_size=3.0), legend=True).legend_size() == small.legend_size()


def test_the_dialog_chooses_the_symbols_and_says_them_in_spanish():
    from ogr_coreblock.ui.stereonet import StereonetOptions, StereonetWidget

    QApplication.instance() or QApplication([])
    widget = StereonetWidget()
    chosen = StereonetOptions(pole_symbol="diamond", pole_size=9.5, intersection_symbol="plus", intersection_size=12.0)
    widget.set_options(chosen)
    dialog = widget.open_options()
    assert dialog.options() == chosen
    dialog.buttons.button(QDialogButtonBox.RestoreDefaults).click()
    assert dialog.options() == StereonetOptions() and dialog.intersection_symbol.currentText() == "Automatic"
    dialog.pole_symbol.setCurrentIndex(dialog.pole_symbol.findText("Circle"))
    dialog.pole_size.setValue(15.0)
    dialog.intersection_symbol.setCurrentIndex(dialog.intersection_symbol.findText("Cross"))
    dialog.intersection_size.setValue(5.0)
    dialog.buttons.button(QDialogButtonBox.Apply).click()
    assert widget.options() == StereonetOptions(pole_symbol="circle", pole_size=15.0, intersection_symbol="cross",
                                                intersection_size=5.0)
    language = i18n.current_language()
    try:
        i18n.set_language("es")
        dialog.retranslate()
        assert dialog.pole_symbol.currentText() == "Círculo" and dialog.intersection_symbol.currentText() == "Aspa"
        assert dialog.pole_size.accessibleName() == "Tamaño del polo"
        assert dialog.options() == widget.options()
    finally:
        i18n.set_language(language)
        dialog.close()
