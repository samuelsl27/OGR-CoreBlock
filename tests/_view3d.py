# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015: whether VTK can paint off screen here, asked in a process of its own (not a test file).

A driver without OpenGL 3.2 may end the process that asks (an X server that is not there, a context
that cannot be made): asked here, in a child, the process of the tests survives and the tests that
paint are skipped with the reason (spec 001, RF-16). The answer is kept for the rest of the process.
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest

_PROBE = r"""
import vtkmodules.vtkRenderingOpenGL2
from vtkmodules.vtkCommonCore import vtkOutputWindow
from vtkmodules.vtkRenderingCore import vtkRenderWindow, vtkRenderer, vtkWindowToImageFilter
vtkOutputWindow.GetInstance().SetDisplayModeToAlwaysStdErr()
window = vtkRenderWindow()
window.SetOffScreenRendering(1)
if not window.SupportsOpenGL():
    raise SystemExit("VTK has no OpenGL 3.2 off screen here")
renderer = vtkRenderer()
renderer.SetBackground(1.0, 0.0, 0.0)
window.AddRenderer(renderer)
window.SetSize(16, 16)
window.Render()
grab = vtkWindowToImageFilter()
grab.SetInput(window)
grab.Update()
red = grab.GetOutput().GetScalarComponentAsDouble(8, 8, 0, 0)
window.Finalize()
if red < 250:
    raise SystemExit("VTK painted nothing off screen here")
print("ok")
"""

_ANSWER = None


def opengl_reason() -> str:
    """Empty if VTK paints off screen here; otherwise why not."""

    global _ANSWER
    if _ANSWER is None:
        try:
            done = subprocess.run([sys.executable, "-c", _PROBE], capture_output=True, text=True, timeout=120,
                                  env=dict(os.environ))
        except subprocess.TimeoutExpired:
            _ANSWER = "VTK did not answer in two minutes when asked to paint off screen"
        else:
            if done.returncode == 0 and done.stdout.strip().endswith("ok"):
                _ANSWER = ""
            else:
                last = (done.stderr.strip() or done.stdout.strip() or f"exit code {done.returncode}").splitlines()
                _ANSWER = f"no 3D off screen here: {last[-1] if last else done.returncode}"
    return _ANSWER


def require_opengl() -> None:
    """Skip the test (spec 001, RF-16) unless VTK paints off screen here."""

    reason = opengl_reason()
    if reason:
        raise unittest.SkipTest(reason)
