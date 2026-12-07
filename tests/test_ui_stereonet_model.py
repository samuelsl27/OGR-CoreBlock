# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, RF-8, RF-9 and RF-20: the data the programs give the stereonet, checked when it is built,
and its options, with the defaults of the reference programs and their dictionary."""

from __future__ import annotations

import math

import numpy as np


def _raises(build, *words):
    try:
        build()
    except ValueError as exc:
        text = str(exc)
        assert all(w in text for w in words), text
        return
    raise AssertionError("ValueError expected")


def test_a_plane_with_its_defaults():
    from ogr_coreblock.ui.stereonet import StereoPlane

    p = StereoPlane("j1", "J1", 45.0, 125.0, "#1f77b4")
    assert (p.style, p.show_pole, p.editable, p.failed, p.failures, p.family) == ("solid", True, False, False, (), None)


def test_each_bad_value_of_a_plane_is_a_value_error_that_names_it():
    from ogr_coreblock.ui.stereonet import StereoPlane

    _raises(lambda: StereoPlane("j", "J", 91.0, 0.0, "red"), "dip")
    _raises(lambda: StereoPlane("j", "J", -1.0, 0.0, "red"), "dip")
    _raises(lambda: StereoPlane("j", "J", math.nan, 0.0, "red"), "dip")
    _raises(lambda: StereoPlane("j", "J", 30.0, math.inf, "red"), "dip_direction")
    _raises(lambda: StereoPlane("j", "J", 30.0, 10.0, "red", style="wavy"), "style")
    _raises(lambda: StereoPlane("", "J", 30.0, 10.0, "red"), "key")
    _raises(lambda: StereoPlane("j", "J", 30.0, 10.0, ""), "colour")


def test_lines_cones_and_intersections_are_checked_too():
    from ogr_coreblock.ui.stereonet import StereoCone, StereoIntersection, StereoLine

    _raises(lambda: StereoLine("t", "T", 45.0, 91.0, "black"), "plunge")
    _raises(lambda: StereoLine("t", "T", 45.0, -91.0, "black"), "plunge")
    _raises(lambda: StereoLine("t", "T", 45.0, 0.0, "black", symbol="star"), "symbol")
    _raises(lambda: StereoLine("t", "T", 45.0, 0.0, "black", trace="arc"), "trace")
    _raises(lambda: StereoCone("c", "C", 0.0, 90.0, 181.0, "black"), "semi_angle")
    _raises(lambda: StereoCone.friction("f", "F", 95.0, "poles", "black"), "phi")
    _raises(lambda: StereoCone.friction("f", "F", 30.0, "joints", "black"), "kind")
    _raises(lambda: StereoIntersection("i", ("a",)), "planes")
    _raises(lambda: StereoIntersection("i", ("a", "a")), "planes")


def test_the_friction_cones_are_cones_about_the_vertical():
    from ogr_coreblock.ui.stereonet import StereoCone

    poles = StereoCone.friction("f", "φ", 30.0, "poles", "black")
    planes = StereoCone.friction("g", "φ", 30.0, "planes", "black")
    # spec 003, RF-11: semi-angle φ from the centre for poles, 90° − φ for planes (Wyllie and Mah 2004)
    assert (poles.plunge, poles.semi_angle) == (90.0, 30.0)
    assert (planes.plunge, planes.semi_angle) == (90.0, 60.0)


def test_the_data_checks_its_keys_and_the_planes_of_its_intersections():
    from ogr_coreblock.ui.stereonet import StereoIntersection, StereoLine, StereonetData, StereoPlane

    a = StereoPlane("a", "A", 45.0, 125.0, "red")
    b = StereoPlane("b", "B", 60.0, 225.0, "blue")
    data = StereonetData(planes=(a, b), intersections=(StereoIntersection("ab", ("a", "b")),))
    assert data.plane("b") is b and not data.is_empty()
    _raises(lambda: StereonetData(planes=(a, a)), "repeated", "a")
    _raises(lambda: StereonetData(planes=(a,), lines=(StereoLine("a", "A", 0.0, 0.0, "black"),)), "repeated")
    _raises(lambda: StereonetData(planes=(a,), intersections=(StereoIntersection("ab", ("a", "z")),)), "z")
    _raises(lambda: StereonetData(planes=(StereoPlane("a", "A", 4.0, 1.0, "red", family="f"),)), "family", "f")
    assert StereonetData().is_empty()


def test_a_cloud_keeps_its_samples_as_arrays():
    from ogr_coreblock.ui.stereonet import StereoCloud

    cloud = StereoCloud("s", "Samples", [10.0, 20.0, np.nan], [0.0, 90.0, 180.0], "grey")
    assert cloud.dips.shape == (3,) and cloud.dip_directions.dtype == float
    _raises(lambda: StereoCloud("s", "S", [1.0, 2.0], [3.0], "grey"), "same length")


def test_the_options_by_default_are_those_of_the_reference_programs():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    o = StereonetOptions()
    # RF-8: equal angle, lower hemisphere, no grid (custom axis 000/00), legend on
    assert (o.method, o.hemisphere, o.grid, o.legend) == ("equal_angle", "lower", "none", True)
    assert (o.grid_trend, o.grid_plunge) == (0.0, 0.0)
    assert o.show_planes and o.show_poles and o.show_intersections and o.show_failures


def test_the_options_go_to_a_dictionary_and_back():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    o = StereonetOptions(method="equal_area", hemisphere="upper", grid="custom", grid_trend=45.0,
                         grid_plunge=30.0, legend=False, show_poles=False)
    assert StereonetOptions.from_dict(o.to_dict()) == o
    old = {"method": "equal_area", "something_new": 3}
    assert StereonetOptions.from_dict(old) == StereonetOptions(method="equal_area")
    _raises(lambda: StereonetOptions(method="orthographic"), "method")
    _raises(lambda: StereonetOptions(hemisphere="both"), "hemisphere")
    _raises(lambda: StereonetOptions(grid="square"), "grid")
    _raises(lambda: StereonetOptions(grid_plunge=100.0), "grid_plunge")
