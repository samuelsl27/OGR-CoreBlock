# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: the command line of the MCP server of a program (RF-47).

The exits are measured in a subprocess (the SDK hidden there with ``sys.modules["mcp"] = None``, so
the test runs with or without the [mcp] extra); what reaches the server, in this process with a
``build`` of the test's own and the root log put back (rule 5)."""

from __future__ import annotations

import importlib.util
import logging
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _automation import make_program

from ogr_coreblock.automation.mcp import cli
from ogr_coreblock.automation.mcp.description import ServerDescription

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent

SCRIPT = """
import sys
sys.path[:0] = [{root!r}, {tests!r}]
{hide}
from _automation import Workspace, make_program
from ogr_coreblock.automation.mcp import cli
from ogr_coreblock.automation.mcp.description import ServerDescription
description = ServerDescription("Toy.", "Call server_info.", "# Guide", "https://example.org", "Units.", "kN", Workspace)
sys.exit(cli.main(make_program(), description, {argv!r}))
"""


def _run(argv: list[str], without_sdk: bool = False) -> subprocess.CompletedProcess:
    hide = 'sys.modules["mcp"] = None' if without_sdk else ""
    script = SCRIPT.format(root=str(ROOT), tests=str(TESTS), hide=hide, argv=argv)
    return subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          timeout=120)


def _description() -> ServerDescription:
    return ServerDescription("Toy.", "Call server_info.", "# Guide", "https://example.org", "Units.", "kN", dict)


def test_version_writes_the_version_to_the_standard_error_and_ends():
    done = _run(["--version"], without_sdk=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout == "" and done.stderr.strip() == "ogr-toyblock-mcp 0.0.1"


def test_without_the_sdk_it_says_which_extra_to_install_and_ends_with_3():
    done = _run([], without_sdk=True)
    assert done.returncode == 3, (done.returncode, done.stderr)
    assert 'pip install "ogr-toyblock[mcp]"' in done.stderr and done.stdout == ""


def test_a_working_folder_that_is_not_a_folder_ends_with_2():
    done = _run(["--workdir", str(ROOT / "no-such-folder")])
    if "SDK is not installed" in done.stderr:
        raise unittest.SkipTest("the [mcp] extra is not installed: the SDK is said first (the test above)")
    assert done.returncode == 2, (done.returncode, done.stderr)
    assert "is not a folder" in done.stderr and done.stdout == ""


def _need_the_sdk() -> None:
    if importlib.util.find_spec("mcp") is None:
        raise unittest.SkipTest("the [mcp] extra is not installed (missing: mcp)")


class _Built:
    def __init__(self) -> None:
        self.transports: list[str] = []

    def run(self, transport: str) -> None:
        self.transports.append(transport)


def _main(argv, **kwargs):
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    try:
        return cli.main(make_program(), _description(), argv, **kwargs)
    finally:
        for handler in root.handlers:
            if handler not in handlers:
                handler.close()
        root.handlers[:], root.level = handlers, level


def test_the_arguments_of_the_program_and_the_common_ones_reach_its_build():
    seen = {}
    built = _Built()

    def extra(parser):
        parser.add_argument("--language", choices=("en", "es"), default="en")

    def build(args):
        seen.update(vars(args))
        logging.getLogger("ogr_toyblock.mcp").info("built over %s", args.workdir)
        return built

    _need_the_sdk()
    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder) / "server.log"
        code = _main(["--workdir", folder, "--language", "es", "--no-window", "--log-file", str(log)],
                     extra=extra, build=build)
        assert code == 0 and built.transports == ["stdio"]
        assert seen["language"] == "es" and seen["no_window"] is True and seen["workdir"] == folder
        assert f"built over {folder}" in log.read_text(encoding="utf-8")


def test_the_default_build_takes_the_folder_and_no_window():
    _need_the_sdk()
    servers = []

    def build(args):
        server = cli.default_build(make_program(), _description(), args)
        servers.append(server)
        return _Built()

    with tempfile.TemporaryDirectory() as folder:
        assert _main(["--workdir", folder, "--no-window"], build=build) == 0
        state = servers[0].state
        assert state.router.window is False and state.workdir == Path(folder).resolve()
    with tempfile.TemporaryDirectory() as folder:
        assert _main(["--workdir", folder], build=build) == 0
        assert servers[1].state.router.window is True
