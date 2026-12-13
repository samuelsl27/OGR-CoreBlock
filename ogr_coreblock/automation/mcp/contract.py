# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The contract of the tools of an MCP server, as an agent sees them (spec 017, RF-46).

Its tools (name, input schema, description and annotations) and its resources (URI, name, type and
description), in JSON that can be saved and compared, so that a program checks its tools stay the
same when it adopts the core (E3, H4). It is read from what the server lists, not from the objects of
the SDK, which change shape between minor versions.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any


def _plain(model: Any) -> dict:
    return model.model_dump(mode="json", by_alias=True, exclude_none=True)


def contract(server: Any) -> dict:
    """``{"tools": [...], "resources": [...]}`` of ``server`` (an ``MCPServer``), each list sorted by
    name and every key sorted, as JSON values."""

    async def listed():
        return await server.list_tools(), await server.list_resources()

    tools, resources = asyncio.run(listed())
    written = {
        "tools": sorted(({key: value for key, value in _plain(tool).items()
                          if key in ("name", "description", "inputSchema", "annotations")} for tool in tools),
                        key=lambda tool: tool["name"]),
        "resources": sorted(({key: value for key, value in _plain(resource).items()
                              if key in ("uri", "name", "mimeType", "description")} for resource in resources),
                            key=lambda resource: resource["uri"]),
    }
    return json.loads(json.dumps(written, sort_keys=True))
