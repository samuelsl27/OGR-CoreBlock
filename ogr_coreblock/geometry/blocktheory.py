# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Block theory: pyramids, half-space codes, finiteness and removability (spec 004, RF-11 to RF-13,
RF-17).

Goodman and Shi (1985), *Block Theory and Its Application to Rock Engineering*, as summarised by
Brady and Brown (2004), *Rock Mechanics for Underground Mining*, 3rd ed., §9.2 (Goodman and Shi
is not among the references of the repository). A pyramid is a convex cone with its apex at the
origin, {v : aᵢ · v ≤ 0}: the joint pyramid JP of a code, the excavation pyramid EP of the free
faces, the block pyramid JP ∩ EP, and the cone of directions along which a set of half-spaces is
unbounded (RF-17).
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ..orientation._degrees import NUMERIC_ZERO
from ..orientation.codes import Code
from ..orientation.planes import DEFAULT_TOL_DEG, _sin_tol
from ._small import cross, pairs
from .results import CodeNumberResult, DigitsResult, HalfSpacesResult, PyramidResult, RemovabilityResult


def _rows(normals, codes: _batch.Codes) -> np.ndarray:
    """Unit rows (N, k, 3) of a batch of normals; a NaN or a null row gives the case its code."""

    codes.not_finite(normals, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        length = np.linalg.norm(normals, axis=2)
    codes.flag((length == 0.0).any(axis=1), Code.VECTOR_ZERO)
    ok = codes.valid
    safe = np.where(ok[:, None] & (length > 0.0), length, 1.0)
    return np.where(ok[:, None, None], normals / safe[:, :, None], 0.0)


def _cone(u: np.ndarray, sin_tol: float) -> tuple[np.ndarray, np.ndarray]:
    """Whether the cones {v : uᵢ · v ≤ 0} of unit rows u (N, k, 3) are only the origin, and a unit
    direction inside each one that is not (NaN otherwise).

    The candidates are ±(uᵢ × uⱼ) and, for sets whose normals are all parallel, two directions
    perpendicular to them. That is enough: a cone that is not only the origin either contains a
    line (then the normals do not span the space and the line is perpendicular to all of them: a
    cross product, or a perpendicular if they are all parallel) or is pointed and has an edge,
    which lies on two of its planes (plan 004). A candidate is inside when no plane leaves it out by
    more than sin(tol); the one left out least is the direction given."""

    n, k, _ = u.shape
    candidates = []
    if k >= 2:
        i, j = pairs(k)
        lines = cross(u[:, i], u[:, j])
        size = np.linalg.norm(lines, axis=2)
        lines = np.where((size > NUMERIC_ZERO)[..., None], lines / np.where(size > 0.0, size, 1.0)[..., None], np.nan)
        candidates += [lines, -lines]
    first = u[:, 0]
    helper = np.where((np.abs(first[:, 2]) < 0.9)[:, None], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0])
    e1 = cross(first, helper)
    size = np.linalg.norm(e1, axis=1)
    e1 = e1 / np.where(size > 0.0, size, 1.0)[:, None]
    e2 = cross(first, e1)
    candidates += [e1[:, None], -e1[:, None], e2[:, None], -e2[:, None]]
    c = np.concatenate(candidates, axis=1)  # (N, Q, 3)
    with np.errstate(invalid="ignore"):
        worst = np.einsum("nkd,nqd->nqk", u, c).max(axis=2)
    worst = np.where(np.isnan(worst), np.inf, worst)
    best = np.argmin(worst, axis=1)
    least = worst[np.arange(n), best]
    empty = least > sin_tol + NUMERIC_ZERO
    direction = np.where(empty[:, None], np.nan, c[np.arange(n), best])
    return empty, direction


def pyramid(normals, tol: float = DEFAULT_TOL_DEG) -> PyramidResult:
    """Whether the pyramid {v : aᵢ · v ≤ 0} is only its apex (spec 004, RF-12, RF-17).

    ``normals`` (N, k, 3): the outward normals aᵢ of its k planes through the origin, of any
    length. It is empty when no direction satisfies every aᵢ · v ≤ 0 within the angular tolerance
    ``tol`` (degrees, 1e-4° by default, as the decisions «parallel» of spec 002); otherwise
    ``direction`` is a unit vector inside it. A joint pyramid that is empty is a tapered block
    (Brady and Brown 2004, §9.2).

    Units: ``tol`` in degrees; the normals and ``direction`` without unit."""

    sin_tol = _sin_tol(tol)
    normals = np.asarray(normals, dtype=float)
    k = normals.shape[-2] if normals.ndim >= 2 else 0
    if k < 1:
        raise ValueError(f"a pyramid needs at least one plane; normals of shape {normals.shape}")
    (normals,), n = _batch.to_batch((normals, (k, 3)))
    codes = _batch.Codes(n)
    u = _rows(normals, codes)
    empty, direction = _cone(np.where(codes.valid[:, None, None], u, np.eye(3)[:1]), sin_tol)
    return PyramidResult(codes.false(empty), codes.nan(direction), codes.valid, codes.code)


# ------------------------------------------------------------ half-space codes (RF-11)


def _n_joints(n_joints) -> int:
    n = int(n_joints)
    if not 1 <= n <= 62:
        raise ValueError(f"a code is for 1 to 62 joints, not {n_joints!r}")
    return n


def _check_codes(codes: np.ndarray, n: int, flags: _batch.Codes) -> np.ndarray:
    """The codes as integers; those that are not integers in [0, 2ⁿ) get their code."""

    with np.errstate(invalid="ignore"):
        good = np.isfinite(codes) & (codes == np.round(codes)) & (codes >= 0) & (codes < 2.0 ** n)
    flags.flag(~good, Code.BLOCK_CODE_OUT_OF_RANGE)
    return np.where(good, codes, 0).astype(np.int64)


def _digits_of(numbers: np.ndarray, n: int) -> np.ndarray:
    shifts = np.arange(n - 1, -1, -1, dtype=np.int64)
    return (numbers[:, None] >> shifts) & 1


def code_digits(codes, n_joints: int = 3) -> DigitsResult:
    """The digits of half-space codes (spec 004, RF-11): one per joint, joint 1 first (the most
    significant), 0 for its upper half-space and 1 for the lower one (Brady and Brown 2004, §9.2),
    so that 011 = 3 is the block ULL. ``np.arange(2 ** n)`` enumerates the 2ⁿ codes in order. A code
    that is not an integer in [0, 2ⁿ) is ``BLOCK_CODE_OUT_OF_RANGE``, with digits −1.

    Units: codes and digits are integers, without unit."""

    n = _n_joints(n_joints)
    (codes,), size = _batch.to_batch((codes, 0))
    flags = _batch.Codes(size)
    numbers = _check_codes(codes, n, flags)
    digits = np.where(flags.valid[:, None], _digits_of(numbers, n), -1)
    return DigitsResult(digits, flags.valid, flags.code)


def code_number(digits) -> CodeNumberResult:
    """The half-space codes (N,) of digits (N, n), joint 1 first (spec 004, RF-11). A digit that is
    neither 0 nor 1 is ``BLOCK_CODE_OUT_OF_RANGE``, with number −1.

    Units: digits and codes are integers, without unit."""

    digits = np.asarray(digits, dtype=float)
    n = digits.shape[-1] if digits.ndim >= 1 else 0
    _n_joints(n)
    (digits,), size = _batch.to_batch((digits, (n,)))
    flags = _batch.Codes(size)
    with np.errstate(invalid="ignore"):
        good = ((digits == 0.0) | (digits == 1.0)).all(axis=1)
    flags.flag(~good, Code.BLOCK_CODE_OUT_OF_RANGE)
    weights = 2 ** np.arange(n - 1, -1, -1, dtype=np.int64)
    number = np.where(good[:, None], digits, 0).astype(np.int64) @ weights
    return CodeNumberResult(np.where(flags.valid, number, -1), flags.valid, flags.code)


def _joint_planes(joint_normals, joint_ds, flags: _batch.Codes) -> tuple[np.ndarray, np.ndarray]:
    """The joints as unit normals turned up (the canonical normal of spec 002, RF-4: a horizontal
    one, of a vertical joint, keeps its sense) and their d scaled and turned with them."""

    u = _rows(joint_normals, flags)
    with np.errstate(invalid="ignore"):
        length = np.linalg.norm(joint_normals, axis=2)
    flags.not_finite(joint_ds, Code.DISTANCE_NOT_FINITE)
    e = np.where(flags.valid[:, None], joint_ds / np.where(length > 0.0, length, 1.0), 0.0)
    down = u[..., 2] < -NUMERIC_ZERO
    return np.where(down[..., None], -u, u), np.where(down, -e, e)


def code_half_spaces(joint_normals, joint_ds, codes) -> HalfSpacesResult:
    """The half-spaces of the block of a code (spec 004, RF-11).

    ``joint_normals`` (N, n, 3) and ``joint_ds`` (N, n) give the n joints as planes n · x = d, with
    normals of any length and sense; ``codes`` (N,) the codes, joint 1 first. With n̂ the upward
    unit normal of each joint (spec 002, RF-4; a vertical joint keeps the sense it is given, which
    :func:`~ogr_coreblock.orientation.plane_normal` turns to its dip direction), the upper
    half-space (digit 0) is n̂ · x ≥ d̂ and the lower one (digit 1) n̂ · x ≤ d̂ (Brady and Brown 2004,
    §9.2). The result is the block's outward form nᵢ · x ≤ dᵢ: −n̂ and −d̂ for a 0, n̂ and d̂ for a
    1.

    Units: ``joint_ds`` and the ``ds`` of the result in m; the normals without unit; codes without unit."""

    joint_normals = np.asarray(joint_normals, dtype=float)
    n = joint_normals.shape[-2] if joint_normals.ndim >= 2 else 0
    _n_joints(n)
    (joint_normals, joint_ds, codes), size = _batch.to_batch((joint_normals, (n, 3)), (joint_ds, (n,)),
                                                             (codes, 0))
    flags = _batch.Codes(size)
    u, e = _joint_planes(joint_normals, joint_ds, flags)
    numbers = _check_codes(codes, n, flags)
    sign = np.where(_digits_of(numbers, n) == 0, -1.0, 1.0)
    return HalfSpacesResult(flags.nan(sign[..., None] * u), flags.nan(sign * e), flags.valid, flags.code)


# ------------------------------------------------------------ finiteness and removability (RF-13)


def removability(joint_normals, codes, ep_normals, tol: float = DEFAULT_TOL_DEG) -> RemovabilityResult:
    """Whether the block of a code is finite and removable (spec 004, RF-13).

    ``joint_normals`` (N, n, 3): the joints (any length and sense, as in :func:`code_half_spaces`);
    ``codes`` (N,); ``ep_normals`` (N, e, 3): the excavation pyramid EP as the outward normals fₖ of
    its planes through the origin, EP = {v : fₖ · v ≤ 0} (the side of the rock; for a horizontal
    roof, f = (0, 0, −1)). With the joint pyramid JP = {v : aᵢ · v ≤ 0} of the code (aᵢ its outward
    normals), the theorems of Goodman and Shi (1985) as given by Brady and Brown (2004, §9.2): the
    block is finite if and only if JP ∩ EP is only the origin, and it is removable if it is finite
    and JP is not only its apex (a block with an empty JP is tapered). ``tol``: the angular
    tolerance of :func:`pyramid`.

    Units: the normals and ``direction`` without unit; ``tol`` in degrees; codes and reasons without unit."""

    sin_tol = _sin_tol(tol)
    joint_normals = np.asarray(joint_normals, dtype=float)
    ep_normals = np.asarray(ep_normals, dtype=float)
    n = joint_normals.shape[-2] if joint_normals.ndim >= 2 else 0
    e = ep_normals.shape[-2] if ep_normals.ndim >= 2 else 0
    _n_joints(n)
    if e < 1:
        raise ValueError(f"the excavation pyramid needs at least one plane; normals of shape {ep_normals.shape}")
    (joint_normals, codes, ep_normals), size = _batch.to_batch((joint_normals, (n, 3)), (codes, 0),
                                                               (ep_normals, (e, 3)))
    flags = _batch.Codes(size)
    u = _rows(joint_normals, flags)
    numbers = _check_codes(codes, n, flags)
    f = _rows(ep_normals, flags)
    jp = np.where(_digits_of(numbers, n)[..., None] == 0, -1.0, 1.0) * np.where(
        (u[..., 2] < -NUMERIC_ZERO)[..., None], -u, u)
    ok = flags.valid
    jp = np.where(ok[:, None, None], jp, np.eye(3)[:1])
    jp_empty, _ = _cone(jp, sin_tol)
    bp_empty, bp_direction = _cone(np.concatenate([jp, np.where(ok[:, None, None], f, 0.0)], axis=1), sin_tol)
    finite = bp_empty
    removable = finite & ~jp_empty
    reason = np.where(~finite, int(Code.INFINITE_BLOCK), np.where(jp_empty, int(Code.EMPTY_JOINT_PYRAMID), 0))
    direction = np.where(finite[:, None], np.nan, bp_direction)
    return RemovabilityResult(flags.false(finite), flags.false(removable), np.where(ok, reason, 0),
                              flags.nan(direction), ok, flags.code)
