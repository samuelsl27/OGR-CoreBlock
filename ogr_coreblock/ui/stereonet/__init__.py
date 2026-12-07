# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The stereonet widget shared by OGR SupraBlock and OGR InfraBlock (spec 014).

The program builds a :class:`StereonetData` with its planes, intersections, lines, cones, clouds of
poles and families, gives it to a :class:`StereonetWidget` and listens to its signals: an orientation
edited by dragging or in its fields, an element clicked, the options changed, the text for its status
bar. The geometry is that of spec 003 (``ogr_coreblock.orientation``); the look, OGR-GUI's.
"""

from .canvas import StereonetCanvas
from .model import (
    StereoCloud,
    StereoCone,
    StereoFamily,
    StereoIntersection,
    StereoLine,
    StereonetData,
    StereonetOptions,
    StereoPlane,
)
from .options_dialog import StereonetOptionsDialog
from .widget import StereonetWidget

__all__ = [
    "StereoCloud",
    "StereoCone",
    "StereoFamily",
    "StereoIntersection",
    "StereoLine",
    "StereoPlane",
    "StereonetCanvas",
    "StereonetData",
    "StereonetOptions",
    "StereonetOptionsDialog",
    "StereonetWidget",
]
