# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Shotcrete and support pressure on the faces of a block, in batches of N blocks with m faces
(spec 008, RF-16–RF-18, RF-22).

The faces are the half-spaces of a block of spec 004 with its arrays (``face_normal``, outward;
``face_area``; ``edge_length``); a datum per face has the shape (m,) or (N, m) and one value is
spread to every face. Forces in kN, lengths in m, areas in m², pressures and strengths in kPa, unit
weights in kN/m³.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.geometry import FaceKind
from ogr_coreblock.orientation.codes import Code

from .properties import SHOTCRETE_STRENGTH, SHOTCRETE_THICKNESS, SHOTCRETE_UNIT_WEIGHT
from .results import PressureForceResult, ShotcreteResult


def _faces_count(normals) -> int:
    shape = np.shape(normals)
    if len(shape) not in (2, 3) or shape[-1] != 3 or shape[-2] < 1:
        raise ValueError(f"normals must be (m, 3) or (N, m, 3) with m >= 1, got shape {shape}")
    return shape[-2]


def _per_face(value, m: int):
    value = np.asarray(value, dtype=float)
    return np.broadcast_to(value, (m,)) if value.ndim == 0 else value


def _check_used_normals(codes: _batch.Codes, normals, used) -> None:
    """``VECTOR_NOT_FINITE`` and ``VECTOR_ZERO`` for the normals of the faces that are used."""

    with np.errstate(invalid="ignore"):
        codes.flag((used & ~np.isfinite(normals).all(axis=-1)).any(axis=1), Code.VECTOR_NOT_FINITE)
        codes.flag((used & (np.linalg.norm(normals, axis=-1) == 0.0)).any(axis=1), Code.VECTOR_ZERO)


def _check_areas(codes: _batch.Codes, areas) -> None:
    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(areas) & (areas >= 0.0)).all(axis=1), Code.AREA_INVALID)


def _unit(vectors):
    with np.errstate(invalid="ignore", divide="ignore"):
        return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def shotcrete_force(normals, areas, edge_lengths, kinds, shotcrete, thickness=SHOTCRETE_THICKNESS,
                    strength=SHOTCRETE_STRENGTH, unit_weight=SHOTCRETE_UNIT_WEIGHT) -> ShotcreteResult:
    """The shotcrete on the faces of a block (spec 008, RF-16, RF-17): its shear capacity, a passive
    force, and its weight, an active one.

    As the help of the reference programs implements it (direct shear, «punching»): the block shears
    through the shotcrete along the edges of each face with shotcrete that it shares with joints
    (the traces of the joints on the face: the edges with other free faces, as the crest or the edge
    between two segments of a tunnel, are not sheared), so the capacity of a face k is
    τk · tk · perimeterₖ, normal to it and towards the rock (−n̂ₖ), and the capacities of several
    faces add as vectors. The weight is Σ γk · tk · Ak, vertical and downwards.

    ``normals`` (N, m, 3) outward, ``areas`` (N, m) and ``edge_lengths`` (N, m, m): the arrays of
    spec 004 (``face_normal``, ``face_area``, ``edge_length``); ``kinds`` (N, m) or (m,): the
    :class:`~ogr_coreblock.geometry.FaceKind` of each half-space; ``shotcrete`` (N, m): the faces with
    shotcrete; per face, or one value: ``thickness`` t (m), ``strength`` τ, the shear strength (kPa),
    ``unit_weight`` γ (kN/m³). A face without shotcrete is not looked at.

    Units: ``areas`` and the area in m²; ``edge_lengths``, the perimeter and ``thickness`` in m; ``strength``
    in kPa; ``unit_weight`` in kN/m³; the capacity, the force and the weight in kN; the normals without unit."""

    m = _faces_count(normals)
    thickness, strength, unit_weight = (_per_face(v, m) for v in (thickness, strength, unit_weight))
    (normals, areas, edge_lengths, kinds, shotcrete, thickness, strength, unit_weight), n = _batch.to_batch(
        (normals, (m, 3)), (areas, (m,)), (edge_lengths, (m, m)), (kinds, (m,)), (shotcrete, (m,)),
        (thickness, (m,)), (strength, (m,)), (unit_weight, (m,)))
    on = shotcrete.astype(bool)
    codes = _batch.Codes(n)
    with np.errstate(invalid="ignore"):
        used = on & (areas > 0.0)
        _check_used_normals(codes, normals, used)
        _check_areas(codes, areas)
        codes.flag(~(np.isfinite(edge_lengths) & (edge_lengths >= 0.0)).all(axis=(1, 2)), Code.EDGE_LENGTH_INVALID)
        codes.flag(~np.isin(kinds, [int(f) for f in FaceKind]).all(axis=1), Code.FACE_KIND_UNKNOWN)
        props = np.stack([thickness, strength, unit_weight], axis=-1)
        good = (np.isfinite(props) & (props >= 0.0)).all(axis=-1)
        codes.flag((on & ~good).any(axis=1), Code.SHOTCRETE_INVALID)
    ok = codes.valid

    perimeter = np.full((n, m), np.nan)
    capacity = np.full((n, m), np.nan)
    force = np.full((n, 3), np.nan)
    weight = np.full((n, 3), np.nan)
    area = np.full(n, np.nan)
    if ok.any():
        rows = np.flatnonzero(ok)
        joint = kinds[rows] == FaceKind.JOINT
        mask = on[rows]
        p = np.where(mask, np.einsum("rkj,rj->rk", edge_lengths[rows], joint.astype(float)), 0.0)
        c = np.where(mask, strength[rows] * thickness[rows] * p, 0.0)
        inward = -np.where(used[rows][..., None], _unit(normals[rows]), 0.0)
        perimeter[rows] = p
        capacity[rows] = c
        force[rows] = np.einsum("rk,rkd->rd", c, inward)
        w = np.where(mask, unit_weight[rows] * thickness[rows] * areas[rows], 0.0).sum(axis=1)
        weight[rows] = np.stack([np.zeros(len(rows)), np.zeros(len(rows)), -w], axis=1)
        area[rows] = np.where(mask, areas[rows], 0.0).sum(axis=1)
    return ShotcreteResult(perimeter, capacity, force, weight, area, codes.valid, codes.code)


def pressure_force(normals, areas, pressure, direction=None, *, active=False) -> PressureForceResult:
    """The force of a support pressure on the faces of a block (spec 008, RF-18): p · A on each face,
    along the direction given or, by default, normal to it and towards the rock (−n̂), as the help of
    the reference programs applies it (for slopes, with a trend and plunge of its own if given; for
    tunnels, always normal: their theory manual of wedges, §2.2.1, P = Σ p · A · n with n the normal
    out of the excavation), and the sums of the faces declared active and passive.

    ``normals`` (N, m, 3) outward and ``areas`` (N, m): the arrays of spec 004; ``pressure`` (N, m)
    in kPa, 0 on a face without it; ``direction`` (N, m, 3): the direction the pressure pushes the
    block along (any length), a row of NaN for the normal; ``active`` (N, m) or one value, by name:
    the face goes to the active sum (Method A), else to the passive one (Method B). A face without
    pressure is not looked at.

    Units: ``areas`` in m²; ``pressure`` in kPa; the forces in kN; the normals and ``direction`` without unit."""

    m = _faces_count(normals)
    if direction is None:
        direction = np.full((m, 3), np.nan)
    active = np.asarray(active)
    active = np.broadcast_to(active, (m,)) if active.ndim == 0 else active
    (normals, areas, pressure, direction, active), n = _batch.to_batch(
        (normals, (m, 3)), (areas, (m,)), (pressure, (m,)), (direction, (m, 3)), (active, (m,)))
    active = active.astype(bool)
    codes = _batch.Codes(n)
    given = ~np.isnan(direction).all(axis=-1)
    with np.errstate(invalid="ignore"):
        used = (pressure != 0.0) & (areas > 0.0)
        _check_used_normals(codes, normals, used & ~given)
        _check_areas(codes, areas)
        codes.flag(~(np.isfinite(pressure) & (pressure >= 0.0)).all(axis=1), Code.SUPPORT_PRESSURE_INVALID)
        _check_used_normals(codes, direction, given)
    ok = codes.valid

    force = np.full((n, m, 3), np.nan)
    sums = {name: np.full((n, 3), np.nan) for name in ("active", "passive")}
    if ok.any():
        rows = np.flatnonzero(ok)
        unit = np.where(given[rows][..., None], _unit(direction[rows]), -_unit(normals[rows]))
        unit = np.where(used[rows][..., None], unit, 0.0)
        f = (pressure[rows] * areas[rows])[..., None] * unit
        force[rows] = f
        sums["active"][rows] = np.where(active[rows][..., None], f, 0.0).sum(axis=1)
        sums["passive"][rows] = np.where(active[rows][..., None], 0.0, f).sum(axis=1)
    return PressureForceResult(force, sums["active"], sums["passive"], codes.valid, codes.code)
