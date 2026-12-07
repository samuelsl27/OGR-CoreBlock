# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The convention of the block suite and the conversions to and from it (spec 002, RF-1 to RF-10,
RF-22, RF-23).

Global axes x East, y North, z up (RF-1). Azimuths (dip direction, strike, trend) in degrees from
North, clockwise, in [0°, 360°). Every function works in batches and returns a named tuple of
arrays with ``valid`` and ``code`` (:mod:`ogr_coreblock.orientation.results`).
"""

from __future__ import annotations

import numpy as np

from .. import _batch
from ._degrees import cosd, sind, wrap
from ._vectors import line_angles, plane_angles, unit
from .codes import Code
from .results import AngleResult, AzimuthResult, LineResult, PlaneResult, VectorResult


def _check_plane(codes: _batch.Codes, dip: np.ndarray, dip_direction: np.ndarray) -> None:
    """The codes of a plane given as dip and dip direction (RF-7), in the order of the data."""

    codes.not_finite(dip, Code.DIP_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag((dip < 0.0) | (dip > 90.0), Code.DIP_OUT_OF_RANGE)
    codes.not_finite(dip_direction, Code.DIP_DIRECTION_NOT_FINITE)


def _check_line(codes: _batch.Codes, trend: np.ndarray, plunge: np.ndarray) -> None:
    """The codes of a line given as trend and plunge (RF-7), in the order of the data."""

    codes.not_finite(trend, Code.TREND_NOT_FINITE)
    codes.not_finite(plunge, Code.PLUNGE_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag(np.abs(plunge) > 90.0, Code.PLUNGE_OUT_OF_RANGE)


# ------------------------------------------------------------ azimuths (RF-6, RF-22)


def normalize_azimuth(azimuth) -> AzimuthResult:
    """An azimuth taken to [0°, 360°) (spec 002, RF-6).

    Any finite azimuth describes the same direction modulo 360°; a valid one does not change. A NaN
    or infinite azimuth is ``AZIMUTH_NOT_FINITE``.

    Units: azimuths in degrees."""

    (azimuth,), n = _batch.to_batch((azimuth, 0))
    codes = _batch.Codes(n)
    codes.not_finite(azimuth, Code.AZIMUTH_NOT_FINITE)
    return AzimuthResult(codes.nan(wrap(azimuth)), codes.valid, codes.code)


def azimuth_difference(azimuth_from, azimuth_to) -> AngleResult:
    """The signed difference ``azimuth_to − azimuth_from`` in (−180°, 180°] (spec 002, RF-22).

    Positive when ``azimuth_to`` is clockwise from ``azimuth_from``: 0.0001° from 359.9999° to 0°.
    Its absolute value is the angle between two directions on the compass, for lateral limits.

    Units: azimuths and the difference in degrees."""

    (start, end), n = _batch.to_batch((azimuth_from, 0), (azimuth_to, 0))
    codes = _batch.Codes(n)
    codes.not_finite(start, Code.AZIMUTH_NOT_FINITE)
    codes.not_finite(end, Code.AZIMUTH_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        difference = wrap(end - start + 180.0) - 180.0
    difference = np.where(difference == -180.0, 180.0, difference)
    return AngleResult(codes.nan(difference), codes.valid, codes.code)


def opposite_azimuth(azimuth) -> AzimuthResult:
    """The opposite azimuth, ``azimuth + 180°`` in [0°, 360°) (spec 002, RF-22).

    Units: azimuths in degrees."""

    (azimuth,), n = _batch.to_batch((azimuth, 0))
    codes = _batch.Codes(n)
    codes.not_finite(azimuth, Code.AZIMUTH_NOT_FINITE)
    return AzimuthResult(codes.nan(wrap(azimuth + 180.0)), codes.valid, codes.code)


# ------------------------------------------------------------ planes and normals (RF-2, RF-4, RF-5, RF-8)


def plane_normal(dip, dip_direction) -> VectorResult:
    """The canonical normal of a plane: the unit vector that points up (spec 002, RF-4).

    n = (sin δ · sin α, sin δ · cos α, cos δ) in the axes x East, y North, z up, for dip δ and dip
    direction α in degrees (Hoek and Bray 1981, appendix 2; Wyllie and Mah 2004, eq. III.1). The
    side it points to is the upper side (U) of the plane. A vertical plane (δ = 90°) has its normal
    horizontal towards α: 90/α and 90/(α + 180°) are the same plane with U and L swapped.

    A dip outside [0°, 90°] is ``DIP_OUT_OF_RANGE`` (a negative dip is not read as the opposite
    plane); NaN or infinite data have their ``*_NOT_FINITE`` code (RF-7).

    Units: dip and dip direction in degrees; the normal is a unit vector, without unit."""

    (dip, dip_direction), n = _batch.to_batch((dip, 0), (dip_direction, 0))
    codes = _batch.Codes(n)
    _check_plane(codes, dip, dip_direction)
    s = sind(dip)
    normal = np.stack([s * sind(dip_direction), s * cosd(dip_direction), cosd(dip)], axis=-1)
    return VectorResult(codes.nan(normal), codes.valid, codes.code)


def plane_from_normal(normal) -> PlaneResult:
    """The dip and dip direction of the plane with a given normal (spec 002, RF-5, RF-8).

    The inverse of RF-4 (Priest 1985): δ = atan2(√(n_x² + n_y²), n_z), α = atan2(n_x, n_y). The
    normal may have any length and sense: it is scaled to 1 and turned upwards (z >= 0); a
    horizontal one keeps its sense, so a vertical plane keeps its dip direction (RF-4). A vertical
    normal gives a horizontal plane with dip direction 0° and ``horizontal`` True (RF-8). A null
    normal is ``VECTOR_ZERO``; a NaN or infinite one, ``VECTOR_NOT_FINITE``.

    Units: the normal without unit (any length); dip and dip direction in degrees."""

    (normal,), n = _batch.to_batch((normal, 1))
    codes = _batch.Codes(n)
    dip, dip_direction, horizontal = plane_angles(unit(normal, codes))
    return PlaneResult(codes.nan(dip), codes.nan(dip_direction), codes.false(horizontal),
                       codes.valid, codes.code)


# ------------------------------------------------------------ lines and vectors (RF-3, RF-5, RF-8, RF-23)


def line_vector(trend, plunge) -> VectorResult:
    """The unit vector of a line with sense (spec 002, RF-3, RF-5).

    v = (cos p · sin t, cos p · cos t, −sin p) in the axes x East, y North, z up, for trend t and
    plunge p in degrees, the plunge positive downwards (Hoek and Bray 1981, appendix 2; Wyllie and
    Mah 2004, eq. III.6). A negative plunge points up. A plunge outside [−90°, 90°] is
    ``PLUNGE_OUT_OF_RANGE``.

    Units: trend and plunge in degrees; the vector is a unit vector, without unit."""

    (trend, plunge), n = _batch.to_batch((trend, 0), (plunge, 0))
    codes = _batch.Codes(n)
    _check_line(codes, trend, plunge)
    c = cosd(plunge)
    vector = np.stack([c * sind(trend), c * cosd(trend), -sind(plunge)], axis=-1)
    return VectorResult(codes.nan(vector), codes.valid, codes.code)


def line_from_vector(vector) -> LineResult:
    """The trend and plunge of a vector, keeping its sense (spec 002, RF-3, RF-5, RF-8).

    The inverse of :func:`line_vector` (Priest 1985): trend = atan2(v_x, v_y),
    plunge = atan2(−v_z, √(v_x² + v_y²)).
    A vector that points up has a negative plunge. A vertical vector has trend 0°, plunge ±90° and
    ``vertical`` True (RF-8). The vector may have any length; a null one is ``VECTOR_ZERO``.

    Units: the vector without unit (any length); trend and plunge in degrees."""

    (vector,), n = _batch.to_batch((vector, 1))
    codes = _batch.Codes(n)
    trend, plunge, vertical = line_angles(unit(vector, codes))
    return LineResult(codes.nan(trend), codes.nan(plunge), codes.false(vertical), codes.valid,
                      codes.code)


def to_lower_hemisphere(trend, plunge) -> LineResult:
    """A line without sense taken to the lower hemisphere (spec 002, RF-23).

    A negative plunge goes to the opposite line (trend + 180°, −plunge); a plunge of 0° keeps the
    trend given. The trend is normalised (RF-6) and otherwise kept: a vertical line keeps its trend
    (``vertical`` True), so the axis of a shaft still orients its section.

    Units: trend and plunge in degrees."""

    (trend, plunge), n = _batch.to_batch((trend, 0), (plunge, 0))
    codes = _batch.Codes(n)
    _check_line(codes, trend, plunge)
    up = plunge < 0.0
    lower_trend = wrap(np.where(up, trend + 180.0, trend))
    lower_plunge = np.abs(plunge)
    return LineResult(codes.nan(lower_trend), codes.nan(lower_plunge), codes.false(lower_plunge == 90.0),
                      codes.valid, codes.code)


# ------------------------------------------------------------ poles (RF-4, RF-5)


def pole_from_plane(dip, dip_direction) -> LineResult:
    """The pole of a plane: the line of its normal pointing down (spec 002, RF-4).

    Trend α + 180° (modulo 360°) and plunge 90° − δ (Priest 1985; Hoek and Bray 1981). The pole of
    a horizontal plane is vertical (``vertical`` True) with the trend α + 180°.

    Units: dip, dip direction, trend and plunge in degrees."""

    (dip, dip_direction), n = _batch.to_batch((dip, 0), (dip_direction, 0))
    codes = _batch.Codes(n)
    _check_plane(codes, dip, dip_direction)
    plunge = 90.0 - dip
    return LineResult(codes.nan(wrap(dip_direction + 180.0)), codes.nan(plunge),
                      codes.false(plunge == 90.0), codes.valid, codes.code)


def plane_from_pole(trend, plunge) -> PlaneResult:
    """The plane of a pole (spec 002, RF-5): dip 90° − plunge, dip direction trend + 180°.

    A pole is a line without sense: one with a negative plunge is taken to the lower hemisphere
    first (RF-23). A vertical pole gives a horizontal plane (``horizontal`` True) that keeps the dip
    direction trend + 180°.

    Units: trend, plunge, dip and dip direction in degrees."""

    (trend, plunge), n = _batch.to_batch((trend, 0), (plunge, 0))
    codes = _batch.Codes(n)
    _check_line(codes, trend, plunge)
    up = plunge < 0.0
    trend = np.where(up, trend + 180.0, trend)
    dip = 90.0 - np.abs(plunge)
    return PlaneResult(codes.nan(dip), codes.nan(wrap(trend + 180.0)), codes.false(dip == 0.0),
                       codes.valid, codes.code)


# ------------------------------------------------------------ strike and declination (RF-9, RF-10)

#: The strike is the dip direction plus this, by each rule (RF-9)
_STRIKE_FROM_DIP_DIRECTION = {"right": -90.0, "left": 90.0}


def _strike_offset(rule: str) -> float:
    try:
        return _STRIKE_FROM_DIP_DIRECTION[rule]
    except KeyError:
        raise ValueError(f"rule must be 'right' or 'left', not {rule!r}") from None


def strike_from_dip_direction(dip_direction, rule: str = "right") -> AzimuthResult:
    """The strike of a plane from its dip direction (spec 002, RF-9).

    ``rule="right"``: right-hand rule, strike = α − 90° (the dip is to the right of the strike,
    looking along it); ``rule="left"``: left-hand rule, strike = α + 90° (Priest 1985). The dip is
    the same in the two notations.

    Units: dip direction and strike in degrees."""

    offset = _strike_offset(rule)
    (dip_direction,), n = _batch.to_batch((dip_direction, 0))
    codes = _batch.Codes(n)
    codes.not_finite(dip_direction, Code.DIP_DIRECTION_NOT_FINITE)
    return AzimuthResult(codes.nan(wrap(dip_direction + offset)), codes.valid, codes.code)


def dip_direction_from_strike(strike, rule: str = "right") -> AzimuthResult:
    """The dip direction of a plane from its strike (spec 002, RF-9): the inverse of
    :func:`strike_from_dip_direction` with the same ``rule``.

    Units: strike and dip direction in degrees."""

    offset = _strike_offset(rule)
    (strike,), n = _batch.to_batch((strike, 0))
    codes = _batch.Codes(n)
    codes.not_finite(strike, Code.STRIKE_NOT_FINITE)
    return AzimuthResult(codes.nan(wrap(strike - offset)), codes.valid, codes.code)


def apply_declination(azimuth, declination) -> AzimuthResult:
    """A magnetic azimuth corrected by the declination (spec 002, RF-10).

    true = magnetic + declination, with the declination positive to the East and negative to the
    West (the usual convention of magnetic declination, also the one of the help of the stereonet
    reference program), normalised to [0°, 360°). Which orientations take it (dip directions, strikes, trends) is
    the caller's choice. One declination may serve a whole batch.

    Units: azimuths and declination in degrees."""

    (azimuth, declination), n = _batch.to_batch((azimuth, 0), (declination, 0))
    codes = _batch.Codes(n)
    codes.not_finite(azimuth, Code.AZIMUTH_NOT_FINITE)
    codes.not_finite(declination, Code.DECLINATION_NOT_FINITE)
    return AzimuthResult(codes.nan(wrap(azimuth + declination)), codes.valid, codes.code)
