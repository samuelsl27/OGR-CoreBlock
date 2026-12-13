# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-3: what OGR SupraBlock and OGR InfraBlock may rely on of the automation, checked as
``ogr_coreblock.testing`` is (spec 001, RF-45): module → name → its parameters, in order. The same
list is in ``CHANGELOG.md``. The MCP part is checked with the [mcp] extra and the window's with the
[gui] one."""

from __future__ import annotations

import importlib.util

from test_package import stable_problems

STABLE = {
    "ogr_coreblock.automation.messages": {
        "Messages": ["templates"],
        "Said": ["code", "fields", "catalogue"],
        "said_of": ["message", "catalogue"],
        "ProjectError": ["said"],
        "FieldError": ["said", "path"],
        "check_messages": ["messages"],
    },
    "ogr_coreblock.automation.program": {
        "Catalog": ["kinds", "destructive", "long", "parameters", "hidden", "examples", "read_paths", "write_paths",
                    "writes_origin", "open_ended", "opens_project", "closes_project"],
        "Program": ["name", "title", "version", "operations", "messages", "catalog", "cancelled",
                    "translator_argument", "error"],
        "program_problems": ["program"],
        "check_program": ["program"],
    },
    "ogr_coreblock.automation.calls": {
        "call": ["program", "workspace", "name", "arguments"],
        "error_info": ["error", "words"],
        "translate": ["value", "messages", "words"],
        "is_message": ["value", "messages"],
        "same": ["text"],
    },
    "ogr_coreblock.automation.jobs": {
        "Jobs": ["messages", "cancelled", "error", "wait_seconds", "keep_finished"],
    },
    "ogr_coreblock.automation.bridge": {
        "settings_folder": ["program"],
        "discovery_path": ["program"],
        "read_discovery": ["program"],
        "find_window": ["program", "max_bytes"],
        "BridgeServer": ["program", "handler", "max_bytes"],
        "BridgeClient": ["info", "program", "max_bytes"],
        "Router": ["program", "workspace", "window", "local", "words", "max_bytes"],
        "encode": ["message"],
        "decode": ["data"],
        "error_to_wire": ["error", "program"],
        "error_from_wire": ["data", "program"],
    },
    "ogr_coreblock.automation.mcp.description": {
        "ServerDescription": ["text", "instructions", "guide", "source_url", "units_line", "units", "workspace"],
    },
    "ogr_coreblock.automation.mcp.cli": {
        "main": ["program", "description", "argv", "prog", "extra", "build", "summary"],
        "default_build": ["program", "description", "args"],
    },
}
STABLE_MCP = {
    "ogr_coreblock.automation.mcp.server": {
        "build_server": ["program", "description", "router", "workdir", "window", "words", "info", "wait_seconds",
                         "keep_finished", "max_bytes"],
        "tool_parameters": ["program", "name"],
        "tool_description": ["program", "description", "name"],
        "json_safe": ["value"],
    },
    "ogr_coreblock.automation.mcp.contract": {
        "contract": ["server"],
    },
}
STABLE_GUI = {
    "ogr_coreblock.ui.agent_bridge": {
        "AgentBridge": ["host", "program", "run_task", "handlers", "runners", "translator", "max_bytes"],
    },
}
#: the constants and their values
CONSTANTS = {
    "ogr_coreblock.automation.program": {"KINDS": ("read", "edit", "history", "compute", "file", "project")},
    "ogr_coreblock.automation.bridge": {"PROTOCOL": 1, "FAMILIES": ("AF_PIPE", "AF_UNIX"),
                                        "MAX_BYTES": 256 * 1024 * 1024},
    "ogr_coreblock.automation.jobs": {"WAIT_SECONDS": 2.0, "KEEP_FINISHED": 50, "RUNNING": "running", "DONE": "done",
                                      "FAILED": "failed", "CANCELLED": "cancelled"},
}


def test_the_stable_names_of_the_automation_are_there():
    assert stable_problems(STABLE) == [], stable_problems(STABLE)
    if importlib.util.find_spec("mcp") is not None:
        assert stable_problems(STABLE_MCP) == [], stable_problems(STABLE_MCP)
    if importlib.util.find_spec("PySide6") is not None and importlib.util.find_spec("ogr_ui") is not None:
        assert stable_problems(STABLE_GUI) == [], stable_problems(STABLE_GUI)


def test_the_stable_constants_and_the_term_are_there():
    import importlib

    from ogr_coreblock.automation.messages import CODES, Term

    for module_name, values in CONSTANTS.items():
        module = importlib.import_module(module_name)
        for name, value in values.items():
            assert getattr(module, name) == value, (module_name, name)
    assert issubclass(Term, str) and len(CODES) == 8


def test_the_package_gives_the_stable_names_without_extras():
    import ogr_coreblock.automation as automation

    for names in STABLE.values():
        for name in names:
            if name in ("main", "default_build", "ServerDescription"):
                continue  # those of the MCP part are in its package
            assert hasattr(automation, name), name
    assert set(automation.__all__) >= {"Term", "CODES", "KINDS"}


def test_the_check_finds_a_name_gone_or_a_parameter_renamed():
    assert stable_problems({"ogr_coreblock.automation.calls": {"called": ["program"]}}) == [
        "ogr_coreblock.automation.calls.called: missing"]
    assert stable_problems({"ogr_coreblock.automation.jobs": {"Jobs": ["catalogue"]}}) == [
        "ogr_coreblock.automation.jobs.Jobs: parameters ['messages', 'cancelled', 'error', 'wait_seconds', "
        "'keep_finished'], not ['catalogue']"]


def test_the_changelog_lists_every_stable_name():
    from pathlib import Path

    text = (Path(__file__).resolve().parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
    section = text.split("### Spec 017: la automatización común", 1)[1].split("\n## ", 1)[0]
    for table in (STABLE, STABLE_MCP, STABLE_GUI):
        for module_name, names in table.items():
            for name in names:
                assert f"`{name}`" in section, f"{module_name}.{name} is not in the section of spec 017"
