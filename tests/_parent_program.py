# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018: the program of the tests of the watch, which opens a pool and dies as a scenario says.

Run as ``python _parent_program.py <scenario> <folder>``. It opens a pool of two processes started with
«spawn», waits until both have answered a task, does what its scenario says and then writes ``ready`` in
the folder. Everything it tells the test goes through files of that folder, never through a pipe: on
Linux and macOS the processes of the pool inherit the output of their parent, and whoever read it would
wait for them to die (spec 018, R8). Its own output goes where the test sends it (files too).

Each process of the pool, the first time it answers, leaves ``token-<pid>`` in the folder: on Linux and
macOS it locks that file with ``fcntl.flock`` and keeps it open while it lives, which the system lets go
of when the process ends. :class:`Watched` is how a test knows, without a library of its own and without
mistaking another process that gets the same number, whether one of them still lives (R1), and how it
kills those that a test leaves alive on purpose (R7).

Imported by the tests for :class:`Watched` and :func:`wait_until`; the processes of the pool import it as
their ``__mp_main__``, so nothing runs at import.
"""

from __future__ import annotations

import functools
import os
import sys
import time
from pathlib import Path

#: the processes of the pool
WORKERS = 2
#: how long a busy task computes, more than any test waits
BUSY_SECONDS = 120.0
#: the longest wait for the processes to answer (a loaded machine of the continuous integration)
START_SECONDS = 60.0

_token = None  # the open, locked file of this process of the pool


# ------------------------------------------------------------ in the processes of the pool

def hold_token(folder: str) -> int:
    """Leave ``token-<pid>`` and, on Linux and macOS, keep it locked while this process lives."""

    global _token
    if _token is None:
        path = Path(folder, f"token-{os.getpid()}")
        if sys.platform == "win32":
            path.touch()
            _token = path
        else:
            import fcntl

            _token = open(path, "w")
            fcntl.flock(_token.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    time.sleep(0.2)  # so that the other process takes the next task
    return os.getpid()


def busy(folder: str) -> int:
    """Say it is busy and compute for :data:`BUSY_SECONDS`, in small operations of NumPy within a loop
    of Python, as the tasks of the two programs do (batches of milliseconds)."""

    import numpy as np

    Path(folder, f"busy-{os.getpid()}").touch()
    values = np.linspace(0.0, 1.0, 1000)
    end = time.monotonic() + BUSY_SECONDS
    while time.monotonic() < end:
        values = np.sin(values) * np.cos(values) + 0.5
    return os.getpid()


_error_output = None  # the file this process of the pool writes its error output to


def program_initializer(folder: str, watch: bool = True) -> None:
    """An initializer of a program (RF-8), in the order R9 asks: the watch first; then the error output of
    this process, Python's and the system's, to ``err-<pid>.txt``, so that RF-5 is seen on every system
    (on Windows the processes of the pool do not inherit their parent's); then a clean-up of exit that
    leaves ``cleanup-<pid>`` if it ever runs. Without ``watch``, the same initializer without the watch, to
    compare with (RF-6, RF-7)."""

    global _error_output
    import atexit

    from ogr_coreblock.processes import watch_parent

    if watch:
        watch_parent()
    pid = os.getpid()
    _error_output = open(Path(folder, f"err-{pid}.txt"), "w", buffering=1, encoding="utf-8")
    os.dup2(_error_output.fileno(), 2)
    sys.stderr = _error_output
    atexit.register(lambda: Path(folder, f"cleanup-{pid}").touch())


def install_twice(folder: str) -> tuple[int, int]:
    """From a task, after the process started (RF-12): the watch twice (RF-10); (pid, watching threads)."""

    import threading

    from ogr_coreblock.processes import THREAD_NAME, watch_parent

    pid = hold_token(folder)
    watch_parent()
    watch_parent()
    return pid, sum(thread.name == THREAD_NAME for thread in threading.enumerate())


#: RF-6: the blocks of the calculation, and how many tasks they are split in
BLOCKS, TASKS = 400, 8


def _flat(result) -> list[tuple[str, tuple, bytes]]:
    """Every array of a result, nested tuples opened, as (dtype, shape, bytes): equal is equal bit for bit."""

    import numpy as np

    if isinstance(result, tuple):
        return [item for part in result for item in _flat(part)]
    array = np.asarray(result)
    return [(array.dtype.str, array.shape, array.tobytes())]


def equilibrium(task: int) -> tuple[int, list]:
    """One task of RF-6: the equilibrium of rigid blocks (spec 006) for its share of :data:`BLOCKS` cases,
    each drawn from the example of ``public.py`` with its own seed; (pid, the result as bytes)."""

    import numpy as np

    from ogr_coreblock.mechanics import block_equilibrium
    from ogr_coreblock.public import _random_block

    share = BLOCKS // TASKS
    cases = [_random_block(np.random.default_rng(seed)) for seed in range(task * share, (task + 1) * share)]
    batch = tuple(np.stack([np.asarray(case[i]) for case in cases]) for i in range(len(cases[0])))
    return os.getpid(), _flat(block_equilibrium(*batch))


# ------------------------------------------------------------ in the program

def _on_each(pool, function, *args) -> dict[int, object]:
    """Run ``function`` until each process of the pool has answered it once: {pid: its answer}."""

    answers: dict[int, object] = {}
    end = time.monotonic() + START_SECONDS
    while len(answers) < WORKERS:
        if time.monotonic() > end:
            raise TimeoutError(f"only {len(answers)} of {WORKERS} processes answered in {START_SECONDS} s")
        futures = [pool.submit(function, *args) for _ in range(WORKERS)]
        for future in futures:
            answer = future.result()
            pid = answer[0] if isinstance(answer, tuple) else answer
            answers.setdefault(pid, answer)
    return answers


def _busy_each(pool, folder: str, pids) -> list:
    """Put each process of the pool to compute, and wait until each says it is busy."""

    futures = [pool.submit(busy, folder) for _ in range(WORKERS)]
    end = time.monotonic() + START_SECONDS
    while not all(Path(folder, f"busy-{pid}").exists() for pid in pids):
        if time.monotonic() > end:
            raise TimeoutError("the processes did not start their tasks")
        time.sleep(0.05)
    return futures


def _ready(folder: str) -> None:
    Path(folder, "ready.tmp").write_text("ready", encoding="utf-8")
    os.replace(Path(folder, "ready.tmp"), Path(folder, "ready"))


def _pool(initializer=None, initargs=()):
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor

    return ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("spawn"),
                               initializer=initializer, initargs=initargs)


def _wait_for_go(folder: str) -> None:
    """Wait until the test has taken the identity of the processes, before this program ends by itself."""

    end = time.monotonic() + START_SECONDS
    while not Path(folder, "go").exists():
        if time.monotonic() > end:
            raise TimeoutError("the test did not say go")
        time.sleep(0.02)


def _wait_for_death() -> None:
    time.sleep(600.0)  # the test kills this program long before


def hold(folder: str) -> None:
    """No pool: this program holds a token itself, to test :class:`Watched`."""

    hold_token(folder)
    _ready(folder)
    _wait_for_death()


def control(folder: str) -> None:
    """Without the watch: the processes, busy, outlive this program (rule 7)."""

    pool = _pool()
    pids = _on_each(pool, hold_token, folder)
    _busy_each(pool, folder, pids)
    _ready(folder)
    _wait_for_death()


def idle(folder: str) -> None:
    """The watch as the initializer of the pool; the processes wait for work (RF-1, RF-2)."""

    from ogr_coreblock.processes import watch_parent

    pool = _pool(initializer=watch_parent)
    _on_each(pool, hold_token, folder)
    _ready(folder)
    _wait_for_death()


def busy_exit(folder: str) -> None:
    """The watch from the program's initializer; the processes busy; the program ends at once, without
    its clean-up of exit (RF-3, RF-4, RF-5, RF-8)."""

    pool = _pool(initializer=program_initializer, initargs=(folder,))
    pids = _on_each(pool, hold_token, folder)
    _busy_each(pool, folder, pids)
    _ready(folder)
    _wait_for_go(folder)
    os._exit(0)


def late(folder: str) -> None:
    """No initializer: a task installs the watch twice, and says how many threads watch (RF-12, RF-10);
    then the processes busy (RF-4)."""

    pool = _pool()
    answers = _on_each(pool, install_twice, folder)
    for pid, threads in answers.values():
        Path(folder, f"threads-{pid}").write_text(str(threads), encoding="utf-8")
    _busy_each(pool, folder, answers)
    _ready(folder)
    _wait_for_death()


def orderly(folder: str) -> None:
    """While the program lives (RF-6, RF-7): the same calculation in a pool with the watch and in one
    without, each closed in order, with warnings as errors; then this program ends normally. What each
    task gave is in ``results-with.pickle`` and ``results-without.pickle``, with the processes each pool
    started with."""

    import pickle
    import warnings

    warnings.simplefilter("error")
    pools = {"with": _pool(program_initializer, (folder, True)),
             "without": _pool(program_initializer, (folder, False))}
    started = {name: sorted(_on_each(pool, hold_token, folder)) for name, pool in pools.items()}
    _ready(folder)
    _wait_for_go(folder)
    for name, pool in pools.items():
        answers = [future.result() for future in [pool.submit(equilibrium, task) for task in range(TASKS)]]
        pool.shutdown(wait=True)
        with open(Path(folder, f"results-{name}.pickle"), "wb") as file:
            pickle.dump({"started": started[name], "answers": answers}, file)


SCENARIOS = {"hold": hold, "control": control, "idle": idle, "busy-exit": busy_exit, "late": late,
             "orderly": orderly}


# ------------------------------------------------------------ in the test

class Watched:
    """One process of a pool, known by what cannot be another process with the same number (R1).

    On Windows, a handle of the process opened while it lives: its number is not given to another
    process while the handle is open. On Linux and macOS, its locked ``token-<pid>``."""

    def __init__(self, folder: str, pid: int):
        self.pid = pid
        self.path = Path(folder, f"token-{pid}")
        self.handle = None
        if sys.platform == "win32":
            import ctypes

            access = 0x00100000 | 0x0001 | 0x1000  # SYNCHRONIZE, PROCESS_TERMINATE, QUERY_LIMITED_INFORMATION
            self.handle = _kernel32().OpenProcess(access, False, pid)
            if not self.handle:
                raise OSError(ctypes.get_last_error(), f"cannot open the process {pid}")

    def alive(self) -> bool:
        if self.handle is not None:
            return _kernel32().WaitForSingleObject(self.handle, 0) == 0x102  # WAIT_TIMEOUT
        import fcntl

        descriptor = os.open(self.path, os.O_RDWR)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        finally:
            os.close(descriptor)  # lets go of the lock too, if it was taken
        return False

    def kill(self) -> None:
        if not self.alive():
            return
        if self.handle is not None:
            _kernel32().TerminateProcess(self.handle, 1)
        else:
            import signal

            os.kill(self.pid, signal.SIGKILL)

    def close(self) -> None:
        if self.handle is not None:
            _kernel32().CloseHandle(self.handle)
            self.handle = None


@functools.cache
def _kernel32():
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel32.TerminateProcess.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.CloseHandle.restype = wintypes.BOOL
    return kernel32


def wait_until(condition, seconds: float, step: float = 0.05) -> float | None:
    """Seconds until ``condition()`` holds, or ``None`` if it does not within ``seconds``."""

    start = time.monotonic()
    while True:
        if condition():
            return time.monotonic() - start
        if time.monotonic() - start > seconds:
            return None
        time.sleep(step)


if __name__ == "__main__":
    SCENARIOS[sys.argv[1]](sys.argv[2])
