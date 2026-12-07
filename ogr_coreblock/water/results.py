# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of spec 007 return (RF-7, RF-10, RF-15, RF-16, RF-18).

Every result is a named tuple of arrays whose first dimension is the number of cases N, with
``valid`` (bool) and ``code`` (int, a :class:`~ogr_coreblock.orientation.Code`). An invalid case has
NaN in its real values, False in its flags and −1 in its indices. Pressures in kPa, forces in kN,
lengths in m, areas in m², points and vectors in the global axes x East, y North, z up.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class PressureResult(NamedTuple):
    """The water pressure at K points of each case (RF-2, RF-3, RF-5, RF-10).

    ``pressure`` (N, K): the pressure, never negative (RF-11); ``nominal`` (N, K): the pressure of
    the model before it is cut at zero, the one to give at the vertices of a polygon (RF-8), so that
    the line of zero pressure is found between them."""

    pressure: np.ndarray
    nominal: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class WaterForceResult(NamedTuple):
    """The water force on F polygons of each case (RF-7, RF-9, RF-11, RF-18).

    Per polygon (N, F): ``force`` (N, F, 3), the force U = ∫ u dA against the outward normal, into
    the block; ``magnitude``, U; ``centre`` (N, F, 3), the centre of pressure ∫ u x dA / U on the
    polygon (NaN where U = 0); ``area``, the area of the polygon; ``wetted_area``, the area where
    u > 0; ``mean_pressure``, U divided by the area of the polygon (0 without area);
    ``max_pressure``, the largest pressure on it (with a function, the largest where it was
    evaluated); ``clipped``, some nominal pressure on it was negative and was taken as zero;
    ``error``, the estimated relative error of the subdivision of a function (0 when the pressure
    was given at the vertices, which is exact). Per case: ``total`` (N, 3), the sum of the forces of
    its polygons, the water force spec 006 takes among the active forces."""

    force: np.ndarray
    magnitude: np.ndarray
    centre: np.ndarray
    area: np.ndarray
    wetted_area: np.ndarray
    mean_pressure: np.ndarray
    max_pressure: np.ndarray
    clipped: np.ndarray
    error: np.ndarray
    total: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class PolygonsResult(NamedTuple):
    """The polygons of the faces of a block of spec 004 (RF-16).

    ``polygons`` (N, F, W, 3) with F = m · P: the polygon f = i · P + k is the face of the
    half-space i in the convex part k, its vertices anticlockwise seen from outside and NaN after
    the last (all NaN where that half-space gives no face in that part); ``half_space`` and ``part``
    (N, F): i and k of each polygon."""

    polygons: np.ndarray
    half_space: np.ndarray
    part: np.ndarray
    valid: np.ndarray
    code: np.ndarray
