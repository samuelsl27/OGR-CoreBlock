# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The force diagram of a bolt and the mark of where it crosses its joint, as points in space for a 3D view
(spec 008, change of 2026-12-23, RF-24 and RF-25). No Qt here: the program gives the strokes to the view.

What is drawn is the calculation of RF-8, the tensile force a bolt can apply at any point along it with
the mode that limits it. How it is drawn has no source [SIN FUENTE]: the diagram rises square to the bolt,
in the plane it makes with an axis of the program, and a line from the head and another from the end close
it.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock import _batch
from ogr_coreblock.orientation import Code

from .bolts import _check_vectors, force_diagram
from .properties import BoltFailure
from .results import BoltDiagramResult, IntersectionMarkResult

#: the points along a bolt where its diagram is evaluated
DIAGRAM_SAMPLES = 41
#: the last point is this fraction of the bolt short of its end: there the anchorage is nil and every capacity
#: 0, which is not a point of the diagram (that of a mechanically anchored bolt is a horizontal line)
_END_BACK = 1e-6
#: an axis this near the direction of the bolt (the sine of their angle) gives no plane with it
_ALONG = 1e-6


def _square_to(directions, axes) -> np.ndarray:
    """(N, 3): the unit vector square to each unit direction, towards the first of its ``axes`` (N, 3, 3)
    that is not along it, in the plane of the two; NaN when all three are."""

    up = np.full(directions.shape, np.nan)
    for k in range(3):
        axis = axes[:, k]
        with np.errstate(invalid="ignore", divide="ignore"):
            across = axis - np.einsum("ij,ij->i", axis, directions)[:, None] * directions
            size = np.linalg.norm(across, axis=1)
            take = np.isnan(up[:, 0]) & (size > _ALONG * np.linalg.norm(axis, axis=1))
            up[take] = (across / size[:, None])[take]
    return up


def bolt_diagram(kind, params, heads, ends, axes, table=None, acting=BoltFailure.NONE, force=0.0, *,
                 samples: int = DIAGRAM_SAMPLES) -> BoltDiagramResult:
    """The force diagram of N bolts placed in space (spec 008, RF-24): their capacity at ``samples`` points
    from the head to the end and the failure mode that limits it in each stretch, both of
    :func:`force_diagram`, with the unit vector the diagram rises along. The strokes to draw are those of
    :meth:`BoltDiagramResult.strokes`, at the scale the program chooses.

    ``kind`` (N,) and ``params`` (N, 6), its design properties, with ``table`` (N, Kt, 2) for a user-defined
    bolt; ``heads`` and ``ends`` (N, 3); ``axes`` (N, 3, 3), three vectors, one per row, by preference: the
    diagram lies in the plane of the bolt and the first of them that is not along it. ``acting`` (N,), the
    :class:`BoltFailure` a bolt that acts on a block has there, 0 for one that does not or when it does not
    matter: with ``SHEAR`` the diagram is constant, ``force`` (N,), «a constant support force for the length
    of the bolt»; with ``COMPRESSION`` it is that of the bolt, all in that mode [SIN FUENTE]; with any other,
    that of the bolt. A bolt without length or with a coordinate that is not finite, axes that give no plane
    and a negative or not finite ``force`` with ``SHEAR`` make the case invalid, as the properties do.

    Units: ``heads``, ``ends`` and the distances of ``table`` in m, in the global axes; ``force`` in kN, as the
    capacities; the parameters as :func:`bolt_capacity`; ``axes``, ``kind`` and ``acting`` without unit."""

    samples = int(samples)
    if samples < 2:
        raise ValueError(f"samples must be at least 2, not {samples}")
    if table is None:
        table = np.full((2, 2), np.nan)
    kt = np.shape(table)[-2]
    (kind, params, heads, ends, axes, table, acting, force), n = _batch.to_batch(
        (kind, 0), (params, (6,)), (heads, 1), (ends, 1), (axes, 2), (table, (kt, 2)), (acting, 0), (force, 0))
    span = ends - heads
    codes = _batch.Codes(n)
    _check_vectors(codes, span[:, None])
    codes.not_finite(axes, Code.VECTOR_NOT_FINITE)
    with np.errstate(invalid="ignore", divide="ignore"):
        lengths = np.linalg.norm(span, axis=1)
        up = _square_to(span / lengths[:, None], axes)
    codes.flag(np.isnan(up[:, 0]), Code.VECTOR_ZERO)
    shear = acting == BoltFailure.SHEAR
    codes.flag(shear & ~(np.isfinite(force) & (force >= 0.0)), Code.BOLT_PARAMETER_INVALID)

    along = np.linspace(0.0, 1.0 - _END_BACK, samples)
    middle = 0.5 * (along[:-1] + along[1:])
    safe = np.where(np.isfinite(lengths) & (lengths > 0.0), lengths, 1.0)[:, None]
    at_points = force_diagram(kind, params, safe[:, 0], along * safe, table)
    between = force_diagram(kind, params, safe[:, 0], middle * safe, table)
    bad = codes.valid & ~at_points.valid  # the geometry first, then the properties
    codes.code[bad] = at_points.code[bad]
    capacity = np.where(shear[:, None], force[:, None], at_points.capacity)
    failure = np.where(shear[:, None] | (acting == BoltFailure.COMPRESSION)[:, None], acting[:, None],
                       between.failure).astype(np.int64)
    failure[~codes.valid] = BoltFailure.NONE
    with np.errstate(invalid="ignore"):
        base = heads[:, None] + along[None, :, None] * span[:, None]
    return BoltDiagramResult(codes.nan(base), codes.nan(up), codes.nan(capacity), failure, codes.valid, codes.code)


def intersection_mark(heads, ends, inside, axes, size=0.04) -> IntersectionMarkResult:
    """The mark of where N bolts cross the joint they leave their block by (spec 008, RF-25): a cross of three
    strokes, one along each of ``axes``, at the length ``inside`` from the head along the bolt.

    ``heads`` and ``ends`` (N, 3); ``inside`` (N,), the length Lw of :func:`bolt_crossing` plus that before the
    block, if any; ``axes`` (N, 3, 3), three vectors, one per row, of which only the direction counts; ``size``
    (N,), the length of each stroke as a fraction of the bolt [SIN FUENTE]. An ``inside`` outside the bolt
    gives ``BOLT_LENGTH_INVALID``.

    Units: ``heads``, ``ends`` and ``inside`` in m, in the global axes; ``size`` and ``axes`` without unit."""

    (heads, ends, inside, axes, size), n = _batch.to_batch((heads, 1), (ends, 1), (inside, 0), (axes, 2), (size, 0))
    span = ends - heads
    codes = _batch.Codes(n)
    _check_vectors(codes, span[:, None])
    _check_vectors(codes, axes)
    with np.errstate(invalid="ignore", divide="ignore"):
        lengths = np.linalg.norm(span, axis=1)
        codes.flag(~((inside >= 0.0) & (inside <= lengths * (1.0 + 1e-9))), Code.BOLT_LENGTH_INVALID)
        codes.flag(~(np.isfinite(size) & (size > 0.0)), Code.BOLT_LENGTH_INVALID)
        point = heads + span * (inside / lengths)[:, None]
        arms = axes / np.linalg.norm(axes, axis=2)[:, :, None] * (0.5 * size * lengths)[:, None, None]
        starts, stops = point[:, None] - arms, point[:, None] + arms
    return IntersectionMarkResult(codes.nan(point), codes.nan(starts), codes.nan(stops), codes.valid, codes.code)
