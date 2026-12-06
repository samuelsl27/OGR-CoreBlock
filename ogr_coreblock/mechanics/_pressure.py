# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The support pressure that brings a block to the design factor of safety (spec 006, RF-17,
RF-18).

The pressure p is uniform and normal to each polygon of the exposed face, towards the rock, and
acts as passive support (method B): its force −p · Σ aₖ n̂ₖ (outward normals) adds to P, as the
reference program for tunnels does (its analysis, `04`: 0.042 MPa for 0.0424 passive and 0.0324
active). The factor of safety of the block (the largest of the three) is found as a function of p
by bisection: the falling FS is linear in p and gives the upper end when the pressure is against
the falling direction; otherwise the upper end is the first of the doublings of |A| / |Σ aₖ n̂ₖ|
that reaches the design.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation.codes import Code

#: halvings of the interval: the relative precision of a double
BISECTIONS = 52
#: doublings of |A| / |Σ aₖ n̂ₖ| tried for the upper end before calling it unreachable
DOUBLINGS = 60


def required_pressure(block, passive, exposed, design, fs):
    """The pressure (kPa) and its code (``OK`` or ``PRESSURE_UNREACHABLE``) of each valid block,
    given its factor of safety without the pressure ``fs``."""

    n = block.n
    pressure = np.full(n, np.nan)
    code = np.full(n, int(Code.OK))
    met = ~block.moves | (fs >= design)
    pressure[met] = 0.0
    todo = np.flatnonzero(~met)
    if not len(todo):
        return pressure, code

    part = block.take(todo)
    p_passive, e, target = passive[todo], exposed[todo], design[todo]

    def reaches(p):
        return part.fs(p_passive - p[:, None] * e) >= target

    # the upper end: the falling FS, (−P · ŝ₀ + p e · ŝ₀ + Σ Tᵢ) / |A|, is linear in p
    upper = np.full(len(todo), np.nan)
    against = np.einsum("nk,nk->n", e, part.s0)
    falling = (against > 0.0) & (part.size > 0.0)
    fs_falling = part.falling_fs(p_passive)[0]
    upper[falling] = (target - fs_falling)[falling] * part.size[falling] / against[falling]
    size = np.linalg.norm(e, axis=1)
    open_ = np.flatnonzero(~falling & (size > 0.0))
    trial = np.zeros(len(todo))
    with np.errstate(invalid="ignore", divide="ignore"):
        trial[open_] = part.size[open_] / size[open_]
    for _ in range(DOUBLINGS):
        if not len(open_):
            break
        some = part.take(open_)
        hit = some.fs(p_passive[open_] - trial[open_, None] * e[open_]) >= target[open_]
        upper[open_[hit]] = trial[open_[hit]]
        open_ = open_[~hit]
        trial[open_] *= 2.0
    found = np.isfinite(upper)

    low = np.zeros(len(todo))
    high = np.where(found, upper, 0.0)
    for _ in range(BISECTIONS):
        middle = 0.5 * (low + high)
        ok = reaches(middle)
        high = np.where(ok & found, middle, high)
        low = np.where(ok | ~found, low, middle)
    pressure[todo] = np.where(found, high, np.nan)
    code[todo] = np.where(found, int(Code.OK), int(Code.PRESSURE_UNREACHABLE))
    return pressure, code
