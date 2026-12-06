# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of spec 005 return.

Every result is a named tuple of arrays whose first dimension is the number of cases N, with
``valid`` (bool) and ``code`` (int, a :class:`~ogr_coreblock.orientation.Code`). An invalid case
has NaN in its values and False in its flags. Stresses in kPa, forces in kN, angles in degrees.

The marks of Barton-Bandis (spec 005, RF-9, RF-10) do not make a case invalid:
``beyond_angle_limit``, its angle JRC · log₁₀(JCS/σn) + φr is above 70° (before any limit);
``beyond_jcs``, σn ≥ JCS and the roughness term is zero. Both are False in the other models.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class StrengthResult(NamedTuple):
    """The shear strength τ (kPa) at a normal stress, waviness included."""

    tau: np.ndarray
    beyond_angle_limit: np.ndarray
    beyond_jcs: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class ForceResult(NamedTuple):
    """The forces of a face: ``shear`` S = τ(σn) · A (kN), zero without contact; ``tensile``, the
    tensile force available, σt · A or d · A (kN); ``normal_stress`` σn = N / A (kPa, 0 if A = 0)."""

    shear: np.ndarray
    tensile: np.ndarray
    normal_stress: np.ndarray
    beyond_angle_limit: np.ndarray
    beyond_jcs: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class InstantaneousResult(NamedTuple):
    """The tangent to the curve at σn: τ (kPa), its ``slope`` dτ/dσn, the instantaneous
    ``friction_angle`` φᵢ = arctan(slope) (degrees) and ``cohesion`` cᵢ = τ − σn · tan φᵢ (kPa)."""

    tau: np.ndarray
    slope: np.ndarray
    friction_angle: np.ndarray
    cohesion: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class StrengthCurveResult(NamedTuple):
    """The curve τ(σn) sampled at M stresses: ``normal_stress`` and ``tau`` (N, M), in kPa."""

    normal_stress: np.ndarray
    tau: np.ndarray
    valid: np.ndarray
    code: np.ndarray
