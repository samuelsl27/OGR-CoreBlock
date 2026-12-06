# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The codes of a failure mode and of a definition of the factor of safety (spec 006, RF-5, RF-13).

The core has no interface texts (AGENTS.md, rule 2): the interface translates these codes, with
the index of the joint for «Sliding on joint n» and «Sliding on joints n–m». The values are public
interface: they are only ever appended, never renumbered.
"""

from __future__ import annotations

from enum import IntEnum


class FailureMode(IntEnum):
    """How a block moves (Goodman and Shi 1985, ch. 9). ``NONE`` is the mode of an invalid case."""

    NONE = 0
    #: no candidate direction is valid: unconditionally stable, infinite factor of safety (RF-6)
    STABLE = 1
    #: it leaves every face and its active force does not point up
    FALLS = 2
    #: it leaves every face and its active force points up
    LIFTS = 3
    #: it slides on one face (the first of ``faces``)
    SLIDING_ONE = 4
    #: it slides along the line of intersection of two faces
    SLIDING_TWO = 5


class FsDefinition(IntEnum):
    """Which factor of safety governs (RF-13), in the order that breaks a tie."""

    NONE = 0
    #: shear strength from the normal forces of the active force alone
    UNSUPPORTED = 1
    #: shear strength from the normal forces of the active plus the passive force, and the passive
    #: force against the movement
    SUPPORTED = 2
    #: no joints: the passive force and the tensile strength against the falling or lifting direction
    FALLING = 3
