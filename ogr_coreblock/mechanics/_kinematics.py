# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""How a rigid block moves and the normal forces on its faces (spec 006, RF-4 to RF-7, RF-16).

Private: arrays already validated, with the INWARD unit normals n̂ᵢ of the manuals ``(N, m, 3)``
and a force ``(N, 3)``. Goodman and Shi (1985, ch. 9) as the theory manuals of wedges of both
reference programs write it (§3, §4), for any number of faces m ≥ 1.
"""

from __future__ import annotations

import numpy as np

from .modes import FailureMode

#: a candidate direction shorter than this, relative to |A| (unit normals), does not count (RF-4):
#: A normal to a face, A perpendicular to a line of intersection, parallel faces
TOL = 1e-12


def _dot(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.einsum("...k,...k->...", a, b)


def candidates(inward: np.ndarray, force: np.ndarray):
    """The candidate directions of RF-4 and whether each satisfies its inequalities of RF-5.

    Returns ``ok`` (N, C) and ``directions`` (N, C, 3) with C = 2 + m + m(m − 1)/2 in the order of
    RF-5 (falls, lifts, sliding on each face, sliding on each pair i < j), and ``pairs``, the (i, j)
    of the last ones. A direction that does not count is NaN."""

    n, m = inward.shape[:2]
    size = np.linalg.norm(force, axis=-1)
    scale = TOL * size
    an = _dot(inward, force[:, None, :])  # A · n̂ᵢ (N, m)

    # ŝ₀ = A / |A|: falls if A leaves every face and does not point up (A · ẑ ≤ 0; the manuals
    # write A · W ≥ 0), lifts if it points up
    leaves_all = (an > 0.0).all(axis=1)
    up = force[:, 2] > 0.0
    with np.errstate(invalid="ignore", divide="ignore"):
        s0 = np.where((size > 0.0)[:, None], force / size[:, None], np.nan)

    # ŝᵢ = (n̂ᵢ × A) × n̂ᵢ, normalised
    raw = np.cross(np.cross(inward, force[:, None, :]), inward)
    length = np.linalg.norm(raw, axis=-1)
    single = length > scale[:, None]
    with np.errstate(invalid="ignore", divide="ignore"):
        s_one = np.where(single[..., None], raw / length[..., None], np.nan)
    # ŝᵢ · n̂ⱼ (N, i, j); a candidate that does not count enters the pair tests as the zero vector,
    # as in the manuals
    sn = np.einsum("nik,njk->nij", np.where(single[..., None], s_one, 0.0), inward)
    others = ~np.eye(m, dtype=bool)
    one_ok = (an <= 0.0) & single & ((sn > 0.0) | ~others).all(axis=2)

    pairs = [(i, j) for i in range(m) for j in range(i + 1, m)]
    pair_ok = np.zeros((n, len(pairs)), dtype=bool)
    s_two = np.full((n, len(pairs), 3), np.nan)
    for p, (i, j) in enumerate(pairs):
        c = np.cross(inward[:, i], inward[:, j])
        cl = np.linalg.norm(c, axis=-1)
        ca = _dot(c, force)
        # parallel faces give no line; a force perpendicular to the line gives no direction
        counts = (cl > TOL) & (np.abs(ca) > scale * cl)
        with np.errstate(invalid="ignore", divide="ignore"):
            s = c / cl[:, None] * np.sign(ca)[:, None]
        rest = [k for k in range(m) if k not in (i, j)]
        beyond = (_dot(s[:, None, :], inward[:, rest]) > 0.0).all(axis=1) if rest else True
        pair_ok[:, p] = counts & beyond & (sn[:, i, j] <= 0.0) & (sn[:, j, i] <= 0.0)
        s_two[:, p] = np.where(counts[:, None], s, np.nan)

    ok = np.concatenate([(leaves_all & ~up)[:, None], (leaves_all & up)[:, None], one_ok, pair_ok], axis=1)
    directions = np.concatenate([s0[:, None], s0[:, None], s_one, s_two], axis=1)
    return ok, directions, pairs


def choose(inward: np.ndarray, force: np.ndarray):
    """The mode (N,), the faces (N, 2) it slides on (−1 for none) and the unit direction (N, 3) of
    the first valid candidate in the order of RF-5; ``STABLE`` and NaN if none is (RF-6)."""

    n, m = inward.shape[:2]
    ok, directions, pairs = candidates(inward, force)
    moves = ok.any(axis=1)
    first = np.argmax(ok, axis=1)

    kind = np.full(ok.shape[1], int(FailureMode.SLIDING_TWO))
    kind[:2] = (FailureMode.FALLS, FailureMode.LIFTS)
    kind[2:2 + m] = FailureMode.SLIDING_ONE
    face_table = np.full((ok.shape[1], 2), -1)
    face_table[2:2 + m, 0] = np.arange(m)
    if pairs:
        face_table[2 + m:] = pairs

    mode = np.where(moves, kind[first], int(FailureMode.STABLE))
    faces = np.where(moves[:, None], face_table[first], -1)
    direction = np.take_along_axis(directions, first[:, None, None], axis=1)[:, 0]
    direction = np.where(moves[:, None], direction, np.nan)
    return mode, faces, direction


def normal_forces(inward: np.ndarray, force: np.ndarray, mode: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """The normal force on each face (N, m) for a resultant ``force`` (RF-7; Hoek and Bray 1981, as
    the manuals write it): zero when the block leaves the face; Nᵢ = −F · n̂ᵢ sliding on i; and
    sliding on i and j, Nᵢ = −[(F × n̂ⱼ) · (n̂ᵢ × n̂ⱼ)] / |n̂ᵢ × n̂ⱼ|² and
    Nⱼ = −[(F × n̂ᵢ) · (n̂ⱼ × n̂ᵢ)] / |n̂ᵢ × n̂ⱼ|²."""

    out = np.zeros(inward.shape[:2])
    rows = np.flatnonzero(mode == FailureMode.SLIDING_ONE)
    i = faces[rows, 0]
    out[rows, i] = -_dot(force[rows], inward[rows, i])
    rows = np.flatnonzero(mode == FailureMode.SLIDING_TWO)
    i, j = faces[rows, 0], faces[rows, 1]
    ni, nj, f = inward[rows, i], inward[rows, j], force[rows]
    c = np.cross(ni, nj)
    cc = _dot(c, c)
    out[rows, i] = -_dot(np.cross(f, nj), c) / cc
    out[rows, j] = _dot(np.cross(f, ni), c) / cc  # (n̂ⱼ × n̂ᵢ) = −(n̂ᵢ × n̂ⱼ)
    return out
