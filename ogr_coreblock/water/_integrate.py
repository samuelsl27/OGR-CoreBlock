# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The integration of a pressure on triangles, exactly (spec 007, RF-8, RF-9, RF-11).

On a triangle with the nominal pressures u₁, u₂, u₃ at its vertices, u is linear, and the pressure
that acts is max(0, u) (no suction, RF-11): the triangle is cut by the line u = 0 into the part
where u > 0 and the rest. With the linear shape functions φᵢ of the triangle, ∫ φᵢ φⱼ dA =
A (1 + δᵢⱼ) / 12 (the integral of area coordinates, ∫ L₁ᵃ L₂ᵇ L₃ᶜ dA = 2A a! b! c! / (a + b + c + 2)!;
Zienkiewicz and Taylor 2000, vol. 1), so on a triangle where u is linear and x the position:

    ∫ u dA = A Σuᵢ / 3,        ∫ u x dA = A / 12 · (Σ uᵢ xᵢ + Σuᵢ Σxᵢ).

The part where u > 0 is nothing (no vertex with u > 0), the whole triangle (three), the small
triangle at the one vertex with u > 0 (one), or the whole triangle less the small triangle at the
one vertex with u ≤ 0 (two); each small triangle has u = 0 at the two points where the line crosses
its edges. Everything is
on arrays already validated, in coordinates the caller has made small (relative to a vertex of the
polygon) so that the moments do not lose digits.
"""

from __future__ import annotations

import functools

import numpy as np


def _whole(corners: np.ndarray, values: np.ndarray, area: np.ndarray):
    """∫ u dA and ∫ u x dA on triangles (…, 3, 3) where u (…, 3) is linear."""

    total = values.sum(axis=-1)
    integral = area * total / 3.0
    moment = area[..., None] / 12.0 * (np.einsum("...k,...kd->...d", values, corners)
                                       + total[..., None] * corners.sum(axis=-2))
    return integral, moment


def _corner(corners: np.ndarray, values: np.ndarray, area: np.ndarray, k: np.ndarray):
    """The small triangle at the vertex k of each triangle, cut by the line u = 0 on its two other
    edges, for u of the sign of u_k at k and of the other sign (or 0) at the other two: its
    integral, moment and area (u_k at k, 0 at the two cuts)."""

    picked = np.take_along_axis(values, k[..., None], axis=-1)[..., 0]
    apex = np.take_along_axis(corners, k[..., None, None], axis=-2)[..., 0, :]
    others = (k[..., None] + np.array([1, 2])) % 3
    far = np.take_along_axis(values, others, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        t = picked[..., None] / (picked[..., None] - far)  # in (0, 1] along apex → other vertex
    t = np.where(np.isfinite(t), t, 0.0)
    ends = np.take_along_axis(corners, others[..., None], axis=-2)
    cuts = apex[..., None, :] + t[..., None] * (ends - apex[..., None, :])
    small = area * t[..., 0] * t[..., 1]
    integral = small * picked / 3.0
    moment = (small * picked / 12.0)[..., None] * (2.0 * apex + cuts.sum(axis=-2))
    return integral, moment, small


def clipped(corners, values):
    """∫ max(0, u) dA, ∫ max(0, u) x dA and the area where u > 0 on triangles ``corners``
    (…, 3, 3) with the nominal pressures ``values`` (…, 3) at their vertices, u linear on each."""

    corners = np.asarray(corners, dtype=float)
    values = np.asarray(values, dtype=float)
    area = 0.5 * np.linalg.norm(np.cross(corners[..., 1, :] - corners[..., 0, :],
                                         corners[..., 2, :] - corners[..., 0, :]), axis=-1)
    positive = (values > 0.0).sum(axis=-1)
    integral, moment = _whole(corners, values, area)
    keep = positive == 3
    integral = np.where(keep, integral, 0.0)
    moment = np.where(keep[..., None], moment, 0.0)
    wetted = np.where(positive > 0, area, 0.0)
    # only the triangles the line u = 0 crosses need cutting: most of a fine subdivision is not
    for count, pick in ((1, np.argmax), (2, np.argmin)):
        cut = positive == count
        if not cut.any():
            continue
        some_corners, some_values, some_area = corners[cut], values[cut], area[cut]
        small_integral, small_moment, small_area = _corner(some_corners, some_values, some_area,
                                                           pick(some_values, axis=-1))
        if count == 1:  # only the small triangle of the vertex with u > 0
            integral[cut], moment[cut], wetted[cut] = small_integral, small_moment, small_area
        else:  # the whole less the small triangle of the vertex with u <= 0
            whole_integral, whole_moment = _whole(some_corners, some_values, some_area)
            integral[cut] = whole_integral - small_integral
            moment[cut] = whole_moment - small_moment
            wetted[cut] = some_area - small_area
    return integral, moment, wetted


@functools.lru_cache(maxsize=None)
def grid(level: int):
    """The subdivision of a triangle into 4^level equal triangles (RF-9).

    ``weights`` (G, 3): the barycentric weights of the points of its regular grid of 2^level + 1
    rows; ``small`` (S, 3): the three points of each small triangle, the upright ones and the
    upside-down ones, anticlockwise like the triangle; ``count`` (G,): how many small triangles each
    point belongs to; ``spread`` (G, 3): count · weights plus the sum, over the small triangles of
    each point, of the weights of their three points. With them, for u ≥ 0 linear on each small
    triangle of area a, ∫ u dA = a/3 · u · count and ∫ u x dA = a/12 · (u · spread) · corners (the
    formulas of :func:`clipped`, summed point by point)."""

    n = 2 ** int(level)
    pairs = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]
    index = {pair: number for number, pair in enumerate(pairs)}
    weights = np.array([[1.0 - (i + j) / n, i / n, j / n] for i, j in pairs])
    small = [(index[i, j], index[i + 1, j], index[i, j + 1]) for i, j in pairs if i + j < n]
    small += [(index[i + 1, j], index[i + 1, j + 1], index[i, j + 1]) for i, j in pairs if i + j < n - 1]
    small = np.array(small, dtype=np.int64)
    count = np.bincount(small.ravel(), minlength=len(pairs)).astype(float)
    spread = count[:, None] * weights
    np.add.at(spread, small.ravel(), np.repeat(weights[small].sum(axis=1), 3, axis=0))
    for array in (weights, small, count, spread):
        array.flags.writeable = False
    return weights, small, count, spread


def subdivided(corners, values, level: int):
    """∫ max(0, u) dA, ∫ max(0, u) x dA and the area where u > 0 on triangles ``corners`` (…, 3, 3)
    cut into 4^level small ones, with the nominal pressures ``values`` (…, G) at the points of
    :func:`grid` and u linear on each small triangle (RF-9).

    The small triangles with u > 0 at their three points, or with u ≤ 0 at the three, are summed
    point by point with max(0, u); only those the line u = 0 crosses are cut with :func:`clipped`."""

    weights, small, count, spread = grid(level)
    corners = np.asarray(corners, dtype=float)
    values = np.asarray(values, dtype=float)
    area = 0.5 * np.linalg.norm(np.cross(corners[..., 1, :] - corners[..., 0, :],
                                         corners[..., 2, :] - corners[..., 0, :]), axis=-1) / 4.0 ** level
    acting = np.maximum(values, 0.0)
    integral = area / 3.0 * (acting @ count)
    moment = area[..., None] / 12.0 * np.einsum("...k,...kd->...d", acting @ spread, corners)
    # a triangle with u > 0 at every point is wet all over; one with u <= 0 at every point is dry
    wetted = np.where(values.min(axis=-1, initial=np.inf) > 0.0, area * len(small), 0.0)
    both = np.nonzero((values.min(axis=-1, initial=np.inf) <= 0.0) & (values.max(axis=-1, initial=-np.inf) > 0.0))
    if len(both[0]):
        at_corners = values[both][:, small]  # (B, S, 3)
        positive = (at_corners > 0.0).sum(axis=-1)
        wetted[both] = area[both] * (positive == 3).sum(axis=-1)
        crossed = np.nonzero((positive == 1) | (positive == 2))
        triangle, which = crossed
        lead = tuple(index[triangle] for index in both)
        points = np.einsum("mkj,mjd->mkd", weights[small[which]], corners[lead])
        some = at_corners[crossed]
        cut_integral, cut_moment, cut_wetted = clipped(points, some)
        flat_integral, flat_moment = _whole(points, np.maximum(some, 0.0), area[lead])
        np.add.at(integral, lead, cut_integral - flat_integral)
        np.add.at(moment, lead, cut_moment - flat_moment)
        np.add.at(wetted, lead, cut_wetted)
    return integral, moment, wetted
