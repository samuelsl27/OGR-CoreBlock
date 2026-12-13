# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Long calculations as jobs with a state, a progress and a cancel (spec 017, RF-16 to RF-21,
RF-56).

A job runs a function in a thread of its own: ``function(cancelled, progress)``, where
``cancelled()`` becomes true when the job is cancelled and ``progress(done, total)`` says how far it
is. Its state is ``running``, then ``done`` (with its result), ``failed`` (with its error) or
``cancelled``. The MCP server answers a long call with its result when it ends within a short wait,
and with its job otherwise.
"""

from __future__ import annotations

import collections
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from .calls import Words, error_info, same
from .messages import Messages, ProjectError

#: RF-19: a long call answers its result when it ends within this wait, its job otherwise
WAIT_SECONDS = 2.0
#: RF-56 (R5): the finished jobs a server keeps; the running ones are always kept
KEEP_FINISHED = 50
RUNNING, DONE, FAILED, CANCELLED = "running", "done", "failed", "cancelled"


@dataclass
class Job:
    """One job: its id («j1»), its operation, its state, its progress and what it ended with."""

    id: str
    operation: str
    state: str = RUNNING
    done: int | None = None
    total: int | None = None
    result: Any = None
    error: ProjectError | None = None
    started: float = field(default_factory=time.monotonic)
    finished: float | None = None
    stop: threading.Event = field(default_factory=threading.Event)
    ended: threading.Event = field(default_factory=threading.Event)
    #: what cancels it besides its flag (the Cancel of the window, through the channel)
    on_cancel: Callable[[], None] | None = None

    def as_dict(self, words: Words = same) -> dict:
        """RF-17: its id, operation, state, progress (null when unknown), seconds and, when it ended,
        its result or its error (RF-14) written with ``words``."""

        out: dict[str, Any] = {"job_id": self.id, "operation": self.operation, "state": self.state,
                               "progress": None if self.total is None else {"done": self.done, "total": self.total},
                               "seconds": round((self.finished or time.monotonic()) - self.started, 3)}
        if self.state in (DONE, CANCELLED) and self.result is not None:
            out["result"] = self.result
        elif self.state == FAILED and self.error is not None:
            out["error"] = error_info(self.error, words)
        return out


class Jobs:
    """The jobs of a server, by their id.

    ``messages`` is the program's catalogue; ``cancelled``, the exceptions that mean the calculation
    was cancelled; ``error``, the program's error; ``wait_seconds``, the short wait of a long call
    (RF-19); ``keep_finished``, how many finished jobs it keeps (RF-56)."""

    def __init__(self, messages: Messages, cancelled: tuple[type[BaseException], ...] = (),
                 error: type[ProjectError] = ProjectError, wait_seconds: float = WAIT_SECONDS,
                 keep_finished: int = KEEP_FINISHED) -> None:
        self.messages = messages
        self.cancelled = tuple(cancelled)
        self.error = error
        self.wait_seconds = wait_seconds
        self.keep_finished = keep_finished
        self._jobs: dict[str, Job] = {}
        self._finished: collections.deque[str] = collections.deque()
        self._next = 1
        self._lock = threading.Lock()

    def start(self, operation: str, function: Callable[[Callable[[], bool], Callable[[int, int], None]], Any],
              on_cancel: Callable[[], None] | None = None) -> Job:
        """Run ``function(cancelled, progress)`` as a new job of ``operation`` (RF-16)."""

        with self._lock:
            job = Job(f"j{self._next}", operation, on_cancel=on_cancel)
            self._next += 1
            self._jobs[job.id] = job

        def progress(done: int, total: int) -> None:
            job.done, job.total = int(done), int(total)

        def run() -> None:
            try:
                job.result = function(job.stop.is_set, progress)
                job.state = CANCELLED if job.stop.is_set() and _cancelled_result(job.result) else DONE
            except self.cancelled:
                job.state = CANCELLED
            except ProjectError as error:
                job.state, job.error = FAILED, error
            except Exception as error:  # noqa: BLE001  (RF-20: said with its type, never lost in a thread)
                job.state = FAILED
                job.error = self.error(self.messages.say("api.internal", operation=operation,
                                                         kind=type(error).__name__, detail=str(error)))
            finally:
                job.finished = time.monotonic()
                self._forget(job)
                job.ended.set()

        threading.Thread(target=run, name=f"ogr-automation-{job.id}", daemon=True).start()
        return job

    def _forget(self, job: Job) -> None:
        """RF-56: the oldest finished jobs beyond ``keep_finished`` are forgotten."""

        with self._lock:
            self._finished.append(job.id)
            while len(self._finished) > self.keep_finished:
                self._jobs.pop(self._finished.popleft(), None)

    def wait(self, job: Job, seconds: float | None = None) -> bool:
        """Whether ``job`` ended within ``seconds`` (by default, the short wait)."""

        return job.ended.wait(self.wait_seconds if seconds is None else seconds)

    def get(self, job_id: str) -> Job:
        """The job ``job_id``; one that does not exist or was forgotten is ``job.unknown`` (RF-21)."""

        try:
            return self._jobs[job_id]
        except KeyError:
            raise self.error(self.messages.say("job.unknown", job_id=job_id)) from None

    def cancel(self, job_id: str) -> Job:
        """Ask ``job_id`` to stop and call what it declared (RF-18); a job that ended stays as it
        ended."""

        job = self.get(job_id)
        if job.state == RUNNING:
            job.stop.set()
            if job.on_cancel is not None:
                job.on_cancel()
        return job

    def listing(self) -> list[Job]:
        """Every job kept, in the order they started."""

        with self._lock:
            return list(self._jobs.values())


def _cancelled_result(result: Any) -> bool:
    """A run that stopped and said so (a batch): its result is kept and its state is «cancelled»."""

    return isinstance(result, dict) and bool(result.get("cancelled"))
