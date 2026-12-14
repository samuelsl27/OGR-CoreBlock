# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018: the processes of a pool end with the program that made them, however it ends.

There is no external numerical reference: the watch is not a formula (rule 1, R12). The reference of
its behaviour is the standard library's code on how a process made with «spawn» knows its parent
(``multiprocessing/spawn.py``, ``process.py``, ``popen_spawn_posix.py``; spec 018, plan).

Each test runs ``_parent_program.py``, which opens a pool of two processes, and kills it or lets it end
as the requirement says; the five seconds count from when ``wait()`` on that program returns (R1). The
test of control, without the watch, shows that these tests see the failure (rule 7). This process never
opens a pool, and whatever a test leaves alive it kills in its ``finally`` (rule 5, R7); no wait is
without a limit (R8). None of these tests is in ``TIMED``: five seconds are a limit of correctness that
the watch meets in milliseconds, and the continuous integration must run them (plan).
"""

from __future__ import annotations

import contextlib
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from _parent_program import START_SECONDS, WORKERS, Watched, wait_until

PROGRAM = Path(__file__).resolve().parent / "_parent_program.py"
#: RF-2, RF-3: the most a process of the pool may outlive its parent
LIMIT = 5.0


@contextlib.contextmanager
def scenario(name: str):
    """Run the program in ``name``; give (program, folder, watched) once it is ``ready``, and clean up."""

    folder = Path(tempfile.mkdtemp(prefix="ogr-coreblock-018-"))
    watched: list[Watched] = []
    with open(folder / "out.txt", "wb") as out, open(folder / "err.txt", "wb") as err:
        program = subprocess.Popen([sys.executable, str(PROGRAM), name, str(folder)],
                                   stdin=subprocess.DEVNULL, stdout=out, stderr=err)
    try:
        started = wait_until(lambda: (folder / "ready").exists() or program.poll() is not None,
                             START_SECONDS * 1.5)
        if started is None or not (folder / "ready").exists():
            raise AssertionError(f"{name}: the program did not get ready (exit {program.poll()}):\n"
                                 + (folder / "err.txt").read_text(encoding="utf-8", errors="replace"))
        for token in sorted(folder.glob("token-*")):
            watched.append(Watched(str(folder), int(token.name.split("-")[1])))
        yield program, folder, watched
    finally:
        if program.poll() is None:
            program.kill()
        program.wait(timeout=30)
        for one in watched:
            one.kill()
        for one in watched:
            wait_until(lambda: not one.alive(), LIMIT)
            one.close()
        for _ in range(50):  # Windows lets go of the files of a dead process a moment later
            shutil.rmtree(folder, ignore_errors=True)
            if not folder.exists():
                break
            time.sleep(0.1)


def test_a_watched_process_goes_from_alive_to_ended_when_killed():
    # the identity itself (R1, R7): a process that holds its token, then killed through it. The program
    # holds it itself; on Windows the interpreter of a virtual environment is a launcher that runs the
    # program in a process of its own, so its number need not be ``program.pid``
    with scenario("hold") as (program, _folder, watched):
        assert len(watched) == 1, [one.pid for one in watched]
        assert watched[0].alive()
        watched[0].kill()
        assert wait_until(lambda: not watched[0].alive(), LIMIT) is not None
        assert program.wait(timeout=LIMIT) is not None


def test_without_the_watch_the_processes_outlive_their_parent():
    # rule 7: the failure the watch mends, seen by the same means as the tests of the watch see its end
    with scenario("control") as (program, _folder, watched):
        assert len(watched) == WORKERS and all(one.alive() for one in watched), watched
        program.kill()
        program.wait(timeout=30)
        time.sleep(LIMIT)
        assert all(one.alive() for one in watched), "a process of the pool ended without the watch"


def _ended_after_its_parent(program, watched) -> float | None:
    """Seconds from when the parent is known dead (``wait()`` returns, R1) until each process of the pool
    has ended, or ``None`` past :data:`LIMIT`."""

    program.wait(timeout=30)
    return wait_until(lambda: not any(one.alive() for one in watched), LIMIT)


def test_killed_with_its_processes_waiting_the_pool_ends_within_five_seconds():
    # RF-1, RF-2: the watch as the initializer of the pool; the parent killed by the system
    with scenario("idle") as (program, _folder, watched):
        assert len(watched) == WORKERS and all(one.alive() for one in watched), watched
        program.kill()
        seconds = _ended_after_its_parent(program, watched)
        assert seconds is not None, f"alive {LIMIT} s after their parent: {[o.pid for o in watched if o.alive()]}"


def test_ended_at_once_with_its_processes_busy_the_pool_ends_within_five_seconds_saying_nothing():
    # RF-3: the parent ends without its clean-up of exit (os._exit); RF-4: its processes are in a task;
    # RF-8: the watch installed from the program's own initializer; RF-5: no clean-up of exit runs in
    # them and nothing is written to their error output
    with scenario("busy-exit") as (program, folder, watched):
        assert len(watched) == WORKERS and all(one.alive() for one in watched), watched
        assert all((folder / f"busy-{one.pid}").exists() for one in watched)
        (folder / "go").touch()
        seconds = _ended_after_its_parent(program, watched)
        assert seconds is not None, f"alive {LIMIT} s after their parent: {[o.pid for o in watched if o.alive()]}"
        for one in watched:
            error = folder / f"err-{one.pid}.txt"
            assert error.exists(), error
            assert error.read_text(encoding="utf-8") == "", error.read_text(encoding="utf-8")
        assert not list(folder.glob("cleanup-*")), list(folder.glob("cleanup-*"))
        # The error output of the program itself is not checked: on Linux and macOS its resource tracker
        # (a process of the standard library, not of the pool) warns about the semaphores of a pool whose
        # program ended at once, with or without the watch. RF-5 is about the processes of the pool.


def test_installed_late_and_twice_from_a_task_one_watch_ends_the_busy_pool_within_five_seconds():
    # RF-12: the watch installed from a task, after the process started; RF-10: twice, one thread;
    # RF-4: the processes in a task when the parent is killed
    with scenario("late") as (program, folder, watched):
        assert len(watched) == WORKERS and all(one.alive() for one in watched), watched
        threads = {one.pid: (folder / f"threads-{one.pid}").read_text(encoding="utf-8") for one in watched}
        assert set(threads.values()) == {"1"}, threads
        program.kill()
        seconds = _ended_after_its_parent(program, watched)
        assert seconds is not None, f"alive {LIMIT} s after their parent: {[o.pid for o in watched if o.alive()]}"
