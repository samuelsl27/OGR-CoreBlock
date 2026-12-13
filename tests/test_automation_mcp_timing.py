# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, «Tiempo»: building the MCP server of a table of 150 operations takes less than 1 s on the
development PC, so the start of OGR SupraBlock (2 s with the SDK imported) keeps its room (R15)."""

from __future__ import annotations

import importlib.util
import unittest

if importlib.util.find_spec("mcp") is None:
    raise unittest.SkipTest("the [mcp] extra is not installed (missing: mcp)")

import dataclasses  # noqa: E402
import logging  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

from _automation import Workspace, make_program  # noqa: E402

from ogr_coreblock.automation.bridge import Router  # noqa: E402
from ogr_coreblock.automation.mcp.server import ServerDescription, build_server  # noqa: E402

TIMED = ("test_a_server_of_150_operations_is_built_in_less_than_a_second",)
KINDS = ("read", "edit", "history", "compute", "file", "project")


def _operation(number: int):
    def operation(workspace, project_id: str, value: float, factor: float = 1.0, path: Path | None = None,
                  names: tuple = ("a", "b")) -> dict:
        return {"value": value}

    operation.__name__ = f"operation_{number}"
    operation.__doc__ = f"Operation {number}: set ``value`` times ``factor``, written to ``path``."
    return operation


def test_a_server_of_150_operations_is_built_in_less_than_a_second():
    toy = make_program()
    operations = dict(toy.operations)
    kinds = dict(toy.catalog.kinds)
    for number in range(150 - len(operations)):
        name = f"operation_{number}"
        operations[name] = _operation(number)
        kinds[name] = KINDS[number % len(KINDS)]
    writes = {name: ("path",) for name, kind in kinds.items() if kind == "file" and name.startswith("operation_")}
    program = make_program(operations=operations, catalog_changes={
        "kinds": kinds, "write_paths": {**toy.catalog.write_paths, **writes},
        "examples": tuple((name, {"value": 1.0}) for name in operations if name.startswith("operation_"))})
    assert len(program.operations) == 150
    description = ServerDescription("Toy.", "Call server_info first.", "# Guide", "https://example.org",
                                    "Values in internal units.", "kN", Workspace)
    router = Router(program, Workspace(), window=False)
    build_server(program, description, router=router)  # the first build imports and warms up the SDK
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    try:
        best = float("inf")
        for _ in range(3):
            start = time.perf_counter()
            build_server(dataclasses.replace(program), description, router=router)
            best = min(best, time.perf_counter() - start)
    finally:
        root.handlers[:], root.level = handlers, level
    assert best < 1.0, f"{best * 1000:.0f} ms for 150 operations"
