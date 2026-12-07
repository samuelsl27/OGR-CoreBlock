# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of spec 009 return (RF-11–RF-13, RF-16, RF-19).

Every result is a named tuple of arrays whose first dimension is the number of cases N, with
``valid`` (bool) and ``code`` (int, a :class:`~ogr_coreblock.orientation.Code`) per case. An invalid
case has NaN in its real values. The design values keep the units of the data they come from (kN,
kPa, kN/m, degrees); the factors are dimensionless.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class JointDesignResult(NamedTuple):
    """The design joint property of spec 005 (RF-11): ``params`` (N, 4) and ``waviness`` (N,) in
    degrees, to pass as they are, and ``strength_factor`` (N,), the divisor of the strength (shear and
    tension) of a face of that joint, to pass to ``block_equilibrium`` (spec 006) per face."""

    params: np.ndarray
    waviness: np.ndarray
    strength_factor: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class DesignValueResult(NamedTuple):
    """A design value (RF-12, RF-13): ``value`` with the shape of the datum it comes from, (N,) for
    a weight or a seismic coefficient, (N, 3) for a force, (N, m) for the faces of shotcrete."""

    value: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class BoltDesignResult(NamedTuple):
    """The design bolt properties of spec 008 (RF-13): ``params`` (N, M, 6) in the order of
    ``BOLT_PARAMETERS`` and ``table`` (N, M, K, 2), distance (m) and capacity (kN) of the user-defined
    bolts, rows of NaN as padding."""

    params: np.ndarray
    table: np.ndarray
    valid: np.ndarray
    code: np.ndarray
