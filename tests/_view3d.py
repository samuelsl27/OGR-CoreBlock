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


#: the OpenGL renderer of the macOS virtual machine of the integration, which draws the translucent
#: context in some windows and not in others (spec 015, changes of 2026-12-07 and 2026-12-29; undiagnosed)
NO_TRANSLUCENCY = "apple software renderer"


def translucency_drawn() -> bool:
    """Whether a translucent surface is always drawn here: not with Apple's software renderer (spec 015,
    change of 2026-12-07), where what checks it is skipped with its reason. A test that compares two
    pictures leaves the context out there."""

    from ogr_coreblock.ui.view3d.scene import renderer_name

    return renderer_name().lower() != NO_TRANSLUCENCY


def require_translucency() -> None:
    """Skip the test unless VTK paints here and draws a translucent surface."""

    require_opengl()
    if not translucency_drawn():
        raise unittest.SkipTest("the translucent context is not always drawn by Apple's software renderer "
                                "(spec 015, pending: undiagnosed)")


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
