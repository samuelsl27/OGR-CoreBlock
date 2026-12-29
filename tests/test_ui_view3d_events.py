# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 015, RF-48: the 3D view attends no event of the system while it paints.

On macOS VTK's own ``Render`` runs the event loop once after the first picture of each window; from inside
``paintEvent`` that ended the program. The first two tests stand in for that window anywhere, with one that
attends Qt's events as VTK's does there; the last one, on macOS, watches the loop of the system itself."""

from __future__ import annotations

import sys
import unittest
from contextlib import contextmanager

import numpy as np
from _view3d import require_opengl
from PySide6.QtCore import QCoreApplication, QEvent, QObject
from PySide6.QtWidgets import QApplication
from vtkmodules.vtkRenderingOpenGL2 import vtkOpenGLRenderWindow

CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


class _Window:
    """A window that says it is ``name`` and, as Cocoa's, attends the events after its first picture."""

    def __init__(self, name: str = "vtkCocoaRenderWindow", real=None) -> None:
        self.name, self.real, self.calls = name, real, []

    def __getattr__(self, attribute):  # what this class does not have, the real window's
        return getattr(self.real, attribute)

    def IsA(self, name: str) -> bool:  # noqa: N802 (VTK's name)
        return name == self.name

    def Render(self) -> None:  # noqa: N802 (VTK's name)
        self.calls.append("own")
        if self.real is not None:
            self.real.Render()
        if self.calls.count("own") == 1:
            QCoreApplication.processEvents()


class _Parent:
    """In the place of ``vtkOpenGLRenderWindow``: it paints a stand-in and attends nothing (the real window is
    painted by the real parent class: on macOS its own ``Render`` would run the loop of the system)."""

    @staticmethod
    def Render(window) -> None:  # noqa: N802 (VTK's name)
        window.calls.append("parent")
        if window.real is not None:
            vtkOpenGLRenderWindow.Render(window.real)


@contextmanager
def _parent():
    from ogr_coreblock.ui.view3d import scene

    previous = scene.vtkOpenGLRenderWindow
    scene.vtkOpenGLRenderWindow = _Parent
    try:
        yield
    finally:
        scene.vtkOpenGLRenderWindow = previous


class _Receiver(QObject):
    """Counts the events of its own it is given."""

    KIND = QEvent.Type(QEvent.registerEventType())

    def __init__(self) -> None:
        super().__init__()
        self.received = 0

    def event(self, event) -> bool:
        if event.type() == self.KIND:
            self.received += 1
            return True
        return super().event(event)


def test_only_the_window_of_macos_is_painted_by_its_parent_class():
    from ogr_coreblock.ui.view3d.scene import paint_window

    _app = QApplication.instance() or QApplication([])
    with _parent():
        for name, call in (("vtkCocoaRenderWindow", "parent"), ("vtkWin32OpenGLRenderWindow", "own"),
                           ("vtkXOpenGLRenderWindow", "own"), ("vtkEGLRenderWindow", "own")):
            window = _Window(name)
            paint_window(window)
            assert window.calls == [call], (name, window.calls)


def test_no_event_is_attended_while_the_view_paints_on_the_screen_and_to_an_image():
    require_opengl()
    from ogr_coreblock.ui.view3d import Block3D, View3DData, View3DOptions
    from ogr_coreblock.ui.view3d.canvas import View3DCanvas

    _app = QApplication.instance() or QApplication([])
    blocks = (Block3D("b1", "1", CUBE, CUBE_FACES, colour="#ff0000", direction=(0, -1, 0)),)

    def screen(canvas):
        return canvas.grab().toImage()

    def output(canvas):
        return canvas.render_image(600, 400)

    for paint in (screen, output):
        canvas, receiver = View3DCanvas(), _Receiver()
        try:
            canvas.resize(600, 400)
            canvas.set_options(View3DOptions(view="front"))
            canvas.set_data(View3DData(blocks=blocks))
            window = _Window(real=canvas._scene._ensure_window())
            canvas._scene._ensure_window = lambda window=window: window
            QCoreApplication.processEvents()
            window.calls.clear()
            with _parent():
                QCoreApplication.postEvent(receiver, QEvent(_Receiver.KIND))
                image = paint(canvas)
            assert window.calls, "VTK did not paint"
            assert receiver.received == 0, f"an event was attended while painting ({paint.__name__})"
            assert not canvas.rendering_failed()
            centre = image.pixelColor(image.width() // 2, image.height() // 2)
            assert centre.red() > 200 and centre.blue() < 60, centre.name()
            QCoreApplication.processEvents()
            assert receiver.received == 1  # it was waiting, and is attended afterwards
        finally:
            canvas.close()
            canvas._scene.close()
            canvas.deleteLater()


@contextmanager
def _main_loop_runs():
    """A list with an item each time the main loop of macOS starts to run."""

    import ctypes
    from ctypes import util

    cf = ctypes.CDLL(util.find_library("CoreFoundation"))
    pointer = ctypes.c_void_p
    callback = ctypes.CFUNCTYPE(None, pointer, ctypes.c_ulong, pointer)
    timer_callback = ctypes.CFUNCTYPE(None, pointer, pointer)
    cf.CFRunLoopGetMain.restype = pointer
    cf.CFRunLoopObserverCreate.restype = pointer
    cf.CFRunLoopObserverCreate.argtypes = [pointer, ctypes.c_ulong, ctypes.c_ubyte, ctypes.c_long, callback, pointer]
    cf.CFRunLoopTimerCreate.restype = pointer
    cf.CFRunLoopTimerCreate.argtypes = [pointer, ctypes.c_double, ctypes.c_double, ctypes.c_ulong, ctypes.c_long,
                                        timer_callback, pointer]
    for function in (cf.CFRunLoopAddObserver, cf.CFRunLoopRemoveObserver, cf.CFRunLoopAddTimer,
                     cf.CFRunLoopRemoveTimer):
        function.restype, function.argtypes = None, [pointer, pointer, pointer]
    cf.CFRelease.restype, cf.CFRelease.argtypes = None, [pointer]
    runs: list = []
    seen = callback(lambda _observer, _activity, _info: runs.append(1))
    nothing = timer_callback(lambda _timer, _info: None)
    loop, mode = cf.CFRunLoopGetMain(), pointer.in_dll(cf, "kCFRunLoopDefaultMode")
    observer = cf.CFRunLoopObserverCreate(None, 1, 1, 0, seen, None)  # 1: kCFRunLoopEntry
    timer = cf.CFRunLoopTimerCreate(None, 1e12, 0.0, 0, 0, nothing, None)  # a loop with nothing in it does not run
    cf.CFRunLoopAddObserver(loop, observer, mode)
    cf.CFRunLoopAddTimer(loop, timer, mode)
    try:
        yield runs
    finally:
        cf.CFRunLoopRemoveTimer(loop, timer, mode)
        cf.CFRunLoopRemoveObserver(loop, observer, mode)
        cf.CFRelease(timer)
        cf.CFRelease(observer)


def test_on_macos_the_loop_of_the_system_does_not_run_while_the_view_paints():
    if sys.platform != "darwin":
        raise unittest.SkipTest("only on macOS: VTK runs the event loop of the system there")
    require_opengl()
    from ogr_coreblock.ui.view3d import scene

    _app = QApplication.instance() or QApplication([])

    def runs_with(paint) -> int:
        painted = scene.Scene()
        try:
            window = painted._ensure_window()
            window.SetSize(64, 48)
            with _main_loop_runs() as runs:
                paint(window)
                return len(runs)
        finally:
            painted.close()

    if not runs_with(lambda window: window.Render()):
        raise unittest.SkipTest("VTK's own Render does not run the loop here: nothing to avoid")
    assert runs_with(scene.paint_window) == 0
