# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Vector helpers shared by the modules of spec 002 (not public)."""

from __future__ import annotations

import numpy as np

from .. import _batch
from ._degrees import NUMERIC_ZERO, atan2d, wrap
from .codes import Code


def unit(vectors: np.ndarray, codes: _batch.Codes) -> np.ndarray:
    """``vectors`` (N, 3) scaled to length 1; NaN or infinite and null ones get their code."""

    codes.not_finite(vectors, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        length = np.linalg.norm(vectors, axis=1)
    codes.flag(length == 0.0, Code.VECTOR_ZERO)
    safe = np.where(codes.valid, length, 1.0)
    return np.where(codes.valid[:, None], vectors / safe[:, None], 0.0)


def upward(u: np.ndarray) -> np.ndarray:
    """Unit vectors turned upwards (z >= 0), the canonical normal of RF-4 and RF-5.

    A horizontal one keeps its sense (RF-4: a vertical plane keeps its dip direction), also with
    a rounding residue below the numerical zero in z."""

    return np.where((u[:, 2] < -NUMERIC_ZERO)[:, None], -u, u)


def downward(u: np.ndarray) -> np.ndarray:
    """Unit vectors turned downwards (z <= 0); a horizontal one keeps its sense."""

    return np.where((u[:, 2] > NUMERIC_ZERO)[:, None], -u, u)


def line_angles(u: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Trend, plunge and the vertical flag of unit vectors (RF-5, RF-8).

    ``atan2`` and not ``arcsin``: a plunge near ±90° keeps its precision (plan 002). A vertical
    vector has trend 0° and plunge exactly ±90°."""

    horizontal = np.hypot(u[:, 0], u[:, 1])
    vertical = horizontal <= NUMERIC_ZERO
    trend = np.where(vertical, 0.0, wrap(atan2d(u[:, 0], u[:, 1])))
    plunge = np.where(vertical, np.where(u[:, 2] <= 0.0, 90.0, -90.0), atan2d(-u[:, 2], horizontal))
    return trend, plunge, vertical


def plane_angles(u: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Dip, dip direction and the horizontal flag of unit normals (RF-5, RF-8).

    The normal is turned upwards first; a horizontal plane has dip 0° and dip direction 0°."""

    u = upward(u)
    horizontal_part = np.hypot(u[:, 0], u[:, 1])
    horizontal = horizontal_part <= NUMERIC_ZERO
    # |z|: a normal left with z slightly below 0 (rounding) still has a dip of at most 90°
    dip = np.where(horizontal, 0.0, atan2d(horizontal_part, np.abs(u[:, 2])))
    dip_direction = np.where(horizontal, 0.0, wrap(atan2d(u[:, 0], u[:, 1])))
    return dip, dip_direction, horizontal
