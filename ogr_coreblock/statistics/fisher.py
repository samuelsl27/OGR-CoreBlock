# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Random orientations of planes (spec 010, RF-8, RF-9): the Fisher distribution about a mean
orientation, and the planes of a dip and a dip direction sampled apart. Angles in degrees, planes with
the convention of spec 002 (x East, y North, z up; dip in [0°, 90°], dip direction in [0°, 360°))."""

from __future__ import annotations

import numpy as np

from .. import _batch
from ..orientation import PlaneResult
from ..orientation._degrees import cosd, sind
from ..orientation._vectors import plane_angles
from ..orientation.codes import Code
from ..orientation.conventions import _check_plane
from .results import DispersionResult, FisherSampleResult

#: Butler (1992): the angular standard deviation of a Fisher distribution is this over √K, in degrees
BUTLER_DEGREES = 81.0


def _dispersion(values, convert) -> DispersionResult:
    (values,), n = _batch.to_batch((values, 0))
    codes = _batch.Codes(n)
    codes.flag(~(np.isfinite(values) & (values > 0.0)), Code.FISHER_DISPERSION_INVALID)
    with np.errstate(all="ignore"):
        return DispersionResult(codes.nan(convert(values)), codes.valid, codes.code)


def fisher_k(deviation) -> DispersionResult:
    """The Fisher K of an angular standard deviation θ in degrees (spec 010, RF-8): K = (81°/θ)²
    (Butler 1992). A deviation that is not a finite positive number is ``FISHER_DISPERSION_INVALID``.

    Units: the deviation in degrees; K without unit."""

    return _dispersion(deviation, lambda theta: (BUTLER_DEGREES / theta) ** 2)


def fisher_deviation(k) -> DispersionResult:
    """The angular standard deviation in degrees of a Fisher K (spec 010, RF-8): θ = 81°/√K (Butler
    1992). A K that is not a finite positive number is ``FISHER_DISPERSION_INVALID``.

    Units: K without unit; the deviation in degrees."""

    return _dispersion(k, lambda kappa: BUTLER_DEGREES / np.sqrt(kappa))


def fisher_orientations(dip, dip_direction, k, u) -> FisherSampleResult:
    """K planes drawn from the Fisher distribution about each of N mean planes (spec 010, RF-8).

    The density of the angle θ between a normal and the mean normal is
    f(θ) = K sin θ e^(K cos θ)/(e^K − e^(−K)) (Fisher 1953); its inverse at the first probability u₁ is
    1 − cos θ = −ln(1 − u₁(1 − e^(−2K)))/K, computed with ``log1p`` and ``expm1`` and turned into
    θ = 2 arcsin(√((1 − cos θ)/2)), which keeps its precision for a very large K. The second, u₂, turns
    the sample 2π·u₂ about the mean normal from the strike of the mean plane (towards the cross product
    of the normal and the strike). ``dip`` and ``dip_direction`` (N,) of the mean plane, in degrees;
    ``k`` (N,), the Fisher K (:func:`fisher_k` from a deviation); ``u`` (K, 2) or (N, K, 2), pairs of
    probabilities in [0, 1] (the sampling of spec 010 gives them, RF-10). It returns the planes with the
    convention of spec 002 and ``angle``, θ in degrees, in [0°, 180°] (the planes, which have no sense,
    are at min(θ, 180° − θ) from the mean one).

    Codes, in the order of the data: those of a plane of spec 002 (``DIP_NOT_FINITE``,
    ``DIP_OUT_OF_RANGE``, ``DIP_DIRECTION_NOT_FINITE``), ``FISHER_DISPERSION_INVALID``,
    ``PROBABILITY_INVALID``.

    Units: dip, dip direction and ``angle`` in degrees; ``k`` and ``u`` without unit."""

    u = np.asarray(u, dtype=float)
    pairs = u.shape[-2] if u.ndim >= 2 else 1
    (dip, dip_direction, k, u), n = _batch.to_batch((dip, 0), (dip_direction, 0), (k, 0),
                                                    (u.reshape(*u.shape[:-2], pairs, 2) if u.ndim >= 2 else u,
                                                     (pairs, 2)))
    codes = _batch.Codes(n)
    _check_plane(codes, dip, dip_direction)
    codes.flag(~(np.isfinite(k) & (k > 0.0)), Code.FISHER_DISPERSION_INVALID)
    codes.flag(~np.all((u >= 0.0) & (u <= 1.0), axis=(1, 2)), Code.PROBABILITY_INVALID)
    kappa = np.where(codes.valid, k, 1.0)[:, np.newaxis]
    u1 = np.where(codes.valid[:, np.newaxis], u[:, :, 0], 0.0)
    u2 = np.where(codes.valid[:, np.newaxis], u[:, :, 1], 0.0)
    with np.errstate(divide="ignore"):
        # 1 − cos θ in [0, 2]: u₁ = 1 is the opposite of the mean (log1p(−1) = −∞)
        t = np.clip(-np.log1p(u1 * np.expm1(-2.0 * kappa)) / kappa, 0.0, 2.0)
    theta = 2.0 * np.arcsin(np.sqrt(t / 2.0))
    psi = 2.0 * np.pi * u2
    s, c = sind(np.where(codes.valid, dip, 0.0)), cosd(np.where(codes.valid, dip, 0.0))
    sa, ca = sind(np.where(codes.valid, dip_direction, 0.0)), cosd(np.where(codes.valid, dip_direction, 0.0))
    normal = np.stack([s * sa, s * ca, c], axis=-1)                       # spec 002, RF-4
    strike = np.stack([ca, -sa, np.zeros_like(sa)], axis=-1)              # horizontal, normal to α
    across = np.cross(normal, strike)
    turn = np.cos(psi)[..., np.newaxis] * strike[:, np.newaxis] + np.sin(psi)[..., np.newaxis] * across[:, np.newaxis]
    vectors = (1.0 - t)[..., np.newaxis] * normal[:, np.newaxis] + np.sin(theta)[..., np.newaxis] * turn
    vectors /= np.linalg.norm(vectors, axis=-1, keepdims=True)
    plane_dip, plane_dd, _ = plane_angles(vectors.reshape(-1, 3))
    shape = (n, pairs)
    return FisherSampleResult(codes.nan(plane_dip.reshape(shape)), codes.nan(plane_dd.reshape(shape)),
                              codes.nan(np.degrees(theta)), codes.valid, codes.code)


def normalize_plane(dip, dip_direction) -> PlaneResult:
    """The plane of a dip and a dip direction sampled apart, in the ranges of spec 002 (spec 010, RF-9).

    The normal (sin δ sin α, sin δ cos α, cos δ) (spec 002, RF-4) is taken for any δ, not only in
    [0°, 90°], and turned into its plane (spec 002, RF-5): a negative dip, or one over 90°, is the plane
    that dips the other way, and the dip direction is taken to [0°, 360°). Codes: ``DIP_NOT_FINITE``,
    ``DIP_DIRECTION_NOT_FINITE``.

    Units: dip and dip direction in degrees."""

    (dip, dip_direction), n = _batch.to_batch((dip, 0), (dip_direction, 0))
    codes = _batch.Codes(n)
    codes.not_finite(dip, Code.DIP_NOT_FINITE)
    codes.not_finite(dip_direction, Code.DIP_DIRECTION_NOT_FINITE)
    d = np.where(codes.valid, dip, 0.0)
    a = np.where(codes.valid, dip_direction, 0.0)
    s = sind(d)
    plane_dip, plane_dd, horizontal = plane_angles(np.stack([s * sind(a), s * cosd(a), cosd(d)], axis=-1))
    return PlaneResult(codes.nan(plane_dip), codes.nan(plane_dd), codes.false(horizontal), codes.valid, codes.code)
