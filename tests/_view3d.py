# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 015: whether VTK can paint off screen here, for the tests (not a test file).

The view asks a child process (``ogr_coreblock.ui.view3d.scene.rendering_available``): a driver without
OpenGL 3.2 may end the process that paints, so the process of the tests survives and the tests that
paint are skipped with the reason (spec 001, RF-16). The times of the spec are those of the development
PC, with a graphics card: with OpenGL in software (the integration machines) they are skipped too.
"""

from __future__ import annotations

import contextlib
import unittest

import numpy as np

#: words of the names of OpenGL renderers that paint in software or in a virtual machine
SOFTWARE = ("llvmpipe", "softpipe", "swrast", "software", "swiftshader", "paravirtual", "basic render", "gdi")


def require_opengl() -> None:
    """Skip the test (spec 001, RF-16) unless VTK paints off screen here."""

    from ogr_coreblock.ui.view3d.scene import rendering_reason, set_rendering_allowed

    previous = set_rendering_allowed(True)
    try:
        reason = rendering_reason()
    finally:
        set_rendering_allowed(previous)
    if reason:
        raise unittest.SkipTest(f"no 3D off screen here: {reason}")


#: the OpenGL renderer of the macOS virtual machines of the integration, which loses faces and thick lines that
#: leave the view unless the scene is cut to it (spec 015, RF-49)
LOSES_WHAT_LEAVES = "apple software renderer"


def require_whole_without_cut() -> None:
    """Skip the test unless VTK paints here and paints the whole of a scene that is not cut to the view: for those
    that compare the picture with the cut to the one without it (spec 015, RF-50)."""

    require_opengl()
    from ogr_coreblock.ui.view3d.scene import renderer_name

    if renderer_name().lower() == LOSES_WHAT_LEAVES:
        raise unittest.SkipTest("without the cut, Apple's software renderer loses what leaves the view (spec 015, "
                                "RF-49)")


def require_graphics_card() -> None:
    """Skip a timing test unless VTK paints here with a graphics card («Rendimiento»: the development
    PC)."""

    require_opengl()
    from ogr_coreblock.ui.view3d.scene import renderer_name

    name = renderer_name()
    if any(word in name.lower() for word in SOFTWARE):
        raise unittest.SkipTest(f"OpenGL in software here ({name}): the times of spec 015 are for a graphics card")


@contextlib.contextmanager
def cutting(cuts=True):
    """The scenes made here cut to the view, or not, in any system."""

    from ogr_coreblock.ui.view3d import scene

    before = scene.cuts_to_view
    scene.cuts_to_view = lambda window: cuts
    try:
        yield
    finally:
        scene.cuts_to_view = before


#: the pictures two scenes that must look the same are compared in, px, and the share of their pixels that may
#: change (:func:`changed`) where there are lines (spec 015, T59)
SAME_SIZE = {"width": 900, "height": 600}
SAME_LINES = 5e-4


def changed(before, after, levels=1) -> float:
    """The share of the pixels of two pictures that are not the same. One level of 255 is not counted (``levels``): VTK
    rounds the light of a face from the triangles it paints, and it is another triangle where the scene is cut;
    without any cut, moving the camera a hundredth of a millimetre does it too. On macOS two scenes that must look
    the same differ now and then in a few pixels of their lines by more than that, for a reason
    not known (spec 015, T62)."""

    return float((np.abs(before.astype(int) - after.astype(int)) > levels).any(axis=2).mean())
