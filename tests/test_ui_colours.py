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


# ------------------------------------------------------------ spec 015: selection and block palette


def test_the_selection_colour_stands_out_on_the_background_of_each_theme():
    """Spec 015, RF-10: the selected block's edges contrast at least 3:1 in both themes."""

    from ogr_coreblock.ui.colours import contrast_ratio, state_colour

    for theme in ("light", "dark"):
        colour = state_colour("selection", theme)
        assert contrast_ratio(colour, theme_color("canvas_bg", theme)) >= 3.0, (theme, colour)
    assert state_colour("selection", "light") != state_colour("failure", "light")


def test_the_block_palette_is_that_of_okabe_and_ito():
    """Spec 015, decision on the default colour: the eight colours of Okabe and Ito (2008)."""

    from ogr_coreblock.ui.colours import BLOCK_PALETTE, block_colour

    assert BLOCK_PALETTE == ("#e69f00", "#56b4e9", "#009e73", "#f0e442",
                             "#0072b2", "#d55e00", "#cc79a7", "#999999")
    assert block_colour(0) == "#e69f00" and block_colour(9) == "#56b4e9"


def test_the_interface_gives_the_palette_of_the_core():
    """Spec 016, change of 2026-12-15 (2): the same objects, so that a program may use either."""

    import ogr_coreblock.colours as core
    import ogr_coreblock.ui.colours as ui

    assert ui.BLOCK_PALETTE is core.BLOCK_PALETTE and ui.block_colour is core.block_colour
