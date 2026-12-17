# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Design standards and partial factors (spec 009).

A design standard (none, Eurocode 7 in its design approaches DA1-C1, DA1-C2, DA2 and DA3, BS 8006-1:2010
section 7 for reinforced slopes, or one of the user) is fifteen partial factors that turn the data of a
block into design values before it is calculated (EN 1997-1:2004, annex A): the parameters of its joints
(spec 005), its weight, its loads, its water and its seismic coefficient (spec 006), and its bolts and
shotcrete (spec 008). The factor of safety computed with them is an over-design factor, which must be
greater than 1. Forces in kN, stresses in kPa, bond strength in kN/m, angles in degrees; the factors are
dimensionless.

Every calculation works in batches and takes the standard as its factors, ``factors`` (15,) or
(N, 15) in the order of :class:`Factor` (or a :class:`DesignStandard`); it returns a named tuple of
arrays with ``valid`` and ``code`` (:class:`~ogr_coreblock.orientation.Code`) per case (RF-16).
"""

from __future__ import annotations

from .apply import (
    design_bolts,
    design_joint,
    design_load,
    design_seismic,
    design_shotcrete,
    design_water,
    design_weight,
)
from .files import ImportResult, StandardFileError, StandardsFile
from .results import BoltDesignResult, DesignValueResult, JointDesignResult
from .standards import (
    FACTOR_SLOTS,
    FACTORS,
    NONE,
    STANDARDS,
    DesignStandard,
    Factor,
    FactorError,
    FactorInfo,
    LoadAction,
    LoadEffect,
)

__all__ = [
    "FACTORS",
    "FACTOR_SLOTS",
    "NONE",
    "STANDARDS",
    "BoltDesignResult",
    "DesignStandard",
    "DesignValueResult",
    "Factor",
    "FactorError",
    "FactorInfo",
    "ImportResult",
    "JointDesignResult",
    "LoadAction",
    "LoadEffect",
    "StandardFileError",
    "StandardsFile",
    "design_bolts",
    "design_joint",
    "design_load",
    "design_seismic",
    "design_shotcrete",
    "design_water",
    "design_weight",
]
