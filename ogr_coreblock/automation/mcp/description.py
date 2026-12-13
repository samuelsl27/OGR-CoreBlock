# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What a program says of its MCP server (spec 017, RF-33, RF-41), without the SDK: the command line
takes it before it knows whether the SDK is installed (RF-47)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class ServerDescription:
    """What a program says of its server: ``text`` (what it does), ``instructions`` (for the agent),
    ``guide`` (the resource ``<name>://guide``, in Markdown), ``source_url``, ``units_line`` (the
    line every tool description ends with), ``units`` (as ``server_info`` names them) and
    ``workspace`` (the factory of the server's own workspace)."""

    text: str
    instructions: str
    guide: str
    source_url: str
    units_line: str
    units: str
    workspace: Callable[[], Any]
