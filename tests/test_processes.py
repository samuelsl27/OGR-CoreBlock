# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018: the watch of the program in the processes of a pool, what is tested without a pool.

What the processes of a pool do when their parent dies is in ``test_processes_end.py``, with a program
of its own (``_parent_program.py``): this process of tests never opens a pool (plan, «Decisiones»).

The stable name is checked as ``ogr_coreblock.testing`` and the automation are (spec 018, R4): module →
name → its parameters, in order. The same list is in ``CHANGELOG.md``."""

from __future__ import annotations

import multiprocessing
import pickle
import threading

from _parent_program import TASKS, WORKERS, wait_until
from test_package import stable_problems
from test_processes_end import LIMIT, scenario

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


def test_while_the_program_lives_the_watch_changes_neither_the_results_nor_the_closing():
    # RF-6: the equilibrium of 400 rigid blocks (spec 006) in 8 tasks, bit for bit and in order the same
    # with the watch as without it, and with the same processes from start to end; RF-7: each pool closed
    # in order, with warnings as errors, says nothing, runs its clean-up of exit as without the watch,
    # and the program ends normally. No external reference: the comparison is with the same calculation
    # without the watch (rule 1, R12).
    with scenario("orderly") as (program, folder, watched):
        assert len(watched) == 2 * WORKERS and all(one.alive() for one in watched), watched
        (folder / "go").touch()
        assert program.wait(timeout=120) == 0, (folder / "err.txt").read_text(errors="replace")
        assert wait_until(lambda: not any(one.alive() for one in watched), LIMIT) is not None
        runs = {}
        for name in ("with", "without"):
            with open(folder / f"results-{name}.pickle", "rb") as file:
                runs[name] = pickle.load(file)
        for name, run in runs.items():
            assert len(run["started"]) == WORKERS and len(run["answers"]) == TASKS, (name, run["started"])
            assert {pid for pid, _ in run["answers"]} <= set(run["started"]), (name, run)
        with_watch = [arrays for _, arrays in runs["with"]["answers"]]
        without = [arrays for _, arrays in runs["without"]["answers"]]
        assert with_watch == without
        assert with_watch[0] and any(len(data) > 0 for _, _, data in with_watch[0])
        assert (folder / "err.txt").read_bytes() == b""
        for one in watched:
            assert (folder / f"err-{one.pid}.txt").read_text(encoding="utf-8") == "", one.pid
            assert (folder / f"cleanup-{one.pid}").exists(), one.pid  # each closed normally
