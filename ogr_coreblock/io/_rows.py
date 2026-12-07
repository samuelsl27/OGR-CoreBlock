# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""From two orientation values to a plane, common to every reader of spec 011 (not public)."""

from __future__ import annotations

import math

import numpy as np

from ..statistics.fisher import normalize_plane
from .model import OrientationFormat


def number(text: str) -> float | None:
    """The finite number written in ``text`` (a point or a comma as decimal mark), or None."""

    try:
        value = float(text.strip().replace(",", "."))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def planes(formats, first, second, declination) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The planes (dip, dip direction) of P rows and whether each was outside its range (spec 011, RF-2).

    ``formats`` (P,), an :class:`OrientationFormat` per row; ``first`` and ``second`` (P,), the two
    values as read; ``declination``, added to the azimuth of each (spec 002, RF-10). Dip and dip
    direction as they are; strike by the right-hand rule, dip direction = strike + 90° (by the left-hand
    rule, strike − 90°); the trend and
    plunge of the pole, the plane of dip 90° − plunge towards trend + 180°. Whatever the values, the
    plane is the one their normal defines (spec 010, RF-9), so a negative dip, or a pole above the
    horizontal, is read as the opposite plane: those rows, and those with an azimuth outside
    [0°, 360°], are marked."""

    formats = np.asarray(formats)
    first, second = np.asarray(first, dtype=float), np.asarray(second, dtype=float)
    is_dip = formats == OrientationFormat.DIP_DIRECTION
    is_left = formats == OrientationFormat.STRIKE_LEFT
    is_strike = (formats == OrientationFormat.STRIKE_RIGHT) | is_left
    dip = np.where(is_dip, first, np.where(is_strike, second, 90.0 - second))
    azimuth = np.where(is_dip, second, first)
    angle = np.where(is_dip | is_strike, dip, second)
    outside = (angle < 0.0) | (angle > 90.0) | (azimuth < 0.0) | (azimuth > 360.0)
    turn = np.where(is_dip, 0.0, np.where(is_left, -90.0, np.where(is_strike, 90.0, 180.0)))
    dip_direction = azimuth + turn + declination
    plane = normalize_plane(dip, dip_direction)
    return plane.dip, plane.dip_direction, outside
