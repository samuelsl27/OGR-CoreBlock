# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The palette of the blocks and the properties of Block, without Qt (spec 015, the default colour of a
block; spec 016, change of 2026-12-15 (2)): the core of a program gives a colour to what it creates with
no window, and ``ogr_coreblock.ui.colours`` gives the same names to the interface.
"""

from __future__ import annotations

#: spec 015: the colour of a block whose program gives none, by its order: the palette of Okabe and
#: Ito (2008, «Color Universal Design»), told apart by readers with colour blindness. Its eighth colour,
#: black, is a grey here: the edges of a block are drawn in the ink of the theme, black in the light one.
BLOCK_PALETTE: tuple[str, ...] = ("#e69f00", "#56b4e9", "#009e73", "#f0e442",
                                  "#0072b2", "#d55e00", "#cc79a7", "#999999")


def block_colour(index: int) -> str:
    """The colour of the block number ``index`` (from 0) of the palette, round and round."""

    return BLOCK_PALETTE[index % len(BLOCK_PALETTE)]


__all__ = ["BLOCK_PALETTE", "block_colour"]
