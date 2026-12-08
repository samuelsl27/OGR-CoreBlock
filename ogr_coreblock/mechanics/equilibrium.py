# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The equilibrium of a rigid block, in batches (spec 006).

A block of N cases rests on m faces: ``normals`` (N, m, 3) are their OUTWARD normals, of any
non-zero length, as spec 004 gives them (``face_normal``, ``code_half_spaces``); the formulas of the
manuals use their opposites, the inward unit normals n̂ᵢ. ``weight`` (N,) is the weight W of the
block in kN, vertical and downwards; ``active`` (N, 3) the other active forces already summed
(water, external loads, weight of shotcrete, active support), in kN. A seismic coefficient k (N,)
adds k · W along ``seismic_direction`` (N, 3), or, where it is NaN or not given, along the direction
of movement without it (RF-3).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.orientation import line_from_vector
from ogr_coreblock.orientation.codes import Code
from ogr_coreblock.strength import shear_force
from ogr_coreblock.strength.models import check_joints

from . import _kinematics
from .modes import FailureMode, FsDefinition
from .results import EquilibriumResult, FilterResult, ModeResult

_DOWN = np.array([0.0, 0.0, -1.0])


def _faces_count(normals) -> int:
    """The number of faces m of ``normals`` (N, m, 3) or (m, 3); other shapes, or m = 0, are the
    caller's mistake."""

    shape = np.shape(normals)
    if len(shape) not in (2, 3) or shape[-1] != 3 or shape[-2] < 1:
        raise ValueError(f"normals must be (m, 3) or (N, m, 3) with m >= 1, got shape {shape}")
    return shape[-2]


def _direction_or_nan(direction):
    return np.full(3, np.nan) if direction is None else direction


def _vector(force):
    """A force of the arguments: the default 0 is the null vector; any other scalar is a mistake."""

    if np.ndim(force) == 0:
        if force != 0:
            raise ValueError(f"a force must be a vector (3,) or (N, 3), got {force!r}")
        return np.zeros(3)
    return force


def _check_normals(codes: _batch.Codes, normals: np.ndarray) -> None:
    codes.not_finite(normals, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag((np.linalg.norm(normals, axis=-1) == 0.0).any(axis=1), Code.VECTOR_ZERO)


def _check_forces(codes: _batch.Codes, weight, active, seismic, direction, passive=None) -> None:
    """The codes of the forces, in the order of the arguments: the weight, the active force, the
    passive one (if any), the seismic coefficient and its direction."""

    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(weight) & (weight >= 0.0)), Code.WEIGHT_INVALID)
        codes.not_finite(active, Code.FORCE_NOT_FINITE)
        if passive is not None:
            codes.not_finite(passive, Code.FORCE_NOT_FINITE)
        codes.flag(~(np.isfinite(seismic) & (seismic >= 0.0)), Code.SEISMIC_COEFFICIENT_INVALID)
        given = ~np.isnan(direction).all(axis=1)  # a row all NaN: along the direction of movement
        codes.flag(given & ~np.isfinite(direction).all(axis=1), Code.VECTOR_NOT_FINITE)
        codes.flag(given & (np.linalg.norm(direction, axis=1) == 0.0), Code.VECTOR_ZERO)


def _per_face(value, m: int, case: tuple[int, ...] = ()):
    """A datum of the faces: one value for all of them (a scalar, or a row of 4 parameters) is
    spread to the m faces; (m, …) or (N, m, …) pass as they are."""

    value = np.asarray(value, dtype=float)
    return np.broadcast_to(value, (m, *case)) if value.ndim == len(case) else value


def _inward(normals: np.ndarray) -> np.ndarray:
    return -normals / np.linalg.norm(normals, axis=-1, keepdims=True)


def _active_force(inward, weight, active, seismic, direction):
    """A = W · (0, 0, −1) + active + k · W · d̂ (RF-1, RF-3), for valid cases.

    Where d̂ is not given it is the direction of movement with A₀ = W · (0, 0, −1) + active; for a
    block that does not move, A₀ / |A₀|, which only scales A₀ and leaves it stable (nothing if A₀ is
    null). No iteration: a force along ŝ does not change the chosen candidate (spec 006,
    «Decisiones»)."""

    base = weight[:, None] * _DOWN + active
    magnitude = seismic * weight
    if not (magnitude > 0.0).any():
        return base
    along = np.isnan(direction).all(axis=1)
    unit = np.zeros_like(base)
    given = ~along & (magnitude > 0.0)
    unit[given] = direction[given] / np.linalg.norm(direction[given], axis=1, keepdims=True)
    sliding = along & (magnitude > 0.0)
    if sliding.any():
        _, _, s = _kinematics.choose(inward[sliding], base[sliding])
        size = np.linalg.norm(base[sliding], axis=1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            still = np.where(size > 0.0, base[sliding] / size, 0.0)
        unit[sliding] = np.where(np.isnan(s), still, s)
    return base + magnitude[:, None] * unit


def _movement(inward, force, ok):
    """Mode, faces and direction of the valid cases; NONE, −1 and NaN elsewhere."""

    n = len(ok)
    mode = np.full(n, int(FailureMode.NONE))
    faces = np.full((n, 2), -1)
    direction = np.full((n, 3), np.nan)
    if ok.any():
        mode[ok], faces[ok], direction[ok] = _kinematics.choose(inward[ok], force[ok])
    return mode, faces, direction


def _trend_plunge(direction):
    with np.errstate(invalid="ignore"):
        line = line_from_vector(direction)
    return line.trend, line.plunge


def sliding_direction(normals, weight, active=0.0, *, seismic=0.0, seismic_direction=None) -> ModeResult:
    """How a block moves: its failure mode, the faces it slides on and its direction of movement ŝ
    (spec 006, RF-4, RF-5, RF-6, RF-23), from the resultant active force alone (the passive one does
    not change it), without its factor of safety: what spec 008 needs before it forms the bolt
    forces.

    Goodman and Shi (1985, ch. 9), as the theory manuals of wedges of both reference programs write
    it: the candidates are ŝ₀ = A/|A| (falls if A leaves every face and A · ẑ ≤ 0, lifts if A · ẑ >
    0), ŝᵢ = (n̂ᵢ × A) × n̂ᵢ normalised (sliding on face i if A · n̂ᵢ ≤ 0 and ŝᵢ · n̂ₖ > 0 for every
    other k) and ŝᵢⱼ = ±(n̂ᵢ × n̂ⱼ)/|n̂ᵢ × n̂ⱼ| with the sign of (n̂ᵢ × n̂ⱼ) · A (sliding along the
    intersection if ŝᵢⱼ · n̂ₖ > 0 for every other k, ŝᵢ · n̂ⱼ ≤ 0 and ŝⱼ · n̂ᵢ ≤ 0); the first valid
    in that order, unconditionally stable if none. A candidate of zero length does not count.

    ``normals`` (N, m, 3) outward, ``weight`` (N,) kN, ``active`` (N, 3) kN, ``seismic`` (N,) and
    ``seismic_direction`` (N, 3): see the module. A = W · (0, 0, −1) + active + k · W · d̂.

    Units: ``weight``, ``active`` and the resultant ``force`` in kN; trend and plunge in degrees; ``seismic``
    (a fraction of the weight), the normals and the directions without unit."""

    m = _faces_count(normals)
    direction = _direction_or_nan(seismic_direction)
    (normals, weight, active, seismic, direction), n = _batch.to_batch(
        (normals, (m, 3)), (weight, 0), (_vector(active), 1), (seismic, 0), (direction, 1))
    codes = _batch.Codes(n)
    _check_normals(codes, normals)
    _check_forces(codes, weight, active, seismic, direction)
    ok = codes.valid
    inward = np.full(normals.shape, np.nan)
    force = np.full((n, 3), np.nan)
    if ok.any():
        inward[ok] = _inward(normals[ok])
        force[ok] = _active_force(inward[ok], weight[ok], active[ok], seismic[ok], direction[ok])
    mode, faces, s = _movement(inward, force, ok)
    trend, plunge = _trend_plunge(s)
    return ModeResult(mode, faces, s, trend, plunge, codes.nan(force), codes.valid, codes.code)


# ------------------------------------------------------------ block_equilibrium


class _Block:
    """The valid blocks of a call, with what does not depend on the passive force."""

    def __init__(self, inward, areas, model, params, waviness, max_angle, force, factor=None):
        n, m = inward.shape[:2]
        self.n, self.m = n, m
        self.inward, self.areas, self.force = inward, areas, force
        self.factor = factor  # spec 009 (RF-18): the divisor of the strength of each face, or None
        self.joint = (model.ravel(), params.reshape(-1, 4), waviness.ravel())
        self.max_angle = max_angle.ravel()
        self.mode, self.faces, self.direction = _kinematics.choose(inward, force)
        self.moves = self.mode != FailureMode.STABLE
        self.contact = np.zeros((n, m), dtype=bool)
        for column in (0, 1):
            rows = np.flatnonzero(self.faces[:, column] >= 0)
            self.contact[rows, self.faces[rows, column]] = True
        s = np.where(self.moves[:, None], self.direction, 0.0)
        self.sn = np.einsum("nk,nmk->nm", s, inward)  # ŝ · n̂ᵢ = sin θᵢ on the faces it leaves
        self.cos = np.sqrt(np.clip(1.0 - self.sn ** 2, 0.0, None))
        size = np.linalg.norm(force, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.s0 = np.where((size > 0.0)[:, None], force / size[:, None], 0.0)
        self.size = size
        self.s0n = np.einsum("nk,nmk->nm", self.s0, inward)
        self.driving = np.einsum("nk,nk->n", force, s)  # D = A · ŝ (RF-9)
        unsupported = self._shear(force)
        self.capacity = unsupported[1]  # σt · A or d · A of each face (spec 005, RF-12)
        self.tensile = self.capacity * np.clip(self.sn, 0.0, None)  # Tᵢ on ŝ (RF-8)
        self.tensile_0 = self.capacity * np.clip(self.s0n, 0.0, None)  # Tᵢ on ŝ₀ (RF-12)
        self.unsupported = unsupported

    def take(self, rows) -> _Block:
        """The same blocks restricted to ``rows``, without computing anything again."""

        part = object.__new__(_Block)
        for name, value in vars(self).items():
            if name in ("n", "m"):
                continue
            if value is None:  # no divisor of the strength (spec 009)
                setattr(part, name, None)
                continue
            if name == "joint":
                value = tuple(v.reshape(self.n, self.m, *v.shape[1:])[rows].reshape(-1, *v.shape[1:])
                              for v in value)
            elif name == "max_angle":
                value = value.reshape(self.n, self.m)[rows].ravel()
            elif name == "unsupported":
                value = tuple(v[rows] for v in value)
            else:
                value = value[rows]
            setattr(part, name, value)
        part.n, part.m = len(part.mode), self.m
        return part

    def fs(self, passive):
        """The factor of safety of the blocks (the largest of the three, RF-13) with ``passive``."""

        return np.maximum(np.maximum(self.unsupported_fs()[0], self.supported_fs(passive)[0]),
                          self.falling_fs(passive)[0])

    def _shear(self, total):
        """Normal forces (RF-7), normal stresses, shear resistances Jᵢ = Sᵢ · cos θᵢ and tensile
        capacities of the faces for a resultant ``total`` (RF-8; spec 005, ``shear_force``)."""

        normal = _kinematics.normal_forces(self.inward, total, self.mode, self.faces)
        faces = shear_force(*self.joint, normal.ravel(), self.areas.ravel(), self.contact.ravel(),
                            max_angle=self.max_angle)
        shape = (self.n, self.m)
        shear = faces.shear.reshape(shape) * self.cos
        tensile = faces.tensile.reshape(shape)
        if self.factor is not None:  # spec 009: design strength, shear and tension (RF-18)
            shear = shear / self.factor
            tensile = tensile / self.factor
        return (normal, tensile, faces.normal_stress.reshape(shape), shear)

    def unsupported_fs(self):
        """FS = Σ (Jᵢ + Tᵢ) / (A · ŝ) with the normal forces of A (RF-10)."""

        normal, _, stress, shear = self.unsupported
        resisting = shear.sum(axis=1) + self.tensile.sum(axis=1)
        return _ratio(resisting, self.driving), resisting, normal, stress, shear

    def supported_fs(self, passive):
        """FS = (−P · ŝ + Σ (Jᵢ + Tᵢ)) / (A · ŝ) with the normal forces of A + P (RF-11)."""

        normal, _, stress, shear = self._shear(self.force + passive)
        s = np.where(self.moves[:, None], self.direction, 0.0)
        resisting = -np.einsum("nk,nk->n", passive, s) + shear.sum(axis=1) + self.tensile.sum(axis=1)
        return _ratio(resisting, self.driving), resisting, normal, stress, shear

    def falling_fs(self, passive):
        """FS = (−P · ŝ₀ + Σ Tᵢ) / (A · ŝ₀), with A · ŝ₀ = |A| (RF-12, RF-15)."""

        resisting = -np.einsum("nk,nk->n", passive, self.s0) + self.tensile_0.sum(axis=1)
        return _ratio(resisting, self.size), resisting


def _ratio(resisting, driving):
    with np.errstate(invalid="ignore", divide="ignore"):
        return resisting / driving


def _check_faces(codes: _batch.Codes, areas, model, params, waviness) -> None:
    """Areas, then the joint property of each face (spec 005): a block takes the code of its first
    bad face."""

    with np.errstate(invalid="ignore"):
        codes.flag(~(np.isfinite(areas) & (areas >= 0.0)).all(axis=1), Code.AREA_INVALID)
    n, m = areas.shape
    faces = _batch.Codes(n * m)
    check_joints(faces, model.ravel(), params.reshape(-1, 4), waviness.ravel())
    per_face = faces.code.reshape(n, m)
    bad = per_face != 0
    first = np.argmax(bad, axis=1)
    rows = np.flatnonzero(bad.any(axis=1) & (codes.code == 0))  # the first problem wins
    codes.code[rows] = per_face[rows, first[rows]]


def block_equilibrium(normals, areas, model, params, waviness, weight, active=0.0, passive=0.0, *,
                      seismic=0.0, seismic_direction=None, exposed=None, design_fs=1.0,
                      max_angle=None, strength_factor=None) -> EquilibriumResult:
    """The equilibrium of a rigid block: how it moves and its factors of safety (spec 006, RF-1 to
    RF-22), as the theory manuals of wedges of both reference programs write it (Hoek and Bray
    1981; Wyllie and Mah 2004; Goodman and Shi 1985, ch. 9).

    The movement as :func:`sliding_direction` finds it with the resultant active force A. Normal
    forces (Hoek and Bray 1981): zero on the faces the block leaves, Nᵢ = −F · n̂ᵢ sliding on i and,
    on i and j, Nᵢ = −[(F × n̂ⱼ) · (n̂ᵢ × n̂ⱼ)] / |n̂ᵢ × n̂ⱼ|². Per face, the shear resistance
    Jᵢ = τ(Nᵢ/Aᵢ) · Aᵢ · cos θᵢ (spec 005, in contact only on the faces it slides on) and the tensile
    one Tᵢ = σt · Aᵢ · sin θᵢ on the faces it leaves. Three factors of safety: unsupported, Σ (Jᵢ +
    Tᵢ) / (A · ŝ) with the normal forces of A; supported, (−P · ŝ + Σ (Jᵢ + Tᵢ)) / (A · ŝ) with those
    of A + P; falling, (−P · ŝ₀ + Σ Tᵢ) / |A| on ŝ₀ = A/|A|; ``fs`` is the largest (a tie goes to
    unsupported, then supported) and the forces of the block are those of the one that governs. A
    stable block has an infinite FS.

    ``normals`` (N, m, 3) outward, ``areas`` (N, m) m², the joint property of each face as spec 005
    takes it (``model`` (N, m), ``params`` (N, m, 4), ``waviness`` (N, m), ``max_angle`` (N, m) by
    name; one value, or one row of parameters, is spread to all the faces), ``weight`` (N,) kN, ``active`` and ``passive`` (N, 3) kN, ``seismic`` and
    ``seismic_direction`` as :func:`sliding_direction`. ``exposed`` (N, 3), Σ aₖ · n̂ₖ of the
    polygons of the exposed face with their outward normals (m²), asks for the support pressure
    (kPa) that brings ``fs`` to ``design_fs`` (N,) applied as passive, −p · ``exposed``, normal to
    each polygon and towards the rock (RF-17). This is the criterion of the reference program for
    tunnels; the one for slopes does not use it: it takes max(0, (FS_d · D − R) / A) with A the area
    of the slope face, which a program computes from ``driving_force`` and ``resisting_force`` without
    ``exposed`` (spec 006, change of 2026-12-08: 0.375 kPa against 0.44 kPa in its default project).

    ``strength_factor`` (N, m), by name, one value per face or one for all (spec 009, RF-18): the
    divisor of the strength of each face, its Sᵢ and its tension, in the three factors of safety and
    in the support pressure; what ``ogr_coreblock.design.design_joint`` gives (γRe and the factor of
    the models that cannot be factored through their parameters). Without it nothing is divided.

    Units: forces (``weight``, ``active``, ``passive``, normal, shear, tensile, driving and resisting) in kN;
    ``areas`` and ``exposed`` in m²; stresses and ``required_pressure`` in kPa; trend, plunge, waviness and
    ``max_angle`` in degrees; factors of safety, ``design_fs``, ``strength_factor``, ``seismic`` and the
    normals without unit; the joint parameters as spec 005."""

    m = _faces_count(normals)
    direction = _direction_or_nan(seismic_direction)
    requested = exposed is not None
    exposed = np.zeros(3) if exposed is None else exposed
    max_angle = np.nan if max_angle is None else max_angle
    divided = strength_factor is not None
    strength_factor = 1.0 if strength_factor is None else strength_factor
    (normals, areas, model, params, waviness, weight, active, passive, seismic, direction, exposed,
     design_fs, max_angle, strength_factor), n = _batch.to_batch(
        (normals, (m, 3)), (_per_face(areas, m), (m,)), (_per_face(model, m), (m,)),
        (_per_face(params, m, (4,)), (m, 4)), (_per_face(waviness, m), (m,)), (weight, 0),
        (_vector(active), 1), (_vector(passive), 1), (seismic, 0), (direction, 1), (exposed, 1),
        (design_fs, 0), (_per_face(max_angle, m), (m,)), (_per_face(strength_factor, m), (m,)))
    codes = _ordered_codes(normals, areas, model, params, waviness, weight, active, passive, seismic,
                           direction, exposed, design_fs, max_angle, strength_factor)
    ok = codes.valid

    out = _empty(n, m)
    if ok.any():
        rows = np.flatnonzero(ok)
        inward = _inward(normals[rows])
        force = _active_force(inward, weight[rows], active[rows], seismic[rows], direction[rows])
        block = _Block(inward, areas[rows], model[rows], params[rows], waviness[rows], max_angle[rows], force,
                       strength_factor[rows] if divided else None)
        _fill(out, rows, block, passive[rows])
        if requested:
            from ._pressure import required_pressure

            pressure, reason = required_pressure(block, passive[rows], exposed[rows], design_fs[rows],
                                                 out["fs"][rows])
            out["required_pressure"][rows] = pressure
            out["pressure_code"][rows] = reason
        else:
            out["pressure_code"][rows] = Code.PRESSURE_NOT_REQUESTED
    out["pressure_code"][~ok] = codes.code[~ok]
    trend, plunge = _trend_plunge(out["direction"])
    out["trend"], out["plunge"] = trend, plunge
    return EquilibriumResult(**out, valid=codes.valid, code=codes.code)


def _ordered_codes(normals, areas, model, params, waviness, weight, active, passive, seismic, direction,
                   exposed, design_fs, max_angle, strength_factor) -> _batch.Codes:
    """The code of each block: its first bad datum in the order of the arguments (RF-21)."""

    codes = _batch.Codes(len(weight))
    _check_normals(codes, normals)
    _check_faces(codes, areas, model, params, waviness)
    _check_forces(codes, weight, active, seismic, direction, passive)
    with np.errstate(invalid="ignore"):
        codes.not_finite(exposed, Code.EXPOSED_FACE_NOT_FINITE)
        codes.flag(~(np.isfinite(design_fs) & (design_fs > 0.0)), Code.DESIGN_FS_INVALID)
        codes.flag((~np.isnan(max_angle) & ~((max_angle > 0.0) & (max_angle < 90.0))).any(axis=1),
                   Code.MAX_ANGLE_INVALID)
        codes.flag(~(np.isfinite(strength_factor) & (strength_factor > 0.0)).all(axis=1),
                   Code.STRENGTH_FACTOR_INVALID)
    return codes


def _empty(n, m):
    """The fields of an EquilibriumResult for N invalid blocks."""

    return dict(
        mode=np.full(n, int(FailureMode.NONE)), faces=np.full((n, 2), -1), direction=np.full((n, 3), np.nan),
        trend=None, plunge=None, force=np.full((n, 3), np.nan), normal_force=np.full((n, m), np.nan),
        normal_stress=np.full((n, m), np.nan), shear_resistance=np.full((n, m), np.nan),
        tensile_resistance=np.full((n, m), np.nan), driving_force=np.full(n, np.nan),
        resisting_force=np.full(n, np.nan), fs_unsupported=np.full(n, np.nan), fs_supported=np.full(n, np.nan),
        fs_falling=np.full(n, np.nan), fs=np.full(n, np.nan), governing=np.full(n, int(FsDefinition.NONE)),
        required_pressure=np.full(n, np.nan), pressure_code=np.zeros(n, dtype=np.int64))


def _fill(out, rows, block: _Block, passive) -> None:
    """The three factors of safety of the valid blocks and the forces of the one that governs
    (RF-9 to RF-13, RF-15); a stable block has them infinite (RF-6, RF-22)."""

    fs_u, r_u, normal_u, stress_u, shear_u = block.unsupported_fs()
    fs_s, r_s, normal_s, stress_s, shear_s = block.supported_fs(passive)
    fs_f, r_f = block.falling_fs(passive)
    stack = np.stack([fs_u, fs_s, fs_f], axis=1)
    pick = np.argmax(stack, axis=1)  # the first of the largest: unsupported, supported, falling
    fs = stack[np.arange(len(pick)), pick]
    governing = pick + int(FsDefinition.UNSUPPORTED)

    zeros = np.zeros_like(normal_u)
    choose = [pick[:, None] == k for k in range(3)]
    normal = np.select(choose, [normal_u, normal_s, zeros])
    stress = np.select(choose, [stress_u, stress_s, zeros])
    shear = np.select(choose, [shear_u, shear_s, zeros])
    tensile = np.select(choose, [block.tensile, block.tensile, block.tensile_0])
    driving = np.where(pick == 2, block.size, block.driving)
    resisting = np.select([pick == 0, pick == 1, pick == 2], [r_u, r_s, r_f])

    still = ~block.moves
    inf = np.inf
    for array in (fs_u, fs_s, fs_f, fs):
        array[still] = inf
    governing[still] = FsDefinition.NONE
    for array in (normal, stress, shear, tensile):
        array[still] = 0.0
    driving[still] = 0.0
    resisting[still] = 0.0

    out["mode"][rows] = block.mode
    out["faces"][rows] = block.faces
    out["direction"][rows] = block.direction
    out["force"][rows] = block.force
    out["normal_force"][rows] = normal
    out["normal_stress"][rows] = stress
    out["shear_resistance"][rows] = shear
    out["tensile_resistance"][rows] = tensile
    out["driving_force"][rows] = driving
    out["resisting_force"][rows] = resisting
    out["fs_unsupported"][rows] = fs_u
    out["fs_supported"][rows] = fs_s
    out["fs_falling"][rows] = fs_f
    out["fs"][rows] = fs
    out["governing"][rows] = governing


# ------------------------------------------------------------ mode_allowed


def mode_allowed(mode, faces, *, falls=True, lifts=True, stable=True, single=True, double=True) -> FilterResult:
    """Whether each block passes a filter of failure modes (spec 006, RF-19), as the failure mode
    filters of both reference programs: ``falls``, ``lifts`` and ``stable`` (unconditionally
    stable) are True or False; ``single`` (sliding on one face) is True, False or one boolean per
    face (m,); ``double`` (sliding on two) is True, False or a matrix (m, m) where either [i, j] or
    [j, i] admits the pair i–j. ``mode`` (N,) and ``faces`` (N, 2) are those of
    :func:`block_equilibrium` or :func:`sliding_direction`.

    A block that does not pass is excluded, not invalid: its calculation stays as it is and the
    programs count it among the blocks that are not valid (S-015, I-010). A mode that is not one of
    :class:`FailureMode` (``NONE`` included) or faces out of range give ``FAILURE_MODE_UNKNOWN``.

    Units: modes, faces and flags without unit."""

    single = np.asarray(single, dtype=bool)
    double = np.asarray(double, dtype=bool)
    if double.ndim == 2:
        double = double | double.T
    sizes = {a.shape[0] for a in (single, double) if a.ndim}
    if len(sizes) > 1 or (double.ndim and double.shape[0] != double.shape[1]):
        raise ValueError("single and double must be for the same number of faces")
    m = sizes.pop() if sizes else None
    (mode, faces), n = _batch.to_batch((mode, 0), (faces, (2,)))
    codes = _batch.Codes(n)
    with np.errstate(invalid="ignore"):
        known = np.isin(mode, [int(k) for k in FailureMode if k != FailureMode.NONE])
        codes.flag(~known, Code.FAILURE_MODE_UNKNOWN)
        limit = np.inf if m is None else m
        inside = (faces >= 0) & (faces < limit) & (faces == np.round(faces))
        one, two = mode == FailureMode.SLIDING_ONE, mode == FailureMode.SLIDING_TWO
        codes.flag(one & ~inside[:, 0], Code.FAILURE_MODE_UNKNOWN)
        codes.flag(two & ~inside.all(axis=1), Code.FAILURE_MODE_UNKNOWN)
    ok = codes.valid
    i = np.where(ok & (one | two), faces[:, 0], 0).astype(int)
    j = np.where(ok & two, faces[:, 1], 0).astype(int)
    admitted = np.select(
        [mode == FailureMode.STABLE, mode == FailureMode.FALLS, mode == FailureMode.LIFTS, one, two],
        [np.full(n, bool(stable)), np.full(n, bool(falls)), np.full(n, bool(lifts)),
         single[i] if single.ndim else np.full(n, bool(single)),
         double[i, j] if double.ndim else np.full(n, bool(double))], False)
    return FilterResult(codes.false(admitted), codes.valid, codes.code)
