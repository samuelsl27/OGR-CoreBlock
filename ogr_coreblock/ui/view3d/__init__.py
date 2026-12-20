# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 3D view of blocks shared by OGR SupraBlock and OGR InfraBlock (spec 015).

The program builds a :class:`View3DData` with its blocks (of spec 004, :meth:`Block3D.from_result`),
its context surfaces, segments, arrows and scalar fields, gives it to a :class:`View3DWidget` and
listens to its signals: a block chosen, the options changed, the text for its status bar. VTK paints
off screen and Qt paints the picture and, over it, the axes, the north arrow, the view cube and the
labels, with the look of OGR-GUI.
"""

from .canvas import View3DCanvas
from .model import (
    Arrows3D,
    Block3D,
    Handle3D,
    ScalarField3D,
    Segments3D,
    Surface3D,
    View3DData,
    View3DOptions,
)
from .scene import PROBE_OPTION, probe_main, rendering_available, set_rendering_allowed
from .widget import View3DWidget

__all__ = [
    "Arrows3D",
    "Block3D",
    "Handle3D",
    "PROBE_OPTION",
    "ScalarField3D",
    "Segments3D",
    "Surface3D",
    "View3DCanvas",
    "View3DData",
    "View3DOptions",
    "View3DWidget",
    "probe_main",
    "rendering_available",
    "set_rendering_allowed",
]
