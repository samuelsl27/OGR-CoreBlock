# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Trigonometry in degrees, exact where the geometry needs it (plan 002, «Decisiones»).

``np.cos(np.radians(90))`` is 6.1e-17, not 0: a vertical plane would get a normal with a vertical
component and a vertical line a horizontal one, and the degenerate cases (RF-8, RF-12) would give
arbitrary answers instead of being found. Here the sine and cosine are exact (0 and ±1) at the
multiples of 90°.
"""

from __future__ import annotations

import numpy as np

#: Below this, a component of a unit vector is zero: a vector is vertical, a plane horizontal, an
#: apparent dip undefined (plan 002: a numerical zero, not the angular tolerance of RF-14, which a
#: program may raise to 1° and would then take a line of plunge 89.5° for a vertical one).
NUMERIC_ZERO = 1e-12


def _reduced(angle) -> np.ndarray:
    with np.errstate(invalid="ignore"):  # a NaN or infinite angle stays NaN: its case has a code
        return np.mod(np.asarray(angle, dtype=float), 360.0)


def sind(angle) -> np.ndarray:
    """Sine of an angle in degrees, exact at the multiples of 90°."""

    r = _reduced(angle)
    return np.select([r == 0.0, r == 90.0, r == 180.0, r == 270.0], [0.0, 1.0, 0.0, -1.0],
                     np.sin(np.radians(r)))


def cosd(angle) -> np.ndarray:
    """Cosine of an angle in degrees, exact at the multiples of 90°."""

    r = _reduced(angle)
    return np.select([r == 0.0, r == 90.0, r == 180.0, r == 270.0], [1.0, 0.0, -1.0, 0.0],
                     np.cos(np.radians(r)))


def atan2d(y, x) -> np.ndarray:
    """The angle of (x, y) in degrees, in (−180°, 180°]."""

    return np.degrees(np.arctan2(y, x))


def wrap(azimuth) -> np.ndarray:
    """An azimuth in [0°, 360°) (RF-6).

    ``np.mod`` gives 360.0 for a tiny negative angle (−1e-14), out of the range: it becomes 0. The
    sum with 0.0 turns −0.0 into 0.0."""

    r = _reduced(azimuth)
    return np.where(r >= 360.0, 0.0, r) + 0.0
