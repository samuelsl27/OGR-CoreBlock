# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""A toy program of Block for the tests of spec 017 (plan, «Estrategia de tests»). Not a file of
tests: the runner only loads ``test_*.py``.

It has what a program gives the automation: a workspace of projects, a table of operations (one of
each kind, the projects, a long calculation with progress, cancel and translator, an open-ended one,
paths read and written, an optional project), its catalogue, its messages with the eight codes of the
core and its cancellation. No test depends on the repositories of the programs.
"""

from __future__ import annotations

import contextlib
import dataclasses
import os
import tempfile
import time
from pathlib import Path
from typing import Callable

from ogr_coreblock.automation.bridge import BridgeServer
from ogr_coreblock.automation.messages import FieldError, Messages, ProjectError
from ogr_coreblock.automation.program import Catalog, Program

MESSAGES = Messages({
    "api.internal": "{operation} failed unexpectedly ({kind}): {detail}",
    "api.unknown_operation": "There is no operation «{name}»",
    "api.argument_unknown": "{operation} has no argument «{argument}»: it takes {arguments}",
    "api.argument_missing": "{operation} needs the argument «{argument}»",
    "api.project_needed": "Give the project (project_id): {count} projects are open",
    "job.unknown": "There is no job «{job_id}»",
    "mcp.outside_workdir": "{path} is outside the working folder {workdir}",
    "compute.cancelled": "The calculation was cancelled",
    "api.no_project": "There is no open project «{project_id}»",
    "api.nothing_to_undo": "There is nothing to undo",
    "slope.dip": "{path}: the dip must be from 0 to 90°, not {found}",
    "compute.done": "Computed in {steps} steps",
    "export.written": "Written to {path}",
})

#: the Spanish of some of them, as a program's translator
SPANISH = {
    "The calculation was cancelled": "Se canceló el cálculo",
    "Computed in {steps} steps": "Calculado en {steps} pasos",
    "Written to {path}": "Escrito en {path}",
    "{path}: the dip must be from 0 to 90°, not {found}": "{path}: el buzamiento va de 0 a 90°, no {found}",
}


def spanish(text: str) -> str:
    return SPANISH.get(text, text)


class ApiError(ProjectError):
    """The program's error of the API."""


class Cancelled(Exception):
    """The program's cancelled calculation."""


class Workspace:
    """Projects by id, each a dict with its path, its slope and its history."""

    def __init__(self, steps: int = 3, step_seconds: float = 0.0) -> None:
        self.projects: dict[str, dict] = {}
        self.next = 1
        self.steps = steps
        self.step_seconds = step_seconds
        self.calls: list[str] = []

    def project(self, project_id: str) -> dict:
        try:
            return self.projects[project_id]
        except KeyError:
            raise ApiError(MESSAGES.say("api.no_project", project_id=project_id)) from None


def project_new(workspace: Workspace, name: str = "Untitled") -> dict:
    """A new project, open."""

    project_id = f"p{workspace.next}"
    workspace.next += 1
    workspace.projects[project_id] = {"name": name, "path": None, "dip": 45.0, "height": 10.0, "history": []}
    return {"project_id": project_id}


def project_open(workspace: Workspace, path: Path) -> dict:
    """Open the project of ``path``."""

    result = project_new(workspace, Path(path).stem)
    workspace.projects[result["project_id"]]["path"] = str(path)
    return result


def project_save(workspace: Workspace, project_id: str, path: Path | None = None) -> dict:
    """Save the project, to ``path`` or to the file it came from."""

    project = workspace.project(project_id)
    project["path"] = str(path) if path is not None else project["path"]
    return {"path": project["path"]}


def project_close(workspace: Workspace, project_id: str) -> dict:
    """Close the project."""

    workspace.project(project_id)
    del workspace.projects[project_id]
    return {"closed": project_id}


def project_list(workspace: Workspace) -> dict:
    """The open projects."""

    return {"projects": [{"project_id": k, "path": v["path"]} for k, v in workspace.projects.items()]}


def slope_get(workspace: Workspace, project_id: str) -> dict:
    """The slope of the project."""

    project = workspace.project(project_id)
    return {"dip": project["dip"], "height": project["height"]}


def slope_set(workspace: Workspace, project_id: str, dip: float, height: float = 10.0) -> dict:
    """Set the slope: ``dip`` in degrees and ``height`` in metres."""

    if not 0 <= dip <= 90:
        raise FieldError(MESSAGES.say("slope.dip", path="slope.dip", found=dip), "slope.dip")
    project = workspace.project(project_id)
    project["history"].append((project["dip"], project["height"]))
    project["dip"], project["height"] = float(dip), float(height)
    return slope_get(workspace, project_id)


def undo(workspace: Workspace, project_id: str) -> dict:
    """Undo the last change."""

    project = workspace.project(project_id)
    if not project["history"]:
        raise ApiError(MESSAGES.say("api.nothing_to_undo"))
    project["dip"], project["height"] = project["history"].pop()
    return slope_get(workspace, project_id)


def compute(workspace: Workspace, project_id: str, progress: Callable | None = None,
            cancelled: Callable | None = None, translate: Callable | None = None) -> dict:
    """Compute the project, step by step."""

    workspace.project(project_id)
    workspace.calls.append(f"compute translate={translate is not None}")
    for step in range(workspace.steps):
        if cancelled is not None and cancelled():
            raise Cancelled()
        time.sleep(workspace.step_seconds)
        if progress is not None:
            progress(step + 1, workspace.steps)
    said = MESSAGES.say("compute.done", steps=workspace.steps)
    return {"fs": float("inf"), "note": said.as_dict(),
            "written_in": (translate or (lambda text: text))("Computed in {steps} steps")}


def results_export(workspace: Workspace, project_id: str, path: Path, translate: Callable | None = None) -> dict:
    """Write the results of the project to ``path``."""

    workspace.project(project_id)
    words = translate or (lambda text: text)
    Path(path).write_text(words("Computed in {steps} steps"), encoding="utf-8")
    return {"note": MESSAGES.say("export.written", path=str(path)).as_dict()}


def display_set(workspace: Workspace, project_id: str, **options) -> dict:
    """Set display options by name."""

    workspace.project(project_id)["display"] = dict(options)
    return {"display": dict(options)}


def joints_import(workspace: Workspace, project_id: str, paths: list[str]) -> dict:
    """Import the joints of the files ``paths``."""

    workspace.project(project_id)
    return {"read": [str(p) for p in paths]}


def units_convert(workspace: Workspace, value: float, project_id: str | None = None) -> dict:
    """Convert ``value`` to the units of the project, or of the program without one."""

    return {"value": value, "project_id": project_id}


OPERATIONS: dict[str, Callable] = {
    "project_new": project_new, "project_open": project_open, "project_save": project_save,
    "project_close": project_close, "project_list": project_list,
    "slope_get": slope_get, "slope_set": slope_set, "undo": undo, "compute": compute,
    "results_export": results_export, "display_set": display_set, "joints_import": joints_import,
    "units_convert": units_convert,
}

CATALOG = Catalog(
    kinds={"project_new": "project", "project_open": "project", "project_save": "project",
           "project_close": "project", "project_list": "read", "slope_get": "read", "slope_set": "edit",
           "undo": "history", "compute": "compute", "results_export": "file", "display_set": "edit",
           "joints_import": "edit", "units_convert": "read"},
    destructive=("project_close",),
    long=("compute",),
    parameters={"project_id": "The project, as project_new or project_open gave it."},
    hidden=("progress", "cancelled", "translate"),
    examples=(("project_new", {"name": "Cut 1"}), ("slope_set", {"dip": 60.0}), ("slope_set", {"dip": 70.0})),
    read_paths={"project_open": ("path",), "joints_import": ("paths",)},
    write_paths={"project_save": ("path",), "results_export": ("path",)},
    writes_origin=("project_save",),
    open_ended={"display_set": ("options", "The display options and their values.")},
    opens_project=("project_new", "project_open"),
    closes_project=("project_close",),
)


def make_program(**changes) -> Program:
    """The toy program, with ``changes`` to its fields (``catalog`` changes go in ``catalog_changes``)."""

    catalog_changes = changes.pop("catalog_changes", {})
    program = Program(name="ogr-toyblock", title="OGR ToyBlock", version="0.0.1", operations=dict(OPERATIONS),
                      messages=MESSAGES, catalog=dataclasses.replace(CATALOG, **catalog_changes),
                      cancelled=(Cancelled,), translator_argument="translate", error=ApiError)
    return dataclasses.replace(program, **changes)


@contextlib.contextmanager
def settings():
    """A folder of settings of the test's own (``OGR_SETTINGS_DIR``), put back afterwards."""

    before = os.environ.get("OGR_SETTINGS_DIR")
    with tempfile.TemporaryDirectory() as folder:
        os.environ["OGR_SETTINGS_DIR"] = folder
        try:
            yield Path(folder)
        finally:
            if before is None:
                os.environ.pop("OGR_SETTINGS_DIR", None)
            else:
                os.environ["OGR_SETTINGS_DIR"] = before


@contextlib.contextmanager
def window(handler=None, program=None, **kwargs):
    """A channel open with ``handler`` (by default, one that echoes), closed afterwards."""

    server = BridgeServer(program or make_program(), handler or (lambda request: {"echo": request}), **kwargs)
    server.start()
    try:
        yield server
    finally:
        server.close()
