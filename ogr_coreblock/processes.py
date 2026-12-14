# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The processes of a pool of calculation end with the program that made them (spec 018).

OGR SupraBlock and OGR InfraBlock split their probabilistic calculations among the processes of a
``ProcessPoolExecutor`` started with «spawn». Such a pool is closed only by ``atexit``: when the program
ends at once (killed by the system, aborted by Qt, ``os._exit``), each process waits for work for ever,
on a queue whose writing end it holds itself, so it never sees its parent die. OGR SupraBlock was left
with 16 processes and about 670 MB after each such end (its review R01-36).

:func:`watch_parent` is what a program puts in each process of its pool; making, sizing and closing the
pool stay with the program (spec 018, decision E1). It is promised and tested only with «spawn» (E2).

This is not a calculation and works on no batch: it is stable, as ``ogr_coreblock.testing`` and the
automation are, outside rule 3 of ``AGENTS.md``. It imports only the standard library (RF-11).
"""

from __future__ import annotations

import multiprocessing
import os
import threading

#: the name of the thread that watches the parent, one in each process at most (RF-10)
THREAD_NAME = "ogr-coreblock-parent-watch"

_lock = threading.Lock()
_watching = False


def watch_parent() -> None:
    """Watch the process that made this one, and end this one, at once, when that one ends, however it
    ends (spec 018, RF-1 to RF-5).

    Give it as the ``initializer`` of the pool, or call it from the program's own initializer, **first**,
    before anything that may fail or take long (such as reading the project; R9): a process that has not
    installed it yet is not watched. It may also be called later, from a task: it watches from then on
    (RF-12). A second call in the same process does nothing (RF-10), and so does a call in a process that
    the standard library of processes did not make, such as the main process of the program (RF-9).

    How the process knows its parent is the standard library's (``multiprocessing.parent_process()``): on
    Windows a handle of the parent, opened while it lived; elsewhere the reading end of the pipe the parent
    sent the start through, whose writing end only the parent holds. A daemon thread waits on it, which
    costs no processor, and then ends the process with ``os._exit(0)``: no clean-up of exit runs, nothing is
    written to the error output (RF-5), and a task halfway through is left (RF-4), since nobody is left to
    read its result. The exit code is read by nobody.

    The thread needs the GIL to end the process: a single call into C that keeps the GIL for longer (a
    very large operation of NumPy) delays the end until it returns. The tasks of the two programs are
    batches of milliseconds.
    """

    global _watching
    parent = multiprocessing.parent_process()
    if parent is None:
        return
    with _lock:
        if _watching:
            return
        _watching = True

    def watch() -> None:
        parent.join()
        os._exit(0)

    threading.Thread(target=watch, name=THREAD_NAME, daemon=True).start()
