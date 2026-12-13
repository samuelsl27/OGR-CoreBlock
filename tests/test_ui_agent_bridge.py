# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: the window's side of the channel (RF-48 to RF-54, RF-58; anomaly A1).

With a host of the test's own (windows that are plain objects) and a ``run_task`` of the test's own
that computes on a thread and lets the user's Cancel be simulated: with the offscreen platform OGR-GUI
computes inline, without its dialog (R14). The requests come from threads, as the channel's do, while
this thread turns the event loop."""

from __future__ import annotations

import dataclasses
import logging
import tempfile
import threading
import time
from pathlib import Path

from _automation import MESSAGES, Workspace, make_program, settings, spanish
from ogr_ui import i18n
from ogr_ui.background import TaskCancelled
from PySide6.QtWidgets import QApplication

from ogr_coreblock.automation.bridge import find_window
from ogr_coreblock.automation.messages import ProjectError
from ogr_coreblock.ui.agent_bridge import AgentBridge

PROGRAM = make_program()


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


class Worker:
    """What ``run_task`` puts on a window while it computes: its stop flag."""

    def __init__(self) -> None:
        self.stop = threading.Event()


class Window:
    def __init__(self, project_id: str) -> None:
        self.project_id = project_id
        self.task_worker = None


class Host:
    """The program's application as the bridge sees it, recording what it is asked to show."""

    def __init__(self) -> None:
        self.workspace = Workspace()
        self.open: list[Window] = []
        self.shown: list[tuple] = []

    def windows(self) -> list[Window]:
        return list(self.open)

    def show_project(self, project_id: str) -> None:
        window = next((w for w in self.open if w.project_id == project_id), None)
        if window is None:
            self.open.append(Window(project_id))
        self.shown.append(("show", project_id))

    def close_quietly(self, window: Window) -> None:
        self.open.remove(window)
        self.shown.append(("close", window.project_id))

    def changed(self, window: Window) -> None:
        self.shown.append(("changed", window.project_id))

    def refresh(self, window: Window) -> None:
        self.shown.append(("refresh", window.project_id))


class RunTask:
    """A ``run_task`` that computes on a thread while the event loop turns, as OGR-GUI's does with a
    display; ``cancel_after`` steps of progress, it does what the user's Cancel does."""

    def __init__(self, cancel_after: int | None = None) -> None:
        self.titles: list[str] = []
        self.cancel_after = cancel_after

    def __call__(self, window, fn, title=""):
        self.titles.append(title)
        worker = Worker()
        window.task_worker = worker
        out: dict = {}
        steps = [0]

        def progress(done, total):
            steps[0] += 1
            if self.cancel_after is not None and steps[0] >= self.cancel_after:
                worker.stop.set()
            if worker.stop.is_set():
                raise TaskCancelled()

        def run():
            try:
                out["result"] = fn(progress)
            except BaseException as error:  # noqa: BLE001
                out["error"] = error

        thread = threading.Thread(target=run)
        thread.start()
        try:
            while thread.is_alive():
                QApplication.processEvents()
                time.sleep(0.002)
        finally:
            window.task_worker = None
        if "error" in out:
            raise out["error"]
        return out["result"]


def _bridge(host=None, **kwargs) -> tuple[AgentBridge, Host]:
    _app()
    host = host or Host()
    kwargs.setdefault("run_task", RunTask())
    return AgentBridge(host, PROGRAM, **kwargs), host


class Asked:
    """A request sent from a thread of its own, as the channel's thread sends it."""

    def __init__(self, bridge: AgentBridge, data: dict) -> None:
        self.result = None
        self.error: BaseException | None = None
        self.thread = threading.Thread(target=self._run, args=(bridge, data))
        self.thread.start()

    def _run(self, bridge, data):
        try:
            self.result = bridge.handle(data)
        except BaseException as error:  # noqa: BLE001
            self.error = error

    @property
    def done(self) -> bool:
        return not self.thread.is_alive()


def _turn(until=lambda: False, seconds: float = 5.0) -> None:
    """Turn the event loop until ``until()`` or ``seconds``."""

    end = time.monotonic() + seconds
    while time.monotonic() < end and not until():
        QApplication.processEvents()
        time.sleep(0.002)


def ask(bridge: AgentBridge, name: str, **kwargs):
    asked = Asked(bridge, {"op": name, "kwargs": kwargs})
    _turn(lambda: asked.done)
    assert asked.done, f"{name} did not end"
    if asked.error is not None:
        raise asked.error
    return asked.result


# ------------------------------------------------------------ T22, RF-48, RF-51, RF-54


def test_requests_run_on_the_windows_thread_in_their_order_with_the_same_call():
    bridge, host = _bridge()
    threads = []
    original = PROGRAM.operations["slope_set"]

    def recording(workspace, project_id: str, dip: float, height: float = 10.0) -> dict:
        threads.append((threading.current_thread() is threading.main_thread(), dip))
        return original(workspace, project_id, dip, height)

    bridge.program = dataclasses.replace(PROGRAM, operations={**PROGRAM.operations, "slope_set": recording})
    project_id = ask(bridge, "project_new")["project_id"]
    asked = []
    for dip in (10, 20, 30):
        asked.append(Asked(bridge, {"op": "slope_set", "kwargs": {"project_id": project_id, "dip": dip}}))
        time.sleep(0.01)
    _turn(lambda: all(a.done for a in asked))
    assert threads == [(True, 10), (True, 20), (True, 30)]


def test_a_change_is_a_change_of_the_window_and_undoing_it_is_another_step():
    bridge, host = _bridge()
    project_id = ask(bridge, "project_new")["project_id"]
    ask(bridge, "slope_set", project_id=project_id, dip=70)
    assert ask(bridge, "undo", project_id=project_id)["dip"] == 45.0
    assert host.shown == [("show", "p1"), ("changed", "p1"), ("changed", "p1")]


def test_what_the_window_shows_after_each_kind_of_operation():
    bridge, host = _bridge()
    with tempfile.TemporaryDirectory() as folder:
        ask(bridge, "project_new")
        ask(bridge, "project_open", path=str(Path(folder) / "cut.json"))
        ask(bridge, "slope_get", project_id="p1")  # a reading shows nothing
        ask(bridge, "results_export", project_id="p1", path=str(Path(folder) / "out.csv"))
        ask(bridge, "project_save", project_id="p1", path=str(Path(folder) / "cut.json"))
        ask(bridge, "compute", project_id="p2")
        ask(bridge, "project_close", project_id="p2")
    assert host.shown == [("show", "p1"), ("show", "p2"), ("refresh", "p1"), ("refresh", "p1"), ("refresh", "p2"),
                          ("close", "p2")]
    assert [w.project_id for w in host.open] == ["p1"]


def test_an_error_of_an_operation_goes_back_as_it_is_and_the_bridge_goes_on():
    bridge, host = _bridge()
    project_id = ask(bridge, "project_new")["project_id"]
    try:
        ask(bridge, "slope_set", project_id=project_id, dip=95)
    except ProjectError as error:
        assert error.said.code == "slope.dip"
    else:
        raise AssertionError("no error")
    assert ask(bridge, "slope_get", project_id=project_id)["dip"] == 45.0


def test_a_program_without_a_kind_for_an_operation_has_no_window_side():
    kinds = {k: v for k, v in PROGRAM.catalog.kinds.items() if k != "undo"}
    _app()
    try:
        AgentBridge(Host(), make_program(catalog_changes={"kinds": kinds}), run_task=RunTask())
    except ValueError as error:
        assert "undo: the catalogue gives it no kind" in str(error)
    else:
        raise AssertionError("built without a kind for undo")


def test_through_the_channel_itself():
    bridge, host = _bridge()
    with settings():
        bridge.start()
        try:
            out = {}
            thread = threading.Thread(target=lambda: out.update(find_window(PROGRAM).call("project_new")))
            thread.start()
            _turn(lambda: not thread.is_alive())
        finally:
            bridge.close()
    assert out == {"project_id": "p1"} and host.shown == [("show", "p1")]


# ------------------------------------------------------------ T23, RF-49, A1: the user's calculation


def test_a_request_waits_while_the_user_computes_and_runs_when_it_ends():
    bridge, host = _bridge()
    project_id = ask(bridge, "project_new")["project_id"]
    window = host.open[0]
    window.task_worker = Worker()  # the user pressed Compute
    asked = Asked(bridge, {"op": "slope_set", "kwargs": {"project_id": project_id, "dip": 60}})
    _turn(seconds=0.4)
    assert not asked.done and host.workspace.projects[project_id]["dip"] == 45.0
    window.task_worker = None
    _turn(lambda: asked.done)
    assert asked.done and asked.result["dip"] == 60.0


def test_cancelling_leaves_the_users_calculation_and_drops_the_agents_requests_of_that_project():
    bridge, host = _bridge()
    ask(bridge, "project_new")
    ask(bridge, "project_new")
    first, second = host.open
    users = Worker()
    first.task_worker = users
    to_first = Asked(bridge, {"op": "slope_set", "kwargs": {"project_id": "p1", "dip": 60}})
    to_second = Asked(bridge, {"op": "slope_set", "kwargs": {"project_id": "p2", "dip": 70}})
    _turn(seconds=0.2)
    assert bridge.handle({"cancel": "p1"}) == {"cancelled": "p1"}
    _turn(lambda: to_first.done)
    assert isinstance(to_first.error, ProjectError) and to_first.error.said.code == "compute.cancelled"
    assert not users.stop.is_set() and not to_second.done  # the user's calculation goes on
    first.task_worker = None
    _turn(lambda: to_second.done)
    assert to_second.result["dip"] == 70.0 and host.workspace.projects["p1"]["dip"] == 45.0


def test_cancelling_without_a_project_drops_every_request_waiting():
    bridge, host = _bridge()
    ask(bridge, "project_new")
    host.open[0].task_worker = Worker()
    waiting = [Asked(bridge, {"op": "slope_get", "kwargs": {"project_id": "p1"}}), Asked(bridge, {"op": "project_list",
                                                                                                  "kwargs": {}})]
    _turn(seconds=0.2)
    bridge.handle({"cancel": None})
    _turn(lambda: all(a.done for a in waiting))
    assert all(a.error.said.code == "compute.cancelled" for a in waiting)


def test_cancelling_stops_the_calculation_the_channel_started():
    host = Host()
    host.workspace.steps, host.workspace.step_seconds = 200, 0.01
    bridge, host = _bridge(host)
    ask(bridge, "project_new")
    seen = []

    def cancel():  # from the channel's thread, while the window's thread computes
        end = time.monotonic() + 5
        while host.open[0].task_worker is None and time.monotonic() < end:
            time.sleep(0.005)
        seen.append(host.open[0].task_worker)
        bridge.handle({"cancel": "p1"})

    asked = Asked(bridge, {"op": "compute", "kwargs": {"project_id": "p1"}})
    canceller = threading.Thread(target=cancel)
    canceller.start()
    _turn(lambda: asked.done)
    canceller.join(5)
    assert seen[0] is not None and seen[0].stop.is_set()
    assert isinstance(asked.error, ProjectError) and asked.error.said.code == "compute.cancelled"


# ------------------------------------------------------------ T24, RF-50, RF-52, RF-53, RF-58


def test_a_long_operation_runs_with_the_dialog_titled_computing_and_the_translator_of_the_window():
    run_task = RunTask()
    bridge, host = _bridge(run_task=run_task, translator=spanish)
    ask(bridge, "project_new")
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        result = ask(bridge, "compute", project_id="p1")
    finally:
        i18n.set_language(previous)
    assert run_task.titles == ["Calculando"]
    assert result["written_in"] == "Calculado en {steps} pasos"  # the translator went in «translate»
    assert host.workspace.calls == ["compute translate=True"]


def test_the_users_cancel_of_the_dialog_is_the_cancellation():
    host = Host()
    host.workspace.steps = 10
    bridge, host = _bridge(host, run_task=RunTask(cancel_after=2))
    ask(bridge, "project_new")
    try:
        ask(bridge, "compute", project_id="p1")
    except ProjectError as error:
        assert error.said.code == "compute.cancelled" and error.said.english == MESSAGES.say(
            "compute.cancelled").english
    else:
        raise AssertionError("not cancelled")


def test_an_operation_the_program_attends_itself_and_a_long_one_it_computes_its_way():
    seen = []

    def view_image(view: str = "3d", project_id: str | None = None) -> dict:
        seen.append(("view", view))
        return {"png": b"\x89PNG", "view": view}

    def runner(window, name, kwargs):
        seen.append(("runner", window.project_id, name, sorted(kwargs)))
        return {"ran": name}

    bridge, host = _bridge(handlers={"view_image": view_image}, runners={"compute": runner})
    ask(bridge, "project_new")
    assert ask(bridge, "view_image", view="plan") == {"png": b"\x89PNG", "view": "plan"}
    assert ask(bridge, "compute", project_id="p1") == {"ran": "compute"}
    assert seen == [("view", "plan"), ("runner", "p1", "compute", ["project_id", "translate"])]
    assert host.shown[-1] == ("refresh", "p1")


def test_a_long_operation_of_a_project_without_a_window_is_computed_without_the_dialog_and_logged():
    run_task = RunTask()
    bridge, host = _bridge(run_task=run_task)
    project_id = ask(bridge, "project_new")["project_id"]
    host.open.clear()  # its window was closed by the user
    records = []
    handler = logging.Handler()
    handler.emit = records.append
    logger = logging.getLogger("ogr_coreblock.ui.agent_bridge")
    level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        result = ask(bridge, "compute", project_id=project_id)
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
    assert result["fs"] == float("inf") and run_task.titles == []
    assert any("compute" in record.getMessage() and project_id in record.getMessage() for record in records)


def test_by_default_the_task_runner_and_the_translator_are_those_of_ogr_gui():
    from ogr_ui.background import run_task
    from ogr_ui.i18n import tr

    _app()
    bridge = AgentBridge(Host(), PROGRAM)
    assert bridge.run_task is run_task and bridge.translator is tr
