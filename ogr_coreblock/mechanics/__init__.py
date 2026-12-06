# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The equilibrium of a rigid block (spec 006).

Given the faces a block may rest on, with their outward normals (as spec 004 gives them), areas and
joint properties (spec 005), its weight and the active and passive forces on it, how it moves
(Goodman and Shi 1985, ch. 9) and its factors of safety (Hoek and Bray 1981; Wyllie and Mah 2004),
as the theory manuals of wedges of both reference programs write them. Forces in kN, stresses and
pressures in kPa, areas in m², angles in degrees; axes x East, y North, z up.

Every calculation works in batches and returns a named tuple of arrays with ``valid`` and ``code``
(:class:`~ogr_coreblock.orientation.Code`) for each block (RF-21).
"""

from __future__ import annotations

from .equilibrium import block_equilibrium, mode_allowed, sliding_direction
from .modes import FailureMode, FsDefinition
from .results import EquilibriumResult, FilterResult, ModeResult

__all__ = [
    "EquilibriumResult",
    "FailureMode",
    "FilterResult",
    "FsDefinition",
    "ModeResult",
    "block_equilibrium",
    "mode_allowed",
    "sliding_direction",
]
