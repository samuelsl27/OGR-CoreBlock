# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Units of the user (spec 012): the quantities, the six systems of the reference programs, the
conversion between them and the internal units, and how a value is written with its unit.

The core computes in internal units (kN, kPa, m, kN/m³, degrees) and never converts: no module of
the core but this one and ``ui`` imports it (RF-11). The programs convert at their edge (interface,
API, MCP server), and the interface writes the unit next to every number (B12).
"""

from ogr_coreblock.units.convert import from_internal, to_internal
from ogr_coreblock.units.display import DEFAULT_DECIMALS, MAX_DECIMALS, Decimals
from ogr_coreblock.units.systems import (
    DEFAULT_SYSTEM,
    QUANTITIES,
    SYSTEMS,
    Quantity,
    QuantityInfo,
    SystemInfo,
    UnitError,
    UnitSystem,
)

__all__ = [
    "DEFAULT_DECIMALS",
    "DEFAULT_SYSTEM",
    "MAX_DECIMALS",
    "Decimals",
    "QUANTITIES",
    "SYSTEMS",
    "Quantity",
    "QuantityInfo",
    "SystemInfo",
    "UnitError",
    "UnitSystem",
    "from_internal",
    "to_internal",
]
