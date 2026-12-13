# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What a program of Block gives the automation, and the check of its catalogue (spec 017, RF-54,
RF-57; plan, «Decisiones»).

A program is described by two data: :class:`Program` (its name, its table of operations, its
messages and its cancellation) and :class:`Catalog` (what each operation is: its kind, whether it
is long or destructive, which parameters are paths read or written, which takes open-ended fields,
which open or close a project). They are the shape of the ``api.catalog`` of each program today,
plus what the spec has them declare (E5, R9, R11, R12).
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Callable, Mapping

from .messages import Messages, ProjectError

#: the kinds of an operation (RF-54): what it does, for the hints of the MCP tools (RF-34) and for
#: what the window shows after it (RF-51)
KINDS = ("read", "edit", "history", "compute", "file", "project")


@dataclass(frozen=True)
class Catalog:
    """What each operation of a program is.

    - ``kinds``: operation → one of :data:`KINDS`, for every operation of the table;
    - ``destructive``: those that take something away (the hint of the MCP tools);
    - ``long``: those that may take long (a job of the MCP server, the dialog of the window);
    - ``parameters``: descriptions of the parameters that many operations share;
    - ``hidden``: parameters a call from outside cannot give (functions, pictures);
    - ``examples``: (operation, arguments), the first of each is in its description;
    - ``read_paths``, ``write_paths``: operation → names of its parameters that are paths it reads
      or writes (E5);
    - ``writes_origin``: those that write the file the project came from when given no path (R11);
    - ``open_ended``: operation with ``**fields`` → (name, description) of its one parameter (R9);
    - ``opens_project``, ``closes_project``: those after which the window shows a project in its
      window or closes it (R12).
    """

    kinds: Mapping[str, str]
    destructive: tuple[str, ...] = ()
    long: tuple[str, ...] = ()
    parameters: Mapping[str, str] = field(default_factory=dict)
    hidden: tuple[str, ...] = ()
    examples: tuple[tuple[str, dict], ...] = ()
    read_paths: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    write_paths: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    writes_origin: tuple[str, ...] = ()
    open_ended: Mapping[str, tuple[str, str]] = field(default_factory=dict)
    opens_project: tuple[str, ...] = ()
    closes_project: tuple[str, ...] = ()

    def first_example(self, name: str) -> dict | None:
        """The arguments of the first example of ``name``, or None."""

        return next((dict(arguments) for operation, arguments in self.examples if operation == name), None)

    def paths(self, name: str) -> tuple[str, ...]:
        """Every parameter of ``name`` declared a path, read or written."""

        return tuple(dict.fromkeys((*self.read_paths.get(name, ()), *self.write_paths.get(name, ()))))


@dataclass(frozen=True)
class Program:
    """A program of Block as the automation sees it.

    - ``name``: its distribution name («ogr-suprablock»), which names its channel and its MCP server;
    - ``title``: its name for people («OGR SupraBlock»);
    - ``operations``: name → function that takes the workspace first and named arguments;
    - ``messages``: its catalogue, with the codes of :data:`~.messages.CODES`;
    - ``cancelled``: the exceptions that mean a calculation was cancelled, which go up as they are;
    - ``translator_argument``: the name of the argument through which its operations take a
      translator, if any («tr», «translate»);
    - ``error``: its error of the API (a :class:`~.messages.ProjectError`), which the core raises.
    """

    name: str
    title: str
    version: str
    operations: Mapping[str, Callable]
    messages: Messages
    catalog: Catalog
    cancelled: tuple[type[BaseException], ...] = ()
    translator_argument: str | None = None
    error: type[ProjectError] = ProjectError


def _parameters(function: Callable) -> tuple[list[str], bool]:
    """(names of the named parameters after the workspace, whether it takes ``**fields``)."""

    every = list(inspect.signature(function).parameters.values())[1:]
    named = [p.name for p in every if p.kind not in (inspect.Parameter.VAR_KEYWORD, inspect.Parameter.VAR_POSITIONAL)]
    return named, any(p.kind is inspect.Parameter.VAR_KEYWORD for p in every)


def program_problems(program: Program) -> list[str]:
    """What the automation lacks from ``program`` (RF-54, RF-57), one line each; empty when nothing.

    The table has ``project_list``; every operation has a kind of :data:`KINDS` and every kind is of
    an operation; every operation of kind «file» declares a path it writes or that it writes the
    project's file; every declared path is a parameter of its operation (or one of its open-ended
    keys); and every name the catalogue lists is an operation. An operation with open-ended fields
    that the catalogue does not name keeps them for the window (a tool gives none, RF-35)."""

    operations, catalog = program.operations, program.catalog
    problems = []
    if "project_list" not in operations:
        problems.append("project_list: the table has no operation that gives the open projects")
    for name, function in operations.items():
        kind = catalog.kinds.get(name)
        if kind is None:
            problems.append(f"{name}: the catalogue gives it no kind")
        elif kind not in KINDS:
            problems.append(f"{name}: the kind «{kind}» is not one of {', '.join(KINDS)}")
        elif kind == "file" and not catalog.write_paths.get(name) and name not in catalog.writes_origin:
            problems.append(f"{name}: of kind file, it declares no path it writes nor that it writes the "
                            "project's file")
        named, open_ended = _parameters(function)
        if not open_ended:
            for path in catalog.paths(name):
                if path not in named:
                    problems.append(f"{name}: the path «{path}» is not one of its parameters")
    for name in catalog.kinds:
        if name not in operations:
            problems.append(f"{name}: the catalogue gives a kind to an operation that is not in the table")
    for name in dict.fromkeys((*catalog.read_paths, *catalog.write_paths)):
        if name not in operations:
            problems.append(f"{name}: the catalogue declares paths of an operation that is not in the table")
    for label, names in (("long", catalog.long), ("destructive", catalog.destructive),
                         ("writing the project's file", catalog.writes_origin),
                         ("open-ended", tuple(catalog.open_ended)), ("opening a project", catalog.opens_project),
                         ("closing a project", catalog.closes_project)):
        for name in names:
            if name not in operations:
                problems.append(f"{name}: declared {label}, it is not an operation of the table")
    return problems


def check_program(program: Program) -> None:
    """Raise ``ValueError`` with every problem of :func:`program_problems`, one per line: the MCP
    server and the window's side do not build without what they need (RF-54)."""

    problems = program_problems(program)
    if problems:
        raise ValueError(f"{program.title} lacks what the automation needs:\n" + "\n".join(problems))
