# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The MCP server of a program of Block, made from its table of operations (spec 017, RF-32 to
RF-47).

Importing this package imports nothing of the SDK of MCP, so that the command line can say which
extra to install when the SDK is missing (RF-47). Its modules ``server`` and ``contract`` need
the ``[mcp]`` extra; ``cli`` imports the SDK only once it has checked it is there. No Qt, VTK or
``ogr_ui`` (RF-2).
"""
