# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Water pressures on the faces of a block (spec 007).

The pressure of a model with a name (a level with Hu, a water surface, a linear pressure through
points) at any points, and the force of a pressure on plane convex polygons: given at their
vertices, linear on each triangle and integrated exactly, or as a function of points, integrated by
subdivision. The force pushes against the outward normal, into the block; its sum is the water force
spec 006 takes among the active forces. Pressures in kPa, elevations and lengths in m, unit weights
in kN/m³, forces in kN; axes x East, y North, z up.

Every calculation works in batches and returns a named tuple of arrays with ``valid`` and ``code``
(:class:`~ogr_coreblock.orientation.Code`) for each case (RF-15).
"""

from __future__ import annotations

from .forces import face_polygons, water_force
from .pressure import WATER_UNIT_WEIGHT, linear_pressure, water_surface_pressure, water_table_pressure
from .results import PolygonsResult, PressureResult, WaterForceResult

__all__ = [
    "WATER_UNIT_WEIGHT",
    "PolygonsResult",
    "PressureResult",
    "WaterForceResult",
    "face_polygons",
    "linear_pressure",
    "water_force",
    "water_surface_pressure",
    "water_table_pressure",
]
