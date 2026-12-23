# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Support of a block: bolts, shotcrete and pressure (spec 008).

How each bolt crosses its block (spec 004) and its length on each side of the joint; its tensile
capacity from its force diagram, how it deforms where it crosses the joint (Windsor 1996), its
orientation efficiency, the force it applies and the sums of the active and passive bolts, which
spec 006 takes in ``active`` and ``passive``; the capacity and the weight of shotcrete; and the
force of a support pressure; and the force diagram of a bolt and the mark of where it crosses its joint
as points in space, for a 3D view. Forces in kN, bond strength in kN/m, lengths in m, pressures and
strengths in kPa, unit weights in kN/m³; axes x East, y North, z up.

Every calculation works in batches of N blocks with M bolts (or m faces) and returns a named tuple
of arrays with ``valid`` and ``code`` (:class:`~ogr_coreblock.orientation.Code`) per block (RF-20).
"""

from __future__ import annotations

from .bolts import bolt_capacity, bolt_crossing, bolt_forces, force_diagram
from .drawing import DIAGRAM_SAMPLES, bolt_diagram, intersection_mark
from .properties import (
    BOLT_PARAMETER_SLOTS,
    BOLT_PARAMETERS,
    BOLT_TYPES,
    SHOTCRETE_STRENGTH,
    SHOTCRETE_THICKNESS,
    SHOTCRETE_UNIT_WEIGHT,
    BoltFailure,
    BoltParameter,
    BoltType,
    BoltTypeInfo,
    DeformationMode,
    EfficiencyMethod,
)
from .results import (
    BoltCrossingResult,
    BoltDiagramResult,
    BoltForceResult,
    CapacityResult,
    IntersectionMarkResult,
    PressureForceResult,
    ShotcreteResult,
)
from .surface import pressure_force, shotcrete_force

__all__ = [
    "BOLT_PARAMETERS",
    "BOLT_PARAMETER_SLOTS",
    "BOLT_TYPES",
    "DIAGRAM_SAMPLES",
    "SHOTCRETE_STRENGTH",
    "SHOTCRETE_THICKNESS",
    "SHOTCRETE_UNIT_WEIGHT",
    "BoltCrossingResult",
    "BoltDiagramResult",
    "BoltFailure",
    "BoltForceResult",
    "BoltParameter",
    "BoltType",
    "BoltTypeInfo",
    "CapacityResult",
    "DeformationMode",
    "EfficiencyMethod",
    "IntersectionMarkResult",
    "PressureForceResult",
    "ShotcreteResult",
    "bolt_capacity",
    "bolt_crossing",
    "bolt_diagram",
    "bolt_forces",
    "force_diagram",
    "intersection_mark",
    "pressure_force",
    "shotcrete_force",
]
