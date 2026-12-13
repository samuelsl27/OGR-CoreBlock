# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: the MCP server made from the table of operations of a program (RF-32 to RF-46, RF-54,
RF-55), with the toy program and a client in memory of the SDK. Without the [mcp] extra, skipped
with its reason."""

from __future__ import annotations

import importlib.util
import unittest

if importlib.util.find_spec("mcp") is None:
    raise unittest.SkipTest("the [mcp] extra is not installed (missing: mcp)")

import asyncio  # noqa: E402
import contextlib  # noqa: E402
import json  # noqa: E402
import logging  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import tempfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from _automation import MESSAGES, ApiError, Workspace, make_program, settings, spanish, window  # noqa: E402

from ogr_coreblock.automation.bridge import Router  # noqa: E402
from ogr_coreblock.automation.mcp.contract import contract  # noqa: E402
from ogr_coreblock.automation.mcp.server import (  # noqa: E402
    ServerDescription,
    build_server,
    json_safe,
    tool_description,
    tool_parameters,
)

PROGRAM = make_program()
OWN = {"server_info", "job_get", "job_cancel", "job_list"}


def describe(**changes) -> ServerDescription:
    fields = dict(text="A toy program of rock slopes.", instructions="Call server_info first.",
                  guide="# The guide\n\nHow to use the toy.", source_url="https://example.org/toy",
                  units_line="Values in internal units: kN, kPa, m, kN/m3, degrees.",
                  units="kN, kPa, m, kN/m3, degrees", workspace=Workspace)
    return ServerDescription(**{**fields, **changes})


def server_of(program=PROGRAM, workspace=None, **kwargs):
    """A server over a workspace of its own and no window (unless a router is given), with the root
    log put back as it was (building a server may configure it: rule 5)."""

    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    kwargs.setdefault("router", Router(program, workspace or Workspace(), window=False))
    try:
        return build_server(program, describe(), **kwargs)
    finally:
        root.handlers[:], root.level = handlers, level


def session(server, script):
    """``script(client)`` (a coroutine function) on a client in memory of ``server``."""

    from mcp import Client

    async def main():
        async with Client(server) as client:
            return await script(client)

    return asyncio.run(main())


async def use(client, name, arguments=None):
    result = await client.call_tool(name, arguments or {})
    text = result.content[0].text if result.content and hasattr(result.content[0], "text") else ""
    if result.is_error:
        return {"error": text.split(": ", 1)[1] if text.startswith("Error executing tool") else text}
    return json.loads(text)


def calls(server, *steps):
    """The answers of ``steps`` ((tool, arguments), …), one after another on one client."""

    async def script(client):
        return [await use(client, name, arguments) for name, arguments in steps]

    return session(server, script)


def tools_of(server) -> dict:
    async def script(client):
        return {tool.name: tool for tool in (await client.list_tools()).tools}

    return session(server, script)


@contextlib.contextmanager
def folder():
    with tempfile.TemporaryDirectory() as path:
        yield Path(path).resolve()


# ------------------------------------------------------------ T14, RF-32, RF-33, RF-43: the tools unregistered


def test_the_parameters_of_a_tool_are_those_of_its_operation_with_a_path_as_a_text():
    names = [p.name for p in tool_parameters(PROGRAM, "compute")]
    assert names == ["project_id"]  # neither the workspace nor the hidden ones
    save = {p.name: p for p in tool_parameters(PROGRAM, "project_save")}
    schema = tools_of(server_of())["project_save"].input_schema
    assert schema["properties"]["path"]["anyOf"] == [{"type": "string"}, {"type": "null"}], schema
    assert save["project_id"].default is None and "project_id" not in schema.get("required", [])
    assert schema["properties"]["project_id"]["description"] == "The project, as project_new or project_open gave it."


def test_a_tuple_by_default_is_a_list_and_a_parameter_named_in_the_text_points_to_it():
    def joints_pick(workspace, project_id: str, which: tuple = (1, 2)) -> dict:
        """Pick the joints ``which``."""
        return {"which": list(which)}

    program = make_program(operations={**PROGRAM.operations, "joints_pick": joints_pick},
                           catalog_changes={"kinds": {**PROGRAM.catalog.kinds, "joints_pick": "read"}})
    which = {p.name: p for p in tool_parameters(program, "joints_pick")}["which"]
    assert which.default == [1, 2]
    schema = tools_of(server_of(program))["joints_pick"].input_schema["properties"]
    assert schema["which"]["description"] == "«which»: see the description of the tool."
    assert schema["which"]["default"] == [1, 2]


def test_the_description_is_the_text_the_units_and_the_first_example():
    text = tool_description(PROGRAM, describe(), "slope_set")
    assert text == ("Set the slope: ``dip`` in degrees and ``height`` in metres.\n\n"
                    "Values in internal units: kN, kPa, m, kN/m3, degrees.\n\n"
                    'Example: {"dip": 60.0}')
    assert "Example" not in tool_description(PROGRAM, describe(), "undo")


def test_the_results_are_valid_json():
    value = {"fs": [math.inf, -math.inf, math.nan, 1.5], "png": b"12345", "n": np.int64(3), "x": np.float64(0.5),
             "inf": np.float64(np.inf), 4: (1, 2), "array": np.array([1.0, np.nan])}
    text = json.dumps(json_safe(value))

    def refuse(constant):
        raise ValueError(f"{constant} is not JSON (RFC 8259, §6)")

    back = json.loads(text, parse_constant=refuse)
    assert back == {"fs": ["inf", "-inf", None, 1.5], "png": "<5 bytes>", "n": 3, "x": 0.5, "inf": "inf",
                    "4": [1, 2], "array": [1.0, None]}


# ------------------------------------------------------------ T15, RF-34, RF-41, RF-42, RF-54: the server


def test_there_is_a_tool_per_operation_and_those_of_the_server():
    assert set(tools_of(server_of())) == set(PROGRAM.operations) | OWN


def test_the_annotations_follow_the_kind_and_every_tool_is_of_a_closed_world():
    tools = tools_of(server_of())
    for name, tool in tools.items():
        hints = tool.annotations
        assert hints.open_world_hint is False, name  # R3: the SDK takes a missing one as true
        if PROGRAM.catalog.kinds.get(name) == "read":
            assert hints.read_only_hint is True and hints.idempotent_hint is True, name
        elif name in PROGRAM.operations:
            assert hints.read_only_hint is False and hints.destructive_hint is (name == "project_close"), name
    assert tools["job_get"].annotations.read_only_hint and not tools["job_cancel"].annotations.read_only_hint


def test_server_info_says_what_the_server_is_and_takes_the_programs_own_fields_and_tools():
    with folder() as work:
        server = server_of(workdir=work, info=lambda: {"language": "en"})

        @server.state.own("echo")
        def echo(text: str) -> dict:
            """Echo ``text``."""
            return {"text": text}

        @server.state.own("forget", read_only=False)
        def forget() -> dict:
            """Forget."""
            return {}

        info, echoed = calls(server, ("server_info", {}), ("echo", {"text": "hi"}))
        tools = tools_of(server)
    assert info == {"server": "ogr-toyblock", "version": "0.0.1", "calls_go_to": "server", "window": None,
                    "workdir": str(work), "language": "en", "units": "kN, kPa, m, kN/m3, degrees",
                    "open_projects": [], "tools": len(PROGRAM.operations) + 6,
                    "guide": "resource ogr-toyblock://guide", "source_code": "https://example.org/toy",
                    "licence": "AGPL-3.0-or-later"}
    assert echoed == {"text": "hi"}
    assert tools["echo"].annotations.open_world_hint is False and tools["echo"].annotations.read_only_hint
    assert tools["forget"].annotations.read_only_hint is False and tools["forget"].annotations.open_world_hint is False


def test_the_guide_is_a_resource_of_the_program():
    async def script(client):
        listed = (await client.list_resources()).resources
        read = await client.read_resource("ogr-toyblock://guide")
        return listed, read

    listed, read = session(server_of(), script)
    assert [str(r.uri) for r in listed] == ["ogr-toyblock://guide"]
    assert read.contents[0].text == "# The guide\n\nHow to use the toy."


def test_a_program_without_project_list_is_not_built_and_says_what_lacks():
    operations = {k: v for k, v in PROGRAM.operations.items() if k != "project_list"}
    kinds = {k: v for k, v in PROGRAM.catalog.kinds.items() if k != "project_list"}
    try:
        server_of(make_program(operations=operations, catalog_changes={"kinds": kinds}))
    except ValueError as error:
        assert "project_list" in str(error)
    else:
        raise AssertionError("built without project_list")


# ------------------------------------------------------------ T16, RF-35 to RF-39: the arguments


def test_an_open_ended_operation_has_one_parameter_named_by_the_program():
    program = make_program(catalog_changes={"open_ended": {"display_set": ("fields", "The fields, by name.")}})
    for chosen, text in ((PROGRAM, "The display options and their values."), (program, "The fields, by name.")):
        name = chosen.catalog.open_ended["display_set"][0]
        schema = tools_of(server_of(chosen))["display_set"].input_schema["properties"]
        assert set(schema) == {"project_id", name} and schema[name]["description"] == text
        server = server_of(chosen)
        _, shown = calls(server, ("project_new", {}), ("display_set", {name: {"colour": "red", "labels": True}}))
        assert shown == {"display": {"colour": "red", "labels": True}}
    # not named by the catalogue, the open-ended fields are not the tool's (they are the window's)
    hidden = make_program(catalog_changes={"open_ended": {}})
    assert set(tools_of(server_of(hidden))["display_set"].input_schema["properties"]) == {"project_id"}


def test_the_project_is_the_only_open_one_when_it_is_needed_and_not_given():
    server = server_of()
    none, = calls(server, ("slope_get", {}))
    assert none["error"] == "[api.project_needed] Give the project (project_id): 0 projects are open"
    _, one = calls(server, ("project_new", {}), ("slope_get", {}))
    assert one == {"dip": 45.0, "height": 10.0}
    _, two = calls(server, ("project_new", {}), ("slope_get", {}))
    assert two["error"].startswith("[api.project_needed]") and "2 projects" in two["error"]
    # an optional one not given stays not given (R10)
    converted, = calls(server, ("units_convert", {"value": 2.0}))
    assert converted == {"value": 2.0, "project_id": None}


def test_relative_paths_are_taken_from_the_resolved_working_folder():
    with folder() as work:
        (work / "sub").mkdir()
        server = server_of(workdir=work / "sub" / "..")
        opened, info = calls(server, ("project_open", {"path": "cut.json"}), ("server_info", {}))
        assert info["workdir"] == str(work)
        listed = server.state.router.call("project_list")["projects"]
        assert listed == [{"project_id": opened["project_id"], "path": str(work / "cut.json")}]


def test_the_working_folder_is_the_current_one_when_not_given():
    with folder() as work:
        before = os.getcwd()
        os.chdir(work)
        try:
            assert calls(server_of(), ("server_info", {}))[0]["workdir"] == str(work)
        finally:
            os.chdir(before)


def test_a_path_written_outside_the_working_folder_is_refused_and_one_read_is_not():
    with folder() as base:
        work = base / "work"
        work.mkdir()
        server = server_of(workdir=work)
        opened, imported, outside, inside = calls(
            server, ("project_open", {"path": str(base / "elsewhere.json")}),
            ("joints_import", {"paths": [str(base / "j.csv"), "k.csv"]}),
            ("results_export", {"path": "../out.csv"}), ("results_export", {"path": "out.csv"}))
        assert "project_id" in opened  # E5: read anywhere
        assert imported == {"read": [str(base / "j.csv"), str(work / "k.csv")]}
        assert outside["error"] == f"[mcp.outside_workdir] ../out.csv is outside the working folder {work}; " \
                                   "field: ../out.csv"
        assert (work / "out.csv").is_file() and not (base / "out.csv").exists() and "note" in inside


def test_a_symbolic_link_that_goes_out_of_the_folder_is_refused():
    with folder() as base:
        work = base / "work"
        work.mkdir()
        try:
            (work / "link").symlink_to(base, target_is_directory=True)
        except OSError:
            return  # the system does not let this user make links (Windows without the privilege)
        server = server_of(workdir=work)
        _, written = calls(server, ("project_new", {}), ("results_export", {"path": "link/out.csv"}))
        assert written["error"].startswith("[mcp.outside_workdir]")


def test_saving_without_a_path_a_project_opened_from_outside_is_refused_and_opening_it_is_not():
    with folder() as base:
        work = base / "work"
        work.mkdir()
        server = server_of(workdir=work)
        opened, saved, inside = calls(server, ("project_open", {"path": str(base / "cut.json")}),
                                      ("project_save", {}), ("project_save", {"path": "cut.json"}))
        assert "project_id" in opened
        assert saved["error"].startswith("[mcp.outside_workdir]") and str(base / "cut.json") in saved["error"]
        assert inside == {"path": str(work / "cut.json")}
        again, = calls(server, ("project_save", {}))
        assert again == {"path": str(work / "cut.json")}  # now its file is inside


# ------------------------------------------------------------ T17, RF-44, RF-45, RF-55: errors and translator


def test_an_error_of_the_project_is_said_with_its_code_field_and_value():
    _, refused = calls(server_of(), ("project_new", {}), ("slope_set", {"dip": 95}))
    # the schema says a number: the SDK gives the operation 95.0
    assert refused["error"] == ("[slope.dip] slope.dip: the dip must be from 0 to 90°, not 95.0; field: slope.dip; "
                                "value: 95.0")


def test_another_exception_is_the_internal_error_and_stays_in_the_log():
    def broken(workspace, project_id: str) -> dict:
        """Break."""
        return {}

    program = make_program(operations={**PROGRAM.operations, "broken": broken},
                           catalog_changes={"kinds": {**PROGRAM.catalog.kinds, "broken": "read"}})

    def explode(name, /, **kwargs):
        raise RuntimeError("the router broke")

    server = server_of(program, router=Router(program, Workspace(), window=False, local=explode))
    logger = logging.getLogger("ogr_toyblock.mcp")
    records = []
    handler = logging.Handler()
    handler.emit = records.append
    logger.addHandler(handler)
    try:
        said, = calls(server, ("broken", {"project_id": "p1"}))
    finally:
        logger.removeHandler(handler)
    assert said["error"] == "[api.internal] tool failed unexpectedly (RuntimeError): the router broke"
    assert records and records[0].exc_info[0] is RuntimeError


def test_with_a_translator_the_messages_of_results_and_errors_are_translated_and_it_can_change():
    workspace = Workspace()
    server = server_of(workspace=workspace, words=spanish)

    @server.state.own("language_set", read_only=False)
    def language_set(language: str) -> dict:
        """Set the language."""
        server.state.words = spanish if language == "es" else None
        return {"language": language}

    _, computed, refused, _, english = calls(
        server, ("project_new", {}), ("compute", {}), ("slope_set", {"dip": 95}), ("language_set", {"language": "en"}),
        ("compute", {}))
    assert computed["note"]["message"] == "Calculado en 3 pasos"
    assert computed["written_in"] == "Calculado en {steps} pasos"  # RF-55: the operation got the translator
    assert refused["error"].startswith("[slope.dip] slope.dip: el buzamiento va de 0 a 90°, no 95.0")
    assert english["note"]["message"] == "Computed in 3 steps" and english["written_in"] == "Computed in {steps} steps"
    assert workspace.calls == ["compute translate=True", "compute translate=False"]


# ------------------------------------------------------------ T18, RF-40: the long operations as jobs


def test_a_long_operation_answers_its_result_within_the_wait_or_its_job():
    workspace = Workspace(steps=3)
    server = server_of(workspace=workspace)
    _, quick = calls(server, ("project_new", {}), ("compute", {}))
    assert quick["fs"] == "inf"
    workspace.steps, workspace.step_seconds = 50, 0.1
    server.state.jobs.wait_seconds = 0.2
    job, = calls(server, ("compute", {}))
    assert job["job_id"] == "j2" and job["state"] == "running" and job["operation"] == "compute"
    time.sleep(0.3)
    state, = calls(server, ("job_get", {"job_id": "j2"}))
    assert state["state"] == "running" and state["progress"]["total"] == 50 and state["progress"]["done"] >= 1
    stopped, listed = calls(server, ("job_cancel", {"job_id": "j2"}), ("job_list", {}))
    assert stopped["state"] == "cancelled" and "result" not in stopped
    assert [(j["job_id"], j["state"]) for j in listed["jobs"]] == [("j1", "done"), ("j2", "cancelled")]
    unknown, = calls(server, ("job_get", {"job_id": "j9"}))
    assert unknown["error"] == "[job.unknown] There is no job «j9»"


def test_a_long_operation_that_fails_is_a_failed_job_and_job_get_says_its_error():
    workspace = Workspace(steps=50, step_seconds=0.02)
    server = server_of(workspace=workspace)
    server.state.jobs.wait_seconds = 0.01
    calls(server, ("project_new", {}))
    job, = calls(server, ("compute", {"project_id": "p9"}))
    assert "error" in job or job["state"] == "running"
    server.state.jobs.wait(server.state.jobs.get("j1"), 5)
    said, = calls(server, ("job_get", {"job_id": "j1"}))
    assert said["error"] == "[api.no_project] There is no open project «p9»"


def test_a_long_operation_goes_to_the_window_and_cancelling_its_job_cancels_it_there():
    started, stop = threading.Event(), threading.Event()
    seen = []

    def handler(request):
        seen.append(request)
        if "cancel" in request:
            stop.set()
            return {"cancelled": request["cancel"]}
        if request["op"] == "project_list":
            return {"projects": [{"project_id": "p1", "path": None}]}
        started.set()
        if stop.wait(5):
            raise ApiError(MESSAGES.say("compute.cancelled"))
        return {"fs": 1.0}

    with settings(), window(handler):
        server = server_of(router=Router(PROGRAM, Workspace()))
        server.state.jobs.wait_seconds = 0.2
        job, = calls(server, ("compute", {}))
        assert job["state"] == "running" and job["progress"] is None
        assert started.wait(5)
        cancelled, = calls(server, ("job_cancel", {"job_id": job["job_id"]}))
    assert cancelled["state"] == "cancelled"  # the window's compute.cancelled is a cancel, not a failure
    assert {"cancel": "p1"} in seen
    assert {"op": "compute", "kwargs": {"project_id": "p1"}} in seen  # no function went by the channel


def test_the_cancel_of_the_window_leaves_the_job_cancelled():
    def handler(request):
        if request.get("op") == "project_list":
            return {"projects": [{"project_id": "p1", "path": None}]}
        raise ApiError(MESSAGES.say("compute.cancelled"))  # the user pressed Cancel in the window

    with settings(), window(handler):
        server = server_of(router=Router(PROGRAM, Workspace()))
        answer, = calls(server, ("compute", {}))
    assert answer["state"] == "cancelled" and answer["operation"] == "compute"


# ------------------------------------------------------------ T19, RF-46: the contract


def test_the_contract_is_json_with_sorted_keys_that_reads_back_the_same():
    server = server_of()
    written = contract(server)
    text = json.dumps(written, sort_keys=True)
    assert json.loads(text) == written
    assert [t["name"] for t in written["tools"]] == sorted(set(PROGRAM.operations) | OWN)
    assert written["resources"] == [{"uri": "ogr-toyblock://guide", "name": "guide", "mimeType": "text/markdown",
                                     "description": "How to use OGR ToyBlock from an agent."}]


def test_two_tools_of_the_contract_are_those_written_by_hand():
    tools = {t["name"]: t for t in contract(server_of())["tools"]}
    assert tools["undo"] == {
        "name": "undo",
        "description": "Undo the last change.\n\nValues in internal units: kN, kPa, m, kN/m3, degrees.",
        "inputSchema": {"type": "object", "properties": {"project_id": {
            "anyOf": [{"type": "string"}, {"type": "null"}], "default": None,
            "description": "The project, as project_new or project_open gave it.", "title": "Project Id"}},
            "title": "undoArguments"},
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    }
    slope = tools["slope_set"]["inputSchema"]
    assert slope["required"] == ["dip"]
    assert slope["properties"]["dip"] == {"type": "number", "title": "Dip", "description": "«dip»: see the "
                                          "description of the tool."}
    assert tools["slope_get"]["annotations"] == {"readOnlyHint": True, "idempotentHint": True,
                                                 "openWorldHint": False}


def test_changing_the_text_of_an_operation_changes_the_contract():
    def undo(workspace, project_id: str) -> dict:
        """Undo the last two changes."""
        return {}

    changed = make_program(operations={**PROGRAM.operations, "undo": undo})
    before = {t["name"]: t for t in contract(server_of())["tools"]}
    after = {t["name"]: t for t in contract(server_of(changed))["tools"]}
    assert before["undo"]["description"] != after["undo"]["description"]
    assert {k: v for k, v in before.items() if k != "undo"} == {k: v for k, v in after.items() if k != "undo"}
