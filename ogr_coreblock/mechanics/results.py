# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of spec 006 return (RF-20).

Every result is a named tuple of arrays whose first dimension is the number of blocks N, with
``valid`` (bool) and ``code`` (int, a :class:`~ogr_coreblock.orientation.Code`). An invalid case
has NaN in its real values, ``NONE`` in its mode and definition, −1 in its faces and False in its
flags. Forces in kN, stresses and pressures in kPa, angles in degrees, vectors as ``(N, 3)`` in the
global axes x East, y North, z up; per-face values are ``(N, m)`` in the order of the faces given.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class ModeResult(NamedTuple):
    """How a block moves (RF-4, RF-5, RF-23).

    ``mode`` (:class:`~ogr_coreblock.mechanics.FailureMode`); ``faces`` (N, 2), the faces it slides
    on (−1 for none; in ``SLIDING_ONE`` only the first); ``direction`` (N, 3), the unit direction of
    movement ŝ (NaN when stable), and its ``trend`` and ``plunge``; ``force`` (N, 3), the resultant
    active force A it was found with."""

    mode: np.ndarray
    faces: np.ndarray
    direction: np.ndarray
    trend: np.ndarray
    plunge: np.ndarray
    force: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class EquilibriumResult(NamedTuple):
    """The equilibrium of a block (RF-6 to RF-18, RF-20, RF-22).

    The movement as in :class:`ModeResult`. The forces of the block are those of the definition that
    ``governing`` names (:class:`~ogr_coreblock.mechanics.FsDefinition`): per face, the
    ``normal_force`` N (kN), the ``normal_stress`` N / A (kPa), the ``shear_resistance`` J = S · cos θ
    and the ``tensile_resistance`` T = σt · A · sin θ (kN) against the movement; the
    ``driving_force`` D and the ``resisting_force`` R (kN). The three factors of safety
    ``fs_unsupported``, ``fs_supported`` and ``fs_falling``, and ``fs``, the largest. A stable block
    has ``numpy.inf`` in all four, D = R = 0 and ``governing`` ``NONE``. ``required_pressure``
    (kPa) is the support pressure for the design factor of safety; ``pressure_code`` says why there
    is none (``PRESSURE_UNREACHABLE``, ``PRESSURE_NOT_REQUESTED``; ``code`` in an invalid case)."""

    mode: np.ndarray
    faces: np.ndarray
    direction: np.ndarray
    trend: np.ndarray
    plunge: np.ndarray
    force: np.ndarray
    normal_force: np.ndarray
    normal_stress: np.ndarray
    shear_resistance: np.ndarray
    tensile_resistance: np.ndarray
    driving_force: np.ndarray
    resisting_force: np.ndarray
    fs_unsupported: np.ndarray
    fs_supported: np.ndarray
    fs_falling: np.ndarray
    fs: np.ndarray
    governing: np.ndarray
    required_pressure: np.ndarray
    pressure_code: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class FilterResult(NamedTuple):
    """Whether each block passes a filter of failure modes (RF-19): ``admitted`` (bool)."""

    admitted: np.ndarray
    valid: np.ndarray
    code: np.ndarray
