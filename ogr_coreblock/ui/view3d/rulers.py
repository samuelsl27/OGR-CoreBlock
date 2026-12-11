# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The numbers of the rulers of the orthogonal panels (spec 015, change of 2026-12-11, RF-32). Numbers
only: no Qt and no VTK; whoever paints passes the width of a text.

A ruler gives the coordinate along an axis of the screen, rightwards along the bottom edge and upwards
along the left one, measured from the program's origin and written in its unit (a factor from the
metre). In parallel projection that coordinate is linear in the pixel: c(x) = f · [(focal − origin) ·
right + (x − w/2) · s], with s = scale / (h/2) metres a pixel, the same as the line of sight of
``camera.ray``; and c(y) = f · [(focal − origin) · up + (h/2 − y) · s] upwards.
"""

from __future__ import annotations

import math
from typing import Callable

import numpy as np

from .camera import Camera

#: spec 015, change of 2026-12-11 [SIN FUENTE]: the least distance between two numbered marks
MIN_GAP = 60.0
#: and the room left between two numbers
PAD = 8.0
MANTISSAS = (1.0, 2.0, 5.0)


def edge_axis(direction, axes) -> tuple:
    """(name, sign) of the program's axis most aligned with ``direction`` (change of 2026-12-11 (2),
    RF-38): the one of largest |cosine|, the first of the three in a tie at 1e-9, and the sign of its
    cosine."""

    best, found = -1.0, None
    for name, vector in axes:
        cosine = float(np.dot(direction, vector))
        if abs(cosine) > best + 1e-9:
            best, found = abs(cosine), (name, 1 if cosine >= 0.0 else -1)
    return found


def edge_axes(camera: Camera, axes) -> tuple:
    """((name, sign) of the bottom ruler, (name, sign) of the left one) for the program's ``axes``: the
    bottom runs to the right of the screen and the left one upwards (RF-38)."""

    return edge_axis(camera.right, axes), edge_axis(camera.up, axes)


def edge_coordinates(camera: Camera, width: float, height: float, origin, factor: float, axes=None) -> tuple:
    """((c0, dc) along the bottom edge, (c0, dc) down the left edge): the coordinate at pixel 0 and
    what it changes a pixel, x to the right and y down, of a camera in parallel projection. With the
    program's ``axes`` (RF-38) each takes the sign of the axis most aligned with its edge: with that axis
    parallel to the edge, the number is its coordinate, f · (P − origin) · axis."""

    s = camera.scale / (height / 2.0)
    rel = np.asarray(camera.focal, dtype=float) - np.asarray(origin, dtype=float)
    across = float(np.dot(rel, camera.right))
    along = float(np.dot(rel, camera.up))
    sx, sy = (1, 1) if axes is None else (edge_axes(camera, axes)[0][1], edge_axes(camera, axes)[1][1])
    horizontal = (sx * factor * (across - (width / 2.0) * s), sx * factor * s)
    vertical = (sy * factor * (along + (height / 2.0) * s), -sy * factor * s)
    return horizontal, vertical


def _text(value: float, decimals: int) -> str:
    text = f"{value:.{decimals}f}"
    return text[1:] if text.startswith("-") and float(text) == 0.0 else text  # no «-0»


def axis_ticks(start: float, per_pixel: float, length: float, text_width: Callable[[str], float],
               min_gap: float = MIN_GAP, pad: float = PAD) -> list:
    """The numbered marks of a ruler ``length`` pixels long whose coordinate is ``start`` at pixel 0
    and changes ``per_pixel`` a pixel: (pixel, value, text), the pixels growing. The step is the least
    of 1, 2 or 5 × 10ⁿ whose marks are at least ``min_gap`` pixels apart and further than the widest
    number plus ``pad``; the numbers have the decimals of the step and a decimal point."""

    rate = abs(float(per_pixel))
    if not (rate > 0.0 and math.isfinite(rate) and length > 0.0):
        return []
    end = start + per_pixel * length
    low, high = min(start, end), max(start, end)
    n = math.floor(math.log10(min_gap * rate)) - 1
    while True:
        for mantissa in MANTISSAS:
            step = mantissa * 10.0 ** n
            gap = step / rate
            if gap < min_gap:
                continue
            decimals = max(0, -n)
            first, last = math.ceil(low / step - 1e-9), math.floor(high / step + 1e-9)
            ticks = []
            for k in range(first, last + 1):
                value = round(k * step, decimals + 1) if decimals else k * step
                ticks.append(((value - start) / per_pixel, value, _text(value, decimals)))
            widest = max((text_width(t) for _p, _v, t in ticks), default=0.0)
            if gap >= widest + pad:
                return sorted(ticks)
        n += 1
