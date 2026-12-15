# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The colours of the states of a block or a joint, the same in every view of Block (B4 of the
interface guide; spec 014, RF-5 and RF-16; spec 015, RF-10: the selection), and the colours a block
takes when its program gives none (spec 015; they live in :mod:`ogr_coreblock.colours`, without Qt).

A state colour is fixed per theme of OGR-GUI and never goes alone: each view adds a symbol or a
text. Each one contrasts at least 3:1 with the background of the canvas of its theme, the WCAG 2.1
minimum for graphics (``tests/test_ui_colours.py``).
"""

from __future__ import annotations

# spec 015: the colour of a block whose program gives none; without Qt since the change of 2026-12-15 (2)
# of spec 016, so that the core of a program uses it with no window
from ogr_coreblock.colours import BLOCK_PALETTE, block_colour  # noqa: F401 (the same names here)

#: state → {theme: colour}
STATE_COLOURS: dict[str, dict[str, str]] = {
    "failure": {"light": "#c62828", "dark": "#ff6b6b"},
    # spec 015, RF-10: the edges of the selected block in the 3D view
    "selection": {"light": "#0063b1", "dark": "#4cc2ff"},
}

def state_colour(state: str, theme: str = "light") -> str:
    """The colour of ``state`` in ``theme`` (an unknown theme is the light one); an unknown state is
    a ``KeyError``."""

    colours = STATE_COLOURS[state]
    return colours.get(theme, colours["light"])


def _channel(value: int) -> float:
    c = value / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(colour: str) -> float:
    """The relative luminance of a colour ``#rrggbb`` (WCAG 2.1, «relative luminance»)."""

    text = colour.lstrip("#")
    r, g, b = (int(text[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast_ratio(first: str, second: str) -> float:
    """(L₁ + 0.05) / (L₂ + 0.05) with L₁ the lighter (WCAG 2.1, «contrast ratio»): 1 to 21."""

    a, b = sorted((relative_luminance(first), relative_luminance(second)), reverse=True)
    return (a + 0.05) / (b + 0.05)
