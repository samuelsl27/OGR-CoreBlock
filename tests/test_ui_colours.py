# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, RF-5 and RF-16: the colours of the states, the same in every view of Block (B4), and
their contrast with the background of each theme of OGR-GUI (WCAG 2.1, «contrast ratio»)."""

from __future__ import annotations

import math

from ogr_ui.themes import theme_color


def test_the_contrast_ratio_is_that_of_wcag():
    from ogr_coreblock.ui.colours import contrast_ratio

    assert math.isclose(contrast_ratio("#ffffff", "#000000"), 21.0, rel_tol=1e-12)
    assert math.isclose(contrast_ratio("#777777", "#777777"), 1.0, rel_tol=1e-12)
    # WCAG 2.1: #767676 on white is the darkest grey that still passes 4.5:1
    assert 4.5 <= contrast_ratio("#767676", "#ffffff") < 4.6
    assert contrast_ratio("#000000", "#ffffff") == contrast_ratio("#ffffff", "#000000")


def test_the_failure_colour_stands_out_on_the_background_of_each_theme():
    from ogr_coreblock.ui.colours import contrast_ratio, state_colour

    for theme in ("light", "dark"):
        colour = state_colour("failure", theme)
        assert contrast_ratio(colour, theme_color("canvas_bg", theme)) >= 3.0, (theme, colour)
    assert state_colour("failure", "light") != state_colour("failure", "dark")


def test_an_unknown_state_or_theme():
    from ogr_coreblock.ui.colours import state_colour

    try:
        state_colour("melting", "light")
    except KeyError:
        pass
    else:
        raise AssertionError("an unknown state must be a KeyError")
    assert state_colour("failure", "sepia") == state_colour("failure", "light")
