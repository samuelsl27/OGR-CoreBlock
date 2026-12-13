# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The automation that OGR SupraBlock and OGR InfraBlock share (spec 017).

What lets an agent drive a program of Block, written once for both: the messages as a code and
its fields, the call of an operation by its name, the long jobs, the channel between the window
and the MCP server and, in ``automation.mcp``, the MCP server made from the table of operations.
Each program gives its operations, its catalogue and its messages; the core writes no text of a
message (RF-4).

Three parts (RF-1): this package, with the standard library alone (no Qt, VTK, ``ogr_ui`` nor
the SDK of MCP); ``automation.mcp``, whose server needs the ``[mcp]`` extra; and
``ogr_coreblock.ui.agent_bridge``, the window's side, with the ``[gui]`` extra. No module of
calculation imports any of them (RF-2, ``tests/test_layers.py``).

Stable for the repositories that pin the core, but not a calculation: outside rule 3 (batches),
as ``ogr_coreblock.testing`` (RF-3, AGENTS.md).
"""

from .bridge import (
    FAMILIES,
    MAX_BYTES,
    PROTOCOL,
    BridgeClient,
    BridgeServer,
    Router,
    decode,
    discovery_path,
    encode,
    error_from_wire,
    error_to_wire,
    find_window,
    read_discovery,
    settings_folder,
)
from .calls import Words, call, error_info, is_message, same, translate
from .jobs import CANCELLED, DONE, FAILED, KEEP_FINISHED, RUNNING, WAIT_SECONDS, Job, Jobs
from .messages import CODES, FieldError, Messages, ProjectError, Said, Term, check_messages, said_of
from .program import KINDS, Catalog, Program, check_program, program_problems

__all__ = [
    "CANCELLED", "CODES", "DONE", "FAILED", "FAMILIES", "KEEP_FINISHED", "KINDS", "MAX_BYTES", "PROTOCOL", "RUNNING",
    "WAIT_SECONDS", "BridgeClient", "BridgeServer", "Catalog", "FieldError", "Job", "Jobs", "Messages", "Program",
    "ProjectError", "Router", "Said", "Term", "Words", "call", "check_messages", "check_program", "decode",
    "discovery_path", "encode", "error_from_wire", "error_info", "error_to_wire", "find_window", "is_message",
    "program_problems", "read_discovery", "said_of", "same", "settings_folder", "translate",
]
