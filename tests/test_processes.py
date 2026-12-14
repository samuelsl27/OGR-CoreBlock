# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018: the watch of the program in the processes of a pool, what is tested without a pool.

What the processes of a pool do when their parent dies is in ``test_processes_end.py``, with a program
of its own (``_parent_program.py``): this process of tests never opens a pool (plan, «Decisiones»).

The stable name is checked as ``ogr_coreblock.testing`` and the automation are (spec 018, R4): module →
name → its parameters, in order. The same list is in ``CHANGELOG.md``."""

from __future__ import annotations

import multiprocessing
import threading

from test_package import stable_problems

STABLE = {
    "ogr_coreblock.processes": {
        "watch_parent": [],
    },
}


def test_the_stable_name_of_the_processes_is_there():
    assert stable_problems(STABLE) == [], stable_problems(STABLE)
    # the check itself: a parameter that appears is found
    assert stable_problems({"ogr_coreblock.processes": {"watch_parent": ["parent"]}}) == [
        "ogr_coreblock.processes.watch_parent: parameters [], not ['parent']"]


def test_in_a_process_that_no_pool_made_the_watch_does_nothing():
    # RF-9: the runner launches this process as a program of its own (or runs the tests in itself),
    # so it has no parent of a pool to watch
    from ogr_coreblock import processes

    assert multiprocessing.parent_process() is None
    before = set(threading.enumerate())
    assert processes.watch_parent() is None
    assert processes.watch_parent() is None  # twice, as RF-10 allows
    after = set(threading.enumerate())
    assert after == before, after - before
    assert not [t for t in after if t.name == processes.THREAD_NAME]
