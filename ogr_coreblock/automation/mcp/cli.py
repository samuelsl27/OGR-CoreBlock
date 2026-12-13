# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The command line of the MCP server of a program, over stdio (spec 017, RF-47).

Each program keeps its own command (``ogr-suprablock-mcp``…) and calls :func:`main` with its
program and its description. Nothing is written to the standard output: over stdio that stream is
the protocol; messages and the log go to the standard error, or to ``--log-file``. The SDK of MCP is
imported only once it is known to be there, so that its absence is said with the extra to install.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Any, Callable

from ..program import Program
from .description import ServerDescription

#: RF-47: the exits
NOT_A_FOLDER, NO_SDK = 2, 3


def _parser(program: Program, prog: str, summary: str | None) -> argparse.ArgumentParser:
    about = f"MCP server of {program.title}" + (f" ({summary})" if summary else "") + ", over stdio."
    parser = argparse.ArgumentParser(prog=prog, description=about)
    parser.add_argument("--workdir", help="Folder of the relative paths (projects, results, reports); files are "
                                          "written only inside it. Default: the current folder.")
    parser.add_argument("--no-window", action="store_true",
                        help="Never act on the projects of an open window of the program.")
    parser.add_argument("--log-file", help="Write the log here instead of the standard error.")
    parser.add_argument("--version", action="store_true", help="Write the version (to the standard error) and end.")
    return parser


def default_build(program: Program, description: ServerDescription, args: argparse.Namespace) -> Any:
    """The server of ``args`` (its working folder and whether it acts on the window)."""

    from .server import build_server

    return build_server(program, description, workdir=args.workdir, window=not args.no_window)


def main(program: Program, description: ServerDescription, argv: list[str] | None = None, prog: str | None = None,
         extra: Callable[[argparse.ArgumentParser], None] | None = None,
         build: Callable[[argparse.Namespace], Any] | None = None, summary: str | None = None) -> int:
    """Run the MCP server of ``program`` over stdio; its exit code (RF-47).

    ``--workdir``, ``--no-window``, ``--log-file`` and ``--version`` are common; ``extra(parser)``
    adds the program's own arguments and ``build(args)`` makes its server when it needs them (by
    default :func:`default_build`). Without the SDK it says which extra to install and ends with 3;
    with a ``--workdir`` that is not a folder, with 2."""

    prog = prog or f"{program.name}-mcp"
    parser = _parser(program, prog, summary)
    if extra is not None:
        extra(parser)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if args.version:
        print(f"{prog} {program.version}", file=sys.stderr)
        return 0
    target = {"filename": args.log_file, "encoding": "utf-8"} if args.log_file else {"stream": sys.stderr}
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s", **target)
    try:
        import mcp  # noqa: F401
    except ImportError:
        print(f'The MCP SDK is not installed. Install the extra:\n    pip install "{program.name}[mcp]"',
              file=sys.stderr)
        return NO_SDK
    if args.workdir and not Path(args.workdir).is_dir():
        print(f"--workdir {args.workdir} is not a folder.", file=sys.stderr)
        return NOT_A_FOLDER
    server = (build or (lambda parsed: default_build(program, description, parsed)))(args)
    server.run("stdio")
    return 0
