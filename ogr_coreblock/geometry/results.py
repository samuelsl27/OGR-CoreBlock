# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of spec 004 return (RF-2, RF-5 to RF-9, RF-11 to RF-13, RF-18, RF-21).

Like those of specs 002 and 003, every result is a named tuple of arrays whose first dimension is
the number of cases N, with ``valid`` (bool) and ``code`` (int, a
:class:`~ogr_coreblock.orientation.Code`). A case whose data are not valid has NaN in its real
values, −1 in its indices and False in its flags. Lengths in metres, areas in m², volumes in m³,
points and vectors as ``(N, 3)`` arrays in the global axes x East, y North, z up.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class HalfSpacesResult(NamedTuple):
    """Half-spaces nᵢ · x ≤ dᵢ: outward ``normals`` (N, m, 3) and ``ds`` (N, m) in metres."""

    normals: np.ndarray
    ds: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class PyramidResult(NamedTuple):
    """A pyramid {v : aᵢ · v ≤ 0} (RF-12, RF-17). ``empty``: it is only its apex; otherwise
    ``direction`` (N, 3) is a unit vector inside it (NaN when it is empty)."""

    empty: np.ndarray
    direction: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class DigitsResult(NamedTuple):
    """The digits (N, n) of half-space codes, joint 1 first: 0 upper, 1 lower (RF-11)."""

    digits: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class CodeNumberResult(NamedTuple):
    """Half-space codes as integers (N,), joint 1 the most significant digit (RF-11)."""

    number: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class RemovabilityResult(NamedTuple):
    """Finiteness and removability of the block of a code (RF-13).

    ``finite``: the joint pyramid JP and the excavation pyramid EP meet only at the origin.
    ``removable``: finite and with a JP that is not only its apex. ``reason``: 0 when removable,
    ``EMPTY_JOINT_PYRAMID`` (tapered) or ``INFINITE_BLOCK``. ``direction`` (N, 3): for an infinite
    block, a unit direction of JP ∩ EP along which it goes on; NaN otherwise."""

    finite: np.ndarray
    removable: np.ndarray
    reason: np.ndarray
    direction: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class BlockResult(NamedTuple):
    """A block (RF-2, RF-4 to RF-7, RF-16 to RF-19), with m half-spaces and P convex parts.

    - ``volume`` (N,), ``centroid`` (N, 3): the centre of gravity of the volume.
    - ``vertices`` (N, P, 2m − 4, 3): the vertices of each part, NaN after the last.
    - ``faces`` (N, P, m, m − 1): for each part and each half-space, the indices of the vertices of
      its face in that part, anticlockwise seen from outside, −1 after the last (and for a
      half-space that gives no face there, and for a partition).
    - ``edges`` (N, P, 3m − 6, 2) and ``edge_faces`` (N, P, 3m − 6, 2): the two vertices of each
      edge and the two half-spaces whose faces meet on it; −1 for no edge.
    - ``face_area`` (N, m), ``face_centroid`` (N, m, 3), ``face_normal`` (N, m, 3): per half-space,
      summed over the parts; the normal is the outward unit normal (NaN if it gives no face).
    - ``redundant`` (N, m): the half-space gives no face of non-zero area (RF-4), or is a partition.
    - ``edge_length`` (N, m, m): the length of the edge common to the faces i and j, summed over
      the parts; 0 if they share none (RF-6).
    - ``persistence`` (N, m): the largest distance between two points of each face (RF-7).
    - ``unbounded_direction`` (N, 3): for an unbounded block, a direction along which it goes on
      (RF-17); NaN otherwise.

    An empty or flat block (``EMPTY_BLOCK``, ``FLAT_BLOCK``) has volume, areas, edge lengths and
    persistences 0 and NaN in the rest (RF-16)."""

    volume: np.ndarray
    centroid: np.ndarray
    vertices: np.ndarray
    faces: np.ndarray
    edges: np.ndarray
    edge_faces: np.ndarray
    face_area: np.ndarray
    face_centroid: np.ndarray
    face_normal: np.ndarray
    redundant: np.ndarray
    edge_length: np.ndarray
    persistence: np.ndarray
    unbounded_direction: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class TraceResult(NamedTuple):
    """The traces of each face (N, m) on a set of faces: their ``total`` and the ``longest`` (RF-6)."""

    total: np.ndarray
    longest: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class HeightResult(NamedTuple):
    """The apex height (N,) over a set of planes, the index of the ``vertex`` (N,) that gives it in
    the points given, and the ``point`` (N, 3) itself (RF-8)."""

    height: np.ndarray
    vertex: np.ndarray
    point: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class LengthResult(NamedTuple):
    """A length (N,) in metres."""

    length: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class CrossingResult(NamedTuple):
    """How a segment A → B crosses a block (RF-21).

    ``hits``: some part of the segment is inside. ``t_in`` and ``t_out`` (N,): the parameters of
    the first entry and the last exit, in [0, 1] along A + t (B − A), and ``point_in`` and
    ``point_out`` (N, 3). ``face_in`` and ``face_out`` (N,): the half-spaces it enters and leaves
    by, −1 if it starts or ends inside. ``length`` (N,): the length of the segment inside the block
    (the sum of its pieces if it leaves and comes back into a non-convex block)."""

    hits: np.ndarray
    t_in: np.ndarray
    t_out: np.ndarray
    point_in: np.ndarray
    point_out: np.ndarray
    face_in: np.ndarray
    face_out: np.ndarray
    length: np.ndarray
    valid: np.ndarray
    code: np.ndarray


# ------------------------------------------------------------ spec 013: scaling blocks


class MeasuresResult(NamedTuple):
    """The measures of a block that can be limited (spec 013, RF-1): ``trace`` (N, m), the trace of
    each half-space on the free faces (the longest or their sum); ``persistence`` (N, m), the largest
    distance between two points of each face; ``volume`` (m³); ``weight`` (kN, NaN without a unit
    weight); ``exposed_area`` (m², the sum of the free faces); ``apex_height`` (m, the largest
    distance of a vertex to the nearest plane of a free face; NaN without free faces); ``extent`` (m,
    along the direction given; NaN without one)."""

    trace: np.ndarray
    persistence: np.ndarray
    volume: np.ndarray
    weight: np.ndarray
    exposed_area: np.ndarray
    apex_height: np.ndarray
    extent: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class ScaleResult(NamedTuple):
    """A block scaled to its limits (spec 013, RF-4–RF-7): ``factor`` s in (0, 1] (1, not scaled);
    ``governing``, the :class:`~ogr_coreblock.geometry.ScaleParameter` that gave it (``NONE`` when s =
    1, −1 when the case is not valid); ``face``, the half-space of the trace or persistence that
    governed (−1 otherwise); ``ds`` (N, m), the half-spaces of the scaled block (the normals do not
    change); and the measures of :class:`MeasuresResult` of the scaled block."""

    factor: np.ndarray
    governing: np.ndarray
    face: np.ndarray
    ds: np.ndarray
    trace: np.ndarray
    persistence: np.ndarray
    volume: np.ndarray
    weight: np.ndarray
    exposed_area: np.ndarray
    apex_height: np.ndarray
    extent: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class LineScaleResult(NamedTuple):
    """The largest factor s in (0, 1] for which a scaled block touches a line (spec 013, RF-9):
    ``factor`` (NaN when there is none) and ``found``."""

    factor: np.ndarray
    found: np.ndarray
    valid: np.ndarray
    code: np.ndarray
