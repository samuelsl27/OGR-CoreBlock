# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What a call for a few blocks spent most of its time on, written for arrays of a few rows (spec 004,
RF-25, change of 2026-12-23). Not public.

``np.cross`` checks and moves axes, and ``np.triu_indices`` builds a mask, on every call: with one
block that costs more than the arithmetic. These give the same bits.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np


def cross(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a × b along the last axis, of 3 components, with the products in the order of ``np.cross``, so
    that not even the last figure changes."""

    a0, a1, a2 = a[..., 0], a[..., 1], a[..., 2]
    b0, b1, b2 = b[..., 0], b[..., 1], b[..., 2]
    x = a1 * b2 - a2 * b1
    out = np.empty((*x.shape, 3))
    out[..., 0] = x
    out[..., 1] = a2 * b0 - a0 * b2
    out[..., 2] = a0 * b1 - a1 * b0
    return out


@lru_cache(maxsize=64)
def pairs(m: int) -> tuple[np.ndarray, np.ndarray]:
    """The pairs i < j of m things, as ``np.triu_indices(m, 1)`` gives them, kept for each m and
    read-only."""

    i, j = np.triu_indices(m, 1)
    i.setflags(write=False)
    j.setflags(write=False)
    return i, j
