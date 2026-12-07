# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The stereographic projection, geometry only (spec 003).

The net is the unit disc (R = 1) seen from above, North up and East right. A line projects at the
distance r from the centre in the direction of its trend, with θ = 90° − plunge its angle from the
vertical of the hemisphere drawn:

- equal angle (Wulff): r = tan(θ/2);
- equal area (Lambert, Schmidt): r = √2 · sin(θ/2);

(Priest 1985, as reproduced in the lecture notes of Amadei, eq. 1-2 and 8; Wyllie and Mah 2004,
§2.5). The lower hemisphere is the default; the upper one is the lower turned 180° (RF-3). Lines
enter as vectors (the ones of spec 002) and lines without sense are taken to the hemisphere drawn.
Curves come as arrays of fixed size per call, (N, M, 2), with NaN between pieces and at the end
(RF-17). There is no text here: the letters of the border and the labels are spec 014's.

Options: ``method`` is ``"equal_angle"`` (default) or ``"equal_area"``; ``hemisphere`` is
``"lower"`` (default) or ``"upper"``. Anything else, or a step or interval that is not a positive
angle, raises ``ValueError`` (RF-18).
"""

from __future__ import annotations

import math

import numpy as np

from .. import _batch
from ._degrees import NUMERIC_ZERO, atan2d, cosd, sind
from ._vectors import line_angles, unit
from .codes import Code
from .results import (
    CircleResult,
    CurveResult,
    DiscLineResult,
    DiscPointResult,
    NetResult,
    SegmentResult,
)

METHODS = ("equal_angle", "equal_area")
HEMISPHERES = ("lower", "upper")
_SQRT2 = math.sqrt(2.0)
#: points inserted where a curve crosses the border: the border point, NaN, the opposite one; a
#: circle on the sphere crosses the horizontal plane at most twice
_SPLIT = 3
_MAX_SPLITS = 2


def _side(method: str, hemisphere: str) -> float:
    """The sign of z of the hemisphere drawn (−1 lower, +1 upper), checking the options."""

    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}, not {method!r}")
    if hemisphere not in HEMISPHERES:
        raise ValueError(f"hemisphere must be one of {HEMISPHERES}, not {hemisphere!r}")
    return 1.0 if hemisphere == "upper" else -1.0


def _angle_parameter(value, name: str, top: float) -> float:
    value = float(value)
    if not (0.0 < value <= top):
        raise ValueError(f"{name} must be an angle in degrees in (0, {top:g}], not {value!r}")
    return value


def _samples(step) -> int:
    """How many samples a full turn takes so that they are at most ``step`` degrees apart."""

    return math.ceil(360.0 / _angle_parameter(step, "step", 360.0)) + 1


def _drawn(v: np.ndarray, side: float) -> tuple[np.ndarray, np.ndarray]:
    """``v`` turned to the hemisphere drawn, and where it pointed away from it. A vector on the
    horizon (|z| within the numerical zero) counts as drawn: a great circle is not split at its
    ends."""

    away = side * v[..., 2] < -NUMERIC_ZERO
    return np.where(away[..., None], -v, v), away


def _to_disc(w: np.ndarray, method: str) -> np.ndarray:
    """The points of unit vectors ``w`` already in the hemisphere drawn (RF-1, RF-2)."""

    horizontal = np.hypot(w[..., 0], w[..., 1])
    theta = np.arctan2(horizontal, np.abs(w[..., 2]))
    r = np.tan(theta / 2.0) if method == "equal_angle" else _SQRT2 * np.sin(theta / 2.0)
    safe = np.where(horizontal > 0.0, horizontal, 1.0)
    return np.where((horizontal > 0.0)[..., None], (r / safe)[..., None] * w[..., :2], 0.0)


# ------------------------------------------------------------ points (RF-1 to RF-7)


def project(vectors, method: str = "equal_angle", hemisphere: str = "lower",
            keep_sense: bool = False) -> DiscPointResult:
    """The points of lines on the net (spec 003, RF-1 to RF-5).

    ``vectors`` (N, 3), of any non-zero length: poles (``plane_normal``, ``pole_from_plane``),
    lines (``line_vector``), intersections (``intersection_line``). A line that points to the
    other hemisphere is drawn by its opposite (spec 002, RF-23); with ``keep_sense=True`` it is
    drawn at the same point and marked ``other_hemisphere``. Equal angle r = tan((90° − plunge)/2),
    equal area r = √2 · sin((90° − plunge)/2) (Priest 1985; Amadei, eq. 1-2 and 8); the upper
    hemisphere is the lower turned 180° (Amadei, eq. 4).

    Units: the vectors without unit (any length); the points of the net without unit (the net is the unit
    disc)."""

    side = _side(method, hemisphere)
    (vectors,), n = _batch.to_batch((vectors, 1))
    codes = _batch.Codes(n)
    w, away = _drawn(unit(vectors, codes), side)
    point = _to_disc(w, method)
    return DiscPointResult(codes.nan(point), codes.false(away & bool(keep_sense)), codes.valid, codes.code)


def unproject(points, method: str = "equal_angle", hemisphere: str = "lower") -> DiscLineResult:
    """The line that projects at each point of the plane of the net (spec 003, RF-6, RF-7).

    The inverse of :func:`project` by the complete projection (Brady and Brown 2004, §9.2.2):
    θ = 2 · atan(r) in equal angle and θ = 2 · asin(r / √2) in equal area. Inside the disc the line
    is in the hemisphere drawn; outside (``outside`` True) it is in the other one, with a negative
    plunge in the lower net; :func:`~ogr_coreblock.orientation.to_lower_hemisphere` gives its
    usual form. In equal area a point farther than √2 is ``BEYOND_PROJECTION``. The centre gives
    trend 0° and ``vertical`` (spec 002, RF-8); the plane of which the line is the pole comes from
    spec 002 (``plane_from_normal`` or ``plane_from_pole``).

    Units: the points of the net without unit (the net is the unit disc); trend and plunge in degrees; the
    vector is a unit vector, without unit."""

    side = _side(method, hemisphere)
    (points,), n = _batch.to_batch((points, (2,)))
    codes = _batch.Codes(n)
    codes.not_finite(points, Code.POINT_NOT_FINITE)
    clean = np.where(codes.valid[:, None], points, 0.0)
    r = np.hypot(clean[:, 0], clean[:, 1])
    if method == "equal_angle":
        theta = 2.0 * np.arctan(r)
    else:
        codes.flag(r > _SQRT2 * (1.0 + 1e-12), Code.BEYOND_PROJECTION)
        theta = 2.0 * np.arcsin(np.clip(r / _SQRT2, 0.0, 1.0))
    direction = np.where((r > 0.0)[:, None], clean / np.where(r > 0.0, r, 1.0)[:, None], 0.0)
    vector = np.column_stack([np.sin(theta)[:, None] * direction, side * np.cos(theta)])
    trend, plunge, vertical = line_angles(vector)
    return DiscLineResult(codes.nan(vector), codes.nan(trend), codes.nan(plunge), codes.false(r > 1.0),
                          codes.false(vertical), codes.valid, codes.code)


# ------------------------------------------------------------ curves (RF-8, RF-10, RF-11, RF-17)


def _frame(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two unit vectors that make a right-handed frame with each axis ``a`` (N, 3): e₁ horizontal."""

    horizontal = np.hypot(a[:, 0], a[:, 1])
    level = horizontal > NUMERIC_ZERO
    safe = np.where(level, horizontal, 1.0)
    e1 = np.where(level[:, None], np.column_stack([a[:, 1], -a[:, 0], np.zeros(len(a))]) / safe[:, None],
                  [1.0, 0.0, 0.0])
    return e1, np.cross(a, e1)


def _cone_curves(a: np.ndarray, theta: np.ndarray, method: str, side: float, samples: int) -> np.ndarray:
    """The polylines (N, samples + 6, 2) of the cones of axes ``a`` and semi-angles ``theta`` (°).

    The cone is sampled at equal turns ω around its axis; the lines that point to the other
    hemisphere are drawn by their opposites (RF-10). Where two samples in a row are on different
    sides, the border point of that side, NaN and the opposite border point are inserted."""

    n = len(a)
    e1, e2 = _frame(a)
    omega = np.linspace(0.0, 360.0, samples)
    ring = cosd(omega)[None, :, None] * e1[:, None, :] + sind(omega)[None, :, None] * e2[:, None, :]
    v = cosd(theta)[:, None, None] * a[:, None, :] + sind(theta)[:, None, None] * ring
    w, away = _drawn(v, side)
    points = _to_disc(w, method)

    out = np.full((n, samples + _SPLIT * _MAX_SPLITS, 2), np.nan)
    switch = away[:, 1:] != away[:, :-1]
    shift = _SPLIT * np.concatenate([np.zeros((n, 1), dtype=int), np.cumsum(switch, axis=1)], axis=1)
    rows = np.arange(n)[:, None]
    out[rows, np.arange(samples)[None, :] + shift] = points
    case, k = np.nonzero(switch)
    if len(case):
        # the exact turn ω* where the cone meets the horizontal plane: e₁ is horizontal, so
        # z(ω) = cos θ a_z + sin θ sin ω e₂_z = 0; of its two roots, the one between the samples
        e2z = e2[case, 2]
        sine = -cosd(theta[case]) * a[case, 2] / np.where(e2z != 0.0, sind(theta[case]) * e2z, 1.0)
        first = np.degrees(np.arcsin(np.clip(sine, -1.0, 1.0))) % 360.0
        second = (180.0 - first) % 360.0
        middle = 0.5 * (omega[k] + omega[k + 1])

        def gap(root):
            return np.abs((root - middle + 180.0) % 360.0 - 180.0)

        root = np.where(gap(first) <= gap(second), first, second)
        ring_at = cosd(root)[:, None] * e1[case] + sind(root)[:, None] * e2[case]
        crossing = (cosd(theta[case])[:, None] * a[case] + sind(theta[case])[:, None] * ring_at)[:, :2]
        crossing /= np.linalg.norm(crossing, axis=1)[:, None]
        border = np.where(away[case, k][:, None], -crossing, crossing)  # on the side of sample k
        at = k + shift[case, k] + 1
        out[case, at] = border
        out[case, at + 2] = -border
    return out


def _cone_checks(codes: _batch.Codes, theta: np.ndarray) -> None:
    codes.not_finite(theta, Code.SEMI_ANGLE_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag((theta < 0.0) | (theta > 180.0), Code.SEMI_ANGLE_OUT_OF_RANGE)


def small_circle(axes, semi_angles, method: str = "equal_angle", hemisphere: str = "lower",
                 step: float = 1.0) -> CurveResult:
    """The cone of each axis and semi-angle θ ∈ [0°, 180°] as a polyline (spec 003, RF-10, RF-17).

    Sampled every ``step`` degrees at most around its axis: (N, ⌈360/step⌉ + 7, 2). Where the cone
    crosses the horizontal plane the polyline is cut at the border and goes on from the opposite
    side (the lines of the other hemisphere by their opposites), with NaN between the pieces.
    θ = 0° is one point; θ = 90° the great circle of the plane normal to the axis; θ > 90° the cone
    of 180° − θ about the opposite axis. A semi-angle out of range is ``SEMI_ANGLE_OUT_OF_RANGE``.

    Units: semi-angles and ``step`` in degrees; the axes and the points of the curve without unit (the net is
    the unit disc)."""

    side, samples = _side(method, hemisphere), _samples(step)
    (axes, theta), n = _batch.to_batch((axes, 1), (semi_angles, 0))
    codes = _batch.Codes(n)
    a = unit(axes, codes)
    _cone_checks(codes, theta)
    curve = _cone_curves(a, np.where(codes.valid, theta, 0.0), method, side, samples)
    return CurveResult(codes.nan(curve), codes.valid, codes.code)


def great_circle(normals, method: str = "equal_angle", hemisphere: str = "lower",
                 step: float = 1.0) -> CurveResult:
    """The great circle of each plane, given by its normal, as a polyline (spec 003, RF-8, RF-17).

    The lines of the plane from border to border, every ``step`` degrees at most: the cone of 90°
    about the normal, so (N, ⌈360/step⌉ + 7, 2) like :func:`small_circle`; its other half retraces
    the same arc. The great circle of a horizontal plane is the whole border.

    Units: ``step`` in degrees; the normals and the points of the curve without unit (the net is the unit
    disc)."""

    side, samples = _side(method, hemisphere), _samples(step)
    (normals,), n = _batch.to_batch((normals, 1))
    codes = _batch.Codes(n)
    a = unit(normals, codes)
    curve = _cone_curves(a, np.full(n, 90.0), method, side, samples)
    return CurveResult(codes.nan(curve), codes.valid, codes.code)


def friction_cone(friction_angles, kind: str = "poles", method: str = "equal_angle",
                  hemisphere: str = "lower", step: float = 1.0) -> CurveResult:
    """The friction cone of a friction angle φ ∈ [0°, 90°] (spec 003, RF-11; Wyllie and Mah 2004,
    §2.6; Hoek and Bray 1981).

    Both have a vertical axis. ``kind="poles"``: semi-angle φ from the centre; the poles of the
    planes that dip less than φ fall inside. ``kind="planes"``: semi-angle 90° − φ, φ from the
    border, for great circles and intersections. φ out of range is ``FRICTION_ANGLE_OUT_OF_RANGE``.

    Units: friction angles and ``step`` in degrees; the points of the curve without unit (the net is the unit
    disc)."""

    if kind not in ("poles", "planes"):
        raise ValueError(f"kind must be 'poles' or 'planes', not {kind!r}")
    side, samples = _side(method, hemisphere), _samples(step)
    (phi,), n = _batch.to_batch((friction_angles, 0))
    codes = _batch.Codes(n)
    codes.not_finite(phi, Code.FRICTION_ANGLE_NOT_FINITE)
    with np.errstate(invalid="ignore"):
        codes.flag((phi < 0.0) | (phi > 90.0), Code.FRICTION_ANGLE_OUT_OF_RANGE)
    phi = np.where(codes.valid, phi, 0.0)
    theta = phi if kind == "poles" else 90.0 - phi
    down = np.tile([0.0, 0.0, -1.0], (n, 1))
    curve = _cone_curves(down, theta, method, side, samples)
    return CurveResult(codes.nan(curve), codes.valid, codes.code)


# ------------------------------------------------------------ exact circles in equal angle (RF-9)


def small_circle_arc(axes, semi_angles, hemisphere: str = "lower") -> CircleResult:
    """The exact circle of each cone in equal angle (spec 003, RF-9).

    In equal angle every circle of the sphere projects as a circle (Priest 1985). Its two ends in the
    vertical plane of the axis are at s(p − θ) and s(p + θ) along the azimuth of the axis, with p
    the plunge of the axis and s(q) = tan((90° − q)/2); the centre is their half sum and the radius
    their half difference (Amadei, eq. 5-6). s goes on past the vertical, so this holds for every θ.
    When one end is infinite the cone passes through the focus of the projection (the zenith for the
    lower hemisphere, the nadir for the upper) and projects as a straight line: ``straight`` True,
    centre and radius NaN. The upper hemisphere is computed with the axis reflected in the
    horizontal plane.

    Units: semi-angles in degrees; the axes, the centre and the radius without unit (the net is the unit
    disc)."""

    side = _side("equal_angle", hemisphere)
    (axes, theta), n = _batch.to_batch((axes, 1), (semi_angles, 0))
    codes = _batch.Codes(n)
    a = unit(axes, codes)
    _cone_checks(codes, theta)
    theta = np.where(codes.valid, theta, 0.0)
    horizontal = np.hypot(a[:, 0], a[:, 1])
    level = horizontal > NUMERIC_ZERO
    towards = np.where(level[:, None], a[:, :2] / np.where(level, horizontal, 1.0)[:, None], [0.0, 1.0])
    plunge = atan2d(-a[:, 2], horizontal) * (-side)  # the lower net: as it is; the upper: reflected
    ends = []
    straight = np.zeros(n, dtype=bool)
    for q in (plunge - theta, plunge + theta):
        half = (90.0 - q) / 2.0
        c = cosd(half)
        straight |= np.abs(c) <= NUMERIC_ZERO
        ends.append(sind(half) / np.where(np.abs(c) > NUMERIC_ZERO, c, 1.0))
    centre = (0.5 * (ends[0] + ends[1]))[:, None] * towards
    radius = 0.5 * np.abs(ends[0] - ends[1])
    centre = np.where(straight[:, None], np.nan, centre)
    radius = np.where(straight, np.nan, radius)
    return CircleResult(codes.nan(centre), codes.nan(radius), codes.false(straight), codes.valid, codes.code)


def great_circle_arc(normals, hemisphere: str = "lower") -> CircleResult:
    """The exact circle of the great circle of each plane in equal angle (spec 003, RF-9).

    Radius R / cos δ and centre at R · tan δ towards α + 180° in the lower hemisphere and towards α
    in the upper (Amadei, eq. 9-11; the thesis of the stereonet reference program, figure 3.4, after
    Priest 1985): the cone of 90° about the normal. A vertical plane projects as a diameter
    (``straight``).

    Units: the normals, the centre and the radius without unit (the net is the unit disc)."""

    (normals,), n = _batch.to_batch((normals, 1))
    return small_circle_arc(normals, np.full(n, 90.0), hemisphere=hemisphere)


# ------------------------------------------------------------ nets (RF-12, RF-13)


def net(axes, interval: float = 10.0, method: str = "equal_angle", hemisphere: str = "lower",
        step: float = 1.0) -> NetResult:
    """The net of each axis (spec 003, RF-12, RF-13).

    Meridians: the great circles of the planes that contain the axis, ⌈180°/interval⌉ of them at
    equal turns (N, K₁, M, 2). Parallels: the cones about the axis with semi-angles that are
    multiples of the interval below 90° (N, K₂, M, 2); each one draws both of its sides, since the
    cones of θ and 180° − θ are the same lines without sense. The polar net is the one of the axis
    000/90 and the equatorial net the one of the axis 000/00 (the help of the stereonet reference
    program: «Polar, Equatorial or Custom axis»; Amadei, §3-4). The interval is in (0°, 90°].

    Units: ``interval`` and ``step`` in degrees; the axes and the points of the curves without unit (the net
    is the unit disc)."""

    interval = _angle_parameter(interval, "interval", 90.0)
    side, samples = _side(method, hemisphere), _samples(step)
    (axes,), n = _batch.to_batch((axes, 1))
    codes = _batch.Codes(n)
    a = unit(axes, codes)
    a = np.where(codes.valid[:, None], a, [0.0, 0.0, -1.0])
    e1, e2 = _frame(a)

    meridians_count = math.ceil(180.0 / interval)
    turn = np.arange(meridians_count) * (180.0 / meridians_count)
    normals = cosd(turn)[None, :, None] * e1[:, None, :] + sind(turn)[None, :, None] * e2[:, None, :]
    meridians = _cone_curves(normals.reshape(-1, 3), np.full(n * meridians_count, 90.0), method, side, samples)

    parallels_count = math.ceil(90.0 / interval) - 1
    theta = np.arange(1, parallels_count + 1) * (90.0 / (parallels_count + 1))
    parallels = _cone_curves(np.repeat(a, parallels_count, axis=0), np.tile(theta, n), method, side, samples)

    width = samples + _SPLIT * _MAX_SPLITS
    meridians = meridians.reshape(n, meridians_count, width, 2)
    parallels = parallels.reshape(n, parallels_count, width, 2)
    return NetResult(codes.nan(meridians), codes.nan(parallels), codes.valid, codes.code)


# ------------------------------------------------------------ border and radial lines (RF-14, RF-16)


def border_point(azimuths) -> DiscPointResult:
    """The point of the border of each azimuth, for the ticks of the border (spec 003, RF-14).

    (sin α, cos α), exact at the multiples of 90°, the same in both hemispheres (the net is always
    seen from above). The letters N, E, S, W are text: spec 014.

    Units: azimuths in degrees; the points without unit (the net is the unit disc)."""

    (azimuth,), n = _batch.to_batch((azimuths, 0))
    codes = _batch.Codes(n)
    codes.not_finite(azimuth, Code.AZIMUTH_NOT_FINITE)
    point = np.column_stack([sind(azimuth), cosd(azimuth)])
    return DiscPointResult(codes.nan(point), np.zeros(n, dtype=bool), codes.valid, codes.code)


def azimuth_line(azimuths, hemisphere: str = "lower", diameter: bool = False) -> SegmentResult:
    """The radial line of each azimuth (spec 003, RF-16): the projection of the lines of that trend
    from horizontal to vertical, from the centre to the border (towards the azimuth in the lower
    hemisphere, towards the opposite one in the upper). With ``diameter=True`` it goes on to the
    other side. For the axis of a tunnel and the lateral limits of planar sliding and toppling.

    Units: azimuths in degrees; the points without unit (the net is the unit disc)."""

    side = _side("equal_angle", hemisphere)
    (azimuth,), n = _batch.to_batch((azimuths, 0))
    codes = _batch.Codes(n)
    codes.not_finite(azimuth, Code.AZIMUTH_NOT_FINITE)
    end = -side * np.column_stack([sind(azimuth), cosd(azimuth)])
    start = -end if diameter else np.zeros_like(end)
    return SegmentResult(codes.nan(start), codes.nan(end), codes.valid, codes.code)
