# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, change of 2026-12-15 (2): the palette of Block without Qt, for the core of a program.

The eight colours of Okabe and Ito (2008, «Color Universal Design»), its eighth a grey (spec 015). That
the module imports nothing of the interface is tested for the whole core by ``tests/test_layers.py``.
"""

from __future__ import annotations

import subprocess
import sys


def test_the_palette_without_qt_is_that_of_okabe_and_ito():
    from ogr_coreblock.colours import BLOCK_PALETTE, block_colour

    assert BLOCK_PALETTE == ("#e69f00", "#56b4e9", "#009e73", "#f0e442",
                             "#0072b2", "#d55e00", "#cc79a7", "#999999")
    assert [block_colour(i) for i in (0, 7, 8, 9)] == ["#e69f00", "#999999", "#e69f00", "#56b4e9"]


def test_the_palette_loads_neither_qt_nor_the_interface():
    code = ("import sys; import ogr_coreblock.colours; "
            "print(sorted(m for m in sys.modules if m.startswith(('PySide6', 'ogr_ui', 'ogr_coreblock.ui'))))")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "[]", done.stdout
