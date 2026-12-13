# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The window's side of the channel with the MCP server of a program (spec 017, RF-48 to RF-53,
RF-58).

The channel (:class:`~ogr_coreblock.automation.bridge.BridgeServer`) receives the requests in a
thread of its own; here each one goes to a queue and a signal wakes the window's thread, which runs
them one at a time, in the order they came, with the same ``call`` of its actions — so a change is a
step of the window's history, which Ctrl+Z undoes (RF-48, B9) — and then shows what changed (RF-51).
The long calculations run with OGR-GUI's dialog of progress, which has Cancel (RF-50, B2).

While a window computes something the channel did not start (the user's Compute), the requests wait
in the queue: ``run_task`` waits with an event loop that would otherwise run them inside that
calculation, changing the model while it is read (anomaly A1). A cancel from the server is attended
at once, in the channel's thread: it stops only the calculation the channel started and drops the
agent's requests still waiting; the user's calculation goes on (RF-49, R4).

The program gives a ``host`` that adapts its application: ``workspace``; ``windows()``, each with
``project_id`` and ``task_worker`` (OGR-GUI puts it while it computes); ``show_project(project_id)``
(its window, opened or activated); ``close_quietly(window)``; ``changed(window)`` and
``refresh(window)``.
"""

from __future__ import annotations

import collections
import inspect
import logging
import threading
from typing import Any, Callable

from ogr_ui.background import TaskCancelled, run_task
from ogr_ui.i18n import tr
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication

from ..automation.bridge import MAX_BYTES, BridgeServer
from ..automation.calls import call
from ..automation.program import Program, check_program

log = logging.getLogger(__name__)

#: how often a request waiting for the user's calculation looks again (ms)
POLL_MS = 100


class _Request:
    def __init__(self, data: dict) -> None:
        self.data = data
        self.done = threading.Event()
        self.result: Any = None
        self.error: BaseException | None = None

    @property
    def project_id(self) -> Any:
        return (self.data.get("kwargs") or {}).get("project_id")


class AgentBridge(QObject):
    """The channel of the windows of ``host`` for ``program``.

    ``run_task`` computes a long operation with the dialog of progress (OGR-GUI's by default; the
    tests give one of their own); ``handlers`` are the operations the program attends itself
    (name → function of the arguments: the picture of a view); ``runners`` the long ones it computes
    its own way (name → ``runner(window, name, kwargs)``, cancelled by the ``task_worker`` it puts, as
    ``run_task``); ``translator`` goes in the program's translator argument of a long operation, so
    the files the window writes are in its language (OGR-GUI's ``tr`` by default)."""

    _wake = Signal()

    def __init__(self, host: Any, program: Program, run_task: Callable | None = None,
                 handlers: dict[str, Callable] | None = None, runners: dict[str, Callable] | None = None,
                 translator: Callable[[str], str] | None = None, max_bytes: int = MAX_BYTES) -> None:
        super().__init__()
        check_program(program)  # RF-54
        self.host = host
        self.program = program
        self.run_task = run_task or globals()["run_task"]
        self.handlers = dict(handlers or {})
        self.runners = dict(runners or {})
        self.translator = translator or tr
        self._queue: collections.deque[_Request] = collections.deque()
        self._lock = threading.Lock()
        self._busy = False
        #: the window and project of the calculation the channel runs now, if any
        self._ours: tuple[Any, Any] | None = None
        self._wake.connect(self._drain, Qt.ConnectionType.QueuedConnection)
        self.server = BridgeServer(program, self.handle, max_bytes)

    def start(self) -> None:
        self.server.start()

    def close(self) -> None:
        self.server.close()

    # -------------------------------------------------------- the channel's thread

    def handle(self, data: dict) -> Any:
        """A request of the channel: a cancel at once; anything else queued for the window's thread,
        waiting for its answer."""

        if "cancel" in data:
            self._cancel(data["cancel"])
            return {"cancelled": data["cancel"]}
        request = _Request(data)
        with self._lock:
            self._queue.append(request)
        self._wake.emit()
        request.done.wait()
        if request.error is not None:
            raise request.error
        return request.result

    def _cancel(self, project_id: Any) -> None:
        """RF-49: the agent's requests of ``project_id`` still waiting (all, without one) answer
        ``compute.cancelled``; the calculation the channel runs for it stops; the user's does not."""

        with self._lock:
            dropped = [r for r in self._queue if project_id is None or r.project_id == project_id]
            for request in dropped:
                self._queue.remove(request)
        for request in dropped:
            request.error = self._cancelled()
            request.done.set()
        ours = self._ours
        if ours is not None and (project_id is None or ours[1] == project_id):
            worker = getattr(ours[0], "task_worker", None)
            if worker is not None:
                worker.stop.set()

    def _cancelled(self) -> BaseException:
        return self.program.error(self.program.messages.say("compute.cancelled"))

    # -------------------------------------------------------- the window's thread

    def _user_computing(self) -> bool:
        """Whether a window computes something the channel did not start (A1)."""

        return self._ours is None and any(getattr(w, "task_worker", None) is not None for w in self.host.windows())

    def _drain(self) -> None:
        """The requests waiting, one at a time and in their order (RF-48); none while the user computes."""

        if self._busy:
            return
        self._busy = True
        try:
            while True:
                if self._user_computing():
                    QTimer.singleShot(POLL_MS, self._drain)
                    return
                with self._lock:
                    if not self._queue:
                        return
                    request = self._queue.popleft()
                try:
                    request.result = self.dispatch(request.data["op"], dict(request.data.get("kwargs") or {}))
                except BaseException as error:  # noqa: BLE001  (every failure goes back to the server)
                    request.error = error
                finally:
                    request.done.set()
        finally:
            self._busy = False

    def _window(self, project_id: Any) -> Any:
        windows = self.host.windows()
        if project_id is None:
            active = QApplication.activeWindow()
            return active if active in windows else (windows[0] if windows else None)
        return next((w for w in windows if w.project_id == project_id), None)

    def dispatch(self, name: str, kwargs: dict) -> Any:
        """Run ``name`` as the window's actions do, and show what changed."""

        if name in self.handlers:
            return self.handlers[name](**kwargs)  # RF-52
        if name in self.program.catalog.long:
            result = self._long(name, kwargs)
        else:
            result = call(self.program, self.host.workspace, name, **kwargs)
        self._show(name, kwargs, result)
        return result

    def _long(self, name: str, kwargs: dict) -> Any:
        """RF-50: a long calculation with the dialog of progress and its Cancel; RF-58: without the
        dialog when its project has no window."""

        project_id = kwargs.get("project_id")
        window = self._window(project_id)
        operation = self.program.operations.get(name)
        takes = inspect.signature(operation).parameters if operation is not None else {}
        if window is None or ("progress" not in takes and name not in self.runners):
            log.info("%s of project %s: no window shows it, computed without the dialog of progress", name,
                     project_id)
            return call(self.program, self.host.workspace, name, **kwargs)
        argument = self.program.translator_argument
        if argument is not None and argument in takes:
            kwargs.setdefault(argument, self.translator)  # the files the window writes, in its language
        self._ours = (window, project_id)
        try:
            if name in self.runners:
                return self.runners[name](window, name, kwargs)

            def task(progress):
                worker = getattr(window, "task_worker", None)
                extra = {}
                if "cancelled" in takes and worker is not None:
                    extra["cancelled"] = worker.stop.is_set
                return call(self.program, self.host.workspace, name, progress=progress, **kwargs, **extra)

            return self.run_task(window, task, tr("Computing"))
        except (TaskCancelled, *self.program.cancelled):
            raise self._cancelled() from None
        finally:
            self._ours = None

    def _show(self, name: str, kwargs: dict, result: Any) -> None:
        """RF-51: what changed, in its window."""

        catalog = self.program.catalog
        if name in catalog.opens_project:
            if isinstance(result, dict) and result.get("project_id") is not None:
                self.host.show_project(result["project_id"])
            return
        if name in catalog.closes_project:
            window = self._window(kwargs.get("project_id"))
            if window is not None:
                self.host.close_quietly(window)
            return
        window = self._window(kwargs["project_id"]) if "project_id" in kwargs else None
        if window is None:
            return
        kind = catalog.kinds.get(name)
        if kind in ("edit", "history"):
            self.host.changed(window)
        elif kind in ("compute", "project", "file") or name in catalog.long:
            self.host.refresh(window)
