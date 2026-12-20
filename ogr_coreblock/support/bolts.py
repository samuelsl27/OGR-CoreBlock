# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Bolts, in batches of N blocks with M bolts (spec 008, RF-1–RF-15, RF-19–RF-21).

A datum of the bolts has the shape of M (``(M,)``, ``(M, 3)``, ``(M, 6)``, ``(M, K, 2)``) and is
spread to the N blocks, or one more dimension, N first, to give it per block and bolt. The direction
of a bolt b̂ goes from its head to its end, into the rock: it is the direction of its tensile force on
the block. Forces in kN, bond strength in kN/m, lengths in m.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.geometry import BlockLayout, FaceKind, segment_crossing
from ogr_coreblock.orientation.codes import Code

from .properties import (
    ANCHOR,
    BOND,
    BONDED_LENGTH,
    PLATE,
    TENSILE,
    SHEAR,
    BoltFailure,
    BoltType,
    DeformationMode,
    EfficiencyMethod,
    bad_parameters,
    bad_table,
    known_kind,
    known_method,
)
from .results import BoltCrossingResult, BoltForceResult, CapacityResult

_GROUTED_LIKE = (BoltType.GROUTED, BoltType.CABLE, BoltType.SPLIT_SET, BoltType.SWELLEX)


def _bolts_count(params) -> int:
    """The number of bolts M of ``params`` (M, 6) or (N, M, 6)."""

    shape = np.shape(params)
    if len(shape) not in (2, 3) or shape[-1] != 6:
        raise ValueError(f"params must be (M, 6) or (N, M, 6), got shape {shape}")
    return shape[-2]


def _table(table, m: int):
    """The tables of the user-defined bolts (M, K, 2) or (N, M, K, 2); none: two rows of padding."""

    if table is None:
        return np.full((m, 2, 2), np.nan), 2
    shape = np.shape(table)
    if len(shape) not in (3, 4) or shape[-1] != 2:
        raise ValueError(f"table must be (M, K, 2) or (N, M, K, 2), got shape {shape}")
    return table, shape[-2]


def _check_lengths(codes: _batch.Codes, inside, anchored, length) -> None:
    """``BOLT_LENGTH_INVALID`` for a length that is not positive or lengths inside and anchored that
    are negative, not finite or longer together than the bolt (RF-21)."""

    with np.errstate(invalid="ignore"):
        good = (np.isfinite(length) & (length > 0.0) & np.isfinite(inside) & (inside >= 0.0)
                & np.isfinite(anchored) & (anchored >= 0.0) & (inside + anchored <= length * (1.0 + 1e-9)))
    codes.flag(~good.all(axis=1), Code.BOLT_LENGTH_INVALID)


def _check_property(codes: _batch.Codes, kind, params, shear) -> None:
    codes.flag(~known_kind(kind).all(axis=1), Code.BOLT_TYPE_UNKNOWN)
    codes.flag(bad_parameters(kind, params, shear).any(axis=1), Code.BOLT_PARAMETER_INVALID)


def _interpolate(table, x):
    """The capacity of user-defined tables (R, K, 2) at the distances x (R,): linear between their
    points (padding rows of NaN at the end), 0 outside the first and the last distance (RF-7)."""

    d, c = table[..., 0], table[..., 1]
    real = ~np.isnan(d)
    d = np.where(real, d, np.inf)
    count = real.sum(axis=1)
    rows = np.arange(len(x))
    k = np.clip((d <= x[:, None]).sum(axis=1) - 1, 0, None)
    last = np.maximum(count - 1, 0)
    k = np.minimum(k, np.maximum(last - 1, 0))
    d0, d1 = d[rows, k], d[rows, np.minimum(k + 1, last)]
    c0, c1 = c[rows, k], c[rows, np.minimum(k + 1, last)]
    with np.errstate(invalid="ignore", divide="ignore"):
        w = np.where(d1 > d0, (x - d0) / (d1 - d0), 0.0)
        value = c0 + w * (c1 - c0)
    first = d[:, 0]
    final = d[rows, last]
    return np.where((count >= 2) & (x >= first) & (x <= final), value, 0.0)


def capacity_of(kind, params, inside, anchored, length, table):
    """The tensile capacity and its failure mode for valid bolts given flat (R,) (RF-3–RF-7).

    With x = L − La the distance from the head to the joint: a simple bolt gives its force; a
    mechanically anchored one min(T, P, A); a grouted dowel and those bonded along their whole length
    min(F1 = B·La′, F2 = T, F3 = P + B·Lw′), La′ and Lw′ the parts of La and of Lw = [x − Lw, x]
    inside the bonded length [L − Lb, L] (help of the reference programs, eqs. 1–4); a user-defined
    one its table at x. A tie goes to tensile, then pullout, then stripping. Without anchored length,
    0 and ``NONE`` (RF-2)."""

    t, p, a, b = params[:, TENSILE], params[:, PLATE], params[:, ANCHOR], params[:, BOND]
    capacity = np.zeros(len(kind))
    failure = np.full(len(kind), int(BoltFailure.NONE))

    simple = kind == BoltType.SIMPLE
    capacity[simple], failure[simple] = t[simple], BoltFailure.SIMPLE_FORCE

    order = np.array([BoltFailure.TENSILE, BoltFailure.PULLOUT, BoltFailure.STRIPPING])
    mechanical = kind == BoltType.MECHANICAL
    stack = np.stack([t, a, p], axis=1)[mechanical]
    pick = np.argmin(stack, axis=1)
    capacity[mechanical] = stack[np.arange(len(pick)), pick]
    failure[mechanical] = order[pick]

    grouted = np.isin(kind, [int(k) for k in _GROUTED_LIKE])
    if grouted.any():
        lb = np.where(kind == BoltType.GROUTED, params[:, BONDED_LENGTH], np.inf)[grouted]
        L, la, lw = length[grouted], anchored[grouted], inside[grouted]
        bonded = np.minimum(lb, L)
        start = L - bonded  # the bond runs from start to the end of the bolt
        x = L - la
        la_b = np.minimum(la, bonded)
        lw_b = np.clip(x - np.maximum(x - lw, start), 0.0, None)
        stack = np.stack([t[grouted], b[grouted] * la_b, p[grouted] + b[grouted] * lw_b], axis=1)
        pick = np.argmin(stack, axis=1)
        capacity[grouted] = stack[np.arange(len(pick)), pick]
        failure[grouted] = order[pick]

    user = kind == BoltType.USER_DEFINED
    if user.any():
        capacity[user] = _interpolate(table[user], (length - anchored)[user])
        failure[user] = BoltFailure.USER_DEFINED

    none = ~(anchored > 0.0)
    capacity[none], failure[none] = 0.0, BoltFailure.NONE
    return capacity, failure


def bolt_capacity(kind, params, inside, anchored, lengths, table=None) -> CapacityResult:
    """The tensile capacity of M bolts from their force diagrams, and the failure mode that limits
    it (spec 008, RF-3–RF-7, RF-19, RF-21): what a bolt in pure tension can apply to a block where a
    joint cuts it.

    The diagrams of the help of both reference programs: «Simple bolt force», its force F;
    mechanically anchored, min(T, P, A) (anchor → pullout, bar → tensile, plate → stripping);
    grouted dowel, min(B · La′, T, P + B · Lw′) (their eqs. 1–4), with the bonded length Lb measured
    from the end of the bolt; cable, split set and swellex, the same bonded along their whole length;
    user-defined, its table distance–capacity interpolated at the distance x = L − La from the head
    (0 outside it). Every capacity is linear in its parameters (RF-19). Without anchored length, 0.

    ``kind`` (N, M) :class:`BoltType`; ``params`` (N, M, 6) in the order of :data:`BOLT_PARAMETERS`;
    ``inside`` Lw, ``anchored`` La and ``lengths`` L (N, M) in m; ``table`` (N, M, K, 2), distance
    (m) and capacity (kN) with rows of NaN at the end, only for user-defined bolts. A datum per bolt
    (M, …) is spread to the N cases.

    Units: ``inside``, ``anchored``, ``lengths`` and the distances of ``table`` in m; capacities (T, P, A, S,
    F and those of ``table``) in kN; the bond strength B in kN/m; the bonded length Lb in m; kinds and failure
    modes without unit."""

    m = _bolts_count(params)
    table, k = _table(table, m)
    (kind, params, inside, anchored, lengths, table), n = _batch.to_batch(
        (kind, (m,)), (params, (m, 6)), (inside, (m,)), (anchored, (m,)), (lengths, (m,)), (table, (m, k, 2)))
    codes = _batch.Codes(n)
    _check_property(codes, kind, params, np.zeros((n, m), dtype=bool))
    _check_lengths(codes, inside, anchored, lengths)
    codes.flag(bad_table(kind, table).any(axis=1), Code.BOLT_TABLE_INVALID)
    ok = codes.valid
    capacity = np.full((n, m), np.nan)
    failure = np.zeros((n, m), dtype=np.int64)
    if ok.any():
        flat = capacity_of(kind[ok].ravel(), params[ok].reshape(-1, 6), inside[ok].ravel(), anchored[ok].ravel(),
                           lengths[ok].ravel(), table[ok].reshape(-1, k, 2))
        capacity[ok] = flat[0].reshape(-1, m)
        failure[ok] = flat[1].reshape(-1, m)
    return CapacityResult(capacity, failure, codes.valid, codes.code)


def force_diagram(kind, params, lengths, distances, table=None) -> CapacityResult:
    """The force diagram of a bolt property (spec 008, RF-8): its tensile capacity and the failure
    mode that limits it at K distances from the head of a bolt of length L with its head on the free
    face, so that a joint at the distance x leaves Lw = x inside the block and La = L − x anchored
    (the diagrams of the help of both reference programs, with the plate at the origin).

    ``kind`` (N,), ``params`` (N, 6), ``lengths`` (N,) in m, ``distances`` (N, K) in m within
    [0, L], ``table`` (N, Kt, 2) for a user-defined bolt. The result is (N, K). A distance outside
    the bolt gives ``BOLT_LENGTH_INVALID``.

    Units: ``lengths``, ``distances`` and the distances of ``table`` in m; capacities in kN; the parameters as
    :func:`bolt_capacity`."""

    shape = np.shape(distances)
    if len(shape) not in (1, 2):
        raise ValueError(f"distances must be (K,) or (N, K), got shape {shape}")
    k = shape[-1]
    if table is None:
        table = np.full((2, 2), np.nan)
    t_shape = np.shape(table)
    if len(t_shape) not in (2, 3) or t_shape[-1] != 2:
        raise ValueError(f"table must be (Kt, 2) or (N, Kt, 2), got shape {t_shape}")
    kt = t_shape[-2]
    (kind, params, lengths, distances, table), n = _batch.to_batch(
        (kind, 0), (params, (6,)), (lengths, 0), (distances, (k,)), (table, (kt, 2)))
    lengths_k = np.broadcast_to(lengths[:, None], (n, k))
    with np.errstate(invalid="ignore"):
        inside = np.where((distances >= 0.0) & (distances <= lengths_k), distances, np.nan)
    result = bolt_capacity(np.broadcast_to(kind[:, None], (n, k)), np.broadcast_to(params[:, None], (n, k, 6)),
                           inside, lengths_k - inside, lengths_k,
                           np.broadcast_to(table[:, None], (n, k, kt, 2)))
    return result


# ------------------------------------------------------------ bolt_crossing (RF-1, RF-2)

#: how far behind its head a bolt is started, as a fraction of its length: a head on the free face,
#: or rounded a little into the block, enters by that face (plan 008)
_HEAD_BACK = 1e-6


def _count(array, axis_from_end: int, name: str, shapes: str) -> int:
    shape = np.shape(array)
    if len(shape) < axis_from_end or (axis_from_end > 1 and shape[-1] != 3):
        raise ValueError(f"{name} must be {shapes}, got shape {shape}")
    return shape[-axis_from_end]


def _check_vectors(codes: _batch.Codes, vectors) -> None:
    """``VECTOR_NOT_FINITE`` and ``VECTOR_ZERO`` for vectors (N, k, 3) of a case."""

    codes.not_finite(vectors, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag((np.linalg.norm(vectors, axis=-1) == 0.0).any(axis=1), Code.VECTOR_ZERO)


def _reason(hits, face_in, face_out, kinds):
    """Why each bolt does not act (RF-2), 0 when it does: it misses the block; it starts inside or
    enters by a face that is not free; it ends inside; it leaves by a face that is not a joint."""

    def kind_of(face):
        return np.take_along_axis(kinds, np.maximum(face, 0)[:, None], axis=1)[:, 0]

    reason = np.zeros(len(hits), dtype=np.int64)
    reason[~hits] = Code.BOLT_MISSES_BLOCK
    entry_bad = hits & ((face_in < 0) | (kind_of(face_in) != FaceKind.FREE))
    reason[entry_bad] = Code.BOLT_NOT_FROM_FREE_FACE
    rest = hits & ~entry_bad
    reason[rest & (face_out < 0)] = Code.BOLT_ENDS_INSIDE
    reason[rest & (face_out >= 0) & (kind_of(face_out) != FaceKind.JOINT)] = Code.BOLT_NOT_THROUGH_JOINT
    return reason


def bolt_crossing(normals, ds, kinds, heads, directions, lengths, *, layout: BlockLayout | None = None
                  ) -> BoltCrossingResult:
    """How M bolts cross their block (spec 008, RF-1, RF-2): the length Lw inside it, from the free
    face it enters by to the joint it leaves by, and the length La anchored beyond that joint, as
    the help of the reference program for slopes defines them («Bolt Implementation»: a bolt acts if
    it starts at the free face and ends beyond a joint face).

    Each bolt is the segment from its head, started 10⁻⁶ · L behind it, to its end, clipped by the
    block with :func:`~ogr_coreblock.geometry.segment_crossing` (spec 004, RF-21; Cyrus and Beck
    1978). It acts when it enters by a face of kind ``FREE`` and leaves by one of kind ``JOINT``;
    otherwise its ``reason`` says why and La = 0.

    ``normals`` (N, m, 3) outward and ``ds`` (N, m) in m: the block, as spec 004 takes it; ``kinds``
    (N, m) or (m,): the :class:`~ogr_coreblock.geometry.FaceKind` of each half-space; ``layout`` (by
    name): its convex parts, for a block that is not convex (its kinds must be ``kinds``);
    ``heads`` (N, M, 3) in m, ``directions`` (N, M, 3) from the head into the rock (any length) and
    ``lengths`` (N, M) in m, or (M, …) for the same bolts in every block.

    Units: ``ds``, ``heads``, ``lengths``, ``inside``, ``anchored``, ``entry`` and ``exit`` in m; the normals
    and ``directions`` without unit; faces and reasons without unit."""

    m = _count(normals, 2, "normals", "(m, 3) or (N, m, 3)")
    k = _count(heads, 2, "heads", "(M, 3) or (N, M, 3)")
    (normals, ds, kinds, heads, directions, lengths), n = _batch.to_batch(
        (normals, (m, 3)), (ds, (m,)), (kinds, (m,)), (heads, (k, 3)), (directions, (k, 3)), (lengths, (k,)))
    if layout is None:
        layout = BlockLayout.default(m)
    else:
        layout.check(m)
        if n and not (kinds == np.asarray(layout.kinds, dtype=float)).all():
            raise ValueError("the kinds of the layout must be the kinds given")
    codes = _batch.Codes(n)
    _check_vectors(codes, normals)
    codes.not_finite(ds, Code.DISTANCE_NOT_FINITE)
    codes.flag(~np.isin(kinds, [int(f) for f in FaceKind]).all(axis=1), Code.FACE_KIND_UNKNOWN)
    codes.not_finite(heads, Code.POINT_NOT_FINITE)
    _check_vectors(codes, directions)
    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(lengths) & (lengths > 0.0)).all(axis=1), Code.BOLT_LENGTH_INVALID)
    ok = codes.valid

    inside = np.full((n, k), np.nan)
    anchored = np.full((n, k), np.nan)
    face = np.full((n, k), -1)
    normal = np.full((n, k, 3), np.nan)
    entry = np.full((n, k, 3), np.nan)
    exit_ = np.full((n, k, 3), np.nan)
    reason = np.zeros((n, k), dtype=np.int64)
    if ok.any():
        rows = np.flatnonzero(ok)
        r = len(rows)
        u = directions[rows] / np.linalg.norm(directions[rows], axis=-1, keepdims=True)
        length = lengths[rows]
        start = heads[rows] - (_HEAD_BACK * length)[..., None] * u
        end = heads[rows] + length[..., None] * u
        block_n = np.repeat(normals[rows], k, axis=0)
        block_d = np.repeat(ds[rows], k, axis=0)
        cross = segment_crossing(block_n, block_d, start.reshape(-1, 3), end.reshape(-1, 3), layout)
        why = _reason(cross.hits, cross.face_in, cross.face_out, np.repeat(kinds[rows], k, axis=0).astype(int))
        acts = why == 0
        lw = np.where(cross.hits, np.linalg.norm(cross.point_out - cross.point_in, axis=1), 0.0)
        la = np.where(acts, np.linalg.norm(end.reshape(-1, 3) - cross.point_out, axis=1), 0.0)
        out = cross.face_out
        unit = normals[rows] / np.linalg.norm(normals[rows], axis=-1, keepdims=True)
        exit_normal = np.where((out >= 0)[:, None], unit[np.repeat(np.arange(r), k), np.maximum(out, 0)], np.nan)
        inside[rows] = lw.reshape(r, k)
        anchored[rows] = la.reshape(r, k)
        face[rows] = out.reshape(r, k)
        normal[rows] = exit_normal.reshape(r, k, 3)
        entry[rows] = cross.point_in.reshape(r, k, 3)
        exit_[rows] = np.where((out >= 0)[:, None], cross.point_out, np.nan).reshape(r, k, 3)
        reason[rows] = why.reshape(r, k)
    return BoltCrossingResult(inside, anchored, face, normal, entry, exit_, reason, codes.valid, codes.code)


# ------------------------------------------------------------ bolt_forces (RF-10–RF-15)

#: |ŝ · n̂| below this: the block slides on the joint (spec 006 puts ŝ in its plane); and the
#: tolerance of the cosines that tell E from D and F, and B from A and C (plan 008)
_TOL = 1e-9

_TENSION, _SHEAR, _NOTHING = 0, 1, 2


def _per_bolt(value, m: int):
    """An option of the bolts: one value for all of them is spread to the M bolts."""

    value = np.asarray(value)
    return np.broadcast_to(value, (m,)) if value.ndim == 0 else value


def _deformation(b, n, s, moving):
    """The mode of Windsor (1996) of each bolt (RF-10) and c = −b̂ · ŝ, the rate at which the bolt
    gets longer; b̂, n̂ and ŝ unit (R, 3), ŝ NaN where the block does not move."""

    c = -np.einsum("rk,rk->r", b, s)
    sn = np.einsum("rk,rk->r", s, n)
    bn = np.einsum("rk,rk->r", b, n)
    sliding = np.abs(sn) <= _TOL
    mode = np.select(
        [~moving, sliding & (c > _TOL), sliding & (c < -_TOL), sliding, c >= 1.0 - _TOL, np.abs(bn) < np.abs(sn)],
        [DeformationMode.NONE, DeformationMode.D, DeformationMode.F, DeformationMode.E, DeformationMode.B,
         DeformationMode.A], DeformationMode.C)
    return mode.astype(np.int64), c


def _efficiency(method, mode, b, s, c, moving, z):
    """The orientation efficiency (RF-12), in [0, 1]: «Cosine» c = −b̂ · ŝ; «Linear» f / (f + g) with
    f = c and g = |(b̂ × ẑ) · ŝ| as the help of the reference programs writes it, ẑ the unit axis
    ``z`` (R, 3) of the excavation; the binary one of the first program for tunnels, 1; 0 in E and F
    and for a bolt that gets shorter (RF-23), all three; 1 when not used or the block does not
    move."""

    g = np.abs(np.einsum("rk,rk->r", np.cross(b, z), s))
    with np.errstate(invalid="ignore", divide="ignore"):
        linear = np.where(c + g > 0.0, c / (c + g), 0.0)
    e = np.select([method == EfficiencyMethod.COSINE, method == EfficiencyMethod.LINEAR], [c, linear], 1.0)
    # spec 008, change of 2026-12-17 (RF-23): the block pushes a bolt that gets shorter into the rock,
    # whatever joint it leaves by; the binary method gave it 1 on a joint that opens
    e = np.where(np.isin(mode, [DeformationMode.E, DeformationMode.F]) | (c < -_TOL), 0.0, e)
    e = np.where((method == EfficiencyMethod.NONE) | ~moving, 1.0, e)
    return np.clip(e, 0.0, 1.0)


def _applied(kind, mode, use_eff, shear, moving):
    """What each bolt applies (RF-11): tension (times the efficiency where it is used), shear or
    nothing; table 1 of the help of the reference programs, but in F without shear nothing also
    without the efficiency. A simple bolt and a block that does not move: tension, whole."""

    along_sliding = np.isin(mode, [DeformationMode.D, DeformationMode.E, DeformationMode.F])
    # spec 008, change of 2026-12-20: in F the bolt gets shorter and the tension would push the block
    # down the joint; the reference program measured applies nothing, against table 1 of its help
    idle = (mode == DeformationMode.F) | ((mode == DeformationMode.E) & use_eff)
    what = np.where(along_sliding & shear, _SHEAR, np.where(idle, _NOTHING, _TENSION))
    return np.where((kind == BoltType.SIMPLE) | ~moving, _TENSION, what)


def bolt_forces(kind, params, inside, anchored, lengths, directions, normals, movement, table=None, *,
                efficiency=EfficiencyMethod.COSINE, shear=False, active=False, axis=None) -> BoltForceResult:
    """The forces of M bolts on their block (spec 008, RF-10–RF-15): how each deforms where it
    crosses its joint, its efficiency, the force it applies and the sums of the active and of the
    passive bolts, for spec 006.

    The deformation modes of Windsor (1996) as the help of the reference programs draws them: on the
    joint the block slides on (ŝ in its plane, |ŝ · n̂| ≤ 10⁻⁹), D, E or F as c = −b̂ · ŝ is positive,
    zero or negative (the bolt gets longer, keeps its length, gets shorter); on a joint the block
    leaves, B along the movement (c = 1), A if the bolt lies closer to the joint than the movement
    (|b̂ · n̂| < |ŝ · n̂|) and C if not (spec 008, «Decisiones»: a reading of the figure). The applied
    force, table 1 of the help: in A–C the tensile capacity of the diagram (:func:`bolt_capacity`),
    times the efficiency if it is used; in D the shear capacity if it is used, else as A–C; in E and
    F the shear capacity if it is used; else, in E, the tension if the efficiency is not used and
    nothing if it is, and in F nothing, with or without the efficiency, and the bolt fails by
    compression (spec 008, change of 2026-12-20: the reference program measured, against table 1 of
    its help); a bolt that gets shorter (c < 0) whose efficiency is used gets nothing in any mode, and
    fails by compression (spec 008, change of 2026-12-17, RF-23). The tension goes along b̂, the
    shear against ŝ, never both. A simple bolt gives its
    force along b̂ in any mode; a block that does not move (ŝ NaN) gets the whole tension. Without
    anchored length a bolt applies nothing (RF-2).

    ``kind``, ``params``, ``inside``, ``anchored``, ``lengths`` and ``table``: as
    :func:`bolt_capacity` (Lw and La from :func:`bolt_crossing`); ``directions`` (N, M, 3), b̂ from
    the head into the rock; ``normals`` (N, M, 3), the outward normal of the joint each bolt leaves
    the block by (looked at only where La > 0); ``movement`` (N, 3), the direction of movement ŝ of
    each block (:func:`~ogr_coreblock.mechanics.sliding_direction`, with the active forces without
    the active bolts; NaN when stable); by name, per bolt (N, M) or (M,): ``efficiency``
    (:class:`EfficiencyMethod`), ``shear`` (use the shear capacity) and ``active`` (its force goes
    to the active sum, Method A; else to the passive one, Method B); and ``axis``, (3,) or (N, 3), the
    axis ẑ of the «Linear» efficiency in global axes, that of the excavation (of a tunnel, its axis;
    not unit necessarily), None for the vertical (0, 0, 1).

    Units: capacities, ``magnitude``, ``force`` and the sums ``active`` and ``passive`` in kN; lengths in m;
    the parameters as :func:`bolt_capacity`; ``directions``, ``normals``, ``movement`` and the efficiency
    without unit."""

    m = _bolts_count(params)
    table, k = _table(table, m)
    efficiency, shear, active = (_per_bolt(v, m) for v in (efficiency, shear, active))
    axis = (0.0, 0.0, 1.0) if axis is None else axis
    (kind, params, inside, anchored, lengths, directions, normals, movement, table, efficiency, shear, active,
     axis), n = (
        _batch.to_batch((kind, (m,)), (params, (m, 6)), (inside, (m,)), (anchored, (m,)), (lengths, (m,)),
                        (directions, (m, 3)), (normals, (m, 3)), (movement, 1), (table, (m, k, 2)),
                        (efficiency, (m,)), (shear, (m,)), (active, (m,)), (axis, 1)))
    shear, active = shear.astype(bool), active.astype(bool)
    codes = _batch.Codes(n)
    _check_property(codes, kind, params, shear)
    _check_lengths(codes, inside, anchored, lengths)
    _check_vectors(codes, directions)
    acts = anchored > 0.0
    _check_vectors(codes, np.where(acts[..., None], normals, 1.0))
    with np.errstate(invalid="ignore"):
        still = np.isnan(movement).all(axis=1)
        codes.flag(~still & ~np.isfinite(movement).all(axis=1), Code.VECTOR_NOT_FINITE)
        codes.flag(~still & (np.linalg.norm(movement, axis=1) == 0.0), Code.VECTOR_ZERO)
    codes.not_finite(axis, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag(np.linalg.norm(axis, axis=1) == 0.0, Code.VECTOR_ZERO)
    codes.flag(bad_table(kind, table).any(axis=1), Code.BOLT_TABLE_INVALID)
    codes.flag(~known_method(efficiency).all(axis=1), Code.EFFICIENCY_METHOD_UNKNOWN)
    ok = codes.valid

    out = dict(capacity=np.full((n, m), np.nan), efficiency=np.full((n, m), np.nan),
               deformation=np.zeros((n, m), dtype=np.int64), failure=np.zeros((n, m), dtype=np.int64),
               magnitude=np.full((n, m), np.nan), force=np.full((n, m, 3), np.nan),
               active=np.full((n, 3), np.nan), passive=np.full((n, 3), np.nan))
    if ok.any():
        rows = np.flatnonzero(ok)
        r = len(rows)

        def flat(a):
            return a[rows].reshape(r * m, *a.shape[2:])

        kd, act, sh, method = flat(kind), flat(acts), flat(shear), flat(efficiency)
        capacity, failure = capacity_of(kd, flat(params), flat(inside), flat(anchored), flat(lengths), flat(table))
        b = flat(directions)
        b = b / np.linalg.norm(b, axis=1, keepdims=True)
        nrm = np.where(act[:, None], flat(normals), [0.0, 0.0, 1.0])
        nrm = nrm / np.linalg.norm(nrm, axis=1, keepdims=True)
        s = np.repeat(movement[rows], m, axis=0)
        moving = ~np.isnan(s).all(axis=1)
        s = np.where(moving[:, None], s / np.where(moving, np.linalg.norm(s, axis=1), 1.0)[:, None], 0.0)
        mode, c = _deformation(b, nrm, s, moving)
        z = np.repeat(axis[rows] / np.linalg.norm(axis[rows], axis=1, keepdims=True), m, axis=0)
        e = _efficiency(method, mode, b, s, c, moving, z)
        simple = kd == BoltType.SIMPLE
        e = np.where(simple, 1.0, e)
        use_eff = (method != EfficiencyMethod.NONE) & ~simple
        what = _applied(kd, mode, use_eff, sh, moving)
        tension = capacity * np.where(use_eff & moving, e, 1.0)
        size = np.select([what == _TENSION, what == _SHEAR], [tension, flat(params)[:, SHEAR]], 0.0)
        force = np.where((what == _SHEAR)[:, None], -s, b) * size[:, None]
        failure = np.where(~simple & (what == _SHEAR), BoltFailure.SHEAR, failure)
        shorter = (c < -_TOL) & moving & ~np.isin(mode, [DeformationMode.D, DeformationMode.E, DeformationMode.F])
        compression = ~simple & (((mode == DeformationMode.F) & ~sh) | (use_eff & shorter))
        failure = np.where(compression, BoltFailure.COMPRESSION, failure)
        mode = np.where(act, mode, DeformationMode.NONE)
        e = np.where(act, e, np.nan)
        size = np.where(act, size, 0.0)
        force = np.where(act[:, None], force, 0.0)
        failure = np.where(act, failure, BoltFailure.NONE)
        force = force.reshape(r, m, 3)
        is_active = active[rows]
        out["capacity"][rows] = capacity.reshape(r, m)
        out["efficiency"][rows] = e.reshape(r, m)
        out["deformation"][rows] = mode.reshape(r, m)
        out["failure"][rows] = failure.reshape(r, m)
        out["magnitude"][rows] = size.reshape(r, m)
        out["force"][rows] = force
        out["active"][rows] = np.where(is_active[..., None], force, 0.0).sum(axis=1)
        out["passive"][rows] = np.where(is_active[..., None], 0.0, force).sum(axis=1)
    return BoltForceResult(**out, valid=codes.valid, code=codes.code)
