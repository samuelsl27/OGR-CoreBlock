# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Blocks as convex polyhedra and block theory (spec 004), and scaling them (spec 013).

A block is the intersection of half-spaces nᵢ · x ≤ dᵢ, with nᵢ the outward normal (of any
non-zero length) and dᵢ in metres, in the global axes x East, y North, z up (RF-1). A non-convex
block is given as a union of disjoint convex parts (RF-19). Lengths in metres, areas in m²,
volumes in m³, angles in degrees.

Every calculation works in batches and returns a named tuple of arrays with ``valid`` and
``code`` (:class:`~ogr_coreblock.orientation.Code`) for each case (RF-18).
"""

from __future__ import annotations

from .blocktheory import code_digits, code_half_spaces, code_number, pyramid, removability
from ._hull import REL_TOL
from .layout import BlockLayout, FaceKind
from .polyhedra import apex_height, block, cut, extent, face_angle, segment_crossing, trace_lengths
from .scaling import ScaleParameter, block_measures, scale_block, scale_to_line, scaled_half_spaces
from .results import (
    BlockResult,
    CodeNumberResult,
    CrossingResult,
    DigitsResult,
    HalfSpacesResult,
    HeightResult,
    LengthResult,
    LineScaleResult,
    MeasuresResult,
    PyramidResult,
    RemovabilityResult,
    ScaleResult,
    TraceResult,
)

__all__ = [
    "REL_TOL",
    "BlockLayout",
    "BlockResult",
    "CodeNumberResult",
    "CrossingResult",
    "DigitsResult",
    "FaceKind",
    "HalfSpacesResult",
    "HeightResult",
    "LengthResult",
    "LineScaleResult",
    "MeasuresResult",
    "PyramidResult",
    "RemovabilityResult",
    "ScaleParameter",
    "ScaleResult",
    "TraceResult",
    "apex_height",
    "block",
    "block_measures",
    "code_digits",
    "code_half_spaces",
    "code_number",
    "cut",
    "extent",
    "face_angle",
    "pyramid",
    "removability",
    "scale_block",
    "scale_to_line",
    "scaled_half_spaces",
    "segment_crossing",
    "trace_lengths",
]
