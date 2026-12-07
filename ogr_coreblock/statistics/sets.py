# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The statistics of a set of joints and the Terzaghi weights (spec 011, RF-8–RF-10, RF-15).

A set is a group of poles, each with a quantity (the identical measurements it stands for) and a
weight (the Terzaghi correction of the sampling bias, 1 without it). The mean is the vector mean of the
poles (Fisher 1953), Fisher's K the concentration of the set and the cones the semi-angles about the
mean that hold a given probability of a pole (variability) or of the true mean (confidence). Angles in
degrees, planes and poles with the convention of spec 002.
"""

from __future__ import annotations

from enum import IntEnum

import numpy as np

from .. import _batch
from ..orientation._degrees import cosd, sind
from ..orientation._vectors import downward, line_angles, plane_angles
from ..orientation.codes import Code
from ..orientation.conventions import _check_line, _check_plane
from .fisher import BUTLER_DEGREES
from .results import SetStatisticsResult, WeightResult

#: The levels of the cones of the reference reports: one, two and three standard deviations of a
#: normal distribution, and the median (spec 011, RF-9)
DEFAULT_CONE_LEVELS = (0.6826, 0.9544, 0.9974, 0.5)

#: The minimum angle between a plane and its traverse, in degrees, below which the Terzaghi weight does
#: not grow (spec 011, RF-10)
DEFAULT_MIN_BIAS = 15.0


class TraverseKind(IntEnum):
    """How the poles of a traverse were sampled (spec 011, RF-10)."""

    #: along a line (a scanline or a borehole): its orientation is its trend and plunge
    LINE = 1
    #: over a plane (a mapped wall or face): its orientation is its dip and dip direction
    PLANE = 2


def _cone(kappa: np.ndarray, levels: np.ndarray) -> np.ndarray:
    """The semi-angle in degrees about the mean that holds the probability P of a Fisher distribution of
    concentration κ: 1 − cos θ = −ln(1 − P(1 − e^(−2κ)))/κ (Fisher 1953), with ``log1p`` and ``expm1``
    and θ = 2 arcsin(√((1 − cos θ)/2)) so that it keeps its precision for a large κ. κ = ∞ gives 0."""

    kappa = kappa[:, np.newaxis]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(np.isinf(kappa), 0.0, -np.log1p(levels * np.expm1(-2.0 * kappa)) / kappa)
    return np.degrees(2.0 * np.arcsin(np.sqrt(np.clip(t, 0.0, 2.0) / 2.0)))


def set_statistics(dip, dip_direction, quantity, weight, levels=DEFAULT_CONE_LEVELS) -> SetStatisticsResult:
    """The statistics of M sets of n poles each (spec 011, RF-8, RF-9, RF-15).

    ``dip`` and ``dip_direction`` (M, n), the planes of the poles in degrees (spec 002), or (n,) for one
    set; ``quantity`` (M, n), the identical measurements each stands for (≥ 0; 0 neither counts nor is
    checked, so sets of different sizes are padded with it); ``weight`` (M, n), the Terzaghi weight of
    each (> 0; 1 without it); quantity and weight may be single numbers. ``levels``, the L probabilities
    of the cones, in (0, 1), the same for all the sets.

    With the unit normal n of each plane and wq its quantity times its weight, the normals are turned
    to the side of the main axis e of the set, the eigenvector of the greatest eigenvalue of the
    orientation matrix Σ wq·n nᵀ (Woodcock 1977), and summed: the mean m is the direction of the
    resultant (Fisher 1953). N = Σ q, R̄ = |Σ wq n|/Σ wq and R = N·R̄, so that the weights are
    normalised to N (Diederichs 1990), and K = (N − 1)/(N − R) (Fisher 1953), computed as
    (N − 1)/(N(1 − R̄)) with 1 − R̄ = Σ wq |n − m|²/(2 Σ wq), which keeps its precision for a tight set.
    The angular deviation is 81°/√K (Butler 1992). The cone of variability holds the probability P of a
    pole of the Fisher distribution of K, and the cone of confidence that of the mean, whose distribution
    given R is Fisher's of K·R (Fisher 1953): see :func:`_cone`. With N ≤ 1, K and the cones are NaN (the
    case stays valid: the mean is defined); with all the poles equal, K is infinite and the cones 0.

    Codes, in this order: ``QUANTITY_INVALID`` (a quantity NaN, infinite or negative),
    ``TERZAGHI_WEIGHT_INVALID`` (a weight of a pole that counts, not a finite positive number), those of
    a plane of spec 002 for a pole that counts (``DIP_NOT_FINITE``, ``DIP_OUT_OF_RANGE``,
    ``DIP_DIRECTION_NOT_FINITE``), ``PROBABILITY_INVALID`` (a level outside (0, 1), for every set) and
    ``NOT_ENOUGH_VALUES`` (no pole that counts).

    Units: dip, dip direction, trend, plunge, the deviation and the semi-angles of the cones in degrees;
    quantities, weights, N, R, R̄, K and ``levels`` without unit."""

    dip = np.asarray(dip, dtype=float)
    size = dip.shape[-1] if dip.ndim else 1
    shape = np.broadcast_shapes(dip.shape, np.shape(dip_direction), np.shape(quantity), np.shape(weight))
    arrays = [np.broadcast_to(np.asarray(a, dtype=float), shape) for a in (dip, dip_direction, quantity, weight)]
    (dip, dip_direction, quantity, weight), m = _batch.to_batch(*((a, (size,)) for a in arrays))
    levels = np.atleast_1d(np.asarray(levels, dtype=float))
    codes = _batch.Codes(m)
    with np.errstate(invalid="ignore"):
        codes.flag(~np.all(np.isfinite(quantity) & (quantity >= 0.0), axis=1), Code.QUANTITY_INVALID)
        counted = np.where(np.isfinite(quantity), quantity, 0.0) > 0.0
        codes.flag(np.any(counted & ~(np.isfinite(weight) & (weight > 0.0)), axis=1), Code.TERZAGHI_WEIGHT_INVALID)
        codes.flag(np.any(counted & ~np.isfinite(dip), axis=1), Code.DIP_NOT_FINITE)
        codes.flag(np.any(counted & ((dip < 0.0) | (dip > 90.0)), axis=1), Code.DIP_OUT_OF_RANGE)
        codes.flag(np.any(counted & ~np.isfinite(dip_direction), axis=1), Code.DIP_DIRECTION_NOT_FINITE)
        codes.flag(np.full(m, not np.all((levels > 0.0) & (levels < 1.0))), Code.PROBABILITY_INVALID)
    codes.flag(~np.any(counted, axis=1), Code.NOT_ENOUGH_VALUES)

    use = counted & codes.valid[:, np.newaxis]
    q = np.where(use, quantity, 0.0)
    wq = np.where(use, weight, 0.0) * q
    d, a = np.where(use, dip, 0.0), np.where(use, dip_direction, 0.0)
    s = sind(d)
    normals = np.stack([s * sind(a), s * cosd(a), cosd(d)], axis=-1)            # spec 002, RF-4
    matrix = np.einsum("mi,mij,mik->mjk", wq, normals, normals)
    matrix[~codes.valid] = np.eye(3)
    axis = np.linalg.eigh(matrix)[1][:, :, -1]                                  # Woodcock (1977)
    side = np.where(np.einsum("mij,mj->mi", normals, axis) < 0.0, -1.0, 1.0)
    normals = normals * side[..., np.newaxis]
    total = wq.sum(axis=1)
    safe_total = np.where(codes.valid, total, 1.0)
    vector = np.einsum("mi,mij->mj", wq, normals)
    length = np.linalg.norm(vector, axis=1)
    mean = vector / np.where(length > 0.0, length, 1.0)[:, np.newaxis]
    rbar = length / safe_total
    spread = np.einsum("mi,mi->m", wq, np.sum((normals - mean[:, np.newaxis]) ** 2, axis=-1)) / (2.0 * safe_total)
    count = q.sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        # equal poles leave only rounding in the spread: a tenth of a nanodegree is already 1e-24
        k = np.where(count <= 1.0, np.nan,
                     np.where(spread <= 1e-30, np.inf, (count - 1.0) / (count * spread)))
        deviation = BUTLER_DEGREES / np.sqrt(k)
    variability = _cone(k, levels)
    confidence = _cone(k * count * rbar, levels)
    plane_dip, plane_dd, _ = plane_angles(mean)
    trend, plunge, _ = line_angles(downward(mean))
    return SetStatisticsResult(
        codes.nan(plane_dip), codes.nan(plane_dd), codes.nan(trend), codes.nan(plunge), codes.nan(count),
        codes.nan(total), codes.nan(rbar), codes.nan(count * rbar), codes.nan(k), codes.nan(deviation),
        codes.nan(variability), codes.nan(confidence), codes.valid, codes.code)


def terzaghi_weights(dip, dip_direction, traverse_kind, traverse_orientation,
                     min_bias=DEFAULT_MIN_BIAS) -> WeightResult:
    """The Terzaghi weight of N poles for the bias of sampling along their traverse (spec 011, RF-10).

    ``dip`` and ``dip_direction`` (N,), the plane of each pole in degrees (spec 002);
    ``traverse_kind`` (N,), a :class:`TraverseKind`; ``traverse_orientation`` (N, 2), the trend and
    plunge of a ``LINE`` or the dip and dip direction of a ``PLANE``, in degrees; ``min_bias`` (N,), the
    minimum bias angle a_min in (0°, 90°].

    W = 1/max(sin a, sin a_min) (Terzaghi 1965; Priest 1993), with a the smallest angle between the
    plane and its traverse: along a line l, sin a = |n·l|; over a plane of normal m, the angle between
    the two planes, sin a = |n × m|. A plane parallel to its traverse would weigh infinity: the minimum
    angle caps it at 1/sin a_min.

    Codes, in the order of the data: those of the plane of the pole (``DIP_NOT_FINITE``,
    ``DIP_OUT_OF_RANGE``, ``DIP_DIRECTION_NOT_FINITE``), ``TRAVERSE_KIND_UNKNOWN``, those of the
    traverse (of a line: ``TREND_NOT_FINITE``, ``PLUNGE_NOT_FINITE``, ``PLUNGE_OUT_OF_RANGE``; of a
    plane, those of a plane) and ``BIAS_ANGLE_INVALID``.

    Units: dip, dip direction, ``traverse_orientation`` and ``min_bias`` in degrees; the weights without unit."""

    (dip, dip_direction, kind, orientation, min_bias), n = _batch.to_batch(
        (dip, 0), (dip_direction, 0), (traverse_kind, 0), (traverse_orientation, (2,)), (min_bias, 0))
    codes = _batch.Codes(n)
    _check_plane(codes, dip, dip_direction)
    is_line, is_plane = kind == TraverseKind.LINE, kind == TraverseKind.PLANE
    codes.flag(~(is_line | is_plane), Code.TRAVERSE_KIND_UNKNOWN)
    first, second = orientation[:, 0], orientation[:, 1]
    line_codes, plane_codes = _batch.Codes(n), _batch.Codes(n)
    _check_line(line_codes, first, second)
    _check_plane(plane_codes, first, second)
    codes.code = np.where(codes.valid & is_line, line_codes.code, codes.code)
    codes.code = np.where(codes.valid & is_plane, plane_codes.code, codes.code)
    with np.errstate(invalid="ignore"):
        codes.flag(~((min_bias > 0.0) & (min_bias <= 90.0)), Code.BIAS_ANGLE_INVALID)

    ok = codes.valid
    d, a = np.where(ok, dip, 0.0), np.where(ok, dip_direction, 0.0)
    normal = np.stack([sind(d) * sind(a), sind(d) * cosd(a), cosd(d)], axis=-1)       # spec 002, RF-4
    f, g = np.where(ok, first, 0.0), np.where(ok, second, 0.0)
    line = np.stack([sind(f) * cosd(g), cosd(f) * cosd(g), -sind(g)], axis=-1)       # spec 002, RF-3
    plane = np.stack([sind(f) * sind(g), sind(f) * cosd(g), cosd(f)], axis=-1)
    sin_a = np.where(is_line, np.abs(np.einsum("ij,ij->i", normal, line)),
                     np.linalg.norm(np.cross(normal, plane), axis=1))
    weight = 1.0 / np.maximum(sin_a, sind(np.where(ok, min_bias, 90.0)))
    return WeightResult(codes.nan(weight), codes.valid, codes.code)
