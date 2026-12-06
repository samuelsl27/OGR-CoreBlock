# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The shear strength of joints (spec 005).

Three models —Mohr-Coulomb, Barton-Bandis and the power curve— with the waviness angle added to
any of them. A joint property is three arrays: its model, its parameters ``(N, 4)`` and its
waviness (see :mod:`ogr_coreblock.strength.models`). Normal stress positive in compression;
stresses in kPa, forces in kN, areas in m², angles in degrees.

Every calculation works in batches and returns a named tuple of arrays with ``valid`` and
``code`` (:class:`~ogr_coreblock.orientation.Code`) for each case (RF-17, RF-18).
"""

from __future__ import annotations

from .joints import instantaneous, shear_force, shear_strength, strength_curve
from .models import (
    HOEK_MAX_ANGLE,
    MODELS,
    PARAMETER_SLOTS,
    WAVINESS,
    WAVINESS_FORMULA,
    ModelInfo,
    ParameterInfo,
    StrengthModel,
)
from .results import ForceResult, InstantaneousResult, StrengthCurveResult, StrengthResult

__all__ = [
    "HOEK_MAX_ANGLE",
    "MODELS",
    "PARAMETER_SLOTS",
    "WAVINESS",
    "WAVINESS_FORMULA",
    "ForceResult",
    "InstantaneousResult",
    "ModelInfo",
    "ParameterInfo",
    "StrengthCurveResult",
    "StrengthModel",
    "StrengthResult",
    "instantaneous",
    "shear_force",
    "shear_strength",
    "strength_curve",
]
